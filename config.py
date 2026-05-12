from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    # Hermes API
    hermes_api_base_url: str = field(
        default_factory=lambda: os.getenv("HERMES_API_BASE_URL", "https://api.together.xyz/v1")
    )
    hermes_api_key: str = field(
        default_factory=lambda: os.getenv("HERMES_API_KEY", "")
    )
    hermes_model: str = field(
        default_factory=lambda: os.getenv("HERMES_MODEL", "nousresearch/hermes-3-llama-3.1-405b")
    )

    # Redis (optional, falls back to in-memory queue)
    redis_url: str = field(
        default_factory=lambda: os.getenv("REDIS_URL", "")
    )

    # Worker
    max_concurrent_tasks: int = field(
        default_factory=lambda: int(os.getenv("MAX_CONCURRENT_TASKS", "5"))
    )
    task_timeout: int = field(
        default_factory=lambda: int(os.getenv("TASK_TIMEOUT", "120"))
    )
    max_retries: int = field(
        default_factory=lambda: int(os.getenv("MAX_RETRIES", "3"))
    )
    retry_base_delay: float = field(
        default_factory=lambda: float(os.getenv("RETRY_BASE_DELAY", "1.0"))
    )

    # Server
    server_host: str = field(
        default_factory=lambda: os.getenv("SERVER_HOST", "0.0.0.0")
    )
    server_port: int = field(
        default_factory=lambda: int(os.getenv("SERVER_PORT", "8000"))
    )

    # Queue
    queue_poll_interval: float = field(
        default_factory=lambda: float(os.getenv("QUEUE_POLL_INTERVAL", "0.5"))
    )


settings = Settings()
