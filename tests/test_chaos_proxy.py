import asyncio

from sec_chaos_proxy import ChaosConfig, ChaosProxy
from sec_chaos_proxy.cli import main


async def ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def run(proxy):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b""}

    async def send(message):
        sent.append(message)

    asyncio.run(proxy({"type": "http", "method": "GET", "path": "/", "headers": []}, receive, send))
    return sent


def test_passthrough_adds_header():
    proxy = ChaosProxy(ok_app, ChaosConfig(seed=1))
    sent = run(proxy)
    assert sent[0]["status"] == 200
    assert b"x-chaos" in dict(sent[0]["headers"])


def test_error_rate_always():
    proxy = ChaosProxy(ok_app, ChaosConfig(error_rate=1.0, error_status=503, seed=1))
    sent = run(proxy)
    assert sent[0]["status"] == 503
    assert proxy.stats()["injected_errors"] == 1


def test_drop_rate_always():
    proxy = ChaosProxy(ok_app, ChaosConfig(drop_rate=1.0, seed=1))

    async def receive():
        return {"type": "http.request"}

    async def send(message):
        pass

    try:
        asyncio.run(
            proxy({"type": "http", "method": "GET", "path": "/", "headers": []}, receive, send)
        )
        raise AssertionError("expected drop")
    except ConnectionAbortedError:
        pass
    assert proxy.stats()["injected_drops"] == 1


def test_cli(capsys):
    assert main(["--error-rate", "1", "--requests", "2", "--json"]) == 0
    assert '"injected_errors": 2' in capsys.readouterr().out
