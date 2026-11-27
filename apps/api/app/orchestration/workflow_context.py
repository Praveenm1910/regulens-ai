from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class WorkflowContext:
    """Structured, serialisable state passed between workflow steps."""

    document_id: int | None = None
    workflow_name: str = "regulatory_analysis"
    data: dict[str, Any] = field(default_factory=dict)
    results: dict[str, Any] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    run_id: int | None = None

    def get(self, key: str, default: Any = None) -> Any:
        return self.results.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.results[key] = value

    def snapshot(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "workflow_name": self.workflow_name,
            "data": self.data,
            "results": self.results,
            "errors": self.errors,
        }
