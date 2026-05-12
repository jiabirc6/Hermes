"""Main entrypoint — starts the API server and background worker."""
from __future__ import annotations

import asyncio
import logging
import signal
import sys

import uvicorn

from config import settings
from hermes_client import HermesClient
from queue import create_queue
from server import app, set_queue
from worker import Worker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def _run_worker(worker: Worker) -> None:
    await worker.start()


def main() -> None:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    queue = loop.run_until_complete(create_queue(settings.redis_url))
    set_queue(queue)

    client = HermesClient()
    worker = Worker(
        task_queue=queue,
        client=client,
        max_concurrent=settings.max_concurrent_tasks,
        poll_interval=settings.queue_poll_interval,
    )

    worker_task = loop.create_task(_run_worker(worker))

    config = uvicorn.Config(
        app,
        host=settings.server_host,
        port=settings.server_port,
        loop="asyncio",
        log_level="info",
    )
    server = uvicorn.Server(config)

    def _shutdown() -> None:
        logger.info("Shutting down...")
        worker_task.cancel()
        server.should_exit = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, _shutdown)

    try:
        loop.run_until_complete(server.serve())
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        loop.run_until_complete(worker.stop())
        loop.run_until_complete(queue.close())
        worker_task.cancel()
        try:
            loop.run_until_complete(worker_task)
        except asyncio.CancelledError:
            pass
        loop.close()
        logger.info("Shutdown complete")


if __name__ == "__main__":
    main()
