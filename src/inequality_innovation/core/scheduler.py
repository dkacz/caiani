from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List

import numpy as np

STEP_NAMES = [
    "production_planning",
    "labor_demand",
    "prices_and_wages",
    "capacity_investment",
    "capital_market_choice",
    "credit_demand",
    "credit_supply",
    "labor_markets",
    "production",
    "rnd_activity",
    "capital_delivery",
    "consumption_market",
    "finance_and_repayments",
    "wages_and_dole",
    "taxes",
    "dividends",
    "deposit_market_selection",
    "bond_purchases",
    "cash_advances",
]


@dataclass
class Event:
    t: int
    step: str
    idx: int


class Simulation:
    def __init__(self, hooks: Dict[str, Callable] | None = None):
        self.hooks: Dict[str, Callable] = hooks or {}
        self.event_log: List[Event] = []
        self._seed = 0
        self.rng = np.random.default_rng(0)
        # One substream per step for deterministic per-step randomness
        self._streams: Dict[str, np.random.Generator] = {}

    def _init_rng(self, seed: int):
        self._seed = int(seed)
        ss = np.random.SeedSequence(self._seed)
        child_seqs = ss.spawn(len(STEP_NAMES))
        self._streams = {name: np.random.default_rng(cs) for name, cs in zip(STEP_NAMES, child_seqs)}
        self.rng = np.random.default_rng(ss)

    def run(self, periods: int, seed: int = 0, config: dict | None = None):
        self._init_rng(seed)
        self.event_log.clear()
        for t in range(periods):
            for i, step in enumerate(STEP_NAMES):
                func = self.hooks.get(step)
                self.event_log.append(Event(t=t, step=step, idx=i))
                if func:
                    func(t, self._streams[step])
        return True

    def get_event_log(self) -> List[Event]:
        return list(self.event_log)
