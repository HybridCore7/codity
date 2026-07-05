from typing import Optional, List, Dict, Any
from sqlmodel import SQLModel, Field, Relationship, Column, JSON
from datetime import datetime, timezone
from enum import Enum
import uuid


class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"


class JobStatus(str, Enum):
    QUEUED = "queued"
    SCHEDULED = "scheduled"
    CLAIMED = "claimed"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    DLQ = "dlq"


class RetryType(str, Enum):
    FIXED = "fixed"
    LINEAR = "linear"
    EXPONENTIAL = "exponential"


class User(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    email: str = Field(unique=True, index=True)
    password_hash: str
    role: UserRole = Field(default=UserRole.USER)

    projects: List["Project"] = Relationship(back_populates="owner")


class Project(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(index=True)
    owner_id: uuid.UUID = Field(foreign_key="user.id")

    owner: User = Relationship(back_populates="projects")
    queues: List["Queue"] = Relationship(back_populates="project")


class Queue(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)
    name: str = Field(index=True)
    priority: int = Field(default=0)
    concurrency_limit: int = Field(default=10)
    is_paused: bool = Field(default=False)
    description: Optional[str] = Field(default=None)
    retry_policy_id: Optional[uuid.UUID] = Field(default=None, foreign_key="retrypolicy.id", index=True)

    project: Project = Relationship(back_populates="queues")
    jobs: List["Job"] = Relationship(back_populates="queue")
    retry_policy: Optional["RetryPolicy"] = Relationship()


class RetryPolicy(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    type: RetryType = Field(default=RetryType.FIXED)
    max_retries: int = Field(default=3)
    delay_ms: int = Field(default=5000)


class Job(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    queue_id: uuid.UUID = Field(foreign_key="queue.id", index=True)
    status: JobStatus = Field(default=JobStatus.QUEUED, index=True)
    payload: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    run_at: Optional[datetime] = Field(default=None, index=True)
    cron_expression: Optional[str] = Field(default=None)
    retry_policy_id: Optional[uuid.UUID] = Field(default=None, foreign_key="retrypolicy.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    attempt_count: int = Field(default=0)
    schedule_type: str = Field(default="immediate")
    is_batch: bool = Field(default=False)
    batch_size: Optional[int] = Field(default=None)

    queue: Queue = Relationship(back_populates="jobs")
    retry_policy: Optional[RetryPolicy] = Relationship()
    executions: List["JobExecution"] = Relationship(back_populates="job")
    logs: List["JobLog"] = Relationship(back_populates="job")


class Worker(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(unique=True, index=True)
    last_heartbeat: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = Field(default=True, index=True)

    executions: List["JobExecution"] = Relationship(back_populates="worker")
    heartbeats: List["WorkerHeartbeat"] = Relationship(back_populates="worker")


class JobExecution(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    job_id: uuid.UUID = Field(foreign_key="job.id", index=True)
    worker_id: uuid.UUID = Field(foreign_key="worker.id", index=True)
    status: JobStatus = Field(index=True)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = Field(default=None)
    error_message: Optional[str] = Field(default=None)
    log_output: Optional[str] = Field(default=None)

    job: Job = Relationship(back_populates="executions")
    worker: Worker = Relationship(back_populates="executions")


class JobLog(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    job_id: uuid.UUID = Field(foreign_key="job.id", index=True)
    level: str = Field(default="info")
    message: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    job: Job = Relationship(back_populates="logs")


class WorkerHeartbeat(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    worker_id: uuid.UUID = Field(foreign_key="worker.id", index=True)
    status: str = Field(default="alive")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    worker: Worker = Relationship(back_populates="heartbeats")
