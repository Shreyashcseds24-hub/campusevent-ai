import hashlib
import re
from pathlib import Path
from typing import Any

import chromadb
import pandas as pd
from pypdf import PdfReader

from backend.app.core.config import settings
from backend.app.rag.embeddings import build_embedding_function


class RAGStore:
    def __init__(self):
        Path(settings.chroma_dir).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=settings.chroma_dir)
        self.embedding_fn, self.embedding_info = build_embedding_function(settings.embedding_model)
        self.collection_name = settings.chroma_collection
        self.collection = self._get_or_create_collection()

    def _get_or_create_collection(self):
        # If collection exists but embedding dimension mismatches, recreate it.
        try:
            col = self.client.get_collection(name=self.collection_name, embedding_function=self.embedding_fn)
            # probe dimension compatibility
            try:
                if col.count() > 0:
                    col.query(query_texts=["dimension probe"], n_results=1)
                else:
                    # safe probe: add & delete a temp vector
                    col.add(ids=["__dim_probe__"], documents=["dimension probe"], metadatas=[{"__probe__": True}])
                    col.delete(ids=["__dim_probe__"])
            except Exception:
                # incompatible collection (likely different embedding dimension)
                self.client.delete_collection(name=self.collection_name)
                col = self.client.create_collection(
                    name=self.collection_name,
                    embedding_function=self.embedding_fn,
                    metadata={"hnsw:space": "cosine"},
                )
            return col
        except Exception:
            return self.client.get_or_create_collection(
                name=self.collection_name,
                embedding_function=self.embedding_fn,
                metadata={"hnsw:space": "cosine"},
            )

    def _chunk_text(self, text: str, chunk_size: int = 900, overlap: int = 150) -> list[str]:
        text = " ".join((text or "").split())
        if not text:
            return []
        chunks = []
        start = 0
        while start < len(text):
            end = min(len(text), start + chunk_size)
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end == len(text):
                break
            start = max(0, end - overlap)
        return chunks

    def _extract_pdf(self, path: Path) -> list[dict[str, Any]]:
        reader = PdfReader(str(path))
        pages = []
        for i, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append({"text": text, "page": i, "section": f"Page {i}"})
        return pages

    def _extract_csv(self, path: Path) -> list[dict[str, Any]]:
        df = pd.read_csv(path)
        rows = []
        for i, row in df.iterrows():
            parts = []
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    continue
                parts.append(f"{col}: {val}")
            text = " | ".join(parts)
            if text.strip():
                rows.append({"text": text, "page": int(i) + 1, "section": f"Row {int(i) + 2}"})
        return rows

    def _extract_text(self, path: Path) -> list[dict[str, Any]]:
        text = path.read_text(encoding="utf-8", errors="ignore")
        return [{"text": text, "page": 1, "section": "Document"}] if text.strip() else []

    def extract(self, path: str) -> list[dict[str, Any]]:
        p = Path(path)
        ext = p.suffix.lower()
        if ext == ".pdf":
            return self._extract_pdf(p)
        if ext == ".csv":
            return self._extract_csv(p)
        if ext in {".txt", ".md"}:
            return self._extract_text(p)
        return self._extract_text(p)

    def file_hash(self, path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    def ingest_document(self, *, doc_id: str, filename: str, file_path: str, doc_type: str) -> int:
        # remove existing chunks for doc (re-index safe)
        self.delete_document(doc_id)
        sections = self.extract(file_path)
        ids = []
        documents = []
        metadatas = []
        chunk_index = 0
        for sec in sections:
            for chunk in self._chunk_text(sec["text"]):
                chunk_index += 1
                ids.append(f"{doc_id}:::{chunk_index}")
                documents.append(chunk)
                metadatas.append(
                    {
                        "doc_id": doc_id,
                        "filename": filename,
                        "doc_type": doc_type,
                        "page": sec.get("page", 1),
                        "section": sec.get("section", ""),
                        "chunk_index": chunk_index,
                        "source": filename,
                    }
                )
        if ids:
            batch = 200
            for i in range(0, len(ids), batch):
                self.collection.add(
                    ids=ids[i : i + batch],
                    documents=documents[i : i + batch],
                    metadatas=metadatas[i : i + batch],
                )
        return len(ids)

    def delete_document(self, doc_id: str):
        try:
            existing = self.collection.get(where={"doc_id": doc_id})
            ids = existing.get("ids", [])
            if ids:
                self.collection.delete(ids=ids)
        except Exception:
            pass

    def _lexical_overlap(self, query: str, text: str) -> tuple[float, int]:
        stop = {
            "the","and","for","with","can","you","are","was","were","what","how","when","where","which","that","this","from","into","our","your","their","has","have","had","not","but","its","all","any","per","than","then","will","would","should","could","about","also","more","most","some","such","only","other","over","under","between","during","before","after","need","needs","organize","event"
        }
        q = {w for w in re.findall(r"[a-zA-Z0-9₹$]+", (query or "").lower()) if len(w) > 2 and w not in stop}
        t = {w for w in re.findall(r"[a-zA-Z0-9₹$]+", (text or "").lower()) if len(w) > 2 and w not in stop}
        if not q:
            return 0.0, 0
        inter = len(q & t)
        return inter / len(q), inter

    def search(self, query: str, top_k: int = 5, doc_type: str | None = None, min_score: float | None = None) -> list[dict[str, Any]]:
        if not query.strip():
            return []
        # Adaptive default: hash fallback embeddings produce lower cosine scores.
        if min_score is None:
            # Fallback embeddings produce noisy/low cosine scores; rely on lexical guard too.
            min_score = 0.03 if self.embedding_info.get("fallback") else 0.18
        where = {"doc_type": doc_type} if doc_type else None
        try:
            count = self.collection.count()
        except Exception:
            count = 0
        if count == 0:
            return []
        n_results = min(max(top_k, 1) + 5, max(count, 1))
        res = self.collection.query(query_texts=[query], n_results=n_results, where=where)
        out = []
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        ids = (res.get("ids") or [[]])[0]
        for i in range(len(docs)):
            meta = metas[i] or {}
            dist = dists[i] if i < len(dists) else None
            score = None
            if dist is not None:
                score = round(max(0.0, 1.0 - float(dist)), 4)
            if score is not None and score < min_score:
                continue
            text = docs[i] or ""
            overlap, overlap_n = self._lexical_overlap(query, text)
            # Guard against unrelated evidence (especially important for hash fallback embeddings).
            # Accept when semantic score is strong OR there is meaningful lexical overlap.
            strong_score = score is not None and score >= 0.45
            meaningful_overlap = overlap_n >= 1  # at least one non-stopword token in common
            if not strong_score and not meaningful_overlap:
                continue
            out.append(
                {
                    "id": ids[i],
                    "text": text,
                    "score": score,
                    "lexical_overlap": round(overlap, 4),
                    "lexical_hits": overlap_n,
                    "source": meta.get("source") or meta.get("filename"),
                    "filename": meta.get("filename"),
                    "doc_type": meta.get("doc_type"),
                    "page": meta.get("page"),
                    "section": meta.get("section"),
                    "doc_id": meta.get("doc_id"),
                }
            )
        out.sort(key=lambda x: ((x.get("score") or 0), (x.get("lexical_overlap") or 0)), reverse=True)
        # de-dup by text
        seen = set()
        deduped = []
        for r in out:
            k = (r.get("source"), r.get("page"), (r.get("text") or "")[:120])
            if k in seen:
                continue
            seen.add(k)
            deduped.append(r)
        return deduped[:top_k]

    def status(self) -> dict[str, Any]:
        try:
            count = self.collection.count()
        except Exception:
            count = 0
        return {
            "available": True,
            "collection": self.collection_name,
            "persist_dir": settings.chroma_dir,
            "document_chunks": count,
            "embedding": self.embedding_info,
        }


_rag_store: RAGStore | None = None


def get_rag_store() -> RAGStore:
    global _rag_store
    if _rag_store is None:
        _rag_store = RAGStore()
    return _rag_store
