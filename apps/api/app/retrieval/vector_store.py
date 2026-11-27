from __future__ import annotations

import logging
from collections.abc import Callable

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from ..core.config import settings
from ..models import Embedding

logger = logging.getLogger(__name__)


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    length = min(len(left), len(right))
    dot = sum(left[i] * right[i] for i in range(length))
    left_norm = sum(value * value for value in left[:length]) ** 0.5
    right_norm = sum(value * value for value in right[:length]) ** 0.5
    return dot / (left_norm * right_norm) if left_norm and right_norm else 0.0


class VectorStore:
    """Retrieval backend.

    ``python`` works everywhere. ``pgvector`` uses the pgvector extension when
    it is installed; otherwise it degrades to the portable JSON backend and
    logs the reason instead of failing the workflow.
    """

    def __init__(self, db: Session, model_name: str, embedder: Callable[[str], list[float]]) -> None:
        self.db = db
        self.model_name = model_name
        self.embed = embedder

    def search(self, entity_type: str, query: str, top_k: int = 10) -> list[tuple[int, float]]:
        query_vector = self.embed(query)
        if settings.vector_backend == "pgvector":
            try:
                rows = self.db.execute(
                    text(
                        "SELECT entity_id, 1 - (vector <=> :query) AS score FROM embeddings "
                        "WHERE entity_type = :kind AND model = :model ORDER BY vector <=> :query LIMIT :limit"
                    ),
                    {"query": str(query_vector), "kind": entity_type, "model": self.model_name, "limit": top_k},
                ).all()
                return [(int(row[0]), float(row[1])) for row in rows]
            except Exception as exc:
                logger.warning("pgvector backend unavailable (%s); using portable cosine search", exc)
                self.db.rollback()
        entities = list(
            self.db.scalars(
                select(Embedding).where(Embedding.entity_type == entity_type, Embedding.model == self.model_name)
            ).all()
        )
        scored = [(entity.entity_id, cosine_similarity(query_vector, entity.vector)) for entity in entities]
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]
