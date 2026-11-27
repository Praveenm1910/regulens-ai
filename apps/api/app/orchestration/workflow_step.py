from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from .workflow_context import WorkflowContext

StepHandler = Callable[[WorkflowContext], WorkflowContext]


@dataclass
class WorkflowStep:
    name: str
    handler: StepHandler
    enabled: bool = True
    retries: int = 0
    optional: bool = False
    description: str = ""

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        return self.handler(context)


@dataclass
class StepOutcome:
    step_name: str
    status: str
    attempts: int = 0
    error: str | None = None
    output: dict = field(default_factory=dict)
