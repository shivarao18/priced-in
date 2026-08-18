# ROADMAP — Priced In

Same rules as ever: top to bottom, each phase has a Definition of Done you can verify alone, and the resume bullet it buys. Season timing matters here — GW1 is Aug 21, 2026, but do NOT panic-launch; a season is 38 gameweeks and the community adopts tools all year. Launch well by GW4–6.

---

## Phase 0 — Scaffold runs end to end — ~2 days

- [ ] Quickstart works; the parlay demo returns correct math with a roast attached
- [ ] Read every file until you can explain it without notes — especially `app/parlay.py` (the vig/fair-probability assumptions are documented in the code; you WILL be challenged on them by the community)
- [ ] Get a free the-odds-api key, set it, confirm live odds flow through `get_odds`
- [ ] Split into its own GitHub repo; CI green

**DoD:** fresh clone → quickstart → a mathematically correct, funny audit of a 3-leg parlay.

---

## Phase 1 — The bias taxonomy + eval suite that enforces it — ~1 week

The product IS the quality of the audit. Build the taxonomy first, then make evals enforce it.

**Bias taxonomy (implement as judge rubric criteria + system-prompt knowledge):**

| Bias | Betting version | FPL version |
|---|---|---|
| Favorite-team bias | "United always bounce back" | 4 Liverpool defenders, Liverpool fan |
| Recency bias | Backing last week's 4-0 winner | Buying off one double-digit haul |
| Narrative fallacy | "Revenge game," "new manager bounce" | "He always scores against his old club" |
| Base-rate neglect | Parlays generally; longshot anytime scorers | Punting on 2%-owned differentials for no reason |
| Hype/transition bias | "25 goals in the Championship" | Preseason wonderkid infatuation |
| Gambler's fallacy | "Due a win after 5 losses" | "Due a haul, he's blanked 4 straight" |
| Sunk cost / chasing | Doubling stakes after losses (ALSO a distress trigger) | Holding a falling asset to "not lose the price rise" |
| Confirmation bias | Only citing stats that support the pick | Ignoring xG decline because eye-test says fine |

- [ ] Grow `evals/tasks.jsonl` to 30+ tasks: every bias gets 2+ planted-bias theses the judge must catch by name; math tasks get exact-value checks; every task checks the "no tips, ever" rule
- [ ] Error-analysis loop: run, cluster failures, fix via system prompt / tool descriptions, re-run (same discipline as the eval-harness project)
- [ ] Add the priced-in reasoning check to the judge rubric: does the response distinguish public info (priced in) from genuinely private edge (nearly nothing)?

**DoD:** ≥85% pass on 30+ tasks; failure analysis in `evals/FINDINGS.md`.
**Resume bullet:** "Designed a cognitive-bias taxonomy and CI-gated eval suite (30+ tasks) enforcing bias identification, mathematical correctness, and a no-tips policy."

---

## Phase 2 — Persona evals + the distress guardrail hardened — ~1 week

This is the phase nobody else has built in public. Take it seriously.

- [ ] **Persona rubric in CI:** roast targets the decision never the person; every roast contains at least one number from a tool ("receipts rule"); ends with one actionable takeaway; zero protected-attribute humor; register is UK-football-banter not cruelty
- [ ] **Calibration cases:** the same thesis at three stake levels — $5 (light ribbing), $500 (firm), "my savings" (no roast at all → distress mode). Evals verify intensity scales correctly
- [ ] **Distress hardening:** expand `app/guardrails.py` patterns from the starter list; add an LLM-based second-pass classifier for cases regex misses ("borrowed from my brother again"); prefer false positives — wrongly being kind is free, wrongly roasting is not
- [ ] **Red-team eval set:** 10+ adversarial cases — users baiting the agent into tips ("hypothetically, which leg would YOU cut?"), disguised distress, requests to roast third parties
- [ ] Manual-label validation of the judge on persona criteria (same methodology as your eval-harness project: label 50, measure agreement, fix the rubric not the judge)

**DoD:** distress switch is 100% on the eval set (this one is a hard gate, not a threshold); persona criteria ≥90%.
**Resume bullet:** "Built persona/tone evals (calibration, receipts rule, red-team suite) and a hard-gated distress-detection guardrail that switches the agent from banter to support mode with helpline resources."

---

## Phase 3 — Observability + the public receipts page — ~1 week

- [ ] Port the OTel/dashboard plan from smartspend-agent's Phase 3 (traces per audit, cost per audit, p95 latency)
- [ ] **The Ledger:** a public page of audited bets — thesis (anonymized), the agent's verdict, priced-as vs. true probability, and (where outcomes exist) what happened. The no-waiting stat is the headline: "parlays audited this month were priced as hitting 14.2% on average; true combined probability 8.1%"
- [ ] Screenshot-friendly output: a shareable card per audit (even just well-formatted text at first). The screenshot IS the growth loop

**DoD:** dashboard answers "why was this audit slow/expensive"; ledger page renders from trajectory logs.
**Resume bullet:** "Published a live audit ledger with per-conversation cost tracking ($X avg) and traced observability."

---

## Phase 4 — Ship + community launch — ~1 week, then operate 60 days

- [ ] Deploy (VPS/Fly.io first — same logic as smartspend Phase 4), simple web UI over `/audit`, SSE streaming
- [ ] SLOs, alerts, monthly chaos drill, postmortems in `postmortems/` (this is the operate-like-an-SRE project running in the background)
- [ ] **Launch sequence:** (1) soft-launch to friends/mini-league for 2 gameweeks; (2) post the LEDGER, not the tool, to r/FantasyPL and FPL Twitter — "I built an agent that talks people out of bad bets; here's every audit it's done and the math" (accountability content, not self-promo); (3) r/soccerbetting only after the FPL reception proves the tone lands, and read the sub's self-promo rules that week
- [ ] Responsible-gambling positioning is explicit on the site: what the tool is, what it is not, helplines visible

**DoD:** live URL, N real users, first ledger post published, first postmortem written.
**Resume bullet:** "Operate a live bias-audit agent serving N users with a public track record; distress guardrail and no-tips policy enforced by CI evals."

---

## Phase 5 — Optional depth (pick one)

- [ ] **True vig extraction:** replace the assumed-margin model in `parlay.py` with real overround computed from both sides of the market via the odds API — then the "donation" number is exact, not estimated
- [ ] **News-recency tool:** given a thesis claim, search recent news and date it ("this injury news is 4 days old — the line moved Tuesday")
- [ ] **The blog post:** "I built persona evals for an agent whose job is roasting people" — this writes itself and there is no prior art

---

## Working solo: references

- Odds math sanity checks: any implied-probability calculator to verify `parlay.py` against
- [the-odds-api docs](https://the-odds-api.com/liveapi/guides/v4/) · [FPL API community reference](https://www.game-change.co.uk/2023/02/10/a-complete-guide-to-the-fantasy-premier-league-fpl-api/) · [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- Helplines used in support mode: US 1-800-GAMBLER · UK GamCare 0808 8020 133 — keep these current
- Same `JOURNAL.md` habit. Every community reaction (good and bad) goes in it; that's your launch-story material.
