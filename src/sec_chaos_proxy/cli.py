"""CLI for sec-chaos-proxy."""

from __future__ import annotations

import argparse
import asyncio
import json

from . import __version__
from .core import ChaosConfig, ChaosProxy


def build_parser():
    p = argparse.ArgumentParser(
        prog="sec-chaos-proxy",
        description="Demo deterministic chaos injection against an ASGI app.",
    )
    p.add_argument("--latency-ms", type=int, default=0)
    p.add_argument("--jitter-ms", type=int, default=0)
    p.add_argument("--error-rate", type=float, default=0.0)
    p.add_argument("--drop-rate", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--requests", type=int, default=5)
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


async def _demo_app(scope, receive, send):
    await send(
        {
            "type": "http.response.start",
            "status": 200,
            "headers": [[b"content-type", b"text/plain"]],
        }
    )
    await send({"type": "http.response.body", "body": b"ok"})


def main(argv=None):
    args = build_parser().parse_args(argv)
    config = ChaosConfig(
        args.latency_ms, args.jitter_ms, args.error_rate, 503, args.drop_rate, args.seed
    )
    proxy = ChaosProxy(_demo_app, config)
    statuses = []

    async def consume():
        for _ in range(args.requests):
            sent = []

            async def receive():
                return {"type": "http.request", "body": b""}

            async def send(message, _sent=sent):
                _sent.append(message)

            try:
                await proxy(
                    {"type": "http", "method": "GET", "path": "/", "headers": []}, receive, send
                )
                statuses.append(sent[0]["status"] if sent else None)
            except ConnectionAbortedError:
                statuses.append("dropped")

    asyncio.run(consume())
    payload = {"statuses": statuses, "stats": proxy.stats()}
    print(json.dumps(payload, indent=2) if args.json else payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
