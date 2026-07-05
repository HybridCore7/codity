from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List, Optional
import uuid

from app.database import get_session
from app.models import Job, Queue, Project, User, JobStatus, JobLog
from app.schemas import JobCreate, JobResponse, JobLogResponse
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/queues/{queue_id}/jobs", tags=["jobs"])


async def verify_queue_access(queue_id: uuid.UUID, current_user: User, session: AsyncSession):
    statement = select(Queue).where(Queue.id == queue_id)
    result = await session.execute(statement)
    queue = result.scalar_one_or_none()
    if not queue:
        raise HTTPException(status_code=404, detail="Queue not found")

    statement_proj = select(Project).where(Project.id == queue.project_id, Project.owner_id == current_user.id)
    result_proj = await session.execute(statement_proj)
    project = result_proj.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=403, detail="Not authorized to access this queue")
    return queue


@router.post("/", response_model=JobResponse)
async def create_job(
    queue_id: uuid.UUID,
    job_in: JobCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_queue_access(queue_id, current_user, session)

    status = JobStatus.QUEUED
    if job_in.run_at or job_in.cron_expression:
        status = JobStatus.SCHEDULED

    job = Job(
        queue_id=queue_id,
        status=status,
        payload=job_in.payload,
        run_at=job_in.run_at,
        cron_expression=job_in.cron_expression,
        schedule_type=job_in.schedule_type,
        is_batch=job_in.is_batch,
        batch_size=job_in.batch_size,
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


@router.get("/", response_model=List[JobResponse])
async def list_jobs(
    queue_id: uuid.UUID,
    limit: int = 100,
    offset: int = 0,
    status: Optional[JobStatus] = Query(default=None),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_queue_access(queue_id, current_user, session)
    statement = select(Job).where(Job.queue_id == queue_id)
    if status is not None:
        statement = statement.where(Job.status == status)
    statement = statement.order_by(Job.created_at.desc()).offset(offset).limit(limit)
    result = await session.execute(statement)
    return result.scalars().all()


@router.get("/{job_id}/logs", response_model=List[JobLogResponse])
async def list_job_logs(
    queue_id: uuid.UUID,
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_queue_access(queue_id, current_user, session)
    statement = select(JobLog).where(JobLog.job_id == job_id)
    result = await session.execute(statement)
    return result.scalars().all()


@router.post("/{job_id}/retry", response_model=JobResponse)
async def retry_job(
    queue_id: uuid.UUID,
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_queue_access(queue_id, current_user, session)
    statement = select(Job).where(Job.id == job_id, Job.queue_id == queue_id)
    result = await session.execute(statement)
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = JobStatus.QUEUED
    job.attempt_count = 0
    job.run_at = None
    job.updated_at = job.created_at
    await session.commit()
    await session.refresh(job)
    return job

@router.post("/claim", response_model=Optional[JobResponse])
async def claim_job(
    queue_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_queue_access(queue_id, current_user, session)
    
    # Core concurrency architecture: SKIP LOCKED
    statement = (
        select(Job)
        .where(Job.queue_id == queue_id, Job.status == JobStatus.QUEUED)
        .order_by(Job.created_at.asc())
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    
    result = await session.execute(statement)
    job = result.scalar_one_or_none()
    
    if not job:
        return None
        
    job.status = JobStatus.RUNNING
    job.attempt_count += 1
    await session.commit()
    await session.refresh(job)
    
    return job

from pydantic import BaseModel
class StatusUpdate(BaseModel):
    status: JobStatus

@router.put("/{job_id}/status", response_model=JobResponse)
async def update_job_status(
    queue_id: uuid.UUID,
    job_id: uuid.UUID,
    status_update: StatusUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_queue_access(queue_id, current_user, session)
    
    statement = select(Job).where(Job.id == job_id, Job.queue_id == queue_id)
    result = await session.execute(statement)
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    job.status = status_update.status
    await session.commit()
    await session.refresh(job)
    return job
