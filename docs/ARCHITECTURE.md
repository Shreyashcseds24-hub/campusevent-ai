# Architecture

## Overview

Campus Event AI is a multi-agent event planning system with a React frontend, a FastAPI backend, a separate A2A Policy Reviewer service, RAG over local documents, LangGraph orchestration, and n8n webhooks.

## Components

### 1. Frontend (React + Vite + Tailwind)
- Bauhaus-styled UI (cream/red/yellow/blue/black, geometric composition).
- Pages: Dashboard, Create Event, AI Planning Workspace, Proposals, Budget Analysis, Faculty Approval, Knowledge Base, Settings.
- Calls backend REST APIs.

### 2. Main Backend (FastAPI)
- Persists events/proposals/workflow runs/approvals/documents/n8n logs in SQLite (SQLAlchemy async).
- Runs LangGraph workflow for planning.
- Uses RAG (ChromaDB) for evidence retrieval.
- Calls n8n webhooks for registration and decision logging.
- Calls Policy Reviewer A2A service over HTTP.

### 3. Policy Reviewer A2A Service (separate process)
- Independent FastAPI app (`backend/a2a_policy_service/main.py`).
- Discovery: `GET /.well-known/agent.json`.
- Task endpoint: `POST /a2a/tasks/send` (JSON-RPC-style A2A envelope).
- Convenience endpoint: `POST /a2a/review`.
- Performs policy checks using shared RAG knowledge and rule evaluation.

### 4. RAG Pipeline
- Ingestion: PDF (`pypdf`) and CSV (`pandas`) extraction.
- Chunking: overlapping text chunks.
- Embeddings: local deterministic hash embedding (offline-safe) stored in ChromaDB.
- Retrieval: semantic query with optional doc_type filter.
- Evidence: source filename, page/section, excerpt, score attached to reviews/proposals.

### 5. LangGraph Workflow
State includes event, context, proposal, budget_review, policy_review, conflicts, iteration, logs.

Flow:
1. `validate_request`
2. `retrieve_context` (RAG)
3. `planner_agent` (proposal generation)
4. `budget_reviewer` (catalogue/budget checks)
5. `policy_reviewer` (A2A call to separate service)
6. `conflict_detection`
7. conditional: `revision` -> loop back to planner (max iterations) or `finalize`
8. `finalize` -> proposal package stored as `awaiting_approval`
9. Faculty approval endpoint records explicit human decision (approve/reject/request changes)

### 6. n8n
- Webhook `campus-event-request`: receives event registration and planning status payloads.
- Webhook `campus-event-status`: receives faculty decisions/status updates.
- Backend logs every attempt (success/failed/skipped) for transparency.

## Data Model (main tables)
- `event_requests`: submitted event details and status.
- `proposals`: versioned proposal + budget review + policy review + conflicts + evidence.
- `workflow_runs`: LangGraph run state/logs.
- `approval_decisions`: faculty decisions with comments and timestamps.
- `documents`: uploaded/indexed knowledge documents.
- `n8n_logs`: webhook call audit trail.

## Human-in-the-Loop
The workflow stops at `awaiting_approval`. No automatic approval is performed. The faculty approval API endpoints are the only path that sets an event/proposal to `approved` or `rejected`.
