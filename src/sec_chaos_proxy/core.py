"""Deterministic ASGI fault-injection middleware."""

from __future__ import annotations

import asyncio
import math
import random
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ChaosConfig:
    latency_ms: int = 0
    jitter_ms: int = 0
    error_rate: float = 0.0
    error_status: int = 503
    drop_rate: float = 0.0
    seed: int = 42
    header_name: str = "x-chaos"

    def validate(self):
        if not 0 <= self.error_rate <= 1 or not 0 <= self.drop_rate <= 1:
            raise ValueError("rates must be between 0 and 1")
        if (
            not math.isfinite(self.latency_ms)
            or not math.isfinite(self.jitter_ms)
            or self.latency_ms < 0
            or self.jitter_ms < 0
        ):
            raise ValueError("latencies must be finite and not negative")
        if not 100 <= int(self.error_status) <= 599:
            raise ValueError("error_status must be a valid HTTP status code")
        if not self.header_name or any(c in self.header_name for c in ("\r", "\n", ":", " ", "\t")):
            raise ValueError("invalid header_name")
        return self


class ChaosProxy:
    """ASGI middleware wrapper around any ASGI app."""

    def __init__(self, app, config=None):
        self.app = app
        self.config = (config or ChaosConfig()).validate()
        self.rng = random.Random(self.config.seed)
        self.requests = 0
        self.injected_errors = 0
        self.injected_drops = 0

    async def _send_error(self, send, status):
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [[b"content-type", b"application/json"]],
            }
        )
        await send({"type": "http.response.body", "body": b'{"error":"chaos injected"}'})

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        self.requests += 1
        delay = self.config.latency_ms / 1000
        if self.config.jitter_ms:
            delay += self.rng.uniform(0, self.config.jitter_ms / 1000)
        if delay:
            await asyncio.sleep(delay)
        if self.rng.random() < self.config.drop_rate:
            self.injected_drops += 1
            raise ConnectionAbortedError("chaos drop injected")
        if self.rng.random() < self.config.error_rate:
            self.injected_errors += 1
            await self._send_error(send, self.config.error_status)
            return

        async def send_with_header(message):
            if message.get("type") == "http.response.start":
                headers = list(message.get("headers") or [])
                headers.append((self.config.header_name.lower().encode("ascii"), b"1"))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_header)

    def stats(self):
        return {
            "requests": self.requests,
            "injected_errors": self.injected_errors,
            "injected_drops": self.injected_drops,
        }
