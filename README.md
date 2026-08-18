# Priced In — the agent that talks you out of bad bets

An LLM agent for football bettors and FPL managers that does the opposite of every tipster tool: it takes your bet thesis or FPL decision, stress-tests the reasoning against odds math and data, names the cognitive bias it finds, and roasts you about it — with receipts.

> **You:** "6-leg parlay tonight. Arsenal ML, Haaland anytime, over 2.5 in the Merseyside derby..."
>
> **Priced In:** "You're being paid like this hits 15% of the time. It hits 8%. You've invented a 7% donation to the bookmaker and called it a strategy. Here's the math, leg by leg..."

**Core thesis:** your betting edge is never "Arsenal are good" — the bookmaker's models knew that before you woke up. The agent decomposes your reasoning into claims, checks whether each one is public information (public = priced in), names the bias driving the pick, and never — ever — gives you a tip of its own. It sells skepticism in a market that only sells hope.

**Two audit modes, one agent:**
- **Bet thesis audit** — parlay/single-bet math (implied probability, vig, compounding), priced-in analysis, bias detection
- **FPL decision audit** — your transfer/captain reasoning vs. actual data ("you've captained Salah six straight weeks out of fear, not fixtures")

**The line it never crosses:** distress detection is a first-class guardrail. Language signaling loss-chasing or financial distress instantly kills the banter and switches the agent to a straight, supportive mode with real resources. Roasting a recreational parlay is comedy; roasting someone chasing rent money is harm. The mode switch is deterministic, tested, and eval-gated.

Season context: built for the 2026/27 Premier League season (GW1: Aug 21, 2026). The plan lives in [ROADMAP.md](ROADMAP.md).

## Architecture

```
Client ──> FastAPI /audit
              │
              ▼
     Distress check (app/guardrails.py)  ── match ──> SUPPORT persona (no banter, resources)
              │ no match
              ▼
     Agent loop, ROAST persona (app/agent.py)
        tools:
          parlay_math            pure deterministic odds math (the flagship)
          get_odds               the-odds-api client (bundled sample data if no key)
          fpl_player_lookup      official FPL API (free, public, cached)
          fpl_my_team            any manager's public team via Team ID
              │
              ▼
     logs/trajectories.jsonl ──> evals/run_evals.py (math + bias + persona + distress gates)
```

Zero infrastructure: no database, no docker compose. The FPL API is free, odds fall back to bundled sample data, logs are JSONL. One `uvicorn` process. (This is deliberate — solo-maintainable after any subscription ends.)

## Quickstart

Prereqs: Python 3.11+, an OpenAI API key. An [the-odds-api.com](https://the-odds-api.com/) key is optional (free tier: 500 req/mo); without it, the odds tool serves bundled sample data clearly marked as such.

```bash
cp .env.example .env        # add OPENAI_API_KEY
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Try the flagship:

```bash
curl -s localhost:8000/audit -X POST -H 'content-type: application/json' -d '{
  "session_id": "demo",
  "message": "Putting $50 on a parlay: Arsenal ML at -150, Haaland anytime at -120, and over 2.5 goals at +100. This is free money."
}' | python -m json.tool
```

Run evals / tests / MCP server:

```bash
python evals/run_evals.py     # math, bias-detection, persona, and distress gates
pytest && ruff check .
python -m mcp_server.server   # expose parlay_math + data tools to any MCP client
```

## Why this project exists (the resume story)

This is the live-product project from `../profile-roadmap.md` (the `smartspend-agent` repo remains as the architectural reference implementation). What it demonstrates that no FPL/betting tool on the market does:

1. **Persona engineering with evals** — roast intensity calibration, "punch at the decision, never the person," tone consistency as CI-gated rubric criteria. Public examples of persona evals basically don't exist; this builds one.
2. **Safety guardrails with teeth** — deterministic distress detection driving a persona switch, eval-gated so a regression that roasts a vulnerable user fails the build.
3. **Honest epistemics as product** — the agent says "I can't tell you this bet loses; I can tell you your reasons are already in the price." That line is enforced by eval criteria.
4. **Deterministic math under a nondeterministic model** — all numbers come from tools; the model is never trusted with arithmetic; evals verify it.

## Making this its own GitHub repo

```bash
cd priced-in
git init && git add -A && git commit -m "Initial scaffold"
gh repo create priced-in --public --source=. --push
```
