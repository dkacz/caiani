from inequality_innovation.agents.firms_c import ConsumptionFirm
from inequality_innovation.agents.firms_k import CapitalFirm


def test_pricing_monotonicity_consumption():
    cf = ConsumptionFirm()
    u_cost = 1.0
    # Positive sales gap should lift price; positive inventory gap should lower
    p1 = cf.update_price(unit_labor_cost=u_cost, inventory_gap=0.0, sales_gap=0.2)
    p2 = cf.update_price(unit_labor_cost=u_cost, inventory_gap=0.2, sales_gap=0.0)
    assert p1 > p2


def test_investment_responsive():
    cf = ConsumptionFirm()
    i_low = cf.investment_demand(utilization=0.7, cashflow_rate=0.02)
    i_high = cf.investment_demand(utilization=0.9, cashflow_rate=0.06)
    assert i_high > i_low


def test_vintage_ranking_deterministic():
    kf = CapitalFirm()
    kf.add_vintage(1.0)
    kf.add_vintage(1.2)
    kf.add_vintage(0.9)
    # Higher productivity first
    order = kf.utilization_order()
    assert order[0][0] >= order[1][0] >= order[2][0]

