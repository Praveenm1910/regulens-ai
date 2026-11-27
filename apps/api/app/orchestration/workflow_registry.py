from __future__ import annotations

from .workflow_definition import WorkflowDefinition


class WorkflowRegistry:
    """Provider-neutral registry; no orchestration library dependency."""

    def __init__(self) -> None:
        self._definitions: dict[str, WorkflowDefinition] = {}

    def register(self, definition: WorkflowDefinition) -> WorkflowDefinition:
        self._definitions[definition.name] = definition
        return definition

    def get(self, name: str) -> WorkflowDefinition:
        if name not in self._definitions:
            raise KeyError(f"Workflow '{name}' is not registered")
        return self._definitions[name]

    def list(self) -> list[str]:
        return sorted(self._definitions)


registry = WorkflowRegistry()
