from __future__ import annotations

import asyncio
import json
import logging
from typing import AsyncGenerator

import aiohttp

from config import settings

logger = logging.getLogger(__name__)


class HermesClientError(Exception):
    def __init__(self, message: str, status: int | None = None):
        self.message = message
        self.status = status
        super().__init__(message)


class HermesClient:
    """Async client for OpenAI-compatible Hermes API endpoints."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
    ):
        self.base_url = (base_url or settings.hermes_api_base_url).rstrip("/")
        self.api_key = api_key or settings.hermes_api_key
        self.model = model or settings.hermes_model
        self.timeout = aiohttp.ClientTimeout(total=settings.task_timeout)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _build_payload(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        stream: bool = False,
    ) -> dict:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        return {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": stream,
        }

    async def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
    ) -> str:
        """Synchronous inference — returns the full completion."""
        payload = self._build_payload(
            prompt, system_prompt, max_tokens, temperature, stream=False
        )
        url = f"{self.base_url}/chat/completions"

        last_error: Exception | None = None
        for attempt in range(settings.max_retries):
            try:
                async with aiohttp.ClientSession(timeout=self.timeout) as session:
                    async with session.post(
                        url, headers=self._headers(), json=payload
                    ) as resp:
                        if resp.status != 200:
                            body = await resp.text()
                            raise HermesClientError(
                                f"API returned {resp.status}: {body}",
                                status=resp.status,
                            )
                        data = await resp.json()
                        return data["choices"][0]["message"]["content"]
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                last_error = e
                delay = settings.retry_base_delay * (2 ** attempt)
                logger.warning(
                    "Request failed (attempt %d/%d), retrying in %.1fs: %s",
                    attempt + 1,
                    settings.max_retries,
                    delay,
                    e,
                )
                await asyncio.sleep(delay)

        raise HermesClientError(
            f"Failed after {settings.max_retries} retries: {last_error}"
        )

    async def stream(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
    ) -> AsyncGenerator[str, None]:
        """Streaming inference — yields tokens as they arrive."""
        payload = self._build_payload(
            prompt, system_prompt, max_tokens, temperature, stream=True
        )
        url = f"{self.base_url}/chat/completions"

        last_error: Exception | None = None
        for attempt in range(settings.max_retries):
            try:
                async with aiohttp.ClientSession(timeout=self.timeout) as session:
                    async with session.post(
                        url, headers=self._headers(), json=payload
                    ) as resp:
                        if resp.status != 200:
                            body = await resp.text()
                            raise HermesClientError(
                                f"API returned {resp.status}: {body}",
                                status=resp.status,
                            )
                        async for line in resp.content:
                            text = line.decode("utf-8").strip()
                            if not text or not text.startswith("data: "):
                                continue
                            data_str = text[6:]
                            if data_str == "[DONE]":
                                return
                            try:
                                chunk = json.loads(data_str)
                                delta = chunk["choices"][0].get("delta", {})
                                if "content" in delta:
                                    yield delta["content"]
                            except (json.JSONDecodeError, KeyError, IndexError):
                                continue
                return  # successful stream completed
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                last_error = e
                delay = settings.retry_base_delay * (2 ** attempt)
                logger.warning(
                    "Stream failed (attempt %d/%d), retrying in %.1fs: %s",
                    attempt + 1,
                    settings.max_retries,
                    delay,
                    e,
                )
                await asyncio.sleep(delay)

        raise HermesClientError(
            f"Stream failed after {settings.max_retries} retries: {last_error}"
        )
