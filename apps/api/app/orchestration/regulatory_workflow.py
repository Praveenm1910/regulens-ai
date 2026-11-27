from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import yaml

from ..core.config import settings
from .workflow_context import WorkflowContext
from .workflow_definition import WorkflowDefinition
from .workflow_registry import WorkflowRegistry, registry
from .workflow_step import WorkflowStep

StepHandler = Callable[[WorkflowContext], WorkflowContext]


def build_regulatory_workflow(
    handlers: dict[str, StepHandler],
    workflow_registry: WorkflowRegistry | None = None,
) -> WorkflowDefinition:
    """Create the workflow from shared YAML configuration and injected steps."""
    with Path(settings.workflow_config_path).open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)["workflow"]
    steps = [
        WorkflowStep(
            name=item["name"],
            handler=handlers[item["name"]],
            enabled=bool(item.get("enabled", True)),
            retries=int(item.get("retries", 0)),
            optional=bool(item.get("optional", False)),
        )
        for item in config["steps"]
        if item["name"] in handlers
    ]
    definition = WorkflowDefinition(
        name=config["name"],
        steps=steps,
        continue_on_failure=bool(config.get("continue_on_failure", False)),
        description="Configuration-driven regulatory document-to-remediation pipeline",
    )
    (workflow_registry or registry).register(definition)
    return definition
