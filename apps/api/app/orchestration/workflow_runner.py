from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from ..core.exceptions import ProcessingError
from ..models import WorkflowRun, WorkflowStepRun
from ..models.enums import WorkflowStatus
from ..repositories import WorkflowRepository, WorkflowStepRepository
from .workflow_context import WorkflowContext
from .workflow_definition import WorkflowDefinition
from .workflow_step import StepOutcome

logger = logging.getLogger(__name__)


class WorkflowRunner:
    """Executes steps, records status/errors and supports recovery.

    Every attempted step is persisted. A completed step is skipped on resume so
    retries never duplicate ingestion or obligation extraction.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.runs = WorkflowRepository(db)
        self.step_runs = WorkflowStepRepository(db)

    def run(
        self,
        definition: WorkflowDefinition,
        context: WorkflowContext,
        *,
        resume_run_id: int | None = None,
    ) -> WorkflowContext:
        existing = self.runs.get(resume_run_id) if resume_run_id else None
        if existing:
            run = existing
            run.status = WorkflowStatus.RUNNING
            run.finished_at = None
            run.error = None
        else:
            run = WorkflowRun(
                document_id=context.document_id,
                workflow_name=definition.name,
                status=WorkflowStatus.RUNNING,
                input_data=context.snapshot(),
            )
            self.runs.create(run)
        self.db.flush()
        context.run_id = run.id
        completed = self.step_runs.completed_steps(run.id)
        outcomes: list[StepOutcome] = []

        try:
            for step in definition.enabled_steps():
                if step.name in completed:
                    logger.info("Skipping already completed step %s in run %s", step.name, run.id)
                    continue
                run.current_step = step.name
                self.db.flush()
                outcome = self._execute_step(step, context)
                outcomes.append(outcome)
                self._persist_step(run.id, outcome, context)
                if outcome.status == "FAILED" and not step.optional and not definition.continue_on_failure:
                    run.status = WorkflowStatus.FAILED
                    run.error = outcome.error
                    break
            else:
                failed = [outcome.step_name for outcome in outcomes if outcome.status == "FAILED"]
                run.status = WorkflowStatus.PARTIAL if failed else WorkflowStatus.COMPLETED
                run.error = ", ".join(failed) if failed else None
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("Workflow run %s crashed", run.id)
            run.status = WorkflowStatus.FAILED
            run.error = str(exc)
            context.errors["workflow"] = str(exc)
        finally:
            run.output_data = context.snapshot()
            run.current_step = None
            run.finished_at = datetime.utcnow()
            # Persist the terminal status even when no step handler commits later;
            # otherwise the run is left as RUNNING with all steps COMPLETED.
            self.db.commit()
        context.set("workflow", {"run_id": run.id, "status": run.status.value, "errors": context.errors})
        return context

    def _execute_step(self, step, context: WorkflowContext) -> StepOutcome:
        attempts = 0
        last_error: str | None = None
        while attempts <= step.retries:
            attempts += 1
            try:
                updated = step.execute(context)
                if updated is not None:
                    context = updated
                return StepOutcome(
                    step_name=step.name,
                    status="COMPLETED",
                    attempts=attempts,
                    output=context.get(step.name, {}),
                )
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                logger.warning("Step %s attempt %s failed: %s", step.name, attempts, last_error)
                context.errors[step.name] = last_error
        return StepOutcome(step_name=step.name, status="FAILED", attempts=attempts, error=last_error)

    def _persist_step(self, run_id: int, outcome: StepOutcome, context: WorkflowContext) -> None:
        row = WorkflowStepRun(
            run_id=run_id,
            step_name=outcome.step_name,
            status=outcome.status,
            attempts=outcome.attempts,
            input_data={"keys": sorted(context.data.keys())},
            output_data=outcome.output if isinstance(outcome.output, dict) else {"value": str(outcome.output)},
            error=outcome.error,
            finished_at=datetime.utcnow(),
        )
        self.step_runs.create(row)
        try:
            from ..core.realtime import realtime_broadcaster
            realtime_broadcaster.broadcast_sync(
                "WORKFLOW_STEP_COMPLETED",
                {
                    "run_id": run_id,
                    "step_name": outcome.step_name,
                    "status": outcome.status,
                    "attempts": outcome.attempts,
                },
            )
        except Exception:
            pass


def ensure_serialisable(value):
    """Helper for tests/consumers that need a JSON-safe workflow result."""
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {key: ensure_serialisable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [ensure_serialisable(item) for item in value]
    return str(value)


__all__ = ["WorkflowRunner", "ProcessingError", "ensure_serialisable"]
