from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from typing import List
import uuid

from app.database import get_session
from app.models import Project, User
from app.schemas import ProjectCreate, ProjectResponse
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/projects", tags=["projects"])

@router.post("/", response_model=ProjectResponse)
async def create_project(
    project_in: ProjectCreate, 
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    project = Project(name=project_in.name, owner_id=current_user.id)
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project

@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    statement = select(Project).where(Project.owner_id == current_user.id)
    result = await session.execute(statement)
    return result.scalars().all()
