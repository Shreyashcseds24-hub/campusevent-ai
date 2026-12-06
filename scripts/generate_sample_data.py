import csv
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem, Table, TableStyle
from reportlab.lib import colors


def ensure_dir(path: str) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def generate_cost_catalogue(out_dir: str):
    p = ensure_dir(out_dir) / "cost_catalogue.csv"
    rows = [
        {"item_id": "CAT-001", "item_name": "Sound System", "category": "Audio", "unit": "set", "approved_unit_price": 5000, "max_quantity": 2, "notes": "Includes speakers, mixer, 2 microphones"},
        {"item_id": "CAT-002", "item_name": "Projector", "category": "AV", "unit": "unit", "approved_unit_price": 1500, "max_quantity": 2, "notes": "HD projector with screen"},
        {"item_id": "CAT-003", "item_name": "Refreshments Pack", "category": "Catering", "unit": "person", "approved_unit_price": 60, "max_quantity": 500, "notes": "Snack + beverage per person"},
        {"item_id": "CAT-004", "item_name": "Printed Certificate", "category": "Stationery", "unit": "piece", "approved_unit_price": 20, "max_quantity": 500, "notes": "Printed certificate with college seal"},
        {"item_id": "CAT-005", "item_name": "Event Kit", "category": "Materials", "unit": "person", "approved_unit_price": 50, "max_quantity": 500, "notes": "Notepad, pen, folder"},
        {"item_id": "CAT-006", "item_name": "Event Banner", "category": "Branding", "unit": "piece", "approved_unit_price": 800, "max_quantity": 5, "notes": "Flex banner 6x3 ft"},
        {"item_id": "CAT-007", "item_name": "Security Staff", "category": "Security", "unit": "person", "approved_unit_price": 1200, "max_quantity": 10, "notes": "Per guard per event day"},
        {"item_id": "CAT-008", "item_name": "Volunteer Badges", "category": "Stationery", "unit": "piece", "approved_unit_price": 15, "max_quantity": 100, "notes": "Printed ID badges"},
        {"item_id": "CAT-009", "item_name": "Photography", "category": "Media", "unit": "event", "approved_unit_price": 2500, "max_quantity": 1, "notes": "Event photography coverage"},
        {"item_id": "CAT-010", "item_name": "Flower Decoration", "category": "Decoration", "unit": "set", "approved_unit_price": 2000, "max_quantity": 2, "notes": "Stage decoration"},
        {"item_id": "CAT-011", "item_name": "Guest Memento", "category": "Gifts", "unit": "piece", "approved_unit_price": 300, "max_quantity": 20, "notes": "For guests/speakers"},
        {"item_id": "CAT-012", "item_name": "Whiteboard Markers Set", "category": "Stationery", "unit": "set", "approved_unit_price": 150, "max_quantity": 10, "notes": "For workshops"},
        {"item_id": "CAT-013", "item_name": "Extension Cords", "category": "Electrical", "unit": "unit", "approved_unit_price": 200, "max_quantity": 10, "notes": "Power strips/cords"},
        {"item_id": "CAT-014", "item_name": "First Aid Kit", "category": "Safety", "unit": "kit", "approved_unit_price": 500, "max_quantity": 3, "notes": "Mandatory for large events"},
    ]
    with p.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return str(p)


def _doc(title: str, subtitle: str, sections: list[tuple[str, list[str]]], out_path: Path):
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=0.7*inch, rightMargin=0.7*inch, topMargin=0.7*inch, bottomMargin=0.7*inch)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph(title, styles['Title']))
    story.append(Paragraph(subtitle, styles['Normal']))
    story.append(Spacer(1, 0.2*inch))
    for heading, bullets in sections:
        story.append(Paragraph(heading, styles['Heading2']))
        for b in bullets:
            story.append(Paragraph(f"- {b}", styles['Normal']))
            story.append(Spacer(1, 0.05*inch))
        story.append(Spacer(1, 0.1*inch))
    doc.build(story)


