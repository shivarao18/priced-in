"""Deterministic odds math -- the flagship tool.

The model is NEVER trusted with arithmetic; every number in a roast comes
from here. Pure stdlib, fully unit-tested.

Honest-assumption note (you will be challenged on this in public): without
both sides of a market we can't compute the exact vig, so fair probability
uses an assumed bookmaker margin per leg (default 5%, typical for football
match markets). ROADMAP Phase 5 replaces this with true overround extracted
from both sides via the odds API. The output labels the estimate as such.
"""

import math

DEFAULT_MARGIN_PER_LEG = 0.05


def american_to_decimal(american: float) -> float:
    if -100 < american < 100:
        raise ValueError(f"Invalid american odds {american}: must be >= +100 or <= -100.")
    if american > 0:
        return 1 + american / 100
    return 1 + 100 / abs(american)


def decimal_to_implied(decimal_odds: float) -> float:
    if decimal_odds <= 1:
        raise ValueError(f"Invalid decimal odds {decimal_odds}: must be > 1.")
    return 1 / decimal_odds


def analyze_leg(name: str, american: float | None = None, decimal: float | None = None,
                margin: float = DEFAULT_MARGIN_PER_LEG) -> dict:
    if decimal is None:
        if american is None:
            raise ValueError(f"Leg '{name}': provide american or decimal odds.")
        decimal = american_to_decimal(american)
    implied = decimal_to_implied(decimal)
    fair = implied / (1 + margin)
    return {
        "name": name,
        "decimal_odds": round(decimal, 4),
        "implied_probability": round(implied, 4),
        "est_fair_probability": round(fair, 4),
    }


def analyze_parlay(legs: list[dict], stake: float | None = None,
                   margin_per_leg: float = DEFAULT_MARGIN_PER_LEG) -> dict:
    """legs: [{"name": str, "american": float} or {"name": str, "decimal": float}]"""
    if not legs:
        raise ValueError("A parlay needs at least one leg.")
    analyzed = [
        analyze_leg(
            leg.get("name", f"leg {i + 1}"),
            american=leg.get("american"),
            decimal=leg.get("decimal"),
            margin=margin_per_leg,
        )
        for i, leg in enumerate(legs)
    ]
    combined_decimal = math.prod(l["decimal_odds"] for l in analyzed)
    breakeven = 1 / combined_decimal  # the win rate the payout is pricing you at
    est_true = math.prod(l["est_fair_probability"] for l in analyzed)

    result = {
        "legs": analyzed,
        "combined_decimal_odds": round(combined_decimal, 4),
        "payout_multiple": round(combined_decimal, 2),
        "breakeven_probability": round(breakeven, 4),
        "est_true_probability": round(est_true, 4),
        "est_edge_donated": round(breakeven - est_true, 4),
        "assumption": f"fair probabilities assume a {margin_per_leg:.0%} bookmaker "
                      "margin per leg (estimate; see Phase 5 for exact vig)",
        "plain_english": (
            f"Paid as if this hits {breakeven:.1%} of the time; "
            f"estimated true chance ~{est_true:.1%}."
        ),
    }
    if stake is not None:
        result["stake"] = stake
        result["payout_if_won"] = round(stake * combined_decimal, 2)
        result["expected_value"] = round(stake * (est_true * combined_decimal - 1), 2)
    return result
