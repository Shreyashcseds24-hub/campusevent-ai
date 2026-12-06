# Campus Event AI — College Event Planning Assistant

Campus Event AI is a full-stack, multi-agent system that helps colleges plan events end-to-end. It generates event proposals, checks budgets against an approved cost catalogue, verifies policy/venue compliance using RAG evidence, routes faculty approval, and logs decisions through n8n.

## Key Capabilities

- **Event Planner Agent (CrewAI role):** creates a structured event proposal (title, objectives, venue, schedule, resources, budget estimate, evidence references).
- **Budget Reviewer Agent (CrewAI role):** validates line items against the cost catalogue, flags overspending, and suggests alternatives.
- **Policy Reviewer Agent (A2A separate service):** independent FastAPI service that checks venue capacity, timing, permissions, and prohibited activities using retrieved guidelines/venue rules.
- **LangGraph workflow:** orchestrates validation → RAG retrieval → planner → budget review → A2A policy review → conflict detection → revision loop → final proposal → faculty approval.
- **RAG (ChromaDB):** ingests PDF/CSV knowledge (guidelines, venue rules, cost catalogue), chunks and embeds content, retrieves evidence for decisions.
- **n8n integration:** webhook registration for event requests and decision/status logging. The app records n8n call status and remains usable if n8n is unavailable.
- **Faculty approval (human-in-the-loop):** proposals stay pending until a faculty member explicitly approves/rejects/requests changes.
- **Bauhaus UI:** React + Tailwind frontend inspired by Bauhaus geometric design (cream/red/yellow/blue/black).

## Architecture

```text
React (Vite + Tailwind)
        |
        | REST
        v
FastAPI Backend (main)
  - Event CRUD / approvals / docs / status
  - LangGraph workflow orchestration
  - CrewAI agent definitions + planning engine
  - RAG (ChromaDB + PDF/CSV ingestion)
  - n8n webhook client
        |
        | A2A (HTTP JSON-RPC-style tasks/send)
        v
Policy Reviewer A2A Service (separate process, port 8001)
  - /.well-known/agent.json (agent card)
  - /a2a/tasks/send
  - /a2a/review
  - uses same RAG knowledge for evidence-based policy checks

Integrations:
  - SQLite (default) for events/proposals/workflows/approvals/logs
  - ChromaDB persistent vector store
  - n8n webhooks for registration and decision logging
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for details.

## Repository Structure

```text
backend/
  app/
    api/            # FastAPI routes
    agents/         # CrewAI agent definitions
    core/           # config
    db/             # SQLAlchemy session/models setup
    integrations/   # A2A client, n8n client
    models/         # DB entities
    rag/            # Chroma store, embeddings, ingestion
    schemas/        # Pydantic schemas
    services/       # domain logic (budget/policy/planner)
    workflows/      # LangGraph workflow
  a2a_policy_service/  # separate A2A policy reviewer FastAPI app
  tests/
frontend/              # React + Vite + Tailwind UI
n8n/                   # n8n workflow export JSON
sample_data/           # sample guideline PDF, venue rules PDF, cost catalogue CSV
scripts/               # sample data generator
docs/                  # architecture notes
```

## Prerequisites

- Python 3.11+ (tested with 3.12)
- Node.js 18+ (tested with Node 24)
- npm
- (Optional) n8n running locally for webhook automation
- (Optional) OpenAI API key for LLM-powered CrewAI agent runs

## Setup

### 1. Clone and configure

```bash
git clone https://github.com/shashwathsd2006-glitch/campus-event-ai.git
cd campus-event-ai
cp .env.example .env
```

Edit `.env` if needed. Do **not** commit secrets.

### 2. Backend (main API)

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Run the main backend:

```bash
uvicorn backend.app.main:app --reload --port 8000
```

API docs: http://127.0.0.1:8000/docs

### 3. A2A Policy Reviewer service (separate process)

In a second terminal (same venv):

```bash
uvicorn backend.a2a_policy_service.main:app --reload --port 8001
```

Agent card: http://127.0.0.1:8001/.well-known/agent.json  
Health: http://127.0.0.1:8001/health

### 4. Frontend

In a third terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://127.0.0.1:5173

The Vite dev server proxies `/api` and `/health` to `http://127.0.0.1:8000`.

### 5. n8n (optional)

1. Start n8n locally (default `http://localhost:5678`).
2. Import `n8n/campus_event_workflow.json`.
3. Activate the workflow.
4. Confirm webhook URLs match `.env`:
   - `N8N_WEBHOOK_URL=http://localhost:5678/webhook/campus-event-request`
   - `N8N_STATUS_WEBHOOK_URL=http://localhost:5678/webhook/campus-event-status`

