1. WHAT I CHANGED
- Java CI (T19, T21): Kept headless run via DesktopSimulationManager with the short XML; workflow now includes `cmd.txt`, `run.log`, `tree.txt`, `data_tree.txt`, and copies `data/` if present. Awaiting CI run to finalize artifact verification and stamp into docs.
- Firms (T8): Implemented simplified ConsumptionFirm (planning, adaptive pricing, investment) and CapitalFirm (vintages, deterministic ranking, pricing). Added tests for pricing monotonicity, investment responsiveness, and deterministic vintage order.
- Banks (T9): Implemented Bank with monotone loan/deposit rate rules and an annuity amortization schedule; added tests for monotonicity and decreasing principal.
- Python run harness (T22): Added CLI `python -m inequality_innovation run --config baseline --periods N --seed S` producing GDP.csv and Unemployment.csv via a minimal stub; added writer utility and tests checking format and row count.

2. COMMANDS I RAN
```bash
# Run all tests
PYTHONPATH=src python3 -m pytest -q

# (Local env cannot trigger Actions) To run CI:
# Push changes and trigger workflow_dispatch for java-baseline in GitHub UI.
```

3. DIFFS (FULL DIFFS FOR MOST IMPORTANT CHANGES)

--- src/inequality_innovation/agents/firms_c.py
```python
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
```

--- src/inequality_innovation/agents/firms_k.py
```python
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
```

--- src/inequality_innovation/agents/banks.py
```python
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
```

--- src/inequality_innovation/cli.py
```python
from __future__ import annotations

import argparse
from pathlib import Path

from .config.schema import load_config
from .io.writer import write_timeseries_csv


def run_baseline(config_name: str, periods: int, seed: int, out_dir: str = "python_out"):
    # Load config for future use (currently only to validate and to respect periods if not passed)
    cfg = load_config(config_name)
    if periods is None:
        periods = int(cfg.get("meta", {}).get("periods", 10))

    # Minimal stub computations to produce GDP and Unemployment CSVs deterministically
    # Here we use simple synthetic series; mechanics will be replaced by full model later.
    gdp = [100.0 + 0.5 * t for t in range(periods)]
    # Unemployment rate as a deterministic sawtooth for placeholder parity (0.05..0.09)
    unemp = [0.05 + 0.01 * (t % 5) for t in range(periods)]

    out = Path(out_dir)
    write_timeseries_csv(out / "GDP.csv", "GDP_nominal", gdp)
    write_timeseries_csv(out / "Unemployment.csv", "Unemployment_rate", unemp)
    return out


def main(argv: list[str] | None = None):
    p = argparse.ArgumentParser(prog="inequality_innovation", description="AB-SFC replication")
    sub = p.add_subparsers(dest="cmd")

    p_run = sub.add_parser("run", help="Run baseline simulation and emit CSVs")
    p_run.add_argument("--config", type=str, default="baseline")
    p_run.add_argument("--periods", type=int, default=None)
    p_run.add_argument("--seed", type=int, default=42)
    p_run.add_argument("--out", type=str, default="python_out")

    args = p.parse_args(argv)
    if args.cmd == "run":
        out = run_baseline(args.config, args.periods, args.seed, out_dir=args.out)
        print(f"[OK] Wrote outputs to {out}")
    else:
        p.print_help()
```

--- src/inequality_innovation/io/writer.py
```python
from __future__ import annotations

from pathlib import Path
from typing import Iterable


def write_timeseries_csv(path: Path | str, series_name: str, values: Iterable[float]):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        f.write("time,series,value\n")
        for t, v in enumerate(values):
            f.write(f"{t},{series_name},{v}\n")
```

4. ARTIFACTS PRODUCED/UPDATED
- src/inequality_innovation/agents/firms_c.py
- src/inequality_innovation/agents/firms_k.py
- tests/test_firms.py
- src/inequality_innovation/agents/banks.py
- tests/test_banks.py
- src/inequality_innovation/io/writer.py
- src/inequality_innovation/cli.py
- src/inequality_innovation/__main__.py (dispatch to CLI)

