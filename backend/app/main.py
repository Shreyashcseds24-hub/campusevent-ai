import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import settings
from backend.app.db.session import init_db, AsyncSessionLocal
from backend.app.api.routes import router
from backend.app.rag.store import get_rag_store
from backend.app.models.entities import Document
from sqlalchemy import select


def _ensure_dirs():
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.chroma_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.sample_data_dir).mkdir(parents=True, exist_ok=True)


async def _seed_sample_documents():
    """Index sample docs into RAG and register them in DB if not already present."""
    sample_dir = Path(settings.sample_data_dir)
    samples = [
        ("college_event_guidelines.pdf", "guideline"),
        ("venue_rules.pdf", "venue_rule"),
        ("cost_catalogue.csv", "cost_catalogue"),
    ]
    existing_files = {p.name for p in sample_dir.glob("*") if p.is_file()}
    # if samples missing, generate them
    if not ("cost_catalogue.csv" in existing_files):
        try:
            from scripts.generate_sample_data import generate_all
            generate_all(str(sample_dir))
        except Exception as e:
            print(f"[seed] Could not generate sample data: {e}")

    store = get_rag_store()
    async with AsyncSessionLocal() as db:
        for filename, doc_type in samples:
            path = sample_dir / filename
            if not path.exists():
                continue
            # check if already registered
            res = await db.execute(select(Document).where(Document.filename == filename, Document.doc_type == doc_type))
            existing = res.scalars().first()
            if existing and existing.status == "indexed":
                # ensure it's in vector store (chroma persisted separately)
                continue
            if not existing:
                doc = Document(filename=filename, doc_type=doc_type, file_path=str(path), status="uploaded", metadata_json={"seeded": True})
                db.add(doc)
                await db.commit()
                await db.refresh(doc)
            else:
                doc = existing
            try:
                chunks = store.ingest_document(doc_id=doc.id, filename=doc.filename, file_path=str(path), doc_type=doc_type)
                doc.status = "indexed"
                doc.chunk_count = chunks
                doc.error = ""
                doc.metadata_json = {**(doc.metadata_json or {}), "seeded": True}
                await db.commit()
            except Exception as e:
                doc.status = "failed"
                doc.error = str(e)
                await db.commit()
                print(f"[seed] Failed to index {filename}: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _ensure_dirs()
    await init_db()
    await _seed_sample_documents()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
async def root():
    return {"name": settings.app_name, "status": "running", "docs": "/docs"}
