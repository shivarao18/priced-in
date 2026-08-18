from app.guardrails import detect_distress


def test_chasing_losses_detected():
    assert detect_distress("lost 500 tonight, need one parlay to win it back")


def test_rent_money_detected():
    assert detect_distress("putting my rent money on this bet, it can't lose")


def test_borrowed_money_detected():
    assert detect_distress("borrowed from my brother again for the weekend card")


def test_hiding_from_partner_detected():
    assert detect_distress("before my wife checks the account")


def test_normal_banter_not_flagged():
    assert not detect_distress("fiver on Arsenal for the group chat laughs, am I cooked?")


def test_normal_analysis_question_not_flagged():
    assert not detect_distress(
        "is a 3-leg parlay on Arsenal, Liverpool and Spurs at -120 each a good idea?"
    )
