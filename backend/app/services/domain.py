import csv
from pathlib import Path
from typing import Any


def load_cost_catalogue(catalogue_path: str) -> list[dict[str, Any]]:
    p = Path(catalogue_path)
    if not p.exists():
        return []
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def normalize_name(s: str) -> str:
    return "".join(ch.lower() for ch in s if ch.isalnum() or ch.isspace()).strip()


def find_catalogue_item(items: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    n = normalize_name(name)
    if not n:
        return None
    best = None
    best_score = 0
    for item in items:
        cand = normalize_name(item.get("item_name", ""))
        if not cand:
            continue
        score = 0
        if n == cand:
            score = 100
        elif n in cand or cand in n:
            score = 80
        else:
            nt = set(n.split())
            ct = set(cand.split())
            overlap = len(nt & ct)
            if overlap:
                score = 10 * overlap
        if score > best_score:
            best_score = score
            best = item
    return best if best_score >= 10 else None


VENUE_DEFAULTS = [
    {"name": "Main Auditorium", "capacity": 200, "base_cost": 8000, "allowed_categories": ["Technical", "Cultural", "Seminar", "Workshop", "General"], "restrictions": ["No open flames", "Sound allowed until 8:00 PM", "Prior permission required for external speakers"], "notes": "Best for indoor events up to 200 participants."},
    {"name": "Open Ground", "capacity": 500, "base_cost": 12000, "allowed_categories": ["Sports", "Cultural", "Technical", "General"], "restrictions": ["No loud music after 9:00 PM", "Weather contingency required", "Security required for >200 participants"], "notes": "Suitable for large gatherings."},
    {"name": "Seminar Hall A", "capacity": 120, "base_cost": 3000, "allowed_categories": ["Seminar", "Workshop", "Technical", "General"], "restrictions": ["No food inside hall", "Sound allowed until 7:00 PM"], "notes": "Good for workshops and seminars."},
    {"name": "Seminar Hall B", "capacity": 80, "base_cost": 2000, "allowed_categories": ["Seminar", "Workshop", "Technical", "General"], "restrictions": ["No food inside hall", "Sound allowed until 7:00 PM"], "notes": "Smaller seminar hall."},
    {"name": "Computer Lab", "capacity": 60, "base_cost": 2500, "allowed_categories": ["Technical", "Workshop"], "restrictions": ["No food or drinks", "Lab equipment must not be modified", "Only enrolled students allowed"], "notes": "For hands-on technical workshops."},
]


def choose_venue(preferred: str, participants: int, category: str) -> dict[str, Any]:
    pref_norm = normalize_name(preferred)
    if pref_norm:
        for v in VENUE_DEFAULTS:
            vn = normalize_name(v["name"])
            if pref_norm in vn or vn in pref_norm:
                return v
    candidates = [v for v in VENUE_DEFAULTS if participants <= v["capacity"] and (category in v["allowed_categories"] or "General" in v["allowed_categories"])]
    if not candidates:
        return sorted(VENUE_DEFAULTS, key=lambda x: x["capacity"], reverse=True)[0]
    return sorted(candidates, key=lambda x: x["capacity"])[0]


def default_resources_for_request(req: dict[str, Any]) -> list[dict[str, Any]]:
    text = " ".join([str(req.get("description", "")), str(req.get("additional_requirements", "")), str(req.get("category", "")), str(req.get("name", ""))]).lower()
    participants = int(req.get("expected_participants") or 0)
    resources = []
    if any(k in text for k in ["sound", "mic", "speaker", "audio", "technical fest", "cultural", "fest"]):
        resources.append({"name": "Sound System", "quantity": 1, "unit": "set"})
    if any(k in text for k in ["projector", "presentation", "seminar", "workshop", "technical", "hackathon"]):
        resources.append({"name": "Projector", "quantity": 1, "unit": "unit"})
    if any(k in text for k in ["refreshment", "snack", "food", "lunch", "tea", "coffee"]):
        resources.append({"name": "Refreshments Pack", "quantity": max(1, participants), "unit": "person"})
    if any(k in text for k in ["certificate", "participation"]):
        resources.append({"name": "Printed Certificate", "quantity": max(1, participants), "unit": "piece"})
    if any(k in text for k in ["material", "kit", "stationery", "event materials"]):
        resources.append({"name": "Event Kit", "quantity": max(1, participants), "unit": "person"})
    if any(k in text for k in ["banner", "poster", "decoration", "stage"]):
        resources.append({"name": "Event Banner", "quantity": 2, "unit": "piece"})
    if participants >= 200:
        resources.append({"name": "Security Staff", "quantity": 2, "unit": "person"})
    if participants >= 100:
        resources.append({"name": "Volunteer Badges", "quantity": min(30, max(10, participants // 10)), "unit": "piece"})
    if not resources:
        resources = [{"name": "Projector", "quantity": 1, "unit": "unit"}, {"name": "Sound System", "quantity": 1, "unit": "set"}, {"name": "Event Banner", "quantity": 1, "unit": "piece"}]
    # dedupe by name
    seen = set()
    deduped = []
    for r in resources:
        k = normalize_name(r["name"])
        if k in seen:
            continue
        seen.add(k)
        deduped.append(r)
    return deduped


def estimate_budget(resources: list[dict[str, Any]], venue: dict[str, Any], catalogue: list[dict[str, Any]]) -> dict[str, Any]:
    breakdown = []
    warnings = []
    total = 0.0
    venue_cost = float(venue.get("base_cost", 0))
    breakdown.append({
        "item_name": f"Venue Rental - {venue.get('name')}",
        "category": "Venue",
        "quantity": 1,
        "unit": "booking",
        "catalogue_unit_price": venue_cost,
        "proposed_unit_price": venue_cost,
        "catalogue_item": "Venue Rental",
        "catalogue_id": "VENUE",
        "line_total": venue_cost,
        "source": "venue_defaults",
        "note": "Standard venue booking fee.",
    })
    total += venue_cost
    for res in resources:
        name = res["name"]
        qty = float(res.get("quantity", 1))
        cat_item = find_catalogue_item(catalogue, name)
        if cat_item:
            unit_price = float(cat_item.get("approved_unit_price") or 0)
            max_qty = cat_item.get("max_quantity")
            note = "Priced from cost catalogue."
            if max_qty not in (None, "", "NA"):
                try:
                    max_q = float(max_qty)
                    if qty > max_q:
                        note = f"Requested quantity {int(qty)} exceeds catalogue max {int(max_q)}; capped for estimate."
                        qty = max_q
                except Exception:
                    pass
            line_total = round(qty * unit_price, 2)
            breakdown.append({
                "item_name": name,
                "category": cat_item.get("category", "General"),
                "quantity": qty,
                "unit": res.get("unit") or cat_item.get("unit", "unit"),
                "catalogue_unit_price": unit_price,
                "proposed_unit_price": unit_price,
                "catalogue_item": cat_item.get("item_name"),
                "catalogue_id": cat_item.get("item_id"),
                "line_total": line_total,
                "source": "cost_catalogue",
                "note": note,
            })
            total += line_total
        else:
            breakdown.append({
                "item_name": name,
                "category": "Uncatalogued",
                "quantity": qty,
                "unit": res.get("unit", "unit"),
                "catalogue_unit_price": None,
                "proposed_unit_price": 0.0,
                "catalogue_item": None,
                "catalogue_id": None,
                "line_total": 0.0,
                "source": "missing_catalogue",
                "note": "No matching catalogue entry found. Requires manual pricing/approval.",
            })
            warnings.append(f"No catalogue entry found for '{name}'.")
    return {"breakdown": breakdown, "total_estimated_cost": round(total, 2), "warnings": warnings}


def evaluate_budget(budget_limit: float, estimate: dict[str, Any], catalogue: list[dict[str, Any]]) -> dict[str, Any]:
    breakdown = estimate["breakdown"]
    total = float(estimate["total_estimated_cost"])
    violations = []
    recommendations = []
    revised = []
    for line in breakdown:
        proposed = line.get("proposed_unit_price")
        cat_price = line.get("catalogue_unit_price")
        name = line.get("item_name")
        if line.get("source") == "missing_catalogue":
            violations.append({"type": "uncatalogued_item", "severity": "medium", "item": name, "message": f"'{name}' has no cost catalogue entry. Manual quote/approval required."})
            recommendations.append({"item": name, "action": "Replace with a catalogued equivalent or attach a vendor quote for approval.", "estimated_savings": 0})
            revised.append({**line, "recommended_action": "needs_quote"})
            continue
        if cat_price is not None and proposed is not None and float(proposed) > float(cat_price):
            diff = round((float(proposed) - float(cat_price)) * float(line.get("quantity", 1)), 2)
            violations.append({"type": "over_catalogue_price", "severity": "high", "item": name, "message": f"'{name}' exceeds catalogue price (proposed Rs.{proposed}, catalogue Rs.{cat_price}).", "catalogue_price": cat_price, "proposed_price": proposed, "difference": diff})
            recommendations.append({"item": name, "action": f"Use catalogue-approved price Rs.{cat_price} per {line.get('unit')}.", "estimated_savings": diff})
            revised.append({**line, "proposed_unit_price": cat_price, "line_total": round(float(cat_price) * float(line.get("quantity", 1)), 2), "recommended_action": "use_catalogue_price"})
        else:
            revised.append({**line, "recommended_action": "ok"})

    if budget_limit and total > budget_limit:
        over = round(total - budget_limit, 2)
        violations.append({"type": "budget_exceeded", "severity": "high", "item": "Total Budget", "message": f"Total estimated cost Rs.{total:.2f} exceeds allocated budget Rs.{budget_limit:.2f} by Rs.{over:.2f}.", "total": total, "budget_limit": budget_limit, "over_by": over})
        optional_keywords = ["banner", "badge", "kit", "decoration", "photography"]
        for line in sorted(breakdown, key=lambda x: x.get("line_total", 0), reverse=True):
            name_lower = str(line.get("item_name", "")).lower()
            if any(k in name_lower for k in optional_keywords) and line.get("line_total", 0) > 0:
                recommendations.append({"item": line["item_name"], "action": f"Reduce quantity or remove optional item to save Rs.{line['line_total']:.2f}.", "estimated_savings": line["line_total"]})
        recommendations.append({"item": "Refreshments/Materials", "action": "Reduce per-person quantities or choose a lower-cost catalogued option to fit within budget.", "estimated_savings": over})

    revised_total = round(sum(float(l.get("line_total", 0)) for l in revised), 2)
    if budget_limit and revised_total > budget_limit:
        for line in revised:
            if "refreshments" in str(line.get("item_name", "")).lower() and line.get("catalogue_unit_price"):
                new_qty = max(1, int(float(line["quantity"]) * 0.8))
                saving = round((float(line["quantity"]) - new_qty) * float(line["proposed_unit_price"]), 2)
                if saving > 0:
                    recommendations.append({"item": line["item_name"], "action": f"Reduce quantity from {int(line['quantity'])} to {new_qty} to save Rs.{saving:.2f}.", "estimated_savings": saving})
                    line["recommended_quantity"] = new_qty
                    line["recommended_line_total"] = round(new_qty * float(line["proposed_unit_price"]), 2)
        revised_total = round(sum(float(l.get("recommended_line_total", l.get("line_total", 0))) for l in revised), 2)

    status = "approved" if len(violations) == 0 else ("needs_revision" if any(v["severity"] == "high" for v in violations) else "warning")
    return {
        "status": status,
        "total_estimated_cost": total,
        "budget_limit": budget_limit,
        "within_budget": (total <= budget_limit) if budget_limit else True,
        "over_by": round(max(0.0, total - budget_limit), 2) if budget_limit else 0.0,
        "breakdown": breakdown,
        "violations": violations,
        "recommendations": recommendations,
        "revised_breakdown": revised,
        "revised_total": revised_total,
    }
