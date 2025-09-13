"""
Configuration schema for baseline parameters.

This captures key baseline parameters from Caiani–Russo–Gallegati (2017),
"Does Inequality Hamper Innovation and Growth? An AB-SFC Analysis".
Values are mapped from the vendored Java model configuration
(`Model/modelInnovationDistribution3.xml`) and align with Table 1
and Section 4 of the paper.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import BaseModel, Field, ConfigDict, NonNegativeInt, PositiveFloat


class Meta(BaseModel):
    """Meta run controls (seed, horizon)."""

    seed: int = Field(1, description="PRNG seed")
    periods: NonNegativeInt = Field(1000, description="Simulation horizon (periods)")


class HouseholdPropensities(BaseModel):
    """Average propensities to consume by class (α values).

    Paper: Table 1; α = {0.95, 0.85, 0.85, 0.75} (workers, managers, researchers, top managers).
    Model groups managers+researchers for the propensity parameter.
    """

    workers: float
    managers_researchers: float
    top_managers: float


class HouseholdConsumption(BaseModel):
    persistence: float = Field(..., description="Consumption persistence parameter")
    propensity: HouseholdPropensities


class HouseholdWageFormation(BaseModel):
    employment_wage_lag: NonNegativeInt = Field(4, description="Unemployment memory (tu)")
    adaptive: Dict[str, float] = Field(default_factory=dict)


class Households(BaseModel):
    consumption: HouseholdConsumption
    wage_formation: HouseholdWageFormation


class PopulationHouseholds(BaseModel):
    workers: NonNegativeInt
    managers: NonNegativeInt
    top_managers: NonNegativeInt
    researchers: NonNegativeInt
    shares: Dict[str, float]


class PopulationFirms(BaseModel):
    consumption: NonNegativeInt
    capital: NonNegativeInt


class Population(BaseModel):
    households: PopulationHouseholds
    firms: PopulationFirms
    banks: NonNegativeInt
    government: NonNegativeInt
    central_bank: NonNegativeInt


class BankRates(BaseModel):
    loan: float
    deposit: float
    advances: float
    reserve: float
    bond: float


class Banks(BaseModel):
    count: NonNegativeInt
    rates: BankRates
    risk_aversion: Dict[str, float]


class GovernmentDeficit(BaseModel):
    adjustment_parameter: float
    deficit_lower_threshold: float
    deficit_upper_threshold: float
    multiplying_factor: float


class GovernmentTaxes(BaseModel):
    profit: float
    income: float
    wealth: float
    progressiveness_exponent: float = Field(0.0, description="θ baseline")
    strategy: int = 2
    lag: int = 0


class Government(BaseModel):
    unemployment_benefit: float
    labor_turnover: float
    bonds_interest_rate: float
    deficit_management: GovernmentDeficit
    taxes: GovernmentTaxes


class Matching(BaseModel):
    switching_thresholds: Dict[str, float]


class Distributions(BaseModel):
    folded_normal: Dict[str, float]
    beta: Dict[str, float]
    uniform: Dict[str, float]


class FirmsPricing(BaseModel):
    markup: float
    threshold: float
    adaptive_parameter: float
    distribution_stdev: float


class FirmsInvestment(BaseModel):
    target_capacity_utilization: float
    target_cash_flow: float
    capacity_weight: float
    cashflow_rate_weight: float


class FirmsConsumption(BaseModel):
    inventory_share: float
    pricing: FirmsPricing
    investment: FirmsInvestment
    loan_length: NonNegativeInt
    loan_amortization_type: NonNegativeInt


class FirmsCapital(BaseModel):
    loan_length: NonNegativeInt
    loan_amortization_type: NonNegativeInt
    capital_amortization: NonNegativeInt
    capital_duration: NonNegativeInt
    capital_productivity: float
    labor_productivity: float
    shares: Dict[str, float]
    pricing: FirmsPricing
    rnd: Dict[str, float]


class Firms(BaseModel):
    consumption: FirmsConsumption
    capital: FirmsCapital


class BaselineConfig(BaseModel):
    """Top-level baseline configuration model.

    Covers the main parameters required for the baseline per Table 1 and
    Section 4. Extra fields are allowed to accommodate future extensions.
    """

    model_config = ConfigDict(extra="allow")

    meta: Meta
    population: Population
    households: Households
    banks: Banks
    government: Government
    matching: Matching
    distributions: Distributions
    firms: Firms
    misc: Optional[Dict[str, float]] = None


def load_config(name: str | Path) -> Dict[str, Any]:
    """Load YAML config by name or path and validate against BaselineConfig.

    If `name` is a bare name (e.g., "baseline"), load from package config dir.
    Returns the parsed dict for convenience.
    """
    if isinstance(name, Path) or ("/" in str(name)):
        p = Path(name)
    else:
        p = (
            Path(__file__).with_name("baseline.yaml")
            if str(name) == "baseline"
            else Path(__file__).with_name(f"{name}.yaml")
        )
    with p.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    # Validate full shape
    BaselineConfig(**data)
    return data
