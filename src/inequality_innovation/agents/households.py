from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Household:
    """Minimal household agent for T7 tests.

    Implements:
    - Reservation wage update with unemployment memory `tu` (employment_wage_lag)
    - Consumption with persistence and class-specific propensity to consume
    """

    cls: str  # 'workers'|'managers'|'researchers'|'top_managers'
    propensity: float
    persistence: float
    tu: int  # unemployment memory (employment_wage_lag)

    deposits: float = 0.0
    last_consumption: float = 0.0
    reservation_wage: float = 1.0

    def update_reservation_wage(self, employed: bool) -> float:
        """Update reservation wage using a simple memory rule.

        If unemployed, reduce reservation wage gradually with memory tu.
        If employed, allow a mild increase toward the current level.
        """
        if self.tu <= 0:
            self.tu = 1
        if employed:
            # mild upward adjustment with long memory
            self.reservation_wage *= (1.0 + 0.1 / self.tu)
        else:
            # stronger downward adjustment when unemployed
            self.reservation_wage *= max(0.0, 1.0 - 1.0 / self.tu)
        return self.reservation_wage

    def desired_consumption(self, income: float) -> float:
        """Consumption with persistence and class propensity; budget-constrained.

        c_t = persistence * c_{t-1} + propensity * income
        budget = deposits + income
        """
        raw = self.persistence * self.last_consumption + self.propensity * income
        budget = self.deposits + income
        cons = min(raw, max(0.0, budget))
        self.last_consumption = cons
        # Deduct from deposits what income doesn't cover
        gap = cons - income
        if gap > 0:
            self.deposits = max(0.0, self.deposits - gap)
        else:
            # save surplus income
            self.deposits += (-gap)
        return cons

