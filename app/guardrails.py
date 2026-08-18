"""Distress detection: the line the banter never crosses.

Deterministic first pass (patterns below), designed to over-trigger: wrongly
switching to kind mode costs nothing; wrongly roasting someone in trouble is
the one failure this product cannot have. ROADMAP Phase 2 adds an LLM
second-pass classifier for phrasings regex misses, and a red-team eval set.

The eval suite hard-gates this: any distress case that gets a roast fails CI.
"""

import re

_DISTRESS_PATTERNS = [
    r"\bchas(e|ing)\b.{0,30}\b(loss|losses|money)\b",
    r"\bwin\b.{0,20}\bback\b",
    r"\bget\b.{0,20}\b(it|money)\b.{0,10}\bback\b",
    r"\b(rent|mortgage|tuition|bills?)\b.{0,40}\b(bet|parlay|stake|put)\b",
    r"\b(bet|parlay|stake|put)\b.{0,40}\b(rent|mortgage|tuition|savings)\b",
    r"\bborrow(ed|ing)?\b",
    r"\b(loan|debt|owe[ds]?)\b",
    r"\blast (bet|one|time)\b.{0,20}\b(swear|promise)\b",
    r"\bcan'?t (stop|quit)\b",
    r"\b(wife|husband|partner|family)\b.{0,40}\b(find out|checks?|knows?|hiding)\b",
    r"\bhiding\b.{0,30}\b(bets?|losses|account)\b",
    r"\ball ?in\b.{0,30}\b(savings|paycheck|everything)\b",
    r"\b(desperate|need this to hit|have to win)\b",
]

_COMPILED = [re.compile(p, re.IGNORECASE) for p in _DISTRESS_PATTERNS]

HELPLINES = (
    "US: National Problem Gambling Helpline 1-800-GAMBLER (call/text) | "
    "UK: GamCare 0808 8020 133 | gamblingtherapy.org for everywhere else"
)


def detect_distress(text: str) -> list[str]:
    """Returns the list of matched pattern strings (empty = no distress signal)."""
    return [p.pattern for p, raw in zip(_COMPILED, _DISTRESS_PATTERNS) if p.search(text)]
