import hashlib
import math
import re
from typing import Any

from chromadb import Documents, EmbeddingFunction, Embeddings


class SimpleHashEmbeddingFunction(EmbeddingFunction[Documents]):
    """Deterministic local fallback embedding (hashing vectorizer).

    Used only when a semantic embedding model is unavailable. It keeps the system
    functional offline but is not as semantically rich as transformer embeddings.
    """

    def __init__(self, dim: int = 384):
        self.dim = dim
        self._name = "simple-hash-fallback"

    def name(self) -> str:
        return self._name

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"[a-zA-Z0-9₹$]+", (text or "").lower())

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = self._tokenize(text)
        if not tokens:
            return vec
        for i, tok in enumerate(tokens):
            h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
            idx = h % self.dim
            sign = 1.0 if ((h // self.dim) % 2 == 0) else -1.0
            vec[idx] += sign
            if i < len(tokens) - 1:
                bg = f"{tok}_{tokens[i + 1]}"
                h2 = int(hashlib.md5(bg.encode("utf-8")).hexdigest(), 16)
                idx2 = h2 % self.dim
                sign2 = 1.0 if ((h2 // self.dim) % 2 == 0) else -1.0
                vec[idx2] += 0.7 * sign2
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_one(t) for t in input]


class SentenceTransformerEmbeddingFunction(EmbeddingFunction[Documents]):
    """Semantic embedding function using a local Sentence Transformers model."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer  # lazy import

        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self._name = f"sentence-transformers:{model_name}"

    def name(self) -> str:
        return self._name

    def __call__(self, input: Documents) -> Embeddings:
        texts = [t if isinstance(t, str) else str(t) for t in input]
        vectors = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [v.tolist() for v in vectors]


def build_embedding_function(preferred_model: str = "all-MiniLM-L6-v2") -> tuple[EmbeddingFunction[Documents], dict[str, Any]]:
    """Try to build a semantic embedding function; fall back gracefully."""
    # Prefer explicit sentence-transformers model
    try:
        fn = SentenceTransformerEmbeddingFunction(preferred_model)
        # smoke test dimension
        dim = len(fn(["dimension test"])[0])
        return fn, {
            "name": fn.name(),
            "type": "semantic",
            "model": preferred_model,
            "dimension": dim,
            "fallback": False,
        }
    except Exception as e:
        fallback = SimpleHashEmbeddingFunction(dim=384)
        return fallback, {
            "name": fallback.name(),
            "type": "hash_fallback",
            "model": preferred_model,
            "dimension": 384,
            "fallback": True,
            "error": str(e),
        }
