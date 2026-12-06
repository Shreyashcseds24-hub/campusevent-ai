from typing import Any
from backend.app.rag.store import get_rag_store


def evaluate_policy(proposal: dict[str, Any], event: dict[str, Any]) -> dict[str, Any]:
    """Evaluate proposal against college guidelines and venue rules.
    This function is used by the A2A Policy Reviewer service.
    """
    rag = get_rag_store()
    venue = proposal.get("venue", {}) or {}
    venue_name = venue.get("name", "")
    participants = int(proposal.get("expected_participants") or event.get("expected_participants") or 0)
    category = proposal.get("event_type") or event.get("category") or "General"
    title = proposal.get("title") or event.get("name") or "Event"
    start = proposal.get("start_time") or event.get("start_time") or ""
    end = proposal.get("end_time") or event.get("end_time") or ""

    # Retrieve relevant evidence
    guideline_hits = rag.search(f"college event guidelines approval permission safety {category} {title}", top_k=4, doc_type="guideline")
    venue_hits = rag.search(f"{venue_name} venue capacity restrictions timing sound food {participants} participants", top_k=4, doc_type="venue_rule")
    general_hits = rag.search(f"{venue_name} {category} event rules capacity timing prohibited", top_k=3)

    # de-dup evidence
    seen = set()
    evidence = []
    for h in guideline_hits + venue_hits + general_hits:
        if h["id"] in seen:
            continue
        seen.add(h["id"])
        evidence.append(h)

    violations = []
    recommendations = []

    # Rule 1: capacity
    capacity = int(venue.get("capacity") or 0)
    if capacity and participants > capacity:
        cap_evidence = _best_evidence(venue_hits, ["capacity", "maximum", "participants", venue_name.lower().split()[0] if venue_name else "venue"])
        violations.append({
            "type": "venue_capacity_exceeded",
            "severity": "high",
            "policy": "Venue capacity limit",
            "message": f"Selected venue '{venue_name}' allows maximum {capacity} participants, but requested attendance is {participants}.",
            "venue": venue_name,
            "capacity": capacity,
            "requested": participants,
            "evidence": cap_evidence,
            "recommendation": "Choose a larger venue (e.g., Open Ground for up to 500) or reduce expected participants.",
        })
        recommendations.append("Select a venue with capacity >= expected participants or reduce attendance.")

    # Rule 2: external speakers / permission (heuristic from description)
    desc = " ".join([str(event.get("description", "")), str(event.get("additional_requirements", "")), title]).lower()
    if any(k in desc for k in ["external speaker", "guest speaker", "industry expert", "chief guest"]):
        perm_evidence = _best_evidence(guideline_hits, ["permission", "approval", "external", "guest"])
        violations.append({
            "type": "external_speaker_permission",
            "severity": "medium",
            "policy": "External speaker approval required",
            "message": "Event mentions external/guest speaker. Prior administrative permission and speaker details are required.",
            "evidence": perm_evidence,
            "recommendation": "Attach speaker details and obtain prior permission from the administration.",
        })
        recommendations.append("Obtain prior written permission for external speakers/guests.")

    # Rule 3: sound timing
    if any(k in desc for k in ["sound", "music", "dj", "band", "loud"]):
        time_evidence = _best_evidence(venue_hits + guideline_hits, ["sound", "music", "pm", "time", "loud"])
        # check end time heuristically
        late = _is_late_end_time(end)
        if late:
            violations.append({
                "type": "sound_timing_restriction",
                "severity": "high",
                "policy": "Sound/time restriction",
                "message": f"Event may involve sound/music and ends at '{end}', which may violate venue/guideline timing restrictions.",
                "evidence": time_evidence,
                "recommendation": "End sound activities by the venue's permitted time (typically 8:00 PM for auditorium, 9:00 PM for open ground).",
            })
            recommendations.append("Adjust schedule so sound/music ends within permitted venue hours.")
        else:
            # still add a compliance note as recommendation if no evidence of explicit permission
            recommendations.append("Ensure sound levels comply with venue rules and end by permitted time.")

    # Rule 4: food in seminar halls
    if "seminar hall" in venue_name.lower() and any(k in desc for k in ["food", "refreshment", "lunch", "snack"]):
        food_evidence = _best_evidence(venue_hits, ["food", "no food", "refreshment", "hall"])
        violations.append({
            "type": "food_restriction",
            "severity": "medium",
            "policy": "No food inside seminar hall",
            "message": f"'{venue_name}' restricts food inside the hall, but the proposal includes refreshments/food.",
            "evidence": food_evidence,
            "recommendation": "Serve refreshments outside the hall or choose a venue that allows food.",
        })
        recommendations.append("Arrange refreshments in designated outside area for seminar halls.")

    # Rule 5: open flames / prohibited activities
    if any(k in desc for k in ["fire", "flame", "candle", "firework", "pyro"]):
        safety_evidence = _best_evidence(guideline_hits + venue_hits, ["fire", "flame", "prohibited", "safety"])
        violations.append({
            "type": "prohibited_activity",
            "severity": "high",
            "policy": "Prohibited activity - open flames",
            "message": "Proposal indicates open flames/fireworks, which are prohibited by venue and college safety guidelines.",
            "evidence": safety_evidence,
            "recommendation": "Remove open flames/fireworks and use safe alternatives.",
        })
        recommendations.append("Remove prohibited activities (open flames/fireworks).")

    # Rule 6: large event security
    if participants >= 200:
        sec_evidence = _best_evidence(venue_hits + guideline_hits, ["security", "200", "large", "participants"])
        # not a violation if security is in resources; check proposal resources
        resources = proposal.get("resource_requirements") or []
        has_security = any("security" in str(r.get("name", "")).lower() for r in resources)
        if not has_security:
            violations.append({
                "type": "security_required",
                "severity": "medium",
                "policy": "Security required for large events",
                "message": f"Expected attendance is {participants} (>=200). Security arrangements are required but not included in resources.",
                "evidence": sec_evidence,
                "recommendation": "Add security staff to the resource plan and coordinate with campus security.",
            })
            recommendations.append("Include security staff for events with 200+ participants.")

    # Rule 7: mandatory approval lead time / general compliance note
    recommendations.append("Ensure the event request is submitted with required lead time and final approval is recorded before execution.")

    status = "compliant" if len([v for v in violations if v.get("severity") == "high"]) == 0 and len(violations) == 0 else (
        "needs_revision" if any(v.get("severity") == "high" for v in violations) else "warning"
    )
    if not violations:
        status = "compliant"

    # Format evidence for response
    evidence_out = []
    for e in evidence[:8]:
        evidence_out.append({
            "source": e.get("source"),
            "doc_type": e.get("doc_type"),
            "page": e.get("page"),
            "section": e.get("section"),
            "excerpt": (e.get("text") or "")[:350],
            "score": e.get("score"),
        })

    insufficient_evidence = len(evidence_out) == 0
    if insufficient_evidence:
        recommendations.append("Insufficient indexed policy/venue evidence was retrieved. Upload relevant guideline and venue rule documents and re-run review.")

    return {
        "status": status,
        "venue_checked": venue_name,
        "capacity_checked": {"venue_capacity": capacity, "expected_participants": participants, "within_capacity": (participants <= capacity) if capacity else None},
        "violations": violations,
        "recommendations": list(dict.fromkeys(recommendations)),
        "evidence": evidence_out,
        "insufficient_evidence": insufficient_evidence,
        "checked_at": _now_iso(),
        "summary": _summary(status, violations) + (" Evidence was insufficient; manual review recommended." if insufficient_evidence else ""),
    }


