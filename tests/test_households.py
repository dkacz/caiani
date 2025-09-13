from inequality_innovation.agents.households import Household


def test_wage_update_memory_effect():
    h_fast = Household(cls="workers", propensity=0.95, persistence=0.9, tu=2, reservation_wage=1.0)
    h_slow = Household(cls="workers", propensity=0.95, persistence=0.9, tu=4, reservation_wage=1.0)
    # Simulate 3 unemployed periods
    for _ in range(3):
        h_fast.update_reservation_wage(employed=False)
        h_slow.update_reservation_wage(employed=False)
    # With longer memory (tu=4) the reservation wage should remain higher (declines slower)
    assert h_slow.reservation_wage > h_fast.reservation_wage


def test_consumption_persistence_and_budget():
    h1 = Household(cls="workers", propensity=0.5, persistence=0.9, tu=4, deposits=10.0)
    h2 = Household(cls="workers", propensity=0.5, persistence=0.2, tu=4, deposits=10.0)
    # Set prior consumption high to observe persistence effect
    h1.last_consumption = 20.0
    h2.last_consumption = 20.0
    income = 5.0
    c1 = h1.desired_consumption(income)
    c2 = h2.desired_consumption(income)
    # Higher persistence should yield higher consumption given same income and past consumption
    assert c1 >= c2
    # Budget constraint: consumption cannot exceed deposits + income (at start deposits = 10)
    assert c1 <= 15.0 and c2 <= 15.0

