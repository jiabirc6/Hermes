"""Tests for FastAPI server endpoints."""
import pytest
from httpx import AsyncClient, ASGITransport

from server import app, set_queue
from queue import MemoryTaskQueue


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
async def setup_queue():
    q = MemoryTaskQueue()
    await q.connect()
    set_queue(q)
    yield
    await q.close()


@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_create_and_get_task():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.post("/tasks", json={"prompt": "hello"})
        assert r.status_code == 201
        data = r.json()
        assert data["prompt"] == "hello"
        tid = data["id"]

        r2 = await client.get(f"/tasks/{tid}")
        assert r2.status_code == 200
        assert r2.json()["id"] == tid


@pytest.mark.asyncio
async def test_list_tasks():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        await client.post("/tasks", json={"prompt": "a"})
        await client.post("/tasks", json={"prompt": "b"})
        r = await client.get("/tasks")
        assert r.status_code == 200
        assert len(r.json()) == 2


@pytest.mark.asyncio
async def test_stats():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        await client.post("/tasks", json={"prompt": "x"})
        r = await client.get("/stats")
        assert r.status_code == 200
        assert r.json()["pending"] == 1
