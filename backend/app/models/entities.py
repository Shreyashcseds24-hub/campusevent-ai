import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Integer, Float, Boolean, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.session import Base


def utcnow():
    return datetime.now(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class EventRequest(Base):
    __tablename__ = "event_requests"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("evt"))
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    event_date: Mapped[str] = mapped_column(String(50), default="")
    start_time: Mapped[str] = mapped_column(String(20), default="")
    end_time: Mapped[str] = mapped_column(String(20), default="")
    expected_participants: Mapped[int] = mapped_column(Integer, default=0)
    preferred_venue: Mapped[str] = mapped_column(String(200), default="")
    budget_limit: Mapped[float] = mapped_column(Float, default=0.0)
    additional_requirements: Mapped[str] = mapped_column(Text, default="")
    requester_name: Mapped[str] = mapped_column(String(120), default="")
    requester_email: Mapped[str] = mapped_column(String(200), default="")
    status: Mapped[str] = mapped_column(String(40), default="draft")  # draft,pending_review,needs_revision,approved,rejected
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    proposals: Mapped[list["Proposal"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    workflow_runs: Mapped[list["WorkflowRun"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    approvals: Mapped[list["ApprovalDecision"]] = relationship(back_populates="event", cascade="all, delete-orphan")


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("prp"))
    event_id: Mapped[str] = mapped_column(ForeignKey("event_requests.id"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(40), default="generated")
    proposal_data: Mapped[dict] = mapped_column(JSON, default=dict)
    budget_review: Mapped[dict] = mapped_column(JSON, default=dict)
    policy_review: Mapped[dict] = mapped_column(JSON, default=dict)
    conflicts: Mapped[list] = mapped_column(JSON, default=list)
    evidence: Mapped[list] = mapped_column(JSON, default=list)
    revision_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    event: Mapped["EventRequest"] = relationship(back_populates="proposals")


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("wfr"))
    event_id: Mapped[str] = mapped_column(ForeignKey("event_requests.id"), index=True)
    status: Mapped[str] = mapped_column(String(40), default="running")  # running,awaiting_approval,completed,failed
    current_step: Mapped[str] = mapped_column(String(80), default="started")
    iteration: Mapped[int] = mapped_column(Integer, default=0)
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    logs: Mapped[list] = mapped_column(JSON, default=list)
    error: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    event: Mapped["EventRequest"] = relationship(back_populates="workflow_runs")


class ApprovalDecision(Base):
    __tablename__ = "approval_decisions"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("apr"))
    event_id: Mapped[str] = mapped_column(ForeignKey("event_requests.id"), index=True)
    proposal_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    decision: Mapped[str] = mapped_column(String(30))  # approved,rejected,changes_requested
    actor_name: Mapped[str] = mapped_column(String(120), default="Faculty")
    actor_role: Mapped[str] = mapped_column(String(120), default="Faculty Advisor")
    comments: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    event: Mapped["EventRequest"] = relationship(back_populates="approvals")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("doc"))
    filename: Mapped[str] = mapped_column(String(255))
    doc_type: Mapped[str] = mapped_column(String(80), default="general")  # guideline,venue_rule,cost_catalogue,general
    file_path: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(40), default="uploaded")  # uploaded,indexed,failed
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class N8NLog(Base):
    __tablename__ = "n8n_logs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("n8n"))
    event_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(40))  # success,failed,skipped
    request_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    response_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
