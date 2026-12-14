# sec-chaos-proxy

Local fault-injection ASGI middleware simulating latency spikes, jitter, 503s, and body drops with deterministic seeds.
Built with Python for application security and software supply-chain safety, it is designed to run locally and be exercised entirely offline in tests.

## Problem

Resilience code is rarely exercised before production. This proxy injects reproducible latency, errors, and drops into any ASGI app for chaos tests.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Demo chaos:

```bash
sec-chaos-proxy --error-rate 0.5 --latency-ms 100 --jitter-ms 50 --seed 42 --json
```

3. Wrap an app:

```python
from sec_chaos_proxy import ChaosConfig, ChaosProxy

app = ChaosProxy(app, ChaosConfig(error_rate=0.1, seed=7))
```

## Architecture

A seeded RNG decides drops/errors per request. Delay combines fixed latency plus uniform jitter. Successful responses gain an `x-chaos: 1` header; stats count requests/errors/drops.

## Usage

CLI flags: `--latency-ms`, `--jitter-ms`, `--error-rate`, `--drop-rate`, `--seed`, `--requests`, and `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).
