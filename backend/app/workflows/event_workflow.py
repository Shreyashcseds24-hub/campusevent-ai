from __future__ import annotations

import operator
from datetime import datetime, timezone
from typing import Any, TypedDict, Annotated

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from backend.app.core.config import settings
from backend.app.services.planner import retrieve_context, build_proposal, get_catalogue
from backend.app.services.domain import evaluate_budget
from backend.app.integrations.a2a_client import a2a_policy_client


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class WorkflowState(TypedDict, total=False):
    event: dict[str, Any]
    event_id: str
    context: dict[str, Any]
    proposal: dict[str, Any]
    budget_review: dict[str, Any]
    policy_review: dict[str, Any]
    conflicts: list[dict[str, Any]]
    revision_notes: str
    iteration: int
    max_iterations: int
    logs: Annotated[list[dict[str, Any]], operator.add]
    status: str
    current_step: str
    error: str
    awaiting_approval: bool
    final_package: dict[str, Any]


def _log(step: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"time": _now(), "step": step, "message": message, **extra}


async def validate_request(state: WorkflowState) -> WorkflowState:
    event = state.get("event") or {}
    errors = []
    if not event.get("name"):
        errors.append("Event name is required.")
    if int(event.get("expected_participants") or 0) <= 0:
        errors.append("Expected participants must be greater than 0.")
    if float(event.get("budget_limit") or 0) <= 0:
        errors.append("Budget limit must be greater than 0.")
    if errors:
        return {
            "status": "failed",
            "current_step": "validate_request",
            "error": " ".join(errors),
            "logs": [_log("validate_request", "Validation failed", errors=errors)],
        }
    return {
        "status": "running",
        "current_step": "validate_request",
        "iteration": int(state.get("iteration") or 0),
        "max_iterations": int(state.get("max_iterations") or settings.max_revision_iterations),
        "logs": [_log("validate_request", "Request validated successfully")],
    }


async def retrieve_context_node(state: WorkflowState) -> WorkflowState:
    event = state["event"]
    context = retrieve_context(event)
    return {
        "context": context,
        "current_step": "retrieve_context",
        "logs": [_log("retrieve_context", "Retrieved RAG context", counts={
            "guidelines": len(context.get("guidelines", [])),
            "venue_rules": len(context.get("venue_rules", [])),
            "catalogue_docs": len(context.get("catalogue_docs", [])),
            "total": len(context.get("all", [])),
        })],
    }


async def planner_agent_node(state: WorkflowState) -> WorkflowState:
    event = state["event"]
    context = state.get("context") or {}
    revision_notes = state.get("revision_notes") or ""
    proposal = build_proposal(event, context, revision_instructions=revision_notes)
    # Attach agent identity (CrewAI role mapping)
    proposal["agent"] = {
        "name": "Event Planner Agent",
        "framework": "CrewAI",
        "role": "Event Planner",
        "goal": "Create a compliant, budget-aware event proposal using retrieved guidelines and cost catalogue.",
    }
    return {
        "proposal": proposal,
        "current_step": "planner_agent",
        "logs": [_log("planner_agent", "Event Planner Agent generated proposal", venue=proposal.get("venue", {}).get("name"), total=proposal.get("total_estimated_cost"))],
    }


async def budget_reviewer_node(state: WorkflowState) -> WorkflowState:
    event = state["event"]
    proposal = state.get("proposal") or {}
    catalogue = get_catalogue()
    estimate = proposal.get("budget_estimate") or {"breakdown": [], "total_estimated_cost": 0}
    review = evaluate_budget(float(event.get("budget_limit") or 0), estimate, catalogue)

    # Add evidence from catalogue docs in context
    context = state.get("context") or {}
    cat_evidence = []
    for item in (context.get("catalogue_docs") or [])[:4]:
        cat_evidence.append({
            "source": item.get("source"),
            "doc_type": item.get("doc_type"),
            "page": item.get("page"),
            "section": item.get("section"),
            "excerpt": (item.get("text") or "")[:300],
        })
    review["evidence"] = cat_evidence
    review["agent"] = {
        "name": "Budget Reviewer Agent",
        "framework": "CrewAI",
        "role": "Budget Reviewer",
        "goal": "Validate costs against catalogue and budget limit and suggest alternatives.",
    }
    return {
        "budget_review": review,
        "current_step": "budget_reviewer",
        "logs": [_log("budget_reviewer", "Budget Reviewer Agent completed review", status=review.get("status"), total=review.get("total_estimated_cost"), over_by=review.get("over_by"))],
    }


