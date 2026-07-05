from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from sqlalchemy import func
from typing import List

from app.database import get_session
from app.models import User, Worker, Queue, Project, Job, JobStatus
from app.schemas import WorkerResponse, MetricsResponse
from app.dependencies import get_current_user

router = APIRouter(prefix="/api", tags=["workers"])


@router.get("/workers", response_model=List[WorkerResponse])
async def list_workers(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    statement = select(Worker).order_by(Worker.last_heartbeat.desc())
    result = await session.execute(statement)
    workers = result.scalars().all()
    return [
        WorkerResponse(
            id=worker.id,
            name=worker.name,
            last_heartbeat=worker.last_heartbeat,
            is_active=worker.is_active,
        )
        for worker in workers
    ]


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    projects_count = await session.execute(select(func.count()).select_from(Project))
    queues_count = await session.execute(select(func.count()).select_from(Queue))
    workers_count = await session.execute(select(func.count()).select_from(Worker).where(Worker.is_active.is_(True)))
    queued_jobs = await session.execute(select(func.count()).select_from(Job).where(Job.status == JobStatus.QUEUED))
    running_jobs = await session.execute(select(func.count()).select_from(Job).where(Job.status == JobStatus.RUNNING))
    completed_jobs = await session.execute(select(func.count()).select_from(Job).where(Job.status == JobStatus.COMPLETED))
    failed_jobs = await session.execute(select(func.count()).select_from(Job).where(Job.status == JobStatus.FAILED))
    dlq_jobs = await session.execute(select(func.count()).select_from(Job).where(Job.status == JobStatus.DLQ))

    return MetricsResponse(
        projects=projects_count.scalar_one(),
        queues=queues_count.scalar_one(),
        active_workers=workers_count.scalar_one(),
        queued_jobs=queued_jobs.scalar_one(),
        running_jobs=running_jobs.scalar_one(),
        completed_jobs=completed_jobs.scalar_one(),
        failed_jobs=failed_jobs.scalar_one(),
        dlq_jobs=dlq_jobs.scalar_one(),
    )

from pydantic import BaseModel
import uuid
from datetime import datetime, timezone

class WorkerCreate(BaseModel):
    name: str

@router.post("/workers", response_model=WorkerResponse)
async def register_worker(
    worker_in: WorkerCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    worker = Worker(
        name=worker_in.name,
        last_heartbeat=datetime.now(timezone.utc),
        is_active=True,
    )
    session.add(worker)
    await session.commit()
    await session.refresh(worker)
    return worker

@router.post("/workers/{worker_id}/heartbeat", response_model=WorkerResponse)
async def worker_heartbeat(
    worker_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    statement = select(Worker).where(Worker.id == worker_id)
    result = await session.execute(statement)
    worker = result.scalar_one_or_none()
    
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
        
    worker.last_heartbeat = datetime.now(timezone.utc)
    worker.is_active = True
    await session.commit()
    await session.refresh(worker)
    return worker

@router.delete("/workers/{worker_id}")
async def unregister_worker(
    worker_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    statement = select(Worker).where(Worker.id == worker_id)
    result = await session.execute(statement)
    worker = result.scalar_one_or_none()
    
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
        
    worker.is_active = False
    await session.commit()
    return {"status": "success"}
