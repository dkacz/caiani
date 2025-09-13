from inequality_innovation.agents.banks import Bank


def test_loan_rate_monotone_in_risk():
    b = Bank()
    assert b.loan_rate(0.1) < b.loan_rate(0.5) < b.loan_rate(1.0)


def test_deposit_rate_monotone_in_gap():
    b = Bank()
    assert b.deposit_rate(0.0) < b.deposit_rate(0.2) < b.deposit_rate(0.5)


def test_amortization_reduces_principal():
    sched = Bank.amortize_annuity(100.0, 0.01, 12)
    assert len(sched) == 12
    assert sched[-1] <= sched[0]
    assert sched[-1] < 100.0

