from fastapi import FastAPI, Depends, HTTPException
import uuid
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Task, Execution, Experiment, Candidate
from app.schemas import TaskCreate, ExecuteRequest, ExperimentCreate, CandidateCreate, ApprovalRequest
from app.services.workflow import execute_task, create_experiment, create_candidate, decide_candidate

app = FastAPI(
    title="RSI Platform API",
    version="0.1.0",
    description="Private, human-approved recursive self-improvement platform"
)

@app.get("/health")
def health():
    return {"status": "ok", "service": "rsi-platform"}

@app.post("/api/v1/tasks", status_code=201)
def create_task(body: TaskCreate, db: Session = Depends(get_db)):
    task = Task(name=body.name, description=body.description, task_type=body.task_type)
    db.add(task); db.commit(); db.refresh(task)
    return {"id": str(task.id), "name": task.name, "description": task.description,
            "task_type": task.task_type, "status": task.status}

@app.get("/api/v1/tasks")
def list_tasks(db: Session = Depends(get_db)):
    rows = db.query(Task).order_by(Task.created_at.desc()).all()
    return [{"id": str(t.id), "name": t.name, "task_type": t.task_type, "status": t.status} for t in rows]

@app.get("/api/v1/tasks/{task_id}")
def get_task(task_id: str, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if not task: raise HTTPException(404, "task not found")
    return {"id": str(task.id), "name": task.name, "description": task.description,
            "task_type": task.task_type, "status": task.status}

@app.post("/api/v1/tasks/{task_id}/execute", status_code=202)
def run_task(task_id: str, body: ExecuteRequest, db: Session = Depends(get_db)):
    try:
        execution = execute_task(db, task_id, body.input_payload, body.asset_snapshot)
        return {"execution_id": str(execution.id), "status": execution.status,
                "output": execution.output_payload}
    except ValueError as e:
        raise HTTPException(404, str(e))

@app.get("/api/v1/executions/{execution_id}")
def get_execution(execution_id: str, db: Session = Depends(get_db)):
    execution = db.get(Execution, uuid.UUID(str(execution_id)))
    if not execution: raise HTTPException(404, "execution not found")
    return {"id": str(execution.id), "task_id": str(execution.task_id),
            "status": execution.status, "output": execution.output_payload,
            "asset_snapshot": execution.asset_snapshot}

@app.post("/api/v1/experiments", status_code=201)
def new_experiment(body: ExperimentCreate, db: Session = Depends(get_db)):
    try:
        exp = create_experiment(db, body.model_dump())
        return {"id": str(exp.id), "status": exp.status}
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/api/v1/experiments/{experiment_id}/candidates", status_code=201)
def new_candidate(experiment_id: str, body: CandidateCreate, db: Session = Depends(get_db)):
    try:
        c = create_candidate(db, experiment_id, body.model_dump())
        return {"id": str(c.id), "status": c.status, "evaluation": c.evaluation}
    except ValueError as e:
        raise HTTPException(400, str(e))

@app.get("/api/v1/approvals/pending")
def pending_approvals(db: Session = Depends(get_db)):
    rows = db.query(Candidate).filter(Candidate.status == "pending_approval").all()
    return [{"candidate_id": str(c.id), "experiment_id": str(c.experiment_id),
             "change_summary": c.change_summary, "evaluation": c.evaluation} for c in rows]

@app.post("/api/v1/candidates/{candidate_id}/approval")
def approve_candidate(candidate_id: str, body: ApprovalRequest, db: Session = Depends(get_db)):
    try:
        c = decide_candidate(db, candidate_id, body.model_dump())
        return {"candidate_id": str(c.id), "status": c.status}
    except ValueError as e:
        raise HTTPException(400, str(e))

@app.post("/api/v1/candidates/{candidate_id}/promote")
def promote_candidate(candidate_id: str, db: Session = Depends(get_db)):
    c = db.get(Candidate, uuid.UUID(str(candidate_id)))
    if not c: raise HTTPException(404, "candidate not found")
    if c.status != "approved":
        raise HTTPException(409, "candidate must be explicitly approved before promotion")
    c.status = "promoted"
    db.commit()
    return {"candidate_id": str(c.id), "status": c.status}
