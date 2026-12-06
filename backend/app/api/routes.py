import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import settings
from backend.app.db.session import get_db
from backend.app.models.entities import EventRequest, Proposal, WorkflowRun, ApprovalDecision, Document, N8NLog
from backend.app.schemas.schemas import (
    EventCreate, EventOut, ApprovalRequest, RevisionRequest, KnowledgeSearchRequest,
)
from backend.app.rag.store import get_rag_store
from backend.app.workflows.event_workflow import run_event_workflow
from backend.app.integrations.a2a_client import a2a_policy_client
from backend.app.integrations.n8n_client import n8n_client
from backend.app.services.domain import load_cost_catalogue

router = APIRouter()


def _now():
    return datetime.now(timezone.utc)


async def _log_n8n(db: AsyncSession, *, event_id: str | None, action: str, result: dict[str, Any], payload: dict[str, Any]):
    status = "success" if result.get("ok") else ("skipped" if result.get("skipped") else "failed")
    log = N8NLog(
        event_id=event_id,
        action=action,
        status=status,
        request_payload=payload,
        response_payload={k: v for k, v in result.items() if k != "ok"},
        error=str(result.get("error") or result.get("reason") or ""),
    )
    db.add(log)
    await db.commit()


def _event_to_dict(e: EventRequest) -> dict[str, Any]:
    return {
        "id": e.id,
        "name": e.name,
        "category": e.category,
        "description": e.description,
        "event_date": e.event_date,
        "start_time": e.start_time,
        "end_time": e.end_time,
        "expected_participants": e.expected_participants,
        "preferred_venue": e.preferred_venue,
        "budget_limit": e.budget_limit,
        "additional_requirements": e.additional_requirements,
        "requester_name": e.requester_name,
        "requester_email": e.requester_email,
        "status": e.status,
    }


@router.get("/health")
async def health():
    return {"status": "ok", "service": settings.app_name, "time": _now().isoformat()}


@router.post("/api/events", response_model=EventOut)
async def create_event(payload: EventCreate, db: AsyncSession = Depends(get_db)):
    event = EventRequest(**payload.model_dump(), status="draft")
    db.add(event)
    await db.commit()
    await db.refresh(event)

    # n8n registration
    n8n_payload = {"event": _event_to_dict(event)}
    n8n_result = await n8n_client.send_event("event_registered", n8n_payload)
    await _log_n8n(db, event_id=event.id, action="event_registered", result=n8n_result, payload=n8n_payload)

    return event


@router.get("/api/events", response_model=list[EventOut])
async def list_events(status: str | None = Query(default=None), db: AsyncSession = Depends(get_db)):
    q = select(EventRequest).order_by(desc(EventRequest.created_at))
    if status:
        q = q.where(EventRequest.status == status)
    res = await db.execute(q)
    return list(res.scalars().all())


