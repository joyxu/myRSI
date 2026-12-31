from pydantic import BaseModel, Field
from typing import Any

class TaskCreate(BaseModel):
    name: str
    description: str | None = None
    task_type: str = "general"

class TaskOut(BaseModel):
    id: str
    name: str
    description: str | None
    task_type: str
    status: str

class ExecuteRequest(BaseModel):
    input_payload: dict[str, Any] = Field(default_factory=dict)
    asset_snapshot: dict[str, Any] = Field(default_factory=dict)

class ExperimentCreate(BaseModel):
    task_id: str
    baseline_execution_id: str | None = None
    hypothesis: str
    optimization_scope: list[str] = ["skill"]

class CandidateCreate(BaseModel):
    candidate_type: str
    change_summary: str

class ApprovalRequest(BaseModel):
    reviewer: str
    decision: str
    comment: str | None = None
