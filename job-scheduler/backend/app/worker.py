import asyncio
import uuid
import socket
import logging
from datetime import datetime, timezone, timedelta
from sqlmodel import select
from sqlalchemy import text
from app.database import async_engine
from app.models import Job, JobStatus, JobExecution, Worker, RetryPolicy, RetryType, JobLog, WorkerHeartbeat
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("worker")

WORKER_NAME = f"worker-{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
POLL_INTERVAL = 2


def calculate_next_run(retry_policy: RetryPolicy, attempt_count: int) -> datetime:
    base_delay = retry_policy.delay_ms / 1000.0
    if retry_policy.type == RetryType.FIXED:
        delay = base_delay
    elif retry_policy.type == RetryType.LINEAR:
        delay = base_delay * attempt_count
    elif retry_policy.type == RetryType.EXPONENTIAL:
        delay = base_delay * (2 ** (attempt_count - 1))
    else:
        delay = base_delay
    return datetime.now(timezone.utc) + timedelta(seconds=delay)


async def add_log(session: AsyncSession, job: Job, message: str, level: str = "info") -> None:
    session.add(JobLog(job_id=job.id, message=message, level=level))


async def execute_job(session: AsyncSession, job: Job, worker_id: uuid.UUID):
    execution = JobExecution(job_id=job.id, worker_id=worker_id, status=JobStatus.RUNNING, started_at=datetime.now(timezone.utc))
    session.add(execution)
    await session.commit()
    await add_log(session, job, f"Executing job {job.id} from queue {job.queue_id}")

    logger.info(f"Executing job {job.id} from queue {job.queue_id}")

    try:
        await asyncio.sleep(0.1)
        if job.payload and job.payload.get("fail_on_purpose"):
            raise Exception("Intentional failure for testing")

        job.status = JobStatus.COMPLETED
        execution.status = JobStatus.COMPLETED
        execution.completed_at = datetime.now(timezone.utc)
        execution.log_output = "Job executed successfully"
        await add_log(session, job, "Job completed successfully")
        logger.info(f"Job {job.id} completed")
    except Exception as e:
        logger.error(f"Job {job.id} failed: {e}")
        execution.status = JobStatus.FAILED
        execution.completed_at = datetime.now(timezone.utc)
        execution.error_message = str(e)
        await add_log(session, job, f"Job failed: {e}", level="error")

        job.attempt_count += 1

        if job.retry_policy_id:
            rp_statement = select(RetryPolicy).where(RetryPolicy.id == job.retry_policy_id)
            rp_result = await session.execute(rp_statement)
            retry_policy = rp_result.scalar_one_or_none()
        else:
            retry_policy = RetryPolicy(max_retries=3, delay_ms=5000, type=RetryType.FIXED)

        if job.attempt_count <= retry_policy.max_retries:
            job.status = JobStatus.SCHEDULED
            job.run_at = calculate_next_run(retry_policy, job.attempt_count)
            await add_log(session, job, f"Scheduled retry attempt {job.attempt_count} for {job.run_at}")
            logger.info(f"Job {job.id} scheduled for retry at {job.run_at}")
        else:
            job.status = JobStatus.DLQ
            await add_log(session, job, "Job moved to DLQ after exceeding retry policy", level="error")
            logger.info(f"Job {job.id} moved to DLQ after {job.attempt_count} attempts")

    job.updated_at = datetime.now(timezone.utc)
    session.add(job)
    session.add(execution)
    await session.commit()


async def poll_for_jobs(session: AsyncSession, worker_id: uuid.UUID):
    now = datetime.now(timezone.utc)

    query = text("""
        UPDATE job
        SET status = 'claimed', updated_at = :now
        WHERE id = (
            SELECT id FROM job
            WHERE (status = 'queued' OR (status = 'scheduled' AND run_at <= :now))
            ORDER BY created_at ASC
            FOR UPDATE SKIP LOCKED
            LIMIT 1
        )
        RETURNING *;
    """)

    result = await session.execute(query, {"now": now})
    row = result.fetchone()

    if row:
        job = Job(**row._mapping)
        await execute_job(session, job, worker_id)
        return True
    return False


async def main():
    async_session = sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        worker = Worker(name=WORKER_NAME, is_active=True)
        session.add(worker)
        await session.commit()
        await session.refresh(worker)
        logger.info(f"Worker {worker.name} (ID: {worker.id}) started")

        try:
            while True:
                worker.last_heartbeat = datetime.now(timezone.utc)
                session.add(worker)
                session.add(WorkerHeartbeat(worker_id=worker.id, status="alive"))
                await session.commit()

                job_processed = await poll_for_jobs(session, worker.id)
                if not job_processed:
                    await asyncio.sleep(POLL_INTERVAL)
        except asyncio.CancelledError:
            pass
        finally:
            worker.is_active = False
            session.add(worker)
            await session.commit()
            logger.info(f"Worker {worker.name} shut down")


if __name__ == "__main__":
    asyncio.run(main())