async def policy_reviewer_node(state: WorkflowState) -> WorkflowState:
    event = state["event"]
    proposal = state.get("proposal") or {}
    task_id = f"a2a_policy_{event.get('id','evt')}_{int(state.get('iteration') or 0)}"
    try:
        a2a_result = await a2a_policy_client.review(event=event, proposal=proposal, task_id=task_id)
        review = a2a_result.get("result", {})
        review["a2a"] = {
            "used": True,
            "service_url": a2a_result.get("service_url"),
            "agent_card_url": a2a_result.get("agent_card_url"),
            "task_id": a2a_result.get("task_id"),
        }
        review["agent"] = {
            "name": "Policy Reviewer Agent",
            "framework": "A2A remote service",
            "role": "Policy Reviewer",
            "goal": "Check college guidelines, venue restrictions, and policy compliance.",
        }
        return {
            "policy_review": review,
            "current_step": "policy_reviewer",
            "logs": [_log("policy_reviewer", "Policy Reviewer Agent (A2A) completed review", status=review.get("status"), violations=len(review.get("violations", [])))],
        }
    except Exception as e:
        # Fallback: call local policy evaluator but mark A2A as unavailable
        from backend.app.services.policy import evaluate_policy
        review = evaluate_policy(proposal=proposal, event=event)
        review["a2a"] = {
            "used": False,
            "error": str(e),
            "service_url": settings.policy_a2a_url,
            "fallback": "local_policy_evaluator",
            "note": "A2A service was unavailable; local fallback was used so the workflow could continue. Start the A2A service for full separate-process compliance checks.",
        }
        review["agent"] = {
            "name": "Policy Reviewer Agent",
            "framework": "A2A remote service (fallback local)",
            "role": "Policy Reviewer",
            "goal": "Check college guidelines, venue restrictions, and policy compliance.",
        }
        return {
            "policy_review": review,
            "current_step": "policy_reviewer",
            "logs": [_log("policy_reviewer", "Policy Reviewer fallback used (A2A unavailable)", error=str(e), status=review.get("status"))],
        }


async def conflict_detection_node(state: WorkflowState) -> WorkflowState:
    budget = state.get("budget_review") or {}
    policy = state.get("policy_review") or {}
    proposal = state.get("proposal") or {}
    conflicts: list[dict[str, Any]] = []

    for v in budget.get("violations", []) or []:
        conflicts.append({
            "source": "budget",
            "severity": v.get("severity", "medium"),
            "type": v.get("type"),
            "message": v.get("message"),
            "detail": v,
        })
    for v in policy.get("violations", []) or []:
        conflicts.append({
            "source": "policy",
            "severity": v.get("severity", "medium"),
            "type": v.get("type"),
            "message": v.get("message"),
            "detail": v,
        })

    # also detect venue capacity mismatch directly as safety net
    venue = (proposal.get("venue") or {})
    cap = int(venue.get("capacity") or 0)
    participants = int(proposal.get("expected_participants") or 0)
    if cap and participants > cap and not any(c.get("type") == "venue_capacity_exceeded" for c in conflicts):
        conflicts.append({
            "source": "policy",
            "severity": "high",
            "type": "venue_capacity_exceeded",
            "message": f"Venue capacity {cap} is less than expected participants {participants}.",
            "detail": {"capacity": cap, "participants": participants},
        })

    status = "conflicts_found" if conflicts else "clean"
    return {
        "conflicts": conflicts,
        "current_step": "conflict_detection",
        "status": "running",
        "logs": [_log("conflict_detection", f"Conflict detection completed: {status}", conflict_count=len(conflicts))],
    }


async def revision_node(state: WorkflowState) -> WorkflowState:
    conflicts = state.get("conflicts") or []
    proposal = state.get("proposal") or {}
    budget = state.get("budget_review") or {}
    policy = state.get("policy_review") or {}
    iteration = int(state.get("iteration") or 0) + 1

    notes = []
    # budget-driven revisions
    if float(budget.get("over_by") or 0) > 0:
        notes.append("Reduce refreshments quantity and remove optional items to fit budget.")
    for v in budget.get("violations", []) or []:
        if v.get("type") == "uncatalogued_item":
            notes.append(f"Find catalogued alternative for {v.get('item')}.")
    # policy-driven revisions
    for v in policy.get("violations", []) or []:
        if v.get("type") == "venue_capacity_exceeded":
            notes.append("Use Open Ground for large attendance.")
        if v.get("type") == "food_restriction":
            notes.append("Serve refreshments outside seminar hall; adjust venue/resources.")
        if v.get("type") == "sound_timing_restriction":
            notes.append("Adjust schedule to end sound before permitted time.")
        if v.get("type") == "security_required":
            # planner will include security by default for >=200; but ensure
            notes.append("Include security staff in resources.")

    revision_notes = " ".join(dict.fromkeys(notes)) or "Apply reviewer recommendations."
    # apply venue fix directly if capacity conflict
    event = dict(state.get("event") or {})
    if any(c.get("type") == "venue_capacity_exceeded" for c in conflicts):
        # bump to Open Ground
        event["preferred_venue"] = "Open Ground"
    # if food restriction in seminar hall, switch venue
    if any(c.get("type") == "food_restriction" for c in conflicts):
        event["preferred_venue"] = "Main Auditorium" if int(event.get("expected_participants") or 0) <= 200 else "Open Ground"

    return {
        "event": event,
        "iteration": iteration,
        "revision_notes": revision_notes,
        "current_step": "revision",
        "logs": [_log("revision", "Revision planned", iteration=iteration, notes=revision_notes)],
    }


