from __future__ import annotations

from app.models import WorkflowRun
from app.models.enums import WorkflowStatus
from app.orchestration import WorkflowContext, WorkflowDefinition, WorkflowRunner, WorkflowStep
from app.repositories import WorkflowStepRepository


def test_workflow_runner_retries_persists_steps_and_resumes(db):
    attempts = {"flaky": 0}

    def flaky(context: WorkflowContext) -> WorkflowContext:
        attempts["flaky"] += 1
        if attempts["flaky"] < 2:
            raise RuntimeError("transient failure")
        context.set("flaky", {"ok": True})
        return context

    def second(context: WorkflowContext) -> WorkflowContext:
        context.set("second", {"ok": True})
        return context

    definition = WorkflowDefinition(
        name="test_workflow",
        steps=[
            WorkflowStep("flaky", flaky, retries=1),
            WorkflowStep("second", second),
        ],
    )
    runner = WorkflowRunner(db)
    result = runner.run(definition, WorkflowContext(document_id=None, data={"test": True}))

    db.expire_all()  # terminal status must be persisted, not just held in the identity map
    run = db.get(WorkflowRun, result.run_id)
    assert run is not None
    assert run.status == WorkflowStatus.COMPLETED
    assert result.get("workflow")["status"] == "COMPLETED"
    assert result.get("flaky") == {"ok": True}
    assert result.get("second") == {"ok": True}

    steps = WorkflowStepRepository(db).for_run(run.id)
    assert [step.step_name for step in steps] == ["flaky", "second"]
    assert steps[0].attempts == 2
    assert steps[0].status == "COMPLETED"


def test_workflow_runner_skips_completed_steps_on_resume(db):
    calls = {"blocked": 0}

    def ok(context: WorkflowContext) -> WorkflowContext:
        context.set("only_step", {"ok": True})
        return context

    def must_not_run(context: WorkflowContext) -> WorkflowContext:
        calls["blocked"] += 1
        raise AssertionError("completed steps must not be re-executed")

    runner = WorkflowRunner(db)
    first = runner.run(
        WorkflowDefinition(name="resume_test", steps=[WorkflowStep("only_step", ok)]),
        WorkflowContext(document_id=None, data={}),
    )

    second = runner.run(
        WorkflowDefinition(name="resume_test", steps=[WorkflowStep("only_step", must_not_run)]),
        WorkflowContext(document_id=None, data={}),
        resume_run_id=first.run_id,
    )
    assert calls["blocked"] == 0
    assert second.run_id == first.run_id
    assert len(WorkflowStepRepository(db).for_run(second.run_id)) == 1


def test_workflow_runner_records_failed_step_without_hiding_error(db):
    def broken(context: WorkflowContext) -> WorkflowContext:
        raise ValueError("deterministic failure")

    runner = WorkflowRunner(db)
    result = runner.run(
        WorkflowDefinition(
            name="failing_test",
            steps=[WorkflowStep("broken", broken, retries=1)],
        ),
        WorkflowContext(document_id=None, data={}),
    )
    run = db.get(WorkflowRun, result.run_id)
    assert run is not None
    assert run.status == WorkflowStatus.FAILED
    step = WorkflowStepRepository(db).for_run(run.id)[0]
    assert step.status == "FAILED"
    assert step.attempts == 2
    assert "deterministic failure" in step.error
