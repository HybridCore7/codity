# JobFlow API Documentation

The JobFlow API is a RESTful service built with FastAPI. The implementation now covers authentication, projects, queue management, job submission, retries, and queue health endpoints.

### Authentication
- `POST /api/auth/register`: Register a new user account.
- `POST /api/auth/login`: Authenticate and receive a JWT access token.

### Projects
- `POST /api/projects/`: Create a new project workspace.
- `GET /api/projects/`: List projects owned by the authenticated user.

### Queues
- `POST /api/projects/{project_id}/queues/`: Create a queue with priority, concurrency, pause state, and description.
- `GET /api/projects/{project_id}/queues/`: List queues for a project.
- `POST /api/projects/{project_id}/queues/{queue_id}/pause`: Pause a queue.
- `POST /api/projects/{project_id}/queues/{queue_id}/resume`: Resume a queue.
- `GET /api/projects/{project_id}/queues/{queue_id}/health`: Fetch queue health statistics.

### Jobs
- `POST /api/queues/{queue_id}/jobs/`: Submit an immediate, delayed, or scheduled job.
- `GET /api/queues/{queue_id}/jobs/`: List jobs in a queue with pagination and optional status filtering.
- `GET /api/queues/{queue_id}/jobs/{job_id}/logs`: Retrieve execution logs for a job.
- `POST /api/queues/{queue_id}/jobs/{job_id}/retry`: Requeue a failed job for retry.

> For full interactive docs, run the backend and open http://localhost:8000/docs.
