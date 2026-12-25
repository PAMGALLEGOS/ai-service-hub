from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str
    department: str
    country: str


class LoginOut(BaseModel):
    user: UserOut
    access_token: str
    token_type: str = "bearer"


class QueryIn(BaseModel):
    text: str = Field(min_length=3, max_length=2000, examples=["No me llegó el depósito de la quincena"])


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sender: str
    agent_key: str | None
    content: str
    sources: list
    created_at: datetime


class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    event: str
    actor: str
    detail: dict
    created_at: datetime


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    subject: str
    description: str
    agent_key: str | None
    priority: str
    status: str
    resolution: str
    confidence: float
    rule_code: str | None
    sla_hours: int
    classification_ms: int
    first_response_ms: int
    created_at: datetime
    updated_at: datetime
    requester_name: str | None = None


class TicketDetail(TicketOut):
    messages: list[MessageOut]
    history: list[HistoryOut]


class QueryOut(BaseModel):
    ticket: TicketOut
    reply: str
    sources: list
    agent_key: str | None
    status: str
    priority: str
    confidence: float
    rule_code: str | None
    classification_ms: int
    first_response_ms: int


class ReplyIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class DecisionIn(BaseModel):
    approve: bool
    note: str = Field(default="", max_length=500)


class IngestIn(BaseModel):
    doc_id: str = Field(pattern=r"^[A-Za-z0-9_-]{3,60}$")
    title: str = Field(min_length=3, max_length=200)
    agent_key: str = Field(pattern=r"^(payroll|documents|systems|hr_operations|general)$")
    content: str = Field(min_length=20, max_length=20000)


class IngestOut(BaseModel):
    doc_id: str
    chunks: int


class EvalBatchIn(BaseModel):
    run_id: int | None = None
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=25)
    pause_s: float = Field(default=0.0, ge=0, le=6)


class LoadIn(BaseModel):
    users: int
    requests: int
    p95_ms: int
    p50_ms: int
    error_rate: float
    rps: float
    duration_s: int
    notes: str = ""
