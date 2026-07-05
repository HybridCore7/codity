# JobFlow: Distributed Background Job Scheduler

![JobFlow Dashboard](docs/assets/dashboard.png)

JobFlow is a production-inspired, distributed background job scheduling platform built with a Python (FastAPI) backend and a Next.js frontend. It is designed to reliably orchestrate complex tasks, monitor queues in real-time, and scale distributed workers with unprecedented simplicity and reliability.

## 🚀 Key Features

- **Distributed Concurrency**: Utilizes PostgreSQL's `SELECT ... FOR UPDATE SKIP LOCKED` to allow hundreds of stateless workers to poll the database concurrently without race conditions or deadlocks.
- **Robust Queue Management**: Support for priority queues, concurrency limits per-queue, and queue pause/resume operations.
- **Resilient Execution**: Built-in Dead Letter Queue (DLQ) support, automatic retries with exponential backoff, and comprehensive job lifecycle management.
- **Real-time Premium Dashboard**: A stunning dark-mode Next.js frontend with live-sync data polling, dynamic glassmorphism panels, interactive job deployment forms, and worker monitoring.
- **Secure Authentication**: JWT-based authentication (python-jose) for securing API endpoints and isolating user workspaces.
- **Production-Ready Worker**: Async Python worker with heartbeat tracking, job logging, status updates, and graceful error handling.
- **Comprehensive Monitoring**: System metrics, queue health statistics, worker status tracking, and execution logs.

---

## 🏗️ Architecture

The backend is built around a robust concurrency model using PostgreSQL row-level locks. When multiple workers attempt to claim jobs simultaneously, they use `SKIP LOCKED` to instantly bypass any rows currently locked by other workers, eliminating contention and wait times.

### System Design

```
┌─────────────────────────────────────────────────────────────────────┐
│                        JobFlow Platform                             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────┐      ┌──────────────────┐                   │
│  │  Next.js         │      │  FastAPI         │                   │
│  │  Dashboard       │◄────►│  Backend Server  │                   │
│  │                  │      │                  │                   │
│  │ • Real-time      │      │ • Auth (JWT)     │                   │
│  │   monitoring     │      │ • Project Mgmt   │                   │
│  │ • Job Deploy     │      │ • Queue Mgmt     │                   │
│  │ • Worker Nodes   │      │ • Job Lifecycle  │                   │
│  │ • Queue Health   │      │ • Metrics        │                   │
│  └──────────────────┘      └────────┬─────────┘                   │
│                                     │                             │
│                           ┌─────────▼──────────┐                 │
│                           │   PostgreSQL DB    │                 │
│                           │                    │                 │
│                           │ • Users            │                 │
│                           │ • Projects         │                 │
│                           │ • Queues           │                 │
│                           │ • Jobs             │                 │
│                           │ • Workers          │                 │
│                           │ • Job Logs         │                 │
│                           │ • Heartbeats       │                 │
│                           └────────┬───────────┘                 │
│                                    │                             │
│           ┌────────────────────────┼────────────────────────┐    │
│           │                        │                        │    │
│    ┌──────▼──────┐         ┌──────▼──────┐         ┌──────▼──────┐
│    │  Worker #1  │         │  Worker #2  │         │  Worker #N  │
│    │             │         │             │         │             │
│    │ • Poll Jobs │         │ • Poll Jobs │         │ • Poll Jobs │
│    │ • Execute   │         │ • Execute   │         │ • Execute   │
│    │ • Heartbeat │         │ • Heartbeat │         │ • Heartbeat │
│    │ • Retry     │         │ • Retry     │         │ • Retry     │
│    └─────────────┘         └─────────────┘         └─────────────┘
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Job Lifecycle

```
QUEUED ──────┐
             │
        [Worker Claims]
             │
             ▼
        RUNNING ──┐
             │   │
          Success Failure
             │   │
        ┌────┘   └──────────┐
        │                   │
        ▼                   ▼
    COMPLETED          FAILED ──┐
                        │       │
                   [Retry Policy]
                        │       │
                    ┌───┘       │
                    │           │
                    ▼      [Max Retries Exceeded]
                QUEUED           │
                                 ▼
                                DLQ
