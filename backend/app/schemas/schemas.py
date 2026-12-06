from datetime import datetime
from typing import Any, Optional, Literal
from pydantic import BaseModel, Field, ConfigDict


class EventCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    category: str = Field(default="General")
    description: str = ""
    event_date: str = ""
    start_time: str = ""
    end_time: str = ""
    expected_participants: int = Field(default=0, ge=0)
    preferred_venue: str = ""
    budget_limit: float = Field(default=0, ge=0)
    additional_requirements: str = ""
    requester_name: str = ""
    requester_email: str = ""


class EventUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    event_date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    expected_participants: Optional[int] = Field(default=None, ge=0)
    preferred_venue: Optional[str] = None
    budget_limit: Optional[float] = Field(default=None, ge=0)
    additional_requirements: Optional[str] = None
    status: Optional[str] = None


class ApprovalRequest(BaseModel):
    actor_name: str = "Faculty Advisor"
    actor_role: str = "Faculty"
    comments: str = ""


class RevisionRequest(BaseModel):
    actor_name: str = "Faculty Advisor"
    comments: str = Field(..., min_length=1)


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)
    doc_type: Optional[str] = None
    min_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class EventOut(BaseModel):
    id: str
    name: str
    category: str
    description: str
    event_date: str
    start_time: str
    end_time: str
    expected_participants: int
    preferred_venue: str
    budget_limit: float
    additional_requirements: str
    requester_name: str
    requester_email: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProposalOut(BaseModel):
    id: str
    event_id: str
    version: int
    status: str
    proposal_data: dict[str, Any]
    budget_review: dict[str, Any]
    policy_review: dict[str, Any]
    conflicts: list[Any]
    evidence: list[Any]
    revision_notes: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WorkflowOut(BaseModel):
    id: str
    event_id: str
    status: str
    current_step: str
    iteration: int
    state: dict[str, Any]
    logs: list[Any]
    error: str
    started_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ApprovalOut(BaseModel):
    id: str
    event_id: str
    proposal_id: Optional[str]
    decision: str
    actor_name: str
    actor_role: str
    comments: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentOut(BaseModel):
    id: str
    filename: str
    doc_type: str
    file_path: str
    status: str
    chunk_count: int
    metadata_json: dict[str, Any]
    error: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