def generate_guidelines_pdf(out_dir: str):
    p = ensure_dir(out_dir) / "college_event_guidelines.pdf"
    sections = [
        ("1. Event Approval and Lead Time", [
            "All student events must be submitted for approval at least 7 working days before the event date.",
            "Events with external guests or speakers require prior written permission from the Principal/Dean.",
            "The organizing department must assign a faculty coordinator for every event.",
            "No event is confirmed until faculty approval is recorded in the event system.",
        ]),
        ("2. Budget and Financial Controls", [
            "Event budgets must use the approved college cost catalogue for standard items.",
            "Any item not in the cost catalogue requires a vendor quote and finance approval.",
            "Total event expenditure must not exceed the approved budget limit.",
            "Overspending beyond the approved budget is not permitted without prior revision and approval.",
            "Refreshments and materials should be planned per participant and must avoid wastage.",
        ]),
        ("3. Safety and Conduct", [
            "Open flames, fireworks, and hazardous materials are strictly prohibited at all campus events.",
            "Events with 200 or more participants must arrange campus security.",
            "A first aid kit must be available for large gatherings and sports/technical events.",
            "Organizers are responsible for maintaining discipline and crowd control.",
        ]),
        ("4. Venue and Scheduling", [
            "Venue booking must match the expected participant count and event category.",
            "The selected venue capacity must not be exceeded under any circumstances.",
            "Sound and music must comply with venue-specific timing restrictions.",
            "Food is not allowed inside seminar halls; refreshments must be served in designated areas.",
            "Events must end by the venue closing time and the venue must be handed over clean.",
        ]),
        ("5. Documentation and Records", [
            "All event proposals, budget reviews, policy checks, and approvals must be stored for audit.",
            "Post-event attendance and expense records should be submitted within 3 working days.",
            "Certificates and materials must be distributed only for approved events.",
        ]),
    ]
    _doc(
        "College Event Guidelines",
        "Campus Event AI - Official Guidelines for Student Event Planning (Sample Document)",
        sections,
        p,
    )
    return str(p)


def generate_venue_rules_pdf(out_dir: str):
    p = ensure_dir(out_dir) / "venue_rules.pdf"
    sections = [
        ("Main Auditorium (Capacity: 200)", [
            "Maximum capacity: 200 participants. Capacity must not be exceeded.",
            "Suitable for: Technical, Cultural, Seminar, Workshop, General events.",
            "Sound and music allowed until 8:00 PM only.",
            "No open flames, candles, or fireworks.",
            "Prior permission required for external speakers or chief guests.",
            "Base venue rental: Rs. 8000 per booking.",
        ]),
        ("Open Ground (Capacity: 500)", [
            "Maximum capacity: 500 participants.",
            "Suitable for: Sports, Cultural, Technical, General large gatherings.",
            "Loud music allowed until 9:00 PM only; local noise rules apply.",
            "Security required for events with more than 200 participants.",
            "Weather contingency plan required for outdoor events.",
            "No open flames or fireworks without special safety permission (normally prohibited).",
            "Base venue rental: Rs. 12000 per booking.",
        ]),
        ("Seminar Hall A (Capacity: 120)", [
            "Maximum capacity: 120 participants.",
            "Suitable for: Seminar, Workshop, Technical, General events.",
            "No food or drinks inside the hall. Refreshments must be served outside.",
            "Sound allowed until 7:00 PM.",
            "Base venue rental: Rs. 3000 per booking.",
        ]),
        ("Seminar Hall B (Capacity: 80)", [
            "Maximum capacity: 80 participants.",
            "Suitable for: Seminar, Workshop, Technical, General events.",
            "No food or drinks inside the hall.",
            "Sound allowed until 7:00 PM.",
            "Base venue rental: Rs. 2000 per booking.",
        ]),
        ("Computer Lab (Capacity: 60)", [
            "Maximum capacity: 60 participants.",
            "Suitable for: Technical workshops and hands-on sessions only.",
            "No food or drinks inside the lab.",
            "Lab equipment must not be modified; software installation requires IT approval.",
            "Only enrolled students allowed unless prior permission is granted.",
            "Base venue rental: Rs. 2500 per booking.",
        ]),
    ]
    _doc(
        "Venue Rules and Regulations",
        "Campus Event AI - Venue Rules, Capacity Limits, and Restrictions (Sample Document)",
        sections,
        p,
    )
    return str(p)


def generate_all(out_dir: str):
    out = ensure_dir(out_dir)
    generate_cost_catalogue(str(out))
    generate_guidelines_pdf(str(out))
    generate_venue_rules_pdf(str(out))
    return str(out)


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "sample_data"
    generate_all(target)
    print(f"Generated sample data in {target}")
