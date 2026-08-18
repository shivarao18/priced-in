"""MCP server exposing Priced In's tools to any MCP client.

Run: python -m mcp_server.server   (stdio transport)
Note: this exposes the TOOLS (math + data), not the persona -- the roast lives
in the agent's system prompt, so MCP clients bring their own personality.
"""

import json

from mcp.server.fastmcp import FastMCP

from app import fpl_client, odds_client
from app.parlay import analyze_parlay

mcp = FastMCP("priced-in")


@mcp.tool()
def parlay_math(legs: list[dict], stake: float | None = None) -> str:
    """Exact odds math for a bet or parlay. legs: [{"name": str, "american": float}
    or {"name": str, "decimal": float}]. Returns combined odds, breakeven probability,
    estimated true probability after bookmaker margin, and EV if stake given."""
    try:
        return json.dumps(analyze_parlay(legs, stake))
    except Exception as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"})


@mcp.tool()
def get_epl_odds(match_query: str = "") -> str:
    """Current Premier League odds (h2h + totals). Source is 'live' with an
    ODDS_API_KEY configured, otherwise clearly-marked bundled sample data."""
    try:
        return json.dumps(odds_client.get_epl_odds(match_query or None))
    except Exception as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"})


@mcp.tool()
def fpl_player_lookup(name: str) -> str:
    """Official FPL data for one player: price, form, points, ownership, xG/xA, news."""
    try:
        return json.dumps(fpl_client.player_lookup(name))
    except Exception as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"})


@mcp.tool()
def fpl_my_team(team_id: int) -> str:
    """A manager's public FPL squad by Team ID: picks, captain, bench, overall rank."""
    try:
        return json.dumps(fpl_client.my_team(team_id))
    except Exception as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"})


if __name__ == "__main__":
    mcp.run()
