from __future__ import annotations

import hashlib
import logging
import math
import re
from functools import lru_cache

from sqlalchemy.orm import Session

from ..core.config import settings
from ..models import Embedding

logger = logging.getLogger(__name__)


@lru_cache
def _sentence_transformer():
    if settings.embedding_provider != "local":
        return None
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(settings.embedding_model)
    except Exception as exc:
        logger.info("Sentence Transformer unavailable (%s); using deterministic local hashing embeddings", exc)
        return None


def _hash_embedding(text: str, dimensions: int = 384) -> list[float]:
    """Deterministic, dependency-free local embedding for offline operation."""
    vector = [0.0] * dimensions
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % dimensions
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [round(value / norm, 6) for value in vector]


class EmbeddingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.model = _sentence_transformer()

    @property
    def model_name(self) -> str:
        return settings.embedding_model if self.model else "local-hashing-384"

    def embed(self, text: str) -> list[float]:
        if self.model is not None:
            try:
                return [float(value) for value in self.model.encode(text, normalize_embeddings=True)]
            except Exception as exc:  # pragma: no cover - model runtime failure
                logger.warning("Embedding model failed, falling back to hashing: %s", exc)
        return _hash_embedding(text)

    def store(self, entity_type: str, entity_id: int, content: str) -> Embedding:
        vector = self.embed(content)
        existing = self.db.query(Embedding).filter_by(
            entity_type=entity_type, entity_id=entity_id, model=self.model_name
        ).first()
        if existing:
            existing.content = content
            existing.vector = vector
            self.db.flush()
            return existing
        entity = Embedding(
            entity_type=entity_type,
            entity_id=entity_id,
            model=self.model_name,
            content=content,
            vector=vector,
        )
        self.db.add(entity)
        self.db.flush()
        return entity

    def search(self, entity_type: str, query: str, top_k: int = 10) -> list[tuple[int, float]]:
        from .vector_store import VectorStore

        return VectorStore(self.db, self.model_name, self.embed).search(entity_type, query, top_k)
