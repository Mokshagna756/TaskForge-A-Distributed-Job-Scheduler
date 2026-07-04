import sys
import time
from datetime import datetime, timedelta

from app.database import SessionLocal
from app import models


WORKER_NAME = sys.argv[1] if len(sys.argv) > 1 else "worker-1"


def register_worker(db):
    worker = db.query(models.Worker).filter(
        models.Worker.name == WORKER_NAME
    ).first()

    if not worker:
        worker = models.Worker(
            name=WORKER_NAME,
            status="ONLINE",
            last_heartbeat=datetime.utcnow()
        )

        db.add(worker)
        db.commit()
        db.refresh(worker)

    else:
        worker.status = "ONLINE"
        worker.last_heartbeat = datetime.utcnow()
        db.commit()

    return worker


def update_heartbeat(db, worker):
    worker.last_heartbeat = datetime.utcnow()
    worker.status = "ONLINE"

    db.commit()


def add_log(db, job_id, message, level="INFO"):
    log = models.JobLog(
        job_id=job_id,
        message=message,
        level=level
    )

    db.add(log)
    db.commit()


def activate_scheduled_jobs(db):
    scheduled_jobs = db.query(models.Job).filter(
        models.Job.status == "SCHEDULED",
        models.Job.scheduled_at <= datetime.utcnow()
    ).all()

    for job in scheduled_jobs:
        job.status = "QUEUED"

        add_log(
            db,
            job.id,
            "Scheduled job moved to queue"
        )

    db.commit()


def claim_job(db, worker):
    job = (
        db.query(models.Job)
        .join(models.Queue)
        .filter(
            models.Job.status == "QUEUED",
            models.Queue.is_paused == False
        )
        .order_by(
            models.Job.priority.desc(),
            models.Job.created_at.asc()
        )
        .with_for_update()
        .first()
    )

    if not job:
        return None

    job.status = "CLAIMED"
    job.worker_id = worker.id
    job.started_at = datetime.utcnow()

    db.commit()
    db.refresh(job)

    add_log(
        db,
        job.id,
        f"Job claimed by {WORKER_NAME}"
    )

    return job


def calculate_retry_delay(job):
    attempt = job.retry_count

    if job.retry_strategy == "FIXED":
        return 3

    if job.retry_strategy == "LINEAR":
        return 3 * attempt

    return 2 ** attempt


def execute_job(db, job):
    print(
        f"[{WORKER_NAME}] Executing Job #{job.id}: {job.name}"
    )

    job.status = "RUNNING"
    db.commit()

    attempt_number = job.retry_count + 1
    start_time = datetime.utcnow()

    execution = models.JobExecution(
        job_id=job.id,
        attempt_number=attempt_number,
        status="RUNNING",
        worker_name=WORKER_NAME,
        started_at=start_time
    )

    db.add(execution)
    db.commit()
    db.refresh(execution)

    add_log(
        db,
        job.id,
        f"Execution attempt {attempt_number} started"
    )

    try:
        time.sleep(3)

        if job.simulate_failure:
            raise Exception("SIMULATED_JOB_FAILURE")

        completed_time = datetime.utcnow()

        execution.status = "COMPLETED"
        execution.completed_at = completed_time
        execution.execution_time = (
            completed_time - start_time
        ).total_seconds()

        job.status = "COMPLETED"
        job.completed_at = completed_time

        db.commit()

        add_log(
            db,
            job.id,
            "Job completed successfully"
        )

        print(
            f"[{WORKER_NAME}] Job #{job.id} COMPLETED"
        )

    except Exception as error:
        completed_time = datetime.utcnow()

        execution.status = "FAILED"
        execution.error_message = str(error)
        execution.completed_at = completed_time
        execution.execution_time = (
            completed_time - start_time
        ).total_seconds()

        job.retry_count += 1

        add_log(
            db,
            job.id,
            f"Job failed: {str(error)}",
            "ERROR"
        )

        if job.retry_count <= job.max_retries:
            delay = calculate_retry_delay(job)

            job.status = "SCHEDULED"
            job.scheduled_at = (
                datetime.utcnow()
                + timedelta(seconds=delay)
            )

            add_log(
                db,
                job.id,
                f"Retry scheduled after {delay} seconds",
                "WARNING"
            )

            print(
                f"[{WORKER_NAME}] Job #{job.id} FAILED"
            )

            print(
                f"[{WORKER_NAME}] Retry in {delay} seconds"
            )

        else:
            job.status = "DLQ"

            dlq_entry = models.DeadLetterQueue(
                job_id=job.id,
                failure_reason=str(error)
            )

            db.add(dlq_entry)

            add_log(
                db,
                job.id,
                "Maximum retries exceeded. Job moved to DLQ",
                "ERROR"
            )

            print(
                f"[{WORKER_NAME}] Job #{job.id} moved to DLQ"
            )

        db.commit()


def run_worker():
    print("---------------------------------------")
    print("TASKFORGE DISTRIBUTED WORKER")
    print("---------------------------------------")
    print(f"Worker Name: {WORKER_NAME}")
    print("Status: ONLINE")
    print("---------------------------------------")

    db = SessionLocal()

    worker = register_worker(db)

    try:
        while True:
            update_heartbeat(db, worker)

            activate_scheduled_jobs(db)

            job = claim_job(db, worker)

            if job:
                execute_job(db, job)

            else:
                print(
                    f"[{WORKER_NAME}] Waiting for jobs..."
                )

                time.sleep(2)

    except KeyboardInterrupt:
        print(
            f"\n[{WORKER_NAME}] Graceful shutdown started"
        )

        worker.status = "OFFLINE"
        worker.last_heartbeat = datetime.utcnow()

        db.commit()

        print(
            f"[{WORKER_NAME}] Worker is OFFLINE"
        )

    finally:
        db.close()


if __name__ == "__main__":
    run_worker()