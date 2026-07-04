from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None


class QueueCreate(BaseModel):
    name: str
    priority: int = 1
    concurrency_limit: int = 5
    project_id: int


class JobCreate(BaseModel):
    name: str
    job_type: str
    priority: int = 1
    payload: Optional[str] = None
    queue_id: int
    max_retries: int = 3
    retry_strategy: str = "EXPONENTIAL"
    simulate_failure: bool = False
    scheduled_at: Optional[datetime] = None