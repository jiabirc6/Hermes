"""Async worker that consumes tasks from the queue."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from hermes_client import HermesClient
from models import Task, TaskStatus
from queue import TaskQueue

logger = logging.getLogger(__name__)


class Worker:
    def __init__(
        self,
        task_queue: TaskQueue,
        client: HermesClient,
        max_concurrent: int = 5,
        poll_interval: float = 0.5,
    ):
        self.queue = task_queue
        self.client = client
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.poll_interval = poll_interval
        self._running = False
        self._tasks: set[asyncio.Task] = set()

    async def start(self) -> None:
        self._running = True
        logger.info("Worker started (max_concurrent=%d)", self.semaphore._value)
        while self._running:
            task = await self.queue.dequeue()
            if task is None:
                await asyncio.sleep(self.poll_interval)
                continue
            t = asyncio.create_task(self._process(task))
            self._tasks.add(t)
            t.add_done_callback(self._tasks.discard)

    async def stop(self) -> None:
        self._running = False
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        logger.info("Worker stopped")

    async def _process(self, task: Task) -> None:
        async with self.semaphore:
            task.status = TaskStatus.RUNNING
            task.touch()
            await self.queue.update_task(task)
            logger.info("Processing task %s", task.id)

            try:
                if task.stream:
                    chunks = []
                    async for token in self.client.stream(
                        prompt=task.prompt,
                        system_prompt=task.system_prompt,
                        max_tokens=task.max_tokens,
                        temperature=task.temperature,
                    ):
                        chunks.append(token)
                    task.result = "".join(chunks)
                else:
                    task.result = await self.client.complete(
                        prompt=task.prompt,
                        system_prompt=task.system_prompt,
                        max_tokens=task.max_tokens,
                        temperature=task.temperature,
                    )
                task.status = TaskStatus.COMPLETED
                task.touch()
                await self.queue.update_task(task)
                logger.info("Task %s completed", task.id)

            except Exception as e:
                task.retries += 1
                if task.retries < 3:
                    task.status = TaskStatus.PENDING
                    task.error = str(e)
                    task.touch()
                    await self.queue.update_task(task)
                    await self.queue.enqueue(task)
                    logger.warning(
                        "Task %s failed (retry %d): %s", task.id, task.retries, e
                    )
                else:
                    task.status = TaskStatus.FAILED
                    task.error = str(e)
                    task.touch()
                    await self.queue.update_task(task)
                    logger.error("Task %s failed permanently: %s", task.id, e)
