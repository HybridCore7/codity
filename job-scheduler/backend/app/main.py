from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, projects, queues, jobs, workers
from app.database import create_db_and_tables

app = FastAPI(
    title="Distributed Job Scheduler API",
    description="API for managing projects, queues, and background jobs.",
    version="1.0.0",
)

# CORS setup for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"], # Specific origins for credentials
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(queues.router)
app.include_router(jobs.router)
app.include_router(workers.router)

@app.on_event("startup")
def on_startup():
    # Only for initial demo; in real production, rely strictly on Alembic migrations
    create_db_and_tables()

@app.get("/")
def root():
    return {"message": "Job Scheduler API is running"}
