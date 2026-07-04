from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Text,
    Boolean,
    Float
)

from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    queues = relationship("Queue", back_populates="project")


class Queue(Base):
    __tablename__ = "queues"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    priority = Column(Integer, default=1)
    concurrency_limit = Column(Integer, default=5)
    is_paused = Column(Boolean, default=False)

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=False
    )

    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="queues")
    jobs = relationship("Job", back_populates="queue")


class Worker(Base):
    __tablename__ = "workers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    status = Column(String, default="ONLINE")
    last_heartbeat = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    job_type = Column(String, nullable=False)
    status = Column(String, default="QUEUED")
    priority = Column(Integer, default=1)
    payload = Column(Text)

    queue_id = Column(
        Integer,
        ForeignKey("queues.id"),
        nullable=False
    )

    worker_id = Column(
        Integer,
        ForeignKey("workers.id"),
        nullable=True
    )

    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    retry_strategy = Column(String, default="EXPONENTIAL")
    simulate_failure = Column(Boolean, default=False)

    scheduled_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    queue = relationship("Queue", back_populates="jobs")


class JobExecution(Base):
    __tablename__ = "job_executions"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    attempt_number = Column(Integer)
    status = Column(String)
    worker_name = Column(String)
    error_message = Column(Text)
    execution_time = Column(Float)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)


class JobLog(Base):
    __tablename__ = "job_logs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    message = Column(Text)
    level = Column(String, default="INFO")
    created_at = Column(DateTime, default=datetime.utcnow)


class DeadLetterQueue(Base):
    __tablename__ = "dead_letter_queue"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    failure_reason = Column(Text)
    failed_at = Column(DateTime, default=datetime.utcnow)