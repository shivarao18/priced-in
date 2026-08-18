"""Tool schemas + dispatch. Tool descriptions are prompts -- fix routing there first."""

import json

from app import fpl_client, odds_client
from app.parlay import analyze_parlay

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "parlay_math",
            "description": (
                "Exact odds math for a bet or parlay: combined odds, breakeven probability "
                "(what the payout is pricing), estimated true probability after bookmaker "
                "margin, and expected value if a stake is given. ALWAYS use this before "
                "stating any probability or payout number -- never compute odds yourself. "
                "Works for a single bet (one leg) too."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "legs": {
                        "type": "array",
                        "description": "One entry per leg with american OR decimal odds.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "american": {
                                    "type": "number",
                                    "description": "American odds, e.g. -150 or +200",
                                },
                                "decimal": {
                                    "type": "number",
                                    "description": "Decimal odds, e.g. 2.50",
                                },
                            },
                            "required": ["name"],
                        },
                    },
                    "stake": {"type": "number", "description": "Optional stake in dollars."},
                },
                "required": ["legs"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_epl_odds",
            "description": (
                "Current Premier League match odds (h2h + totals, both sides of each market). "
                "Use to check what the market already prices for a match the user mentions. "
                "Response includes source: 'live' or 'sample' -- if sample, SAY SO in your answer."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "match_query": {
                        "type": "string",
                        "description": "Team name to filter by, e.g. 'Arsenal'. Omit for all.",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fpl_player_lookup",
            "description": (
                "Official FPL data for one player: price, form, total points, ownership %, "
                "expected goals/assists (xG/xA), injury news. Use for any claim about a "
                "player's form, value, or fitness -- especially to puncture eye-test takes."
            ),
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "Player name."}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fpl_my_team",
            "description": (
                "A manager's public FPL squad by Team ID (the number in their FPL points-page "
                "URL): current picks, captain, bench, overall rank. Use when auditing someone's "
                "actual team decisions."
            ),
            "parameters": {
                "type": "object",
                "properties": {"team_id": {"type": "integer"}},
                "required": ["team_id"],
            },
        },
    },
]


def dispatch(name: str, arguments: dict) -> str:
    """Errors are returned as content so the model can read them and retry."""
    try:
        if name == "parlay_math":
            return json.dumps(analyze_parlay(arguments["legs"], arguments.get("stake")))
        if name == "get_epl_odds":
            return json.dumps(odds_client.get_epl_odds(arguments.get("match_query")))
        if name == "fpl_player_lookup":
            return json.dumps(fpl_client.player_lookup(arguments["name"]))
        if name == "fpl_my_team":
            return json.dumps(fpl_client.my_team(int(arguments["team_id"])))
        return json.dumps({"error": f"Unknown tool: {name}"})
    except Exception as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"})
