"""Matching protocol & switching rules (T6).

Implements simple, monotone switching probabilities for:
- Goods market: lower price preferred (cheapest supplier with switching)
- Deposits market: higher deposit rate preferred (most paying deposit)
- Loans market: lower loan rate preferred (cheapest lender)

Thresholds come from config (baseline.yaml -> matching.switching_thresholds).
These rules provide deterministic, testable monotonicity properties.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _prob_from_delta(delta: float, threshold: float, steepness: float = 20.0) -> float:
    """Map a benefit delta and threshold to a switch probability via logistic.

    - delta > threshold -> higher probability to switch
    - delta < threshold -> lower probability to switch
    """
    return _sigmoid(steepness * (delta - threshold))


def prob_switch_goods(current_price: float, alt_price: float, threshold: float) -> float:
    """Probability to switch to an alternative supplier offering a cheaper price.

    delta is normalized price improvement: (current - alt) / max(current, eps)
    """
    eps = 1e-12
    improve = max(0.0, (current_price - alt_price) / max(current_price, eps))
    return _prob_from_delta(improve, threshold)


def prob_switch_deposit(current_rate: float, alt_rate: float, threshold: float) -> float:
    """Probability to switch deposits to a higher-paying bank.

    delta is rate improvement: max(0, alt - current)
    """
    improve = max(0.0, alt_rate - current_rate)
    return _prob_from_delta(improve, threshold)


def prob_switch_loan(current_rate: float, alt_rate: float, threshold: float) -> float:
    """Probability to switch lenders to a cheaper loan offer.

    delta is rate improvement: max(0, current - alt)
    """
    improve = max(0.0, current_rate - alt_rate)
    return _prob_from_delta(improve, threshold)


@dataclass
class SwitchingThresholds:
    cheapest_lender: float = 0.15
    most_paying_deposit: float = 0.15
    cheapest_good_supplier: float = 0.15
    best_quality_price_capital_supplier: float = 0.05

