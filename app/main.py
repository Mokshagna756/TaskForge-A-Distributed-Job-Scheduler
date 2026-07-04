from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import engine, get_db
from app import models, schemas


models.Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="TaskForge API",
    description="Production-inspired Distributed Job Scheduling Platform",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "application": "TaskForge",
        "description": "Distributed Job Scheduling Platform",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/projects")
def create_project(
    project: schemas.ProjectCreate,
    db: Session = Depends(get_db)
):
    new_project = models.Project(
        name=project.name,
        description=project.description
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    return new_project


@app.get("/projects")
def get_projects(
    db: Session = Depends(get_db)
):
    return db.query(models.Project).all()


@app.post("/queues")
def create_queue(
    queue: schemas.QueueCreate,
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(
        models.Project.id == queue.project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    new_queue = models.Queue(
        name=queue.name,
        priority=queue.priority,
        concurrency_limit=queue.concurrency_limit,
        project_id=queue.project_id
    )

    db.add(new_queue)
    db.commit()
    db.refresh(new_queue)

    return new_queue


@app.get("/queues")
def get_queues(
    db: Session = Depends(get_db)
):
    return db.query(models.Queue).all()


@app.patch("/queues/{queue_id}/pause")
def pause_queue(
    queue_id: int,
    db: Session = Depends(get_db)
):
    queue = db.query(models.Queue).filter(
        models.Queue.id == queue_id
    ).first()

    if not queue:
        raise HTTPException(
            status_code=404,
            detail="Queue not found"
        )

    queue.is_paused = True
    db.commit()

    return {
        "message": "Queue paused successfully"
    }


@app.patch("/queues/{queue_id}/resume")
def resume_queue(
    queue_id: int,
    db: Session = Depends(get_db)
):
    queue = db.query(models.Queue).filter(
        models.Queue.id == queue_id
    ).first()

    if not queue:
        raise HTTPException(
            status_code=404,
            detail="Queue not found"
        )

    queue.is_paused = False
    db.commit()

    return {
        "message": "Queue resumed successfully"
    }


@app.post("/jobs")
def create_job(
    job: schemas.JobCreate,
    db: Session = Depends(get_db)
):
    queue = db.query(models.Queue).filter(
        models.Queue.id == job.queue_id
    ).first()

    if not queue:
        raise HTTPException(
            status_code=404,
            detail="Queue not found"
        )

    status = "QUEUED"

    if job.scheduled_at:
        status = "SCHEDULED"

    new_job = models.Job(
        name=job.name,
        job_type=job.job_type,
        status=status,
        priority=job.priority,
        payload=job.payload,
        queue_id=job.queue_id,
        max_retries=job.max_retries,
        retry_strategy=job.retry_strategy,
        simulate_failure=job.simulate_failure,
        scheduled_at=job.scheduled_at
    )

    db.add(new_job)
    db.commit()
    db.refresh(new_job)

    return new_job


@app.get("/jobs")
def get_jobs(
    status: str = None,
    queue_id: int = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Job)

    if status:
        query = query.filter(
            models.Job.status == status.upper()
        )

    if queue_id:
        query = query.filter(
            models.Job.queue_id == queue_id
        )

    return query.order_by(
        models.Job.priority.desc(),
        models.Job.created_at.asc()
    ).all()


@app.get("/jobs/{job_id}")
def get_job(
    job_id: int,
    db: Session = Depends(get_db)
):
    job = db.query(models.Job).filter(
        models.Job.id == job_id
    ).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return job


@app.get("/dashboard/stats")
def dashboard_stats(
    db: Session = Depends(get_db)
):
    stats = db.query(
        models.Job.status,
        func.count(models.Job.id)
    ).group_by(
        models.Job.status
    ).all()

    job_stats = {
        status: count
        for status, count in stats
    }

    workers = db.query(models.Worker).count()
    queues = db.query(models.Queue).count()

    return {
        "jobs": job_stats,
        "total_workers": workers,
        "total_queues": queues
    }
@app.get("/jobs/{job_id}/executions")
def get_job_executions(
    job_id: int,
    db: Session = Depends(get_db)
):
    job = db.query(models.Job).filter(
        models.Job.id == job_id
    ).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    executions = db.query(models.JobExecution).filter(
        models.JobExecution.job_id == job_id
    ).order_by(
        models.JobExecution.attempt_number.asc()
    ).all()

    return executions


@app.get("/jobs/{job_id}/logs")
def get_job_logs(
    job_id: int,
    db: Session = Depends(get_db)
):
    job = db.query(models.Job).filter(
        models.Job.id == job_id
    ).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    logs = db.query(models.JobLog).filter(
        models.JobLog.job_id == job_id
    ).order_by(
        models.JobLog.created_at.asc()
    ).all()

    return logs


@app.get("/workers")
def get_workers(
    db: Session = Depends(get_db)
):
    workers = db.query(models.Worker).all()

    return workers


@app.get("/dlq")
def get_dlq_jobs(
    db: Session = Depends(get_db)
):
    dlq_entries = db.query(
        models.DeadLetterQueue
    ).all()

    return dlq_entries


@app.post("/dlq/{job_id}/retry")
def retry_dlq_job(
    job_id: int,
    db: Session = Depends(get_db)
):
    job = db.query(models.Job).filter(
        models.Job.id == job_id
    ).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    if job.status != "DLQ":
        raise HTTPException(
            status_code=400,
            detail="Job is not in DLQ"
        )

    job.status = "QUEUED"
    job.retry_count = 0
    job.worker_id = None
    job.started_at = None
    job.completed_at = None

    dlq_entry = db.query(
        models.DeadLetterQueue
    ).filter(
        models.DeadLetterQueue.job_id == job_id
    ).first()

    if dlq_entry:
        db.delete(dlq_entry)

    log = models.JobLog(
        job_id=job_id,
        message="Job manually retried from DLQ",
        level="INFO"
    )

    db.add(log)
    db.commit()

    return {
        "message": "Job successfully moved from DLQ to queue",
        "job_id": job_id
    }
app.mount(
    "/dashboard",
    StaticFiles(directory="frontend", html=True),
    name="dashboard"
)