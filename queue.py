"""Task queue with Redis backend and in-memory fallback."""
from __future__ import annotations

import asyncio
import json
import logging
from abc import ABC, abstractmethod

from models import Task, TaskPriority

logger = logging.getLogger(__name__)


class TaskQueue(ABC):
    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def enqueue(self, task: Task) -> None: ...

    @abstractmethod
    async def dequeue(self) -> Task | None: ...

    @abstractmethod
    async def get_task(self, task_id: str) -> Task | None: ...

    @abstractmethod
    async def update_task(self, task: Task) -> None: ...

    @abstractmethod
    async def cancel_task(self, task_id: str) -> bool: ...

    @abstractmethod
    async def list_tasks(
        self, status_filter: str | None = None
    ) -> list[Task]: ...

    @abstractmethod
    async def size(self) -> int: ...

    @abstractmethod
    async def close(self) -> None: ...


class RedisTaskQueue(TaskQueue):
    QUEUE_KEY = "hermes:tasks:queue"
    TASK_PREFIX = "hermes:task:"

    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.redis = None

    async def connect(self) -> None:
        try:
            import redis.asyncio as aioredis
            self.redis = aioredis.from_url(
                self.redis_url, decode_responses=True
            )
            await self.redis.ping()
            logger.info("Connected to Redis at %s", self.redis_url)
        except Exception as e:
            logger.warning("Redis unavailable (%s), falling back to memory queue", e)
            raise

    async def enqueue(self, task: Task) -> None:
        await self.redis.set(f"{self.TASK_PREFIX}{task.id}", task.model_dump_json())
        await self.redis.zadd(
            self.QUEUE_KEY, {task.id: task.priority.value}
        )

    async def dequeue(self) -> Task | None:
        result = await self.redis.zpopmin(self.QUEUE_KEY, count=1)
        if not result:
            return None
        task_id = result[0][0]
        data = await self.redis.get(f"{self.TASK_PREFIX}{task_id}")
        if not data:
            return None
        return Task.model_validate_json(data)

    async def get_task(self, task_id: str) -> Task | None:
        data = await self.redis.get(f"{self.TASK_PREFIX}{task_id}")
        return Task.model_validate_json(data) if data else None

    async def update_task(self, task: Task) -> None:
        await self.redis.set(f"{self.TASK_PREFIX}{task.id}", task.model_dump_json())

    async def cancel_task(self, task_id: str) -> bool:
        removed = await self.redis.zrem(self.QUEUE_KEY, task_id)
        task = await self.get_task(task_id)
        if task:
            task.status = "cancelled"
            task.touch()
            await self.update_task(task)
        return removed > 0

    async def list_tasks(self, status_filter: str | None = None) -> list[Task]:
        keys = []
        async for key in self.redis.scan_iter(f"{self.TASK_PREFIX}*"):
            keys.append(key)
        tasks = []
        for key in keys:
            data = await self.redis.get(key)
            if data:
                task = Task.model_validate_json(data)
                if status_filter is None or task.status.value == status_filter:
                    tasks.append(task)
        return sorted(tasks, key=lambda t: t.created_at)

    async def size(self) -> int:
        return await self.redis.zcard(self.QUEUE_KEY)

    async def close(self) -> None:
        if self.redis:
            await self.redis.close()


class MemoryTaskQueue(TaskQueue):
    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}
        self._queue: asyncio.PriorityQueue[tuple[int, str]] = (
            asyncio.PriorityQueue()
        )

    async def connect(self) -> None:
        logger.info("Using in-memory task queue")

    async def enqueue(self, task: Task) -> None:
        self._tasks[task.id] = task
        await self._queue.put((-task.priority.value, task.id))

    async def dequeue(self) -> Task | None:
        while not self._queue.empty():
            _, task_id = await self._queue.get()
            task = self._tasks.get(task_id)
            if task and task.status.value == "pending":
                return task
        return None

    async def get_task(self, task_id: str) -> Task | None:
        return self._tasks.get(task_id)

    async def update_task(self, task: Task) -> None:
        self._tasks[task.id] = task

    async def cancel_task(self, task_id: str) -> bool:
        task = self._tasks.get(task_id)
        if task:
            task.status = "cancelled"
            task.touch()
            return True
        return False

    async def list_tasks(self, status_filter: str | None = None) -> list[Task]:
        tasks = list(self._tasks.values())
        if status_filter:
            tasks = [t for t in tasks if t.status.value == status_filter]
        return sorted(tasks, key=lambda t: t.created_at)

    async def size(self) -> int:
        count = 0
        for t in self._tasks.values():
            if t.status.value == "pending":
                count += 1
        return count

    async def close(self) -> None:
        pass


async def create_queue(redis_url: str = "") -> TaskQueue:
    if redis_url:
        q = RedisTaskQueue(redis_url)
        try:
            await q.connect()
            return q
        except Exception:
            pass
    q = MemoryTaskQueue()
    await q.connect()
    return q
