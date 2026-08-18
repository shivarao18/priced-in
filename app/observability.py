"""Trajectory logging + token/cost/latency accounting.

Same design as smartspend-agent (the reference implementation): JSONL + in-process
aggregates now, OpenTelemetry internals in ROADMAP Phase 3 behind the same functions.
The trajectory log doubles as the source for the public audit Ledger (Phase 3).
"""

import json
import threading
import time
import uuid
from pathlib import Path

from app.config import settings

PRICES = {  # USD per 1M tokens
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
}

_lock = threading.Lock()
_totals = {"requests": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
_latencies_ms: list[float] = []


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    prices = PRICES.get(model, {"input": 0.0, "output": 0.0})
    return (input_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000


def record_request(model: str, input_tokens: int, output_tokens: int, latency_ms: float) -> float:
    cost = estimate_cost(model, input_tokens, output_tokens)
    with _lock:
        _totals["requests"] += 1
        _totals["input_tokens"] += input_tokens
        _totals["output_tokens"] += output_tokens
        _totals["cost_usd"] += cost
        _latencies_ms.append(latency_ms)
        del _latencies_ms[:-1000]
    return cost


def stats() -> dict:
    with _lock:
        lat = sorted(_latencies_ms)
        pct = lambda p: lat[min(int(len(lat) * p), len(lat) - 1)] if lat else 0.0  # noqa: E731
        return {
            **_totals,
            "cost_usd": round(_totals["cost_usd"], 6),
            "avg_cost_per_audit_usd": round(
                _totals["cost_usd"] / _totals["requests"], 6
            ) if _totals["requests"] else 0.0,
            "latency_ms": {"p50": pct(0.50), "p95": pct(0.95)},
        }


def log_trajectory(record: dict) -> str:
    run_id = record.get("run_id") or str(uuid.uuid4())
    record = {"run_id": run_id, "ts": time.time(), **record}
    log_dir = Path(settings.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    with _lock, open(log_dir / "trajectories.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, default=str) + "\n")
    return run_id
