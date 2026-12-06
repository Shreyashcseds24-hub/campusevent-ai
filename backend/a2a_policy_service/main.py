"""
A2A Policy Reviewer Service (separate process).

Run:
  uvicorn backend.a2a_policy_service.main:app --port 8001 --reload

This service exposes a discoverable agent card and an A2A-style task endpoint.
The main Campus Event AI backend sends proposal review requests here over HTTP.
"""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Allow running as a standalone process from repo root
import sys
from pathlib import Path
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.core.config import settings  # noqa: E402
from backend.app.rag.store import get_rag_store  # noqa: E402
from backend.app.services.policy import evaluate_policy  # noqa: E402


app = FastAPI(title="Campus Event AI - Policy Reviewer A2A Service", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class A2AMessagePart(BaseModel):
    type: str = "text"
    text: str = ""


class A2AMessage(BaseModel):
    role: str = "user"
    parts: list[A2AMessagePart] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class A2ATaskRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    method: str = "tasks/send"
    params: dict[str, Any] = Field(default_factory=dict)


class A2ASimpleReviewRequest(BaseModel):
    """Convenience non-JSONRPC payload for local integration/tests."""
    task_id: str = Field(default_factory=lambda: f"task_{uuid.uuid4().hex[:10]}")
    event: dict[str, Any] = Field(default_factory=dict)
    proposal: dict[str, Any] = Field(default_factory=dict)
    message: str = "Review proposal for policy compliance"


def _agent_card() -> dict[str, Any]:
    base = os.getenv("POLICY_A2A_BASE_URL", settings.policy_a2a_url)
    return {
        "name": "Campus Policy Reviewer Agent",
        "description": "Independent A2A agent that reviews campus event proposals for guideline, venue, and policy compliance using RAG evidence.",
        "url": base,
        "version": "1.0.0",
        "protocol": "a2a",
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "tools": ["rag_guideline_search", "venue_rule_check", "policy_compliance_evaluation"],
        },
        "skills": [
            {
                "id": "policy-review",
                "name": "Policy Compliance Review",
                "description": "Checks event proposals against college guidelines and venue restrictions and returns structured violations with evidence.",
                "inputModes": ["application/json"],
                "outputModes": ["application/json"],
            }
        ],
        "endpoints": {
            "card": "/.well-known/agent.json",
            "tasks_send": "/a2a/tasks/send",
            "simple_review": "/a2a/review",
            "health": "/health",
        },
    }


@app.get("/.well-known/agent.json")
async def agent_card():
    return _agent_card()


@app.get("/health")
async def health():
    # Ensure RAG store is reachable
    rag_status = {"available": False}
    try:
        rag_status = get_rag_store().status()
    except Exception as e:
        rag_status = {"available": False, "error": str(e)}
    return {
        "status": "ok",
        "service": "policy-reviewer-a2a",
        "time": datetime.now(timezone.utc).isoformat(),
        "rag": rag_status,
    }


def _review(event: dict[str, Any], proposal: dict[str, Any], task_id: str) -> dict[str, Any]:
    result = evaluate_policy(proposal=proposal, event=event)
    return {
        "task_id": task_id,
        "status": "completed",
        "agent": "policy-reviewer-a2a",
        "review_type": "policy_compliance",
        "result": result,
    }


@app.post("/a2a/review")
async def simple_review(payload: A2ASimpleReviewRequest):
    try:
        out = _review(payload.event, payload.proposal, payload.task_id)
        return {"ok": True, "data": out}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Policy review failed: {e}")


@app.post("/a2a/tasks/send")
async def tasks_send(payload: A2ATaskRequest):
    # Support JSON-RPC-like A2A envelope
    if payload.method not in ("tasks/send", "message/send"):
        raise HTTPException(status_code=400, detail=f"Unsupported method: {payload.method}")
    params = payload.params or {}
    task_id = params.get("id") or payload.id or f"task_{uuid.uuid4().hex[:10]}"
    message = params.get("message") or {}
    metadata = message.get("metadata") or params.get("metadata") or {}
    event = metadata.get("event") or params.get("event") or {}
    proposal = metadata.get("proposal") or params.get("proposal") or {}

    # also allow direct event/proposal at top-level
    if not proposal and isinstance(params.get("input"), dict):
        proposal = params["input"].get("proposal", {})
        event = params["input"].get("event", event)

    try:
        review = _review(event, proposal, task_id)
    except Exception as e:
        return {
            "jsonrpc": "2.0",
            "id": payload.id,
            "error": {"code": -32000, "message": f"Policy review failed: {e}"},
        }

    # Return A2A-style task response
    return {
        "jsonrpc": "2.0",
        "id": payload.id,
        "result": {
            "id": task_id,
            "status": {"state": "completed"},
            "artifacts": [
                {
                    "name": "policy_review",
                    "parts": [
                        {"type": "data", "data": review["result"]},
                        {"type": "text", "text": review["result"].get("summary", "Policy review completed.")},
                    ],
                }
            ],
            "metadata": {"agent": "policy-reviewer-a2a", "review_type": "policy_compliance"},
        },
    }
