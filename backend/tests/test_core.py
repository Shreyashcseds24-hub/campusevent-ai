import os
import asyncio
import pytest
from fastapi.testclient import TestClient

# Use isolated test DB/chroma before importing app
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_campus_event_ai.db"
os.environ["CHROMA_DIR"] = "./test_chroma_data"
os.environ["N8N_ENABLED"] = "false"
os.environ["POLICY_A2A_URL"] = "http://127.0.0.1:8001"

from backend.app.main import app  # noqa: E402
from backend.app.services.domain import load_cost_catalogue, choose_venue, default_resources_for_request, estimate_budget, evaluate_budget  # noqa: E402
from backend.app.rag.store import get_rag_store  # noqa: E402
from backend.app.services.policy import evaluate_policy  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_list_event(client):
    payload = {
        "name": "Test Seminar",
        "category": "Seminar",
        "description": "A seminar on AI.",
        "event_date": "2026-05-01",
        "start_time": "10:00",
        "end_time": "12:00",
        "expected_participants": 50,
        "preferred_venue": "Seminar Hall A",
        "budget_limit": 10000,
        "additional_requirements": "projector, refreshments, certificates",
        "requester_name": "Tester",
        "requester_email": "t@test.edu",
    }
    r = client.post("/api/events", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Test Seminar"
    event_id = data["id"]

    r2 = client.get("/api/events")
    assert r2.status_code == 200
    assert any(e["id"] == event_id for e in r2.json())


def test_cost_catalogue_and_budget():
    cat = load_cost_catalogue("sample_data/cost_catalogue.csv")
    assert len(cat) > 0
    venue = choose_venue("Main Auditorium", 100, "Technical")
    resources = default_resources_for_request({
        "description": "technical fest sound system refreshments certificates event materials",
        "additional_requirements": "sound system refreshments certificates event materials",
        "category": "Technical",
        "expected_participants": 100,
        "name": "TechFest"
    })
    est = estimate_budget(resources, venue, cat)
    assert est["total_estimated_cost"] > 0
    review = evaluate_budget(5000, est, cat)  # small budget to force violation
    assert review["status"] in ("needs_revision", "warning", "approved")
    assert "total_estimated_cost" in review


def test_rag_search():
    store = get_rag_store()
    # ensure sample docs indexed (main app lifespan may have done it; but in tests we can ingest)
    store.ingest_document(doc_id="test_guideline", filename="college_event_guidelines.pdf", file_path="sample_data/college_event_guidelines.pdf", doc_type="guideline")
    store.ingest_document(doc_id="test_venue", filename="venue_rules.pdf", file_path="sample_data/venue_rules.pdf", doc_type="venue_rule")
    results = store.search("Main Auditorium capacity 200 participants", top_k=3, doc_type="venue_rule")
    assert isinstance(results, list)
    assert len(results) > 0
    assert any("200" in r["text"] or "auditorium" in r["text"].lower() for r in results)


def test_rag_unrelated_query_no_fabricated_evidence():
    store = get_rag_store()
    # reset collection for deterministic behavior
    try:
        store.client.delete_collection(name=store.collection_name)
    except Exception:
        pass
    store.collection = store._get_or_create_collection()
    store.ingest_document(doc_id="t_guideline", filename="college_event_guidelines.pdf", file_path="sample_data/college_event_guidelines.pdf", doc_type="guideline")
    store.ingest_document(doc_id="t_venue", filename="venue_rules.pdf", file_path="sample_data/venue_rules.pdf", doc_type="venue_rule")
    store.ingest_document(doc_id="t_cost", filename="cost_catalogue.csv", file_path="sample_data/cost_catalogue.csv", doc_type="cost_catalogue")
    results = store.search("What is the recipe for chocolate cake and best pizza toppings?", top_k=5)
    assert isinstance(results, list)
    assert len(results) == 0


def test_policy_evaluation_capacity_violation():
    # make sure venue rules are indexed
    store = get_rag_store()
    store.ingest_document(doc_id="test_venue2", filename="venue_rules.pdf", file_path="sample_data/venue_rules.pdf", doc_type="venue_rule")
    proposal = {
        "title": "Big Event",
        "event_type": "Technical",
        "expected_participants": 300,
        "venue": {"name": "Main Auditorium", "capacity": 200, "restrictions": [], "base_cost": 8000},
        "resource_requirements": [{"name": "Sound System", "quantity": 1}],
    }
    event = {"name": "Big Event", "category": "Technical", "description": "sound system", "expected_participants": 300}
    result = evaluate_policy(proposal, event)
    assert result["status"] in ("needs_revision", "warning", "compliant")
    assert any(v["type"] == "venue_capacity_exceeded" for v in result["violations"])


def test_workflow_end_to_end(client):
    payload = {
        "name": "TechFest E2E",
        "category": "Technical",
        "description": "Technical fest with demos.",
        "event_date": "2026-06-01",
        "start_time": "09:00",
        "end_time": "17:00",
        "expected_participants": 300,
        "preferred_venue": "Main Auditorium",
        "budget_limit": 50000,
        "additional_requirements": "Need auditorium, sound system, refreshments, certificates, and event materials.",
        "requester_name": "Council",
        "requester_email": "council@test.edu",
    }
    r = client.post("/api/events", json=payload)
    assert r.status_code == 200
    event_id = r.json()["id"]

    r2 = client.post(f"/api/events/{event_id}/plan")
    assert r2.status_code == 200
    plan = r2.json()
    assert plan["ok"] is True
    assert plan["event_status"] in ("pending_approval", "needs_revision", "planned")

    r3 = client.get(f"/api/events/{event_id}/proposal")
    assert r3.status_code == 200
    proposal = r3.json()["latest"]
    assert proposal["proposal_data"]["venue"]["name"] in ("Open Ground", "Main Auditorium")
    # for 300 participants it should pick Open Ground
    assert proposal["proposal_data"]["venue"]["capacity"] >= 300
    assert "budget_review" in proposal
    assert "policy_review" in proposal

    # approve
    r4 = client.post(f"/api/events/{event_id}/approve", json={"actor_name": "Faculty", "actor_role": "Faculty", "comments": "Approved"})
    assert r4.status_code == 200
    assert r4.json()["status"] == "approved"