@router.get("/api/events/{event_id}", response_model=EventOut)
async def get_event(event_id: str, db: AsyncSession = Depends(get_db)):
    event = await db.get(EventRequest, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.post("/api/events/{event_id}/plan")
async def plan_event(event_id: str, db: AsyncSession = Depends(get_db)):
    event = await db.get(EventRequest, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    event.status = "planning"
    await db.commit()

    # Run LangGraph workflow
    try:
        result = await run_event_workflow(event=_event_to_dict(event), event_id=event.id, thread_id=event.id)
    except Exception as e:
        event.status = "draft"
        # store failed workflow
        run = WorkflowRun(event_id=event.id, status="failed", current_step="error", state={}, logs=[{"time": _now().isoformat(), "step": "error", "message": str(e)}], error=str(e), completed_at=_now())
        db.add(run)
        await db.commit()
        raise HTTPException(status_code=500, detail=f"Workflow failed: {e}")

    # Persist workflow run
    run = WorkflowRun(
        event_id=event.id,
        status="awaiting_approval" if result.get("status") == "awaiting_approval" else result.get("status", "completed"),
        current_step=result.get("current_step", "finalize"),
        iteration=int(result.get("iteration") or 0),
        state={
            "status": result.get("status"),
            "current_step": result.get("current_step"),
            "iteration": result.get("iteration"),
            "conflicts": result.get("conflicts", []),
            "revision_notes": result.get("revision_notes", ""),
        },
        logs=result.get("logs", []),
        error=result.get("error", "") or "",
        completed_at=_now() if result.get("status") != "awaiting_approval" else None,
    )
    db.add(run)

    # Persist proposal
    final_package = result.get("final_package") or {}
    proposal = Proposal(
        event_id=event.id,
        version=1 + await _latest_proposal_version(db, event.id),
        status="pending_approval" if result.get("status") == "awaiting_approval" else "generated",
        proposal_data=result.get("proposal") or final_package.get("proposal") or {},
        budget_review=result.get("budget_review") or final_package.get("budget_review") or {},
        policy_review=result.get("policy_review") or final_package.get("policy_review") or {},
        conflicts=result.get("conflicts") or final_package.get("conflicts") or [],
        evidence=final_package.get("evidence") or [],
        revision_notes=result.get("revision_notes") or "",
    )
    db.add(proposal)

    # Update event status
    event.status = "pending_approval" if result.get("status") == "awaiting_approval" else ("needs_revision" if result.get("conflicts") else "planned")
    event.updated_at = _now()
    await db.commit()
    await db.refresh(proposal)
    await db.refresh(run)

    # n8n status
    n8n_payload = {
        "event": _event_to_dict(event),
        "workflow_run_id": run.id,
        "proposal_id": proposal.id,
        "status": event.status,
        "conflicts": result.get("conflicts", []),
        "budget_status": (proposal.budget_review or {}).get("status"),
        "policy_status": (proposal.policy_review or {}).get("status"),
    }
    n8n_result = await n8n_client.send_status("proposal_generated", n8n_payload)
    await _log_n8n(db, event_id=event.id, action="proposal_generated", result=n8n_result, payload=n8n_payload)

    return {
        "ok": True,
        "event_id": event.id,
        "event_status": event.status,
        "workflow_run_id": run.id,
        "proposal_id": proposal.id,
        "current_step": run.current_step,
        "iteration": run.iteration,
        "conflicts": proposal.conflicts,
        "budget_status": (proposal.budget_review or {}).get("status"),
        "policy_status": (proposal.policy_review or {}).get("status"),
    }


async def _latest_proposal_version(db: AsyncSession, event_id: str) -> int:
    res = await db.execute(select(Proposal).where(Proposal.event_id == event_id).order_by(desc(Proposal.version)))
    p = res.scalars().first()
    return p.version if p else 0


@router.get("/api/events/{event_id}/workflow")
async def get_workflow(event_id: str, db: AsyncSession = Depends(get_db)):
    event = await db.get(EventRequest, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    res = await db.execute(select(WorkflowRun).where(WorkflowRun.event_id == event_id).order_by(desc(WorkflowRun.started_at)))
    runs = res.scalars().all()
    return {
        "event_id": event_id,
        "latest": _serialize_run(runs[0]) if runs else None,
        "runs": [_serialize_run(r) for r in runs],
    }


def _serialize_run(r: WorkflowRun) -> dict[str, Any]:
    return {
        "id": r.id,
        "event_id": r.event_id,
        "status": r.status,
        "current_step": r.current_step,
        "iteration": r.iteration,
        "state": r.state,
        "logs": r.logs,
        "error": r.error,
        "started_at": r.started_at.isoformat() if r.started_at else None,
        "completed_at": r.completed_at.isoformat() if r.completed_at else None,
    }


@router.get("/api/events/{event_id}/proposal")
async def get_proposal(event_id: str, db: AsyncSession = Depends(get_db)):
    event = await db.get(EventRequest, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    res = await db.execute(select(Proposal).where(Proposal.event_id == event_id).order_by(desc(Proposal.version)))
    proposals = res.scalars().all()
    if not proposals:
        raise HTTPException(status_code=404, detail="No proposal found for this event")
    latest = proposals[0]
    # approvals
    ares = await db.execute(select(ApprovalDecision).where(ApprovalDecision.event_id == event_id).order_by(desc(ApprovalDecision.created_at)))
    approvals = ares.scalars().all()
    return {
        "event": _event_to_dict(event),
        "latest": _serialize_proposal(latest),
        "proposals": [_serialize_proposal(p) for p in proposals],
        "approvals": [_serialize_approval(a) for a in approvals],
    }


def _serialize_proposal(p: Proposal) -> dict[str, Any]:
    return {
        "id": p.id,
        "event_id": p.event_id,
        "version": p.version,
        "status": p.status,
        "proposal_data": p.proposal_data,
        "budget_review": p.budget_review,
        "policy_review": p.policy_review,
        "conflicts": p.conflicts,
        "evidence": p.evidence,
        "revision_notes": p.revision_notes,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _serialize_approval(a: ApprovalDecision) -> dict[str, Any]:
    return {
        "id": a.id,
        "event_id": a.event_id,
        "proposal_id": a.proposal_id,
        "decision": a.decision,
        "actor_name": a.actor_name,
        "actor_role": a.actor_role,
        "comments": a.comments,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }


async def _latest_proposal(db: AsyncSession, event_id: str) -> Proposal | None:
    res = await db.execute(select(Proposal).where(Proposal.event_id == event_id).order_by(desc(Proposal.version)))
    return res.scalars().first()


@router.post("/api/events/{event_id}/approve")
async def approve_event(event_id: str, payload: ApprovalRequest, db: AsyncSession = Depends(get_db)):
    event = await db.get(EventRequest, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    proposal = await _latest_proposal(db, event_id)
    if not proposal:
        raise HTTPException(status_code=400, detail="No proposal exists for this event. Run planning first.")
    # record decision
    decision = ApprovalDecision(
        event_id=event.id,
        proposal_id=proposal.id,
        decision="approved",
        actor_name=payload.actor_name,
        actor_role=payload.actor_role,
        comments=payload.comments,
    )
    db.add(decision)
    event.status = "approved"
    event.updated_at = _now()
    proposal.status = "approved"
    await db.commit()

    n8n_payload = {"event": _event_to_dict(event), "proposal_id": proposal.id, "decision": "approved", "actor": payload.actor_name, "comments": payload.comments}
    n8n_result = await n8n_client.send_status("faculty_decision", n8n_payload)
    await _log_n8n(db, event_id=event.id, action="faculty_decision_approved", result=n8n_result, payload=n8n_payload)

    return {"ok": True, "event_id": event.id, "status": event.status, "decision": "approved"}


@router.post("/api/events/{event_id}/reject")
async def reject_event(event_id: str, payload: ApprovalRequest, db: AsyncSession = Depends(get_db)):
    event = await db.get(EventRequest, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    proposal = await _latest_proposal(db, event_id)
    if not proposal:
        raise HTTPException(status_code=400, detail="No proposal exists for this event. Run planning first.")
    if not payload.comments.strip():
        raise HTTPException(status_code=400, detail="Rejection reason/comments are required.")
    decision = ApprovalDecision(
        event_id=event.id,
        proposal_id=proposal.id if proposal else None,
        decision="rejected",
        actor_name=payload.actor_name,
        actor_role=payload.actor_role,
        comments=payload.comments,
    )
    db.add(decision)
    event.status = "rejected"
    event.updated_at = _now()
    if proposal:
        proposal.status = "rejected"
    await db.commit()

    n8n_payload = {"event": _event_to_dict(event), "proposal_id": proposal.id if proposal else None, "decision": "rejected", "actor": payload.actor_name, "comments": payload.comments}
    n8n_result = await n8n_client.send_status("faculty_decision", n8n_payload)
    await _log_n8n(db, event_id=event.id, action="faculty_decision_rejected", result=n8n_result, payload=n8n_payload)

    return {"ok": True, "event_id": event.id, "status": event.status, "decision": "rejected"}


@router.post("/api/events/{event_id}/revision")
async def request_revision(event_id: str, payload: RevisionRequest, db: AsyncSession = Depends(get_db)):
    event = await db.get(EventRequest, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    proposal = await _latest_proposal(db, event_id)
    decision = ApprovalDecision(
        event_id=event.id,
        proposal_id=proposal.id if proposal else None,
        decision="changes_requested",
        actor_name=payload.actor_name,
        actor_role="Faculty",
        comments=payload.comments,
    )
    db.add(decision)
    event.status = "needs_revision"
    event.updated_at = _now()
    # store revision notes on event description/additional requirements for traceability
    event.additional_requirements = (event.additional_requirements or "") + f"\n[Faculty revision request]: {payload.comments}"
    if proposal:
        proposal.status = "changes_requested"
    await db.commit()

    n8n_payload = {"event": _event_to_dict(event), "proposal_id": proposal.id if proposal else None, "decision": "changes_requested", "actor": payload.actor_name, "comments": payload.comments}
    n8n_result = await n8n_client.send_status("faculty_decision", n8n_payload)
    await _log_n8n(db, event_id=event.id, action="faculty_decision_changes_requested", result=n8n_result, payload=n8n_payload)

    return {"ok": True, "event_id": event.id, "status": event.status, "decision": "changes_requested"}



# ---- Documents / Knowledge ----

def _file_sha256(path: str) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


@router.post("/api/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(default="general"),
    db: AsyncSession = Depends(get_db),
):
    allowed = {".pdf", ".csv", ".txt", ".md"}
    ext = Path(file.filename or "").suffix.lower()
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {sorted(allowed)}")

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{Path(file.filename).name}"
    dest = upload_dir / safe_name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    file_hash = _file_sha256(str(dest))
    res = await db.execute(select(Document).where(Document.filename == (file.filename or safe_name), Document.doc_type == doc_type))
    for existing in res.scalars().all():
        if (existing.metadata_json or {}).get("sha256") == file_hash and existing.status == "indexed":
            try:
                dest.unlink(missing_ok=True)
            except Exception:
                pass
            return {"ok": True, "duplicate": True, "message": "Document already indexed (same content).", "document": _serialize_doc(existing)}

    doc = Document(filename=file.filename or safe_name, doc_type=doc_type, file_path=str(dest), status="uploaded", metadata_json={"sha256": file_hash})
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    try:
        store = get_rag_store()
        chunks = store.ingest_document(doc_id=doc.id, filename=doc.filename, file_path=str(dest), doc_type=doc_type)
        doc.status = "indexed"
        doc.chunk_count = chunks
        doc.metadata_json = {**(doc.metadata_json or {}), "ingested_at": _now().isoformat(), "ext": ext, "sha256": file_hash, "embedding": store.embedding_info}
        await db.commit()
        await db.refresh(doc)
    except Exception as e:
        doc.status = "failed"
        doc.error = str(e)
        doc.metadata_json = {**(doc.metadata_json or {}), "sha256": file_hash}
        await db.commit()
        await db.refresh(doc)
        raise HTTPException(status_code=500, detail=f"Document saved but indexing failed: {e}")

    return {"ok": True, "duplicate": False, "document": _serialize_doc(doc)}


@router.get("/api/documents")
async def list_documents(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Document).order_by(desc(Document.created_at)))
    docs = res.scalars().all()
    return {"documents": [_serialize_doc(d) for d in docs]}


@router.post("/api/documents/{doc_id}/reindex")
async def reindex_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    doc = await db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if not Path(doc.file_path).exists():
        doc.status = "failed"
        doc.error = "Source file missing on disk."
        await db.commit()
        raise HTTPException(status_code=400, detail="Source file missing on disk; cannot re-index.")
    try:
        store = get_rag_store()
        chunks = store.ingest_document(doc_id=doc.id, filename=doc.filename, file_path=doc.file_path, doc_type=doc.doc_type)
        doc.status = "indexed"
        doc.chunk_count = chunks
        doc.error = ""
        doc.metadata_json = {**(doc.metadata_json or {}), "reindexed_at": _now().isoformat(), "embedding": store.embedding_info}
        await db.commit()
        await db.refresh(doc)
        return {"ok": True, "document": _serialize_doc(doc)}
    except Exception as e:
        doc.status = "failed"
        doc.error = str(e)
        await db.commit()
        raise HTTPException(status_code=500, detail=f"Re-index failed: {e}")


@router.delete("/api/documents/{doc_id}")
async def delete_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    doc = await db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        store = get_rag_store()
        store.delete_document(doc_id)
    except Exception:
        pass
    try:
        p = Path(doc.file_path)
        upload_dir = Path(settings.upload_dir).resolve()
        if p.exists() and upload_dir in p.resolve().parents:
            p.unlink(missing_ok=True)
    except Exception:
        pass
    await db.delete(doc)
    await db.commit()
    return {"ok": True, "deleted_id": doc_id}


def _serialize_doc(d: Document) -> dict[str, Any]:
    return {
        "id": d.id,
        "filename": d.filename,
        "doc_type": d.doc_type,
        "file_path": d.file_path,
        "status": d.status,
        "chunk_count": d.chunk_count,
        "metadata_json": d.metadata_json,
        "error": d.error,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }


@router.post("/api/knowledge/search")
async def knowledge_search(payload: KnowledgeSearchRequest):
    store = get_rag_store()
    min_score = float(payload.min_score) if getattr(payload, "min_score", None) is not None else None
    results = store.search(payload.query, top_k=payload.top_k, doc_type=payload.doc_type, min_score=min_score)
    sources = {}
    for r in results:
        key = (r.get("source"), r.get("doc_type"))
        if key not in sources:
            sources[key] = {"source": r.get("source"), "doc_type": r.get("doc_type"), "chunks": 0, "best_score": r.get("score") or 0}
        sources[key]["chunks"] += 1
        sources[key]["best_score"] = max(sources[key]["best_score"], r.get("score") or 0)
    insufficient = len(results) == 0
    return {
        "query": payload.query,
        "count": len(results),
        "insufficient_evidence": insufficient,
        "message": "No sufficiently relevant evidence found in indexed documents." if insufficient else "Relevant evidence retrieved.",
        "results": results,
        "sources": list(sources.values()),
        "retrieved_context": "\n\n".join([f"[{r.get('source')} p.{r.get('page')} {r.get('section')}] {r.get('text')}" for r in results]),
    }


# ---- Integrations / status ----

@router.get("/api/integrations/status")
async def integrations_status(db: AsyncSession = Depends(get_db)):
    db_ok = True
    try:
        await db.execute(select(EventRequest).limit(1))
    except Exception:
        db_ok = False
    rag = {}
    try:
        rag = get_rag_store().status()
    except Exception as e:
        rag = {"available": False, "error": str(e)}
    a2a = {"available": False, "url": settings.policy_a2a_url}
    try:
        a2a_health = await a2a_policy_client.health()
        a2a = {"available": True, "url": settings.policy_a2a_url, "health": a2a_health}
        try:
            card = await a2a_policy_client.agent_card()
            a2a["agent_card"] = card
        except Exception as e:
            a2a["agent_card_error"] = str(e)
    except Exception as e:
        a2a["error"] = str(e)
    n8n = {"enabled": settings.n8n_enabled, "webhook_url": settings.n8n_webhook_url, "reachable": False}
    n8n["note"] = "Webhook reachability is checked when events are registered/decisions are made. See n8n logs."
    crewai_ok = False
    crewai_err = None
    try:
        import crewai  # noqa
        crewai_ok = True
    except Exception as e:
        crewai_err = str(e)
    langgraph_ok = False
    langgraph_err = None
    try:
        import langgraph  # noqa
        langgraph_ok = True
    except Exception as e:
        langgraph_err = str(e)
    n8n_logs_res = await db.execute(select(N8NLog).order_by(desc(N8NLog.created_at)).limit(5))
    n8n_logs = n8n_logs_res.scalars().all()
    return {
        "backend": {"status": "ok", "time": _now().isoformat()},
        "database": {"ok": db_ok, "url": settings.database_url},
        "rag": rag,
        "a2a_policy_service": a2a,
        "n8n": n8n,
        "n8n_recent_logs": [
            {"id": l.id, "action": l.action, "status": l.status, "error": l.error, "created_at": l.created_at.isoformat() if l.created_at else None}
            for l in n8n_logs
        ],
        "crewai": {"installed": crewai_ok, "error": crewai_err},
        "langgraph": {"installed": langgraph_ok, "error": langgraph_err},
        "llm": {
            "provider": settings.llm_provider,
            "model": settings.llm_model,
            "configured": bool(settings.openai_api_key) or settings.llm_provider == "mock",
            "mode": "llm" if (settings.openai_api_key and settings.llm_provider != "mock") else "deterministic_fallback",
        },
    }


@router.get("/api/dashboard/stats")
async def dashboard_stats(db: AsyncSession = Depends(get_db)):
    events_res = await db.execute(select(EventRequest).order_by(desc(EventRequest.created_at)))
    events = list(events_res.scalars().all())
    total = len(events)
    pending = len([e for e in events if e.status == "pending_approval"])
    approved = len([e for e in events if e.status == "approved"])
    rejected = len([e for e in events if e.status == "rejected"])
    drafts = len([e for e in events if e.status in ("draft", "needs_revision")])
    proposals_res = await db.execute(select(Proposal).order_by(desc(Proposal.created_at)))
    proposals = list(proposals_res.scalars().all())
    total_budget = sum(float(e.budget_limit or 0) for e in events)
    total_estimated = 0.0
    seen_events = set()
    for p in proposals:
        if p.event_id in seen_events:
            continue
        seen_events.add(p.event_id)
        br = p.budget_review or {}
        total_estimated += float(br.get("total_estimated_cost") or (p.proposal_data or {}).get("total_estimated_cost") or 0)
    recent = []
    for e in events[:8]:
        recent.append({
            "id": e.id,
            "name": e.name,
            "category": e.category,
            "status": e.status,
            "budget_limit": e.budget_limit,
            "event_date": e.event_date,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        })
    return {
        "total_events": total,
        "pending_approvals": pending,
        "approved_proposals": approved,
        "rejected_proposals": rejected,
        "drafts": drafts,
        "budget": {
            "total_requested_budget": round(total_budget, 2),
            "total_estimated_cost": round(total_estimated, 2),
            "utilization_percent": round((total_estimated / total_budget * 100), 2) if total_budget else 0,
        },
        "recent_events": recent,
    }


@router.get("/api/n8n/logs")
async def n8n_logs(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(N8NLog).order_by(desc(N8NLog.created_at)).limit(100))
    logs = res.scalars().all()
    return {"logs": [
        {"id": l.id, "event_id": l.event_id, "action": l.action, "status": l.status, "error": l.error, "response_payload": l.response_payload, "created_at": l.created_at.isoformat() if l.created_at else None}
        for l in logs
    ]}
