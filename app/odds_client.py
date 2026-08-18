"""the-odds-api client with a bundled-sample fallback.

Without an API key the tool serves data/sample_odds.json, clearly marked
source="sample" so the agent (and its evals) never confuse it for live lines.
Free tier: 500 requests/month -- responses are cached for 10 minutes.
"""

import json
import time
from pathlib import Path

import httpx

from app.config import settings

SPORT = "soccer_epl"
BASE = "https://api.the-odds-api.com/v4"
SAMPLE_FILE = Path(__file__).resolve().parents[1] / "data" / "sample_odds.json"

_cache: dict = {"ts": 0.0, "data": None}
CACHE_TTL_S = 600


def _fetch_live() -> list[dict]:
    if _cache["data"] is not None and time.time() - _cache["ts"] < CACHE_TTL_S:
        return _cache["data"]
    response = httpx.get(
        f"{BASE}/sports/{SPORT}/odds",
        params={
            "apiKey": settings.odds_api_key,
            "regions": "us,uk",
            "markets": "h2h,totals",
            "oddsFormat": "decimal",
        },
        timeout=10,
    )
    response.raise_for_status()
    _cache.update(ts=time.time(), data=response.json())
    return _cache["data"]


def get_epl_odds(match_query: str | None = None) -> dict:
    if settings.odds_api_key:
        events, source = _fetch_live(), "live"
    else:
        events, source = json.loads(SAMPLE_FILE.read_text()), "sample"

    if match_query:
        q = match_query.lower()
        events = [
            e for e in events
            if q in e.get("home_team", "").lower() or q in e.get("away_team", "").lower()
        ]

    # Trim to what the model needs; keep both sides of each market so true
    # vig extraction (ROADMAP Phase 5) has the data it needs.
    trimmed = []
    for event in events[:5]:
        bookmaker = (event.get("bookmakers") or [{}])[0]
        trimmed.append(
            {
                "match": f"{event.get('home_team')} vs {event.get('away_team')}",
                "kickoff": event.get("commence_time"),
                "bookmaker": bookmaker.get("title"),
                "markets": bookmaker.get("markets", []),
            }
        )
    return {"source": source, "events": trimmed}
