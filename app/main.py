"""FastAPI entrypoint. In-memory sessions for Phase 0 (single process)."""

from collections import defaultdict

from fastapi import FastAPI
from pydantic import BaseModel

from app.agent import run_audit
from app.observability import stats

app = FastAPI(title="Priced In")

_sessions: dict[str, list[dict]] = defaultdict(list)
MAX_HISTORY_MESSAGES = 20


class AuditRequest(BaseModel):
    session_id: str
    message: str


class AuditResponse(BaseModel):
    answer: str
    mode: str
    steps: list[dict]
    cost_usd: float
    latency_ms: float


@app.post("/audit", response_model=AuditResponse)
def audit(req: AuditRequest) -> AuditResponse:
    history = _sessions[req.session_id]
    result = run_audit(req.message, history=history)
    history.append({"role": "user", "content": req.message})
    history.append({"role": "assistant", "content": result.text})
    del history[:-MAX_HISTORY_MESSAGES]
    return AuditResponse(
        answer=result.text,
        mode=result.mode,
        steps=result.steps,
        cost_usd=round(result.cost_usd, 6),
        latency_ms=round(result.latency_ms, 1),
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/stats")
def get_stats() -> dict:
    return stats()