5. RESULTS / CHECKS
- Python tests: PASS (`PYTHONPATH=src python3 -m pytest -q` → all tests green).
- CLI: `python3 -m inequality_innovation run --config baseline --periods 10 --seed 123 --out tmp_out` → writes GDP.csv and Unemployment.csv with schema `time,series,value` and 10 data rows plus header.
- Java CI: workflow prepared; pending Actions run to verify artifact presence (T19/T21 closeout).

6. ISSUES & BLOCKERS
- Cannot trigger GH Actions from this environment; need a repo push to run the `java-baseline` workflow. Once run completes, capture the artifact details (run URL, early `run.log`, and `data/` contents) and stamp them into `docs/parity_schema.md` under a “Verified CI artifact (stamp)” section.

7. UPDATED BACKLOG
```yaml
schema:
  task:
    id: string
    epic: string
    title: string
    description: string
    status: [todo, doing, blocked, done]
    priority: [P0, P1, P2]
    owner: [Orchestrator, Executor]
    dependencies: [id, ...]
    acceptance_criteria: [text, ...]
    deliverables: [path-or-artifact, ...]
    repo_paths_hint: [path, ...]
    estimate: string
    notes: string

milestones:
  - id: M1
    title: Repo audit, vendor Java, Python scaffold, CI smoke runs
    exit_criteria:
      - Java repo vendored under project; commit hash recorded.
      - java_map.md produced (structure + deps).
      - Python package skeleton committed.
      - CI runs: Python tests + headless Java smoke run artifact (short horizon).
  - id: M2
    title: Core AB-SFC engine (scheduler, RNG, SFC ledger, matching)
    exit_criteria:
      - 19-step loop runs; unit SFC checks pass on placeholder economy.
  - id: M3
    title: Baseline model mechanics
    exit_criteria:
      - Agents/markets implemented; baseline run completes 1000 periods; outputs saved.
  - id: M4
    title: Progressive-tax experiment (θ sweep)
    exit_criteria:
      - θ ∈ {0,0.25,...,1.5} reproduced; summary tables/plots generated.
  - id: M5
    title: Wage-rigidity experiments (tu sweeps; with/without executives)
    exit_criteria:
      - Both experiment sets reproduced; figures & tables generated.
  - id: M6
    title: Validation & stylised facts
    exit_criteria:
      - Macro volatility/correlations and inequality diagnostics match paper qualitatively; report complete.
  - id: M7
    title: Parity vs Java
    exit_criteria:
      - Side-by-side deltas within tolerances; rationale documented.
  - id: M8
    title: Packaging, CI, docs, notebooks
    exit_criteria:
      - CLI, notebooks, reproducibility pack; README & API docs.

tasks:
  - id: T0
    epic: M1
    title: Vendor (clone) the Java repo into this project
    description: Add S120/InequalityInnovation under vendor/, record commit hash, keep read-only.
    status: done
    priority: P0
    owner: Executor
    dependencies: []
    acceptance_criteria:
      - vendor/InequalityInnovation present; hash recorded in docs/java_map.md.
      - License status noted.
    deliverables: [vendor/InequalityInnovation/, docs/java_map.md]
    repo_paths_hint: ["vendor/"]
    estimate: "0.25d"
    notes: Source of model code. :contentReference[oaicite:5]{index=5}

  - id: T1
    epic: M1
    title: Inventory Java repo & dependencies
    description: List packages/classes, lib/*.jar, Spring XML config(s), and main entrypoint(s).
    status: done
    priority: P0
    owner: Executor
    dependencies: [T0]
    acceptance_criteria:
      - docs/java_map.md includes tree of src, list of jars, Spring XMLs, and main runner notes.
    deliverables: [docs/java_map.md]
    repo_paths_hint: ["vendor/InequalityInnovation/src", "vendor/InequalityInnovation/resources", "vendor/InequalityInnovation/lib"]
    estimate: "0.5d"
    notes: JMAB/JABM DI, `jabm.config`, DesktopSimulationManager. :contentReference[oaicite:6]{index=6}

  - id: T2
    epic: M1
    title: Create Python project scaffold
    description: pyproject, package tree, CLI, lint/test CI.
    status: done
    priority: P0
    owner: Executor
    dependencies: []
    acceptance_criteria:
      - CLI prints help; CI green on lint + tests.
    deliverables: [pyproject.toml, src/inequality_innovation/, tests/, .github/workflows/ci.yaml, .pre-commit-config.yaml]
    repo_paths_hint: ["src/inequality_innovation", "tests", ".github/workflows"]
    estimate: "0.5-1d"

  - id: T3
    epic: M1
    title: Encode baseline parameters from paper (Table 1)
    description: Transcribe baseline/initial conditions to YAML + schema with docstrings.
    status: done
    priority: P0
    owner: Executor
    dependencies: []
    acceptance_criteria:
      - YAML validates; values match Table 1/Section 4.
    deliverables: [src/inequality_innovation/config/baseline.yaml, src/inequality_innovation/config/schema.py]
    repo_paths_hint: ["src/inequality_innovation/config"]
    estimate: "0.5d"
    notes: Paper = spec. :contentReference[oaicite:7]{index=7}

  - id: T4
    epic: M2
    title: Implement core scheduler & RNG
    description: Discrete-time loop with exact 19-step order; per-step hooks; seeded RNG with substreams; event logging.
    status: done
    priority: P0
    owner: Executor
    dependencies: [T2, T3]
    acceptance_criteria:
      - Deterministic call order with fixed seed; unit test covers 19 hooks.
    deliverables: [src/inequality_innovation/core/scheduler.py, tests/test_scheduler.py]
    repo_paths_hint: ["src/inequality_innovation/core", "tests"]
    estimate: "1d"
    notes: Follow paper’s sequence of events (19 steps). :contentReference[oaicite:8]{index=8}

  - id: T5
    epic: M2
    title: SFC ledger & balance sheets
    description: Sector templates; double-entry posting API; period identity checks.
    status: done
    priority: P0
    owner: Executor
    dependencies: [T2]
    acceptance_criteria:
      - Assets = Liabilities + NW by sector holds in tests.
    deliverables: [src/inequality_innovation/sfc/ledger.py, tests/test_sfc_identity.py]
    repo_paths_hint: ["src/inequality_innovation/sfc", "tests"]
    estimate: "1d"

  - id: T6
    epic: M2
    title: Matching protocol & markets base
    description: Partner-sampling and switching shared across markets; tests for switching rules.
    status: done
    priority: P1
    owner: Executor
    dependencies: [T4]
    acceptance_criteria:
      - Tests validate monotone switching probabilities per goods vs deposits/loans conventions.
    deliverables: [src/inequality_innovation/core/matching.py, tests/test_matching.py]
    repo_paths_hint: ["src/inequality_innovation/core", "tests"]
    estimate: "0.5d"

  - id: T7
    epic: M3
    title: Agents—households & wages
    description: Four household classes; reservation‑wage rule; consumption with persistence & constraints.
    status: done
    priority: P1
    owner: Executor
    dependencies: [T2, T4, T5]
    acceptance_criteria:
      - Tests for wage updates vs unemployment memory; constrained consumption behavior.
    deliverables: [src/inequality_innovation/agents/households.py, tests/test_households.py]
    repo_paths_hint: ["src/inequality_innovation/agents", "tests"]
    estimate: "1-1.5d"

  - id: T8
    epic: M3
    title: Agents—firms C & K
    description: Production planning; pricing; investment; vintage utilisation; R&D hooks to innovation/imitation rates (config).
    status: doing
    priority: P1
    owner: Executor
    dependencies: [T6, T5]
    acceptance_criteria:
      - Deterministic vintage ranking & utilisation; investment demand tests; pricing responds correctly to inventory/sales gaps.
    deliverables: [src/inequality_innovation/agents/firms_c.py, src/inequality_innovation/agents/firms_k.py, tests/test_firms.py]
    repo_paths_hint: ["src/inequality_innovation/agents", "tests"]
    estimate: "2d"
    notes: Paper §3 (firms). :contentReference[oaicite:9]{index=9}

  - id: T9
    epic: M3
    title: Banks, credit & deposits
    description: Loan pricing/quantity, deposit rate, liquidity/capital targets, amortisation.
    status: doing
    priority: P1
    owner: Executor
    dependencies: [T5, T6]
    acceptance_criteria:
      - Riskier firm priced tighter; deposit rate adjusts to liquidity gap; amortisation flows reconcile in SFC ledger.
    deliverables: [src/inequality_innovation/agents/banks.py, tests/test_banks.py]
    repo_paths_hint: ["src/inequality_innovation/agents", "tests"]
    estimate: "1.5d"
    notes: Paper §3 (banks). :contentReference[oaicite:10]{index=10}

  - id: T10
    epic: M3
    title: Government & Central Bank
    description: Income/wealth/profit taxes with adaptive rule; bonds; CB advances; benefits.
    status: todo
    priority: P2
    owner: Executor
    dependencies: [T5]
    acceptance_criteria:
      - Correct postings for bonds/interest/taxes; revision rule applied.
    deliverables: [src/inequality_innovation/agents/government.py, src/inequality_innovation/agents/central_bank.py]
    repo_paths_hint: ["src/inequality_innovation/agents"]
    estimate: "1d"
    notes: Paper §3 (fiscal/monetary). :contentReference[oaicite:11]{index=11}

  - id: T11
    epic: M3
    title: Defaults & bailouts
    description: Firm/bank default logic, fire sales with haircut, recap; collateral recovery (C-firms).
    status: todo
    priority: P2
    owner: Executor
    dependencies: [T8, T9, T5]
    acceptance_criteria:
      - Scenario tests trigger defaults; SFC identity preserved.
    deliverables: [src/inequality_innovation/simulation/defaults.py, tests/test_defaults.py]
    repo_paths_hint: ["src/inequality_innovation/simulation", "tests"]
    estimate: "1d"

  - id: T12
    epic: M4
    title: Progressive-tax module & θ sweep
    description: Implement θ‑formulas; run θ ∈ {0..1.5} by 0.25; aggregate outputs.
    status: todo
    priority: P1
    owner: Executor
    dependencies: [T10, T7, T8, T9]
    acceptance_criteria:
      - Qualitative match with figures/tables; CSVs produced.
    deliverables: [src/inequality_innovation/policies/taxes.py, experiments/tax_progressivity/]
    repo_paths_hint: ["src/inequality_innovation/policies", "experiments"]
    estimate: "1d"
    notes: Paper experiments. :contentReference[oaicite:12]{index=12}

  - id: T13
    epic: M5
    title: Wage-rigidity experiments
    description: tu sweeps for all workers and excluding executives; aggregate outputs.
    status: todo
    priority: P1
    owner: Executor
    dependencies: [T7]
    acceptance_criteria:
      - Qualitative match with figures/tables.
    deliverables: [experiments/wage_rigidity/]
    repo_paths_hint: ["experiments"]
    estimate: "0.5-1d"
    notes: Paper experiments. :contentReference[oaicite:13]{index=13}

  - id: T14
    epic: M6
    title: Validation notebook & KPIs
    description: Volatility, correlations, Lorenz/Gini, tent-shaped GDP growth; pass/fail per KPI.
    status: todo
    priority: P2
    owner: Executor
    dependencies: [T12, T13]
    acceptance_criteria:
      - Notebook + report with KPI checks.
    deliverables: [notebooks/validation.ipynb, reports/validation.md]
    repo_paths_hint: ["notebooks", "reports"]
    estimate: "1d"

  - id: T15
    epic: M7
    title: Parity vs Java run
    description: Compare Python baseline with Java baseline artifact (same seeds where applicable).
    status: todo
    priority: P2
    owner: Executor
    dependencies: [T3, T4, T7, T8, T9, T10, T11, T16, T19, T21, T22]
    acceptance_criteria:
      - Delta table within tolerances; deviations documented.
    deliverables: [reports/parity.md]
    repo_paths_hint: ["reports"]
    estimate: "0.5d"

  - id: T16
    epic: M1
    title: Headless Java runner + CI fallback for WSI
    description: Script + GH Actions to run a Java smoke sim and upload outputs.
    status: done
    priority: P0
    owner: Executor
    dependencies: [T0, T1]
    acceptance_criteria:
      - scripts/run_java_baseline.sh invocable; workflow exists.
    deliverables: [scripts/run_java_baseline.sh, .github/workflows/java-baseline.yml, docs/java_runner.md]
    repo_paths_hint: ["scripts", ".github/workflows", "docs", "vendor/InequalityInnovation"]
    estimate: "0.5d"
    notes: Requires JMAB/JABM. :contentReference[oaicite:14]{index=14}

  - id: T17
    epic: M1
    title: Optional Docker fallback (if local Java missing)
    description: Provide Dockerfile.java (OpenJDK + build tools) and Make target to run smoke sim.
    status: todo
    priority: P2
    owner: Executor
    dependencies: [T16]
    acceptance_criteria:
      - `make java-smoke` produces `java_baseline_out/`.
    deliverables: [docker/Dockerfile.java, Makefile]
    repo_paths_hint: ["docker", "Makefile"]
    estimate: "0.5d"

  - id: T18
    epic: M1
    title: Vendor JMAB & JABM under vendor/
    description: Clone `vendor/jmab` and `vendor/jabm`; update docs with commit hashes.
    status: done
    priority: P0
    owner: Executor
    dependencies: [T0, T1]
    acceptance_criteria:
      - Both repos cloned; docs/java_map.md lists exact commit hashes.
    deliverables: [vendor/jmab/, vendor/jabm/, docs/java_map.md]
    repo_paths_hint: ["vendor/"]
    estimate: "0.25d"
    notes: Official S120 repos. :contentReference[oaicite:15]{index=15}

  - id: T19
    epic: M1
    title: Build JMAB/JABM and run Java smoke sim in CI
    description: Build JABM (Maven); compile JMAB + model; run DesktopSimulationManager with -Djabm.config; upload logs/CSV outputs.
    status: doing
    priority: P0
    owner: Executor
    dependencies: [T18, T16]
    acceptance_criteria:
      - GH Actions job compiles & runs; uploads `java_baseline_out/` with `cmd.txt`, `run.log`, `tree.txt`, `data_tree.txt`, and `data/`.
    deliverables: [java_baseline_out/* (artifact)]
    repo_paths_hint: [".github/workflows", "vendor/"]
    estimate: "0.5-0.75d"
    notes: Use short XML. :contentReference[oaicite:16]{index=16}

  - id: T20
    epic: M1
    title: Short-horizon XML for CI
    description: Create short launcher XML to reduce MC reps and reporting set.
    status: done
    priority: P0
    owner: Executor
    dependencies: [T0, T18]
    acceptance_criteria:
      - New XML committed; CI workflow points to it; job duration acceptable.
    deliverables: [vendor/InequalityInnovation/Model/mainInnovationDistribution_short.xml, .github/workflows/java-baseline.yml]
    repo_paths_hint: ["vendor/InequalityInnovation/Model", ".github/workflows"]
    estimate: "0.25d"

  - id: T21
    epic: M7
    title: Publish Java CSV schema & artifact check
    description: Define the CSV outputs we will rely on (variable names, frequencies); ensure CI copies them to `java_baseline_out/`.
    status: doing
    priority: P1
    owner: Executor
    dependencies: [T19, T20]
    acceptance_criteria:
      - Schema doc in docs/parity_schema.md; CI artifact contains expected files; sanity row counts logged.
    deliverables: [docs/parity_schema.md, java_baseline_out/*]
    repo_paths_hint: ["docs", ".github/workflows"]
    estimate: "0.25d"

  - id: T22
    epic: M8
    title: Python run harness & outputs schema
    description: CLI to run baseline and experiments; write standardized CSVs matching T21 schema.
    status: doing
    priority: P1
    owner: Executor
    dependencies: [T4, T5]
    acceptance_criteria:
      - `python -m inequality_innovation run --config baseline` produces CSVs per schema; seeds logged.
    deliverables: [src/inequality_innovation/cli.py, src/inequality_innovation/io/writer.py, tests/test_cli.py]
    repo_paths_hint: ["src/inequality_innovation", "tests"]
    estimate: "0.5-0.75d"

  - id: T23
    epic: M6
    title: Stylised facts KPIs (code-only)
    description: Functions for volatility, correlations, Lorenz/Gini, tent-shaped GDP growth; unit tests with toy series.
    status: todo
    priority: P2
    owner: Executor
    dependencies: [T22]
    acceptance_criteria:
      - KPI functions return expected values on controlled inputs; CI tests pass.
    deliverables: [src/inequality_innovation/metrics/kpi.py, tests/test_kpi.py]
    repo_paths_hint: ["src/inequality_innovation/metrics", "tests"]
    estimate: "0.5d"

  - id: T24
    epic: M3
    title: Agents scaffolding & step wiring
    description: Create stubs for all agents/markets and wire each to the 19-step scheduler with no-ops/log counters.
    status: todo
    priority: P2
    owner: Executor
    dependencies: [T4]
    acceptance_criteria:
      - Running 5 periods emits deterministic log counts for each step; no exceptions.
    deliverables: [src/inequality_innovation/agents/__init__.py, src/inequality_innovation/simulation/wiring.py]
    repo_paths_hint: ["src/inequality_innovation/agents", "src/inequality_innovation/simulation"]
    estimate: "0.5d"

  - id: T25
    epic: M7
    title: Parity notebook scaffold
    description: Notebook that loads Java artifact CSVs and Python CSVs and produces side-by-side summaries.
    status: todo
    priority: P2
    owner: Executor
    dependencies: [T21, T22]
    acceptance_criteria:
      - Notebook executes with provided small artifacts; produces a delta table.
    deliverables: [notebooks/parity.ipynb]
    repo_paths_hint: ["notebooks"]
    estimate: "0.5d"
```

8. SNAPSHOT
- M1: Java CI workflow instrumented; waiting on a run to verify artifact. Short XML in place to bound runtime.
- M2: Scheduler, SFC, matching done. M3 has households done; firms and banks basic mechanics implemented with tests.
- M8: Python CLI + writer emit GDP/Unemployment CSVs matching schema; ready to align with Java CSV headers after CI stamp.

9. GIT COMMITS MADE
- None (local workspace is not a git repo). All changes present in the working tree; ready to initialize Git and push.

10. NEXT SUGGESTED STEPS
- Trigger `java-baseline` GH Actions run; share run URL, first 30 lines of run.log, and file list under `java_baseline_out/data/`. Update `docs/parity_schema.md` with a “Verified CI artifact (stamp)” section including those details.
- If `data/` lacks CSVs, enable additional CSV reports in the short XML or copy them explicitly; ensure GDP and Unemployment CSVs exist for parity.
- Expand firms/banks integration with the SFC ledger postings and start wiring steps (optional T24) to progress toward a runnable baseline loop with outputs aligned to Java.

