from inequality_innovation.core.matching import (
    prob_switch_goods,
    prob_switch_deposit,
    prob_switch_loan,
)


def test_goods_switching_monotone():
    th = 0.15
    p_cur = 1.00
    # Alternative prices from slightly cheaper to much cheaper
    alts = [0.99, 0.95, 0.90, 0.80]
    probs = [prob_switch_goods(p_cur, a, th) for a in alts]
    assert all(probs[i] <= probs[i + 1] for i in range(len(probs) - 1))


def test_deposit_switching_monotone():
    th = 0.15
    r_cur = 0.01
    alts = [0.011, 0.02, 0.03, 0.05]
    probs = [prob_switch_deposit(r_cur, a, th) for a in alts]
    assert all(probs[i] <= probs[i + 1] for i in range(len(probs) - 1))


def test_loan_switching_monotone():
    th = 0.15
    r_cur = 0.05
    alts = [0.049, 0.04, 0.03, 0.01]
    probs = [prob_switch_loan(r_cur, a, th) for a in alts]
    assert all(probs[i] <= probs[i + 1] for i in range(len(probs) - 1))

