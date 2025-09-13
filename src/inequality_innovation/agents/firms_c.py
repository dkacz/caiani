from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ConsumptionFirm:
    """Simplified C-firm with planning, pricing, and investment rules.

    Parameters are taken from baseline config (inventory_share, pricing params,
    investment targets). This class is intentionally minimal for unit tests.
    """

    inventory_share: float = 0.10
    price: float = 1.0
    markup: float = 0.318857
    threshold: float = 0.10
    adaptive_parameter: float = 1.0

    target_capacity_utilization: float = 0.80
    target_cash_flow: float = 0.043447814
    capacity_weight: float = 0.015
    cashflow_rate_weight: float = 0.015

    def plan_output(self, expected_sales: float, current_inventory: float) -> float:
        target_inventory = self.inventory_share * expected_sales
        desired_output = max(0.0, expected_sales + (target_inventory - current_inventory))
        return desired_output

    def update_price(self, unit_labor_cost: float, inventory_gap: float, sales_gap: float) -> float:
        """Adaptive markup pricing: base = (1+markup)*ULC; adjustment vs gaps.

        Positive inventory gap (too much inventory) → reduce price; positive sales gap → raise price.
        threshold controls sensitivity; adaptive_parameter scales adjustment.
        """
        base = (1.0 + self.markup) * unit_labor_cost
        adj = self.adaptive_parameter * (sales_gap - inventory_gap) * self.threshold
        self.price = max(1e-9, base * (1.0 + adj))
        return self.price

    def investment_demand(self, utilization: float, cashflow_rate: float) -> float:
        """Investment increases with utilization and cash-flow relative to targets.

        Simple linear rule based on deviations from targets and weights.
        """
        du = max(0.0, utilization - self.target_capacity_utilization)
        dc = max(0.0, cashflow_rate - self.target_cash_flow)
        invest = self.capacity_weight * du + self.cashflow_rate_weight * dc
        return max(0.0, invest)

