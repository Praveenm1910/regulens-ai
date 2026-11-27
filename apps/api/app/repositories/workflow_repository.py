from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import WorkflowRun, WorkflowStepRun
from .base import BaseRepository


class WorkflowRepository(BaseRepository[WorkflowRun]):
    model = WorkflowRun

    def list_for_document(self, document_id: int) -> list[WorkflowRun]:
        return list(
            self.db.scalars(
                select(WorkflowRun).where(WorkflowRun.document_id == document_id).order_by(WorkflowRun.id.desc())
            ).all()
        )

    def active_run(self, document_id: int) -> WorkflowRun | None:
        return self.db.scalar(
            select(WorkflowRun).where(
                WorkflowRun.document_id == document_id,
                WorkflowRun.status.in_(["RUNNING", "PARTIAL", "FAILED"]),
            ).order_by(WorkflowRun.id.desc())
        )


class WorkflowStepRepository(BaseRepository[WorkflowStepRun]):
    model = WorkflowStepRun

    def for_run(self, run_id: int) -> list[WorkflowStepRun]:
        return list(
            self.db.scalars(
                select(WorkflowStepRun).where(WorkflowStepRun.run_id == run_id).order_by(WorkflowStepRun.id)
            ).all()
        )

    def completed_steps(self, run_id: int) -> set[str]:
        return {
            row[0]
            for row in self.db.execute(
                select(WorkflowStepRun.step_name).where(
                    WorkflowStepRun.run_id == run_id,
                    WorkflowStepRun.status.in_(["COMPLETED", "SKIPPED"]),
                )
            ).all()
        }
