# Design Decisions

1. Database-backed queueing with PostgreSQL `SKIP LOCKED`
   - This keeps the platform operationally simple while supporting safe, concurrent job claiming across multiple workers.

2. SQLModel + FastAPI
   - The backend uses SQLModel for database models and FastAPI for validation, auth, and OpenAPI-based docs.

3. Queue-level controls and lifecycle visibility
   - Pause/resume, priority, concurrency, queue health, job logs, and retry endpoints are included to make the platform production-inspired rather than purely demo-only.

4. Retry strategy support
   - Fixed, linear, and exponential backoff are implemented via a dedicated retry policy and handled by the worker.

5. Dashboard-first observability
   - The frontend is intentionally lightweight and focuses on queue health, recent jobs, and aggregate metrics rather than overbuilding unrelated features.
