# Architecture Diagram

This document describes the high-level architecture of the distributed job scheduling platform.

```mermaid
graph TD
    subgraph Frontend
        Dashboard[Next.js Dashboard UI]
    end

    subgraph Backend APIs
        API[FastAPI Server]
        Auth[Authentication & JWT]
        QueueMgmt[Queue Management]
        JobMgmt[Job Submission & Lifecycle]
        API --> Auth
        API --> QueueMgmt
        API --> JobMgmt
    end

    subgraph Workers
        Worker1[Python Worker 1]
        Worker2[Python Worker 2]
        WorkerN[Python Worker N]
    end

    subgraph Database
        PG[(PostgreSQL)]
    end

    Dashboard -- REST / Metrics --> API
    API --> PG
    Worker1 --> PG
    Worker2 --> PG
    WorkerN --> PG
```

### Components
1. Frontend dashboard for queue health, job inspection, and metrics.
2. FastAPI backend for authentication, queue CRUD, job submission, retries, and logs.
3. Worker processes that poll jobs, claim them atomically with `SKIP LOCKED`, execute them, emit heartbeats, and route failures to DLQ.
4. PostgreSQL as the persistent store for jobs, executions, retries, logs, and worker state.
