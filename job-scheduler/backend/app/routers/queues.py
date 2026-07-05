from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List
import uuid

from app.database import get_session
from app.models import Queue, Project, User, Job, JobStatus
from app.schemas import QueueCreate, QueueResponse, QueueHealthResponse, QueueStats
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/projects/{project_id}/queues", tags=["queues"])


async def verify_project_ownership(project_id: uuid.UUID, current_user: User, session: AsyncSession):
    statement = select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    result = await session.execute(statement)
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned by user")
    return project


@router.post("/", response_model=QueueResponse)
async def create_queue(
    project_id: uuid.UUID,
    queue_in: QueueCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_project_ownership(project_id, current_user, session)
    queue = Queue(
        project_id=project_id,
        name=queue_in.name,
        priority=queue_in.priority,
        concurrency_limit=queue_in.concurrency_limit,
        is_paused=queue_in.is_paused,
        description=queue_in.description,
    )
    session.add(queue)
    await session.commit()
    await session.refresh(queue)
    return queue


@router.get("/", response_model=List[QueueResponse])
async def list_queues(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_project_ownership(project_id, current_user, session)
    statement = select(Queue).where(Queue.project_id == project_id)
    result = await session.execute(statement)
    return result.scalars().all()


@router.post("/{queue_id}/pause", response_model=QueueResponse)
async def pause_queue(
    project_id: uuid.UUID,
    queue_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_project_ownership(project_id, current_user, session)
    statement = select(Queue).where(Queue.id == queue_id, Queue.project_id == project_id)
    result = await session.execute(statement)
    queue = result.scalar_one_or_none()
    if not queue:
        raise HTTPException(status_code=404, detail="Queue not found")
    queue.is_paused = True
    await session.commit()
    await session.refresh(queue)
    return queue


@router.post("/{queue_id}/resume", response_model=QueueResponse)
async def resume_queue(
    project_id: uuid.UUID,
    queue_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_project_ownership(project_id, current_user, session)
    statement = select(Queue).where(Queue.id == queue_id, Queue.project_id == project_id)
    result = await session.execute(statement)
    queue = result.scalar_one_or_none()
    if not queue:
        raise HTTPException(status_code=404, detail="Queue not found")
    queue.is_paused = False
    await session.commit()
    await session.refresh(queue)
    return queue


@router.get("/{queue_id}/health", response_model=QueueHealthResponse)
async def get_queue_health(
    project_id: uuid.UUID,
    queue_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await verify_project_ownership(project_id, current_user, session)
    statement = select(Queue).where(Queue.id == queue_id, Queue.project_id == project_id)
    result = await session.execute(statement)
    queue = result.scalar_one_or_none()
    if not queue:
        raise HTTPException(status_code=404, detail="Queue not found")

    stats_statement = select(Job.status).where(Job.queue_id == queue_id)
    stats_result = await session.execute(stats_statement)
    statuses = list(stats_result.scalars().all())
    stats = QueueStats(
        queued=sum(1 for status in statuses if status == JobStatus.QUEUED),
        running=sum(1 for status in statuses if status == JobStatus.RUNNING),
        completed=sum(1 for status in statuses if status == JobStatus.COMPLETED),
        failed=sum(1 for status in statuses if status == JobStatus.FAILED),
        dlq=sum(1 for status in statuses if status == JobStatus.DLQ),
    )
    return {"queue": queue, "stats": stats}
