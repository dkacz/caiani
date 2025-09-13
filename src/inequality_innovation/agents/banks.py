from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Bank:
    """Simplified bank with loan/deposit rate rules and amortization.

    This is a minimal implementation to support unit tests for monotonicity
    and amortization reconciliation; not a full balance-sheet model.
    """

    base_loan_rate: float = 0.0075
    base_deposit_rate: float = 0.0025
    liquidity_target: float = 0.10  # target reserves/deposits ratio

    def loan_rate(self, borrower_risk: float) -> float:
        """Higher risk → higher loan rate (linear premium)."""
        return self.base_loan_rate + 0.01 * max(0.0, borrower_risk)

    def deposit_rate(self, liquidity_gap: float) -> float:
        """Higher liquidity gap (below target) → higher deposit rate to attract funds."""
        return self.base_deposit_rate + 0.02 * max(0.0, liquidity_gap)

    @staticmethod
    def amortize_annuity(principal: float, annual_rate: float, periods: int) -> list[float]:
        """Return principal outstanding after each period for a level-payment loan.

        Simple annuity formula on a per-period rate (annual_rate is per-period here for tests).
        """
        if periods <= 0:
            return [0.0]
        r = annual_rate
        if r == 0:
            payment = principal / periods
        else:
            payment = principal * (r * (1 + r) ** periods) / ((1 + r) ** periods - 1)
        bal = principal
        schedule: list[float] = []
        for _ in range(periods):
            interest = bal * r
            principal_pay = payment - interest
            bal = max(0.0, bal - principal_pay)
            schedule.append(bal)
        return schedule