def _best_evidence(hits: list[dict[str, Any]], keywords: list[str]) -> dict[str, Any] | None:
    if not hits:
        return None
    best = None
    best_score = -1
    for h in hits:
        text = (h.get("text") or "").lower()
        score = sum(1 for k in keywords if k.lower() in text)
        # prefer keyword match, then retrieval score
        score = score * 10 + float(h.get("score") or 0)
        if score > best_score:
            best_score = score
            best = h
    if best is None:
        best = hits[0]
    return {
        "source": best.get("source"),
        "doc_type": best.get("doc_type"),
        "page": best.get("page"),
        "section": best.get("section"),
        "excerpt": (best.get("text") or "")[:350],
        "score": best.get("score"),
    }


def _is_late_end_time(end_time: str) -> bool:
    if not end_time:
        return False
    t = end_time.strip().upper().replace(".", "")
    # parse simple formats like 9:00 PM, 21:00
    try:
        import re
        m = re.match(r"(\d{1,2}):(\d{2})\s*(AM|PM)?", t)
        if not m:
            return False
        hour = int(m.group(1))
        minute = int(m.group(2))
        ampm = m.group(3)
        if ampm == "PM" and hour != 12:
            hour += 12
        if ampm == "AM" and hour == 12:
            hour = 0
        # consider late if after 8:00 PM (20:00) as a conservative venue rule
        return (hour > 20) or (hour == 20 and minute > 0)
    except Exception:
        return False


def _summary(status: str, violations: list[dict[str, Any]]) -> str:
    if not violations:
        return "No policy violations detected. Proposal is compliant with retrieved guidelines and venue rules."
    high = len([v for v in violations if v.get("severity") == "high"])
    med = len([v for v in violations if v.get("severity") == "medium"])
    return f"Policy review found {len(violations)} issue(s): {high} high severity, {med} medium severity. Revisions recommended before approval."


def _now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()