```

---

## 🛠️ Quick Start

### Prerequisites
- Python 3.8+
- Node.js 18+
- PostgreSQL 12+ (or use Supabase)

### 1. Clone & Setup Backend

```bash
cd backend
python -m venv venv

# On Windows:
.\venv\Scripts\Activate.ps1

# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Database

Update `backend/app/database.py` with your PostgreSQL connection string:

```python
DATABASE_URL = "postgresql+asyncpg://user:password@localhost:5432/jobflow"
```

### 3. Start the Backend API

```bash
cd backend
uvicorn app.main:app --reload
```

The API will be available at [http://localhost:8000](http://localhost:8000)

### 4. Start the Frontend Dashboard

Open a new terminal:

```bash
cd frontend
npm install
npm run dev
```

The dashboard will be available at [http://localhost:3000](http://localhost:3000)

### 5. Create Demo User & Start Processing

In your browser at [http://localhost:3000](http://localhost:3000):
1. Sign up with any email and password
2. A demo project and queue will be created automatically
3. Click **"Deploy Job"** to submit a background task
4. Watch it appear in the "Queue Health" and "Execution Log"

To actually process jobs, you can start a worker. JobFlow supports two types of workers:

**1. Internal Database Worker** (Connects directly to PostgreSQL):
Open a new terminal and run:

```bash
cd backend
python -m app.worker
```

**2. External API Worker** (Connects via HTTP API, simulating remote edge workers):
Open a new terminal and run the external worker script:

```bash
# Provide the email and password you used to sign up
python run_worker.py --email test@example.com --password mysecurepassword
```

**Pro tip**: Open multiple terminals and run workers in each to simulate a distributed cluster!

---

## 📁 Project Structure

```
job-scheduler/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, router registration
│   │   ├── models.py            # SQLModel database schema
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── database.py          # Async session, connection config
│   │   ├── dependencies.py      # Auth dependencies
│   │   ├── worker.py            # Async worker polling logic
│   │   ├── auth.py              # Authentication utilities
│   │   └── routers/
│   │       ├── auth.py          # Auth endpoints
│   │       ├── projects.py      # Project CRUD
│   │       ├── queues.py        # Queue CRUD & health
│   │       ├── jobs.py          # Job CRUD & logs
│   │       └── workers.py       # Worker & metrics endpoints
│   ├── migrations/              # Alembic database migrations
│   ├── tests/                   # pytest test suite
│   ├── requirements.txt         # Python dependencies
│   └── alembic.ini             # Alembic configuration
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx       # Root layout
│   │   │   ├── page.tsx         # Dashboard page
│   │   │   ├── globals.css      # Global styles & themes
│   │   │   ├── login.tsx        # Login page
│   │   │   └── register.tsx     # Registration page
│   │   ├── components/
│   │   │   └── Dashboard.tsx    # Main dashboard component
│   │   └── lib/
│   │       └── auth.ts          # Auth utilities
│   ├── public/                  # Static assets
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.ts
│   └── tailwind.config.js
│
├── docs/
│   ├── api_docs.md              # API endpoint reference
│   ├── architecture.md          # Detailed architecture
│   ├── design_decisions.md      # Design rationale
│   ├── er_diagram.md            # Database schema diagram
│   └── assets/                  # Documentation images
│
├── docker-compose.yml           # Docker orchestration (optional)
└── README.md                    # This file
```

---

## 🔌 API Endpoints

### Authentication
- `POST /api/auth/register` - Register a new user
- `POST /api/auth/login` - Login and get JWT token

### Projects
- `GET /api/projects/` - List user's projects
- `POST /api/projects/` - Create a new project

### Queues
- `GET /api/projects/{project_id}/queues/` - List queues in project
- `POST /api/projects/{project_id}/queues/` - Create a new queue
- `POST /api/projects/{project_id}/queues/{queue_id}/pause` - Pause queue
- `POST /api/projects/{project_id}/queues/{queue_id}/resume` - Resume queue
- `GET /api/projects/{project_id}/queues/{queue_id}/health` - Get queue health stats

### Jobs
- `GET /api/queues/{queue_id}/jobs/` - List jobs in queue
- `POST /api/queues/{queue_id}/jobs/` - Deploy a new job
- `GET /api/queues/{queue_id}/jobs/{job_id}/logs` - Get job execution logs
- `POST /api/queues/{queue_id}/jobs/{job_id}/retry` - Retry a failed job

### Monitoring
- `GET /api/workers` - List active workers
- `GET /api/metrics` - Get platform metrics

---

## 💾 Database Schema

The platform uses SQLModel with PostgreSQL. Key tables:

- **users** - User accounts with hashed passwords
- **projects** - User projects (logical grouping)
- **queues** - Job queues with priority and concurrency limits
- **jobs** - Background job tasks with status tracking
- **job_executions** - Individual job execution attempts
- **job_logs** - Detailed logs for each job execution
- **workers** - Worker node registration and status
- **worker_heartbeats** - Heartbeat pings from workers
- **retry_policies** - Retry configuration per queue

See [docs/er_diagram.md](docs/er_diagram.md) for the full schema.

---

## 🧪 Testing

Run the test suite:

```bash
cd backend
pytest tests/ -v
```

Tests cover:
- API smoke tests
- Worker backoff logic
- Database operations
- Authentication

---

## 💻 Tech Stack

### Frontend
- **Framework**: Next.js 16 (with Turbopack)
- **Language**: TypeScript 5
- **UI**: React 19 + Tailwind CSS 4
- **Icons**: Lucide React
- **Styling**: Glassmorphism, dark mode, custom animations
- **HTTP Client**: Native Fetch API

### Backend
- **Framework**: FastAPI
- **Language**: Python 3.8+
- **ORM**: SQLModel (SQLAlchemy + Pydantic)
- **Database**: PostgreSQL + asyncpg
- **Auth**: JWT (python-jose) + bcrypt
- **Migrations**: Alembic
- **Async**: asyncio, async/await

### Infrastructure (Optional)
- **Docker**: docker-compose.yml for containerized deployment
- **Database**: Supabase PostgreSQL (or self-hosted PostgreSQL)

---

## 📊 Dashboard Features

The JobFlow dashboard provides:

### Real-Time Monitoring
- **Active Workers** - Live count of connected worker nodes
- **Queued Jobs** - Number of jobs waiting to be processed
- **Completed** - Total jobs successfully processed
- **Failed** - Jobs that encountered errors

### Queue Health
- Visual health cards for each queue
- Queue status (Active/Paused)
- Per-queue job counts (Queued, Running, Completed, Failed)
- Priority and concurrency configuration

### Worker Cluster
- List of active worker nodes
- Last heartbeat timestamp
- Online/Offline status

### Execution Log
- Recent jobs with ID, queue, status, and timestamp
- Real-time status updates (runs every 2.5 seconds)
- Color-coded status badges

### Job Deployment
- Professional form-based job submission
- Select target queue
- Specify job name for tracking
- Choose task type (video processing, transcoding, email, etc.)
- Configure job parameters (file IDs, priority levels)

---

## 🚀 Deployment

### Docker Deployment

Build and run with Docker Compose:

```bash
docker-compose up -d
```

This starts:
- PostgreSQL database (available on localhost:5432)

Note: You will still need to run the backend (`uvicorn app.main:app --reload`) and frontend (`npm run dev`) manually.

### Production Checklist
- [ ] Set strong `SECRET_KEY` in backend
- [ ] Configure `DATABASE_URL` for production PostgreSQL
- [ ] Set `NEXT_PUBLIC_API_URL` to backend hostname
- [ ] Enable HTTPS on frontend and backend
- [ ] Configure CORS properly for your domain
- [ ] Set up monitoring and logging
- [ ] Configure database backups
- [ ] Run database migrations before deploying

---

## 🤝 Contributing

To contribute to JobFlow:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🎯 Roadmap

Future enhancements:
- [ ] WebSocket live updates (replace polling)
- [ ] Role-based access control (RBAC)
- [ ] Rate limiting per user/queue
- [ ] Workflow dependencies (job DAGs)
- [ ] AI-powered failure summaries
- [ ] Advanced charting & analytics
- [ ] Scheduled jobs (cron)
- [ ] Job templates and batch operations
- [ ] Kubernetes deployment manifests

---

## 📞 Support

For issues, questions, or feature requests, please open a GitHub issue or reach out to the maintainers.

---

**JobFlow** - Making distributed job scheduling simple, reliable, and beautiful.

