from inequality_innovation.core.scheduler import Simulation, STEP_NAMES


def test_order_and_calls():
    calls = []
    hooks = {name: (lambda t, rng, n=name: calls.append(n)) for name in STEP_NAMES}
    sim = Simulation(hooks)
    assert sim.run(1, seed=1) is True
    assert calls == STEP_NAMES


def test_determinism_across_runs():
    hooks = {name: (lambda t, rng: None) for name in STEP_NAMES}
    sim1 = Simulation(hooks)
    sim2 = Simulation(hooks)
    sim1.run(3, seed=123)
    sim2.run(3, seed=123)
    log1 = [(e.t, e.step, e.idx) for e in sim1.get_event_log()]
    log2 = [(e.t, e.step, e.idx) for e in sim2.get_event_log()]
    assert log1 == log2