async def finalize_node(state: WorkflowState) -> WorkflowState:
    proposal = state.get("proposal") or {}
    budget = state.get("budget_review") or {}
    policy = state.get("policy_review") or {}
    conflicts = state.get("conflicts") or []
    context = state.get("context") or {}

    # gather evidence
    evidence = []
    for e in (proposal.get("supporting_guideline_references") or []):
        evidence.append({"type": "guideline", **e})
    for e in (budget.get("evidence") or []):
        evidence.append({"type": "budget_catalogue", **e})
    for e in (policy.get("evidence") or []):
        evidence.append({"type": "policy", **e})
    # include conflict evidence details
    for c in conflicts:
        detail = c.get("detail") or {}
        ev = detail.get("evidence")
        if isinstance(ev, dict):
            evidence.append({"type": "conflict_evidence", "conflict_type": c.get("type"), **ev})

    # de-dup by source+excerpt
    seen = set()
    deduped = []
    for e in evidence:
        k = (e.get("source"), (e.get("excerpt") or "")[:80])
        if k in seen:
            continue
        seen.add(k)
        deduped.append(e)

    final_package = {
        "event_id": state.get("event_id"),
        "generated_at": _now(),
        "proposal": proposal,
        "budget_review": budget,
        "policy_review": policy,
        "conflicts": conflicts,
        "evidence": deduped,
        "workflow": {
            "iteration": state.get("iteration", 0),
            "max_iterations": state.get("max_iterations", settings.max_revision_iterations),
            "status": "awaiting_approval",
        },
        "decision": None,
    }

    return {
        "final_package": final_package,
        "status": "awaiting_approval",
        "current_step": "faculty_approval",
        "awaiting_approval": True,
        "logs": [_log("finalize", "Final proposal package generated; awaiting faculty approval", conflicts=len(conflicts))],
    }


def route_after_validation(state: WorkflowState) -> str:
    if state.get("status") == "failed":
        return END
    return "retrieve_context"


def route_after_conflict(state: WorkflowState) -> str:
    conflicts = state.get("conflicts") or []
    iteration = int(state.get("iteration") or 0)
    max_iterations = int(state.get("max_iterations") or settings.max_revision_iterations)
    high_conflicts = [c for c in conflicts if c.get("severity") == "high"]
    if high_conflicts and iteration < max_iterations:
        return "revision"
    return "finalize"


def build_workflow():
    graph = StateGraph(WorkflowState)
    graph.add_node("validate_request", validate_request)
    graph.add_node("retrieve_context", retrieve_context_node)
    graph.add_node("planner_agent", planner_agent_node)
    graph.add_node("budget_reviewer", budget_reviewer_node)
    graph.add_node("policy_reviewer", policy_reviewer_node)
    graph.add_node("conflict_detection", conflict_detection_node)
    graph.add_node("revision", revision_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("validate_request")
    graph.add_conditional_edges("validate_request", route_after_validation, {END: END, "retrieve_context": "retrieve_context"})
    graph.add_edge("retrieve_context", "planner_agent")
    graph.add_edge("planner_agent", "budget_reviewer")
    graph.add_edge("budget_reviewer", "policy_reviewer")
    graph.add_edge("policy_reviewer", "conflict_detection")
    graph.add_conditional_edges("conflict_detection", route_after_conflict, {"revision": "revision", "finalize": "finalize"})
    graph.add_edge("revision", "planner_agent")  # loop back after revision
    graph.add_edge("finalize", END)

    # Use memory checkpointer; we also persist state in DB ourselves.
    memory = MemorySaver()
    return graph.compile(checkpointer=memory)


# Singleton compiled graph
_workflow = None


def get_workflow():
    global _workflow
    if _workflow is None:
        _workflow = build_workflow()
    return _workflow


async def run_event_workflow(*, event: dict[str, Any], event_id: str, thread_id: str | None = None) -> WorkflowState:
    wf = get_workflow()
    config = {"configurable": {"thread_id": thread_id or event_id}}
    initial: WorkflowState = {
        "event": event,
        "event_id": event_id,
        "iteration": 0,
        "max_iterations": settings.max_revision_iterations,
        "logs": [],
        "revision_notes": "",
    }
    # run until END (finalize ends the graph; approval is handled by app layer)
    result = await wf.ainvoke(initial, config=config)
    return result
