from datetime import datetime, timezone
import uuid
from sqlalchemy.orm import Session
from app.db.models import Task, Execution, Experiment, Candidate, Approval
from app.services.adapters import ExecutionAdapter, EvaluationAdapter

executor = ExecutionAdapter()
evaluator = EvaluationAdapter()

def execute_task(db: Session, task_id: str, payload: dict, asset_snapshot: dict):
    task = db.get(Task, uuid.UUID(str(task_id)))
    if not task:
        raise ValueError("task not found")
    execution = Execution(
        task_id=task.id, status="running",
        input_payload=payload, asset_snapshot=asset_snapshot,
        started_at=datetime.now(timezone.utc)
    )
    db.add(execution)
    db.flush()
    try:
        output = executor.run(
            {"name": task.name, "description": task.description},
            payload, asset_snapshot
        )
        execution.output_payload = output
        execution.status = "succeeded"
    except Exception:
        execution.status = "failed"
        raise
    finally:
        execution.finished_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(execution)
    return execution

def create_experiment(db: Session, data: dict):
    exp = Experiment(
        task_id=uuid.UUID(str(data["task_id"])),
        baseline_execution_id=data.get("baseline_execution_id"),
        hypothesis=data["hypothesis"],
        optimization_scope=data.get("optimization_scope", ["skill"]),
        status="created"
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp

def create_candidate(db: Session, experiment_id: str, data: dict):
    exp = db.get(Experiment, uuid.UUID(str(experiment_id)))
    if not exp:
        raise ValueError("experiment not found")
    candidate = Candidate(
        experiment_id=exp.id,
        candidate_type=data["candidate_type"],
        change_summary=data["change_summary"],
        status="testing"
    )
    db.add(candidate)
    db.flush()
    result = evaluator.evaluate({"candidate": True}, candidate=True)
    candidate.evaluation = result
    candidate.status = "pending_approval" if result["passed"] else "failed"
    exp.status = "awaiting_approval" if result["passed"] else "evaluated"
    db.commit()
    db.refresh(candidate)
    return candidate

def decide_candidate(db: Session, candidate_id: str, data: dict):
    candidate = db.get(Candidate, uuid.UUID(str(candidate_id)))
    if not candidate:
        raise ValueError("candidate not found")
    if candidate.status != "pending_approval":
        raise ValueError("candidate is not awaiting approval")
    decision = data["decision"]
    if decision not in ("approved", "rejected", "changes_requested"):
        raise ValueError("invalid decision")
    approval = Approval(
        candidate_id=candidate.id,
        reviewer=data["reviewer"],
        decision=decision,
        comment=data.get("comment")
    )
    db.add(approval)
    if decision == "approved":
        candidate.status = "approved"
    elif decision == "rejected":
        candidate.status = "rejected"
    else:
        candidate.status = "proposed"
    db.commit()
    db.refresh(candidate)
    return candidate
