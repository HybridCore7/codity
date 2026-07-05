from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import uuid
from datetime import datetime
from app.models import JobStatus, RetryType


class UserCreate(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str


class ProjectCreate(BaseModel):
    name: str


class ProjectResponse(BaseModel):
    id: uuid.UUID
    name: str
    owner_id: uuid.UUID


class RetryPolicyCreate(BaseModel):
    type: RetryType = RetryType.FIXED
    max_retries: int = Field(default=3, ge=0)
    delay_ms: int = Field(default=5000, ge=0)


class RetryPolicyResponse(BaseModel):
    id: uuid.UUID
    type: RetryType
    max_retries: int
    delay_ms: int


class QueueCreate(BaseModel):
    name: str
    priority: int = 0
    concurrency_limit: int = 10
    is_paused: bool = False
    description: Optional[str] = None


class QueueResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    priority: int
    concurrency_limit: int
    is_paused: bool
    description: Optional[str]


class JobCreate(BaseModel):
    payload: Dict[str, Any]
    run_at: Optional[datetime] = None
    cron_expression: Optional[str] = None
    schedule_type: str = "immediate"
    is_batch: bool = False
    batch_size: Optional[int] = None


class JobResponse(BaseModel):
    id: uuid.UUID
    queue_id: uuid.UUID
    status: JobStatus
    payload: Dict[str, Any]
    run_at: Optional[datetime]
    cron_expression: Optional[str]
    attempt_count: int
    created_at: datetime
    updated_at: datetime
    schedule_type: str
    is_batch: bool
    batch_size: Optional[int]


class JobLogResponse(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    level: str
    message: str
    created_at: datetime


class QueueStats(BaseModel):
    queued: int
    running: int
    completed: int
    failed: int
    dlq: int


class QueueHealthResponse(BaseModel):
    queue: QueueResponse
    stats: QueueStats


class WorkerResponse(BaseModel):
    id: uuid.UUID
    name: str
    last_heartbeat: datetime
    is_active: bool


class MetricsResponse(BaseModel):
    projects: int
    queues: int
    active_workers: int
    queued_jobs: int
    running_jobs: int
    completed_jobs: int
    failed_jobs: int
    dlq_jobs: int
