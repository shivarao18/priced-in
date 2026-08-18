"""Official FPL API client. Free, public, no auth -- team data is public by ID.

bootstrap-static is ~2MB and changes slowly; cached to .cache/ for 6 hours.
"""

import difflib
import json
import time
from pathlib import Path

import httpx

BASE = "https://fantasy.premierleague.com/api"
CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache"
CACHE_TTL_S = 6 * 3600


def _bootstrap() -> dict:
    CACHE_DIR.mkdir(exist_ok=True)
    cache_file = CACHE_DIR / "fpl_bootstrap.json"
    if cache_file.exists() and time.time() - cache_file.stat().st_mtime < CACHE_TTL_S:
        return json.loads(cache_file.read_text())
    response = httpx.get(f"{BASE}/bootstrap-static/", timeout=15)
    response.raise_for_status()
    data = response.json()
    cache_file.write_text(json.dumps(data))
    return data


def player_lookup(name: str) -> dict:
    data = _bootstrap()
    teams = {t["id"]: t["name"] for t in data["teams"]}
    players = data["elements"]
    by_name = {f"{p['first_name']} {p['second_name']}": p for p in players}
    web_names = {p["web_name"]: p for p in players}

    matches = difflib.get_close_matches(name, list(by_name) + list(web_names), n=1, cutoff=0.6)
    if not matches:
        return {"error": f"No player matching '{name}'."}
    p = by_name.get(matches[0]) or web_names[matches[0]]
    return {
        "name": f"{p['first_name']} {p['second_name']}",
        "team": teams.get(p["team"]),
        "position": {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}.get(p["element_type"]),
        "price": p["now_cost"] / 10,
        "total_points": p["total_points"],
        "form": p["form"],
        "ownership_pct": p["selected_by_percent"],
        "expected_goals": p.get("expected_goals"),
        "expected_assists": p.get("expected_assists"),
        "status_news": p.get("news") or "fit, no news",
    }


def my_team(team_id: int) -> dict:
    entry = httpx.get(f"{BASE}/entry/{team_id}/", timeout=15)
    entry.raise_for_status()
    info = entry.json()
    current_gw = info.get("current_event")
    if not current_gw:
        return {"manager": info.get("name"), "note": "Season not started / no picks yet."}

    picks_resp = httpx.get(f"{BASE}/entry/{team_id}/event/{current_gw}/picks/", timeout=15)
    picks_resp.raise_for_status()
    picks = picks_resp.json().get("picks", [])

    data = _bootstrap()
    by_id = {p["id"]: p for p in data["elements"]}
    squad = [
        {
            "player": by_id[pk["element"]]["web_name"],
            "is_captain": pk["is_captain"],
            "on_bench": pk["position"] > 11,
        }
        for pk in picks if pk["element"] in by_id
    ]
    return {
        "manager": info.get("name"),
        "overall_rank": info.get("summary_overall_rank"),
        "gameweek": current_gw,
        "squad": squad,
    }
