"""Tests for data models."""
from models import Task, TaskCreate, TaskStatus, TaskPriority


def test_task_create_defaults():
    t = TaskCreate(prompt="hello")
    assert t.prompt == "hello"
    assert t.system_prompt is None
    assert t.priority == TaskPriority.NORMAL
    assert t.max_tokens == 2048


def test_task_id_unique():
    t1 = Task(prompt="a")
    t2 = Task(prompt="b")
    assert t1.id != t2.id


def test_task_status_transitions():
    t = Task(prompt="x")
    assert t.status == TaskStatus.PENDING
    t.status = TaskStatus.RUNNING
    assert t.status == TaskStatus.RUNNING
    t.status = TaskStatus.COMPLETED
    assert t.status == TaskStatus.COMPLETED


def test_task_priority():
    assert TaskPriority.HIGH > TaskPriority.NORMAL > TaskPriority.LOW
