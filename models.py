from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(int, Enum):
    LOW = 0
    NORMAL = 1
    HIGH = 2


class TaskCreate(BaseModel):
    prompt: str
    system_prompt: str | None = None
    priority: TaskPriority = TaskPriority.NORMAL
    max_tokens: int = 2048
    temperature: float = 0.7
    stream: bool = False


class Task(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    prompt: str
    system_prompt: str | None = None
    priority: TaskPriority = TaskPriority.NORMAL
    max_tokens: int = 2048
    temperature: float = 0.7
    stream: bool = False
    result: str | None = None
    error: str | None = None
    retries: int = 0

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)


class TaskResult(BaseModel):
    task_id: str
    status: TaskStatus
    result: str | None = None
    error: str | None = None


class Stats(BaseModel):
    total: int
    pending: int
    running: int
    completed: int
    failed: int
    cancelled: int
