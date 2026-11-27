from __future__ import annotations

from dataclasses import dataclass, field

from .workflow_step import WorkflowStep


@dataclass
class WorkflowDefinition:
    name: str
    steps: list[WorkflowStep] = field(default_factory=list)
    continue_on_failure: bool = False
    description: str = ""

    def enabled_steps(self) -> list[WorkflowStep]:
        return [step for step in self.steps if step.enabled]
