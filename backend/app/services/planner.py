import json
from datetime import datetime, timezone
from typing import Any

from backend.app.core.config import settings
from backend.app.rag.store import get_rag_store
from backend.app.services.domain import (
    load_cost_catalogue,
    choose_venue,
    default_resources_for_request,
    estimate_budget,
    evaluate_budget,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _catalogue_path() -> str:
    # prefer uploaded/known sample catalogue; fallback to sample_data
    from pathlib import Path
    p = Path(settings.sample_data_dir) / "cost_catalogue.csv"
    return str(p)


def get_catalogue() -> list[dict[str, Any]]:
    return load_cost_catalogue(_catalogue_path())


def retrieve_context(event: dict[str, Any]) -> dict[str, Any]:
    rag = get_rag_store()
    query = " ".join([
        str(event.get("name", "")),
        str(event.get("category", "")),
        str(event.get("description", "")),
        str(event.get("additional_requirements", "")),
        str(event.get("preferred_venue", "")),
        "college event guidelines venue rules cost catalogue budget approval safety",
    ]).strip()
    guidelines = rag.search(query, top_k=4, doc_type="guideline")
    venue_rules = rag.search(f"{event.get('preferred_venue','')} venue capacity rules restrictions {event.get('expected_participants','')} participants", top_k=4, doc_type="venue_rule")
    catalogue_docs = rag.search(f"{event.get('name','')} {event.get('additional_requirements','')} cost price rental refreshment sound certificate", top_k=4, doc_type="cost_catalogue")
    # also general search
    general = rag.search(query, top_k=4)
    # merge unique by id
    seen = set()
    merged = []
    for item in guidelines + venue_rules + catalogue_docs + general:
        if item["id"] in seen:
            continue
        seen.add(item["id"])
        merged.append(item)
    return {
        "query": query,
        "guidelines": guidelines,
        "venue_rules": venue_rules,
        "catalogue_docs": catalogue_docs,
        "all": merged,
        "insufficient_evidence": len(merged) == 0,
        "evidence_note": "No sufficiently relevant indexed evidence was found. Decisions should be reviewed manually." if len(merged) == 0 else "Evidence retrieved from indexed documents.",
    }


def build_proposal(event: dict[str, Any], context: dict[str, Any], revision_instructions: str = "") -> dict[str, Any]:
    catalogue = get_catalogue()
    participants = int(event.get("expected_participants") or 0)
    category = event.get("category") or "General"
    preferred_venue = event.get("preferred_venue") or ""

    venue = choose_venue(preferred_venue, participants, category)
    resources = default_resources_for_request(event)

    # apply simple revision instructions
    ri = (revision_instructions or "").lower()
    if "reduce" in ri and "refreshment" in ri:
        for r in resources:
            if "refreshments" in r["name"].lower():
                r["quantity"] = max(1, int(r["quantity"] * 0.7))
    if "remove banner" in ri:
        resources = [r for r in resources if "banner" not in r["name"].lower()]
    if "remove kit" in ri or "remove event kit" in ri:
        resources = [r for r in resources if "kit" not in r["name"].lower()]
    if "open ground" in ri:
        venue = choose_venue("Open Ground", participants, category)
    if "seminar hall" in ri:
        venue = choose_venue("Seminar Hall A", participants, category)

    estimate = estimate_budget(resources, venue, catalogue)

    # If over budget, auto-adjust quantities for per-person items as a first-pass planner revision
    budget_limit = float(event.get("budget_limit") or 0)
    if budget_limit and estimate["total_estimated_cost"] > budget_limit:
        # reduce refreshments/kits to fit
        adjusted = []
        for r in resources:
            rr = dict(r)
            if any(k in rr["name"].lower() for k in ["refreshments", "event kit"]):
                # scale down
                factor = max(0.4, budget_limit / max(estimate["total_estimated_cost"], 1))
                rr["quantity"] = max(1, int(rr["quantity"] * min(0.85, factor + 0.15)))
            adjusted.append(rr)
        resources = adjusted
        estimate = estimate_budget(resources, venue, catalogue)

    # Build schedule
    start = event.get("start_time") or "10:00 AM"
    end = event.get("end_time") or "4:00 PM"
    schedule = [
        {"time": start, "activity": "Registration and check-in"},
        {"time": "Opening", "activity": "Inauguration and welcome address"},
        {"time": "Main Session", "activity": f"{event.get('name', 'Event')} core activities / sessions"},
        {"time": "Break", "activity": "Refreshments and networking"},
        {"time": "Closing", "activity": "Valedictory, certificate distribution, and feedback"},
        {"time": end, "activity": "Event close and venue handover"},
    ]

    objectives = [
        f"Organize a well-structured {category.lower()} event for {participants} participants.",
        "Ensure compliance with college event guidelines and venue restrictions.",
        "Deliver the event within the approved budget using catalogued resources.",
    ]

    # evidence refs from context
    supporting_refs = []
    for item in (context.get("all") or [])[:6]:
        supporting_refs.append({
            "source": item.get("source"),
            "doc_type": item.get("doc_type"),
            "page": item.get("page"),
            "section": item.get("section"),
            "excerpt": (item.get("text") or "")[:280],
            "score": item.get("score"),
        })

    proposal = {
        "title": event.get("name"),
        "event_type": category,
        "description": event.get("description") or f"A planned {category.lower()} event for the campus community.",
        "objectives": objectives,
        "event_date": event.get("event_date"),
        "start_time": event.get("start_time"),
        "end_time": event.get("end_time"),
        "duration": f"{start} - {end}",
        "expected_participants": participants,
        "venue": {
            "name": venue["name"],
            "capacity": venue["capacity"],
            "base_cost": venue["base_cost"],
            "restrictions": venue["restrictions"],
            "notes": venue["notes"],
            "selection_reason": f"Selected based on capacity ({venue['capacity']}) vs expected participants ({participants}) and category ({category}).",
        },
        "resource_requirements": resources,
        "budget_estimate": estimate,
        "total_estimated_cost": estimate["total_estimated_cost"],
        "budget_limit": budget_limit,
        "schedule": schedule,
        "supporting_guideline_references": supporting_refs,
        "assumptions": [
            "Cost estimates are based on the approved cost catalogue where matches exist.",
            "Venue availability is subject to final administrative confirmation.",
            "Final participant count should be confirmed before purchase orders are issued.",
        ],
        "generated_at": _now_iso(),
        "revision_instructions_applied": revision_instructions or "",
    }
    return proposal
