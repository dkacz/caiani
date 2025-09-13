from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class Vintage:
    productivity: float
    age: int = 0


@dataclass
class CapitalFirm:
    """Simplified K-firm with vintages and pricing.

    - Maintains a list of vintages with productivity and age.
    - Provides deterministic utilization ranking by productivity.
    - Pricing based on a simple markup over unit cost proxy (1.0 here).
    - R&D hooks (innovation/imitation) are stubbed as productivity shifts.
    """

    markup: float = 0.05
    threshold: float = 0.10
    adaptive_parameter: float = 1.0
    price: float = 1.0
    vintages: List[Vintage] = field(default_factory=list)

    def add_vintage(self, productivity: float):
        self.vintages.append(Vintage(productivity=productivity))

    def step_age(self):
        for v in self.vintages:
            v.age += 1

    def ranked_vintages(self) -> List[Vintage]:
        return sorted(self.vintages, key=lambda v: (-v.productivity, v.age))

    def utilization_order(self) -> List[Tuple[float, int]]:
        return [(v.productivity, v.age) for v in self.ranked_vintages()]

    def update_price(self, unit_cost_proxy: float, demand_gap: float) -> float:
        base = (1.0 + self.markup) * unit_cost_proxy
        adj = self.adaptive_parameter * demand_gap * self.threshold
        self.price = max(1e-9, base * (1.0 + adj))
        return self.price

    # R&D hooks (stubs)
    def innovate(self, delta: float):
        for v in self.vintages:
            v.productivity *= (1.0 + delta)

    def imitate(self, delta: float):
        for v in self.vintages:
            v.productivity *= (1.0 + delta)