The backend logs n8n call results in the `n8n_logs` table and shows them in Settings.

## Sample End-to-End Flow

1. Open **Create Event**.
2. Use the sample scenario:
   - "Organize a technical fest for 300 students with a budget of ₹50,000. We need an auditorium, sound system, refreshments, certificates, and event materials."
3. Submit & Run AI Planning.
4. The system:
   - registers the request (and calls n8n webhook if configured),
   - retrieves guidelines/venue rules/catalogue via RAG,
   - generates a proposal (Event Planner),
   - reviews budget (Budget Reviewer),
   - calls the A2A Policy Reviewer service for compliance,
   - detects conflicts (e.g., auditorium capacity 200 vs 300 participants),
   - revises proposal (e.g., switches to Open Ground / adjusts costs),
   - produces final proposal with evidence.
5. Open **Faculty Approval** to approve/reject/request changes.
6. The decision is stored and sent to n8n status webhook.

## RAG Knowledge Sources

Sample documents are included in `sample_data/`:
- `college_event_guidelines.pdf`
- `venue_rules.pdf`
- `cost_catalogue.csv`

On startup, the backend indexes these into ChromaDB. You can also upload documents from the Knowledge Base page.

### RAG implementation details
- **Supported formats:** PDF, CSV, TXT, MD (uploaded via Knowledge Base or `/api/documents/upload`).
- **Extraction/chunking:** PDF text is extracted per page; CSV rows are converted to text records; documents are chunked with overlap and stored with metadata (filename, doc type, page/section, chunk index).
- **Embeddings:** prefers local semantic embeddings via Sentence Transformers **`all-MiniLM-L6-v2`** (`sentence-transformers`). If the model is unavailable, the system falls back gracefully to a deterministic local hash embedding (same interface, consistent dimensions) so RAG remains functional offline.
- **Vector store:** persistent **ChromaDB** collection (`campus_knowledge`) in `CHROMA_DIR` (default `./chroma_data`).
- **Retrieval:** semantic similarity search with configurable `top_k`, optional `doc_type` filter, relevance score, and lexical relevance guard to avoid unrelated/fabricated evidence. Search returns `insufficient_evidence` when no relevant chunks are found.
- **Document management:** upload, list, delete, and re-index endpoints/UI; duplicate ingestion is prevented by file-hash + filename + doc type check.
- **Agent usage:** Planner/Budget/Policy (A2A service) retrieve RAG evidence and include source/page/section excerpts in proposals/conflicts. If evidence is missing, the system reports insufficient evidence instead of inventing rules/prices.

### Example RAG query
`POST /api/knowledge/search`
```json
{
  "query": "Can we organize a technical fest for 300 students with a budget of ₹50,000 in the college auditorium?",
  "top_k": 5
}
```
Response includes `results` (chunks with source/page/section/score), `sources`, `retrieved_context`, and `insufficient_evidence`.

## API Endpoints (main)

- `GET /health`
- `POST /api/events`
- `GET /api/events`
- `GET /api/events/{event_id}`
- `POST /api/events/{event_id}/plan`
- `GET /api/events/{event_id}/workflow`
- `GET /api/events/{event_id}/proposal`
- `POST /api/events/{event_id}/approve`
- `POST /api/events/{event_id}/reject`
- `POST /api/events/{event_id}/revision`
- `POST /api/documents/upload`
- `GET /api/documents`
- `POST /api/knowledge/search`
- `GET /api/integrations/status`
- `GET /api/dashboard/stats`
- `GET /api/n8n/logs`

## A2A Policy Service Endpoints

- `GET /health`
- `GET /.well-known/agent.json` (agent card/discovery)
- `POST /a2a/tasks/send` (JSON-RPC-style A2A task)
- `POST /a2a/review` (simple local review endpoint)

## Testing

Run backend tests (from repo root):

```bash
pytest backend/tests -q
```

The tests cover event creation, RAG retrieval, budget evaluation, policy evaluation, A2A service communication, and the LangGraph workflow end-to-end.

## Notes on LLM / CrewAI Mode

- The system is designed to run locally. The workflow, RAG, budget/policy checks, A2A service, DB persistence, and approval flow work without an external LLM key.
- CrewAI agent definitions are included in `backend/app/agents/crew.py`. When `OPENAI_API_KEY` (or configured LLM provider) is available, CrewAI can be used for LLM-powered agent execution.
- When no LLM key is configured, the app uses a deterministic RAG+rules planning engine for reliable local execution and clearly reports the mode in Settings.

## Security

- No secrets are committed.
- Use `.env` for local configuration.
- Review uploaded documents before indexing in production.

## License

MIT (or project default).
