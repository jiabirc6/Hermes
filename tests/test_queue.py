"""Tests for the in-memory task queue."""
import pytest

from models import Task, TaskPriority, TaskStatus
from queue import MemoryTaskQueue


@pytest.fixture
def q():
    return MemoryTaskQueue()


@pytest.mark.asyncio
async def test_enqueue_dequeue(q: MemoryTaskQueue):
    t = Task(prompt="hi")
    await q.enqueue(t)
    result = await q.dequeue()
    assert result is not None
    assert result.prompt == "hi"


@pytest.mark.asyncio
async def test_priority_order(q: MemoryTaskQueue):
    low = Task(prompt="low", priority=TaskPriority.LOW)
    high = Task(prompt="high", priority=TaskPriority.HIGH)
    normal = Task(prompt="normal", priority=TaskPriority.NORMAL)
    await q.enqueue(low)
    await q.enqueue(high)
    await q.enqueue(normal)
    first = await q.dequeue()
    assert first.prompt == "high"


@pytest.mark.asyncio
async def test_get_task(q: MemoryTaskQueue):
    t = Task(prompt="test")
    await q.enqueue(t)
    found = await q.get_task(t.id)
    assert found is not None
    assert found.prompt == "test"


@pytest.mark.asyncio
async def test_cancel_task(q: MemoryTaskQueue):
    t = Task(prompt="cancel-me")
    await q.enqueue(t)
    ok = await q.cancel_task(t.id)
    assert ok
    found = await q.get_task(t.id)
    assert found.status == TaskStatus.CANCELLED


@pytest.mark.asyncio
async def test_list_tasks_filter(q: MemoryTaskQueue):
    t1 = Task(prompt="a", status=TaskStatus.PENDING)
    t2 = Task(prompt="b", status=TaskStatus.COMPLETED)
    await q.enqueue(t1)
    await q.update_task(t2)
    pending = await q.list_tasks(status_filter="pending")
    assert len(pending) == 1
    assert pending[0].prompt == "a"


@pytest.mark.asyncio
async def test_size(q: MemoryTaskQueue):
    assert await q.size() == 0
    await q.enqueue(Task(prompt="one"))
    assert await q.size() == 1
