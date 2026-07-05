import os
from sqlmodel import SQLModel, create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://jobuser:jobpassword@localhost:5432/job_scheduler")
ASYNC_DATABASE_URL = os.getenv("ASYNC_DATABASE_URL", "postgresql+asyncpg://jobuser:jobpassword@localhost:5432/job_scheduler")

# Synchronous engine (mainly for migrations or simple setup)
engine = create_engine(DATABASE_URL, echo=False)

# Asynchronous engine for FastAPI dependency and Worker polling
async_engine = create_async_engine(ASYNC_DATABASE_URL, echo=False)

async def get_session():
    async_session = sessionmaker(
        async_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session


def create_db_and_tables():
    from app.models import User, Project, Queue, RetryPolicy, Job, JobExecution, Worker, JobLog, WorkerHeartbeat
    SQLModel.metadata.create_all(engine)
