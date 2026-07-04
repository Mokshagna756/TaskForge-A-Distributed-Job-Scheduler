# TaskForge Design Decisions

## 1. Backend Framework

FastAPI was selected because it provides high-performance REST APIs, request validation and automatic OpenAPI documentation.

## 2. Database Abstraction

SQLAlchemy is used as the ORM layer.

SQLite is used for the local demonstration because it requires no external database installation.

The persistence layer can be migrated to PostgreSQL for production deployment.

## 3. Atomic Job Claiming

Workers claim only jobs with the QUEUED state.

The job is immediately transitioned to CLAIMED and assigned to a worker.

For production deployment PostgreSQL row-level locking with FOR UPDATE SKIP LOCKED is recommended.

This prevents multiple distributed workers from executing the same job.

## 4. Job Lifecycle

The job lifecycle is:

QUEUED → CLAIMED → RUNNING → COMPLETED

Scheduled jobs follow:

SCHEDULED → QUEUED

Failure handling follows:

RUNNING → FAILED → SCHEDULED → RETRY

Permanent failures follow:

FAILED → DEAD LETTER QUEUE

## 5. Retry Strategies

TaskForge supports:

- Fixed delay
- Linear backoff
- Exponential backoff

Exponential backoff reduces repeated pressure on external services during failures.

## 6. Worker Heartbeats

Every worker periodically updates its last heartbeat timestamp.

This allows the system to monitor worker availability.

## 7. Graceful Shutdown

Workers handle keyboard interrupts and update their status to OFFLINE before closing the database session.

## 8. Observability

Every execution attempt records:

- Attempt number
- Worker assignment
- Execution status
- Failure reason
- Start timestamp
- Completion timestamp
- Execution duration

Job logs provide a chronological view of the complete job lifecycle.

## 9. Dead Letter Queue

Jobs exceeding their configured retry limit are moved to the Dead Letter Queue.

Administrators can manually retry DLQ jobs through the dashboard.

## 10. Frontend Updates

The dashboard uses periodic polling every five seconds.

Polling was selected instead of WebSockets to reduce implementation complexity for the local demonstration.

WebSockets can be introduced for production real-time monitoring.

## 11. Production Improvements

Future production deployment should include:

- PostgreSQL
- Distributed locking
- Queue sharding
- Rate limiting
- Role-based access control
- WebSocket live updates
- Containerized worker deployment