"""FastAPI server for task submission and management."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException

from models import Task, TaskCreate, Stats, TaskStatus
from queue import TaskQueue

app = FastAPI(title="Hermes Task Module", version="0.1.0")

_task_queue: TaskQueue | None = None


def set_queue(q: TaskQueue) -> None:
    global _task_queue
    _task_queue = q


def get_queue() -> TaskQueue:
    if _task_queue is None:
        raise RuntimeError("Queue not initialized")
    return _task_queue


@app.post("/tasks", response_model=Task, status_code=201)
async def create_task(req: TaskCreate) -> Task:
    task = Task(
        prompt=req.prompt,
        system_prompt=req.system_prompt,
        priority=req.priority,
        max_tokens=req.max_tokens,
        temperature=req.temperature,
        stream=req.stream,
    )
    q = get_queue()
    await q.enqueue(task)
    return task


@app.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: str) -> Task:
    q = get_queue()
    task = await q.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.delete("/tasks/{task_id}")
async def cancel_task(task_id: str) -> dict:
    q = get_queue()
    cancelled = await q.cancel_task(task_id)
    if not cancelled:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"task_id": task_id, "status": "cancelled"}


@app.get("/tasks", response_model=list[Task])
async def list_tasks(status: str | None = None) -> list[Task]:
    q = get_queue()
    return await q.list_tasks(status_filter=status)


@app.get("/stats", response_model=Stats)
async def get_stats() -> Stats:
    q = get_queue()
    all_tasks = await q.list_tasks()
    return Stats(
        total=len(all_tasks),
        pending=sum(1 for t in all_tasks if t.status == TaskStatus.PENDING),
        running=sum(1 for t in all_tasks if t.status == TaskStatus.RUNNING),
        completed=sum(1 for t in all_tasks if t.status == TaskStatus.COMPLETED),
        failed=sum(1 for t in all_tasks if t.status == TaskStatus.FAILED),
        cancelled=sum(1 for t in all_tasks if t.status == TaskStatus.CANCELLED),
    )


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
