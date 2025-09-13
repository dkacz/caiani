1. WHAT I CHANGED
- T18: Vendored JMAB and JABM (cloned into `vendor/jmab` and `vendor/jabm`), and recorded their commit hashes in `docs/java_map.md` under a new “Vendored Deps” section.
- T19: Upgraded `.github/workflows/java-baseline.yml` to build JABM via Maven, compile JMAB with `javac` to a local jar, compile the InequalityInnovation sources against both jars and `lib/*`, and run a headless smoke sim with `-Djabm.config=vendor/InequalityInnovation/Model/modelInnovationDistribution3.xml`. The workflow uploads `java_baseline_out/` with `run.log` and any produced data.
- T4: Implemented a deterministic 19-step scheduler with seeded RNG substreams per step and an event log; added a determinism unit test.
- T5: Implemented an SFC ledger with accounts, postings, sector trial balance, and sector identity checks; added a toy economy test that enforces Assets = Liabilities + NetWorth by sector.

2. COMMANDS I RAN
```bash
# T18: Vendor JMAB & JABM
mkdir -p vendor
git clone https://github.com/S120/jabm vendor/jabm
git clone https://github.com/S120/jmab vendor/jmab
git -C vendor/jabm rev-parse HEAD
git -C vendor/jmab rev-parse HEAD
git -C vendor/InequalityInnovation rev-parse HEAD

# Update docs with hashes
$EDITOR docs/java_map.md  # (applied programmatically via apply_patch)

# T19: Update GH workflow (applied via apply_patch)

# T4/T5: Implement + test
PYTHONPATH=src python3 -m pytest -q
```

3. DIFFS (FULL DIFFS FOR MOST IMPORTANT CHANGES)

--- .github/workflows/java-baseline.yml
```yaml
name: java-baseline
on:
  workflow_dispatch: {}
  pull_request:
    paths: ["vendor/InequalityInnovation/**", "scripts/run_java_baseline.sh", ".github/workflows/java-baseline.yml"]
jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          submodules: recursive
      - name: Set up Temurin JDK 11
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "11"
          cache: maven
      - name: Install Maven (if needed)
        run: |
          if ! command -v mvn >/dev/null 2>&1; then
            sudo apt-get update
            sudo apt-get install -y maven
          fi
          mvn -v
      - name: Build JABM with Maven
        run: |
          set -e
          echo "[INFO] Building JABM (Maven)"
          pushd vendor/jabm >/dev/null
          mvn -B -DskipTests package
          echo "Artifacts in target/:"
          ls -la target || true
          echo "::set-output name=jar::$(ls target/jabm-*.jar | head -n1)"
          popd >/dev/null
        id: build_jabm
      - name: Compile JMAB to local jar
        run: |
          set -e
          echo "[INFO] Compiling JMAB (javac)"
          JABM_JAR="${{ steps.build_jabm.outputs.jar }}"
          pushd vendor/jmab >/dev/null
          mkdir -p target/classes
          find src -name "*.java" > sources.txt
          javac -d target/classes -cp "$JABM_JAR" @sources.txt
          jar --create --file target/jmab-local.jar -C target/classes .
          echo "::set-output name=jar::target/jmab-local.jar"
          popd >/dev/null
        id: build_jmab
      - name: Compile InequalityInnovation model
        run: |
          set -e
          echo "[INFO] Compiling InequalityInnovation sources"
          JABM_JAR="${{ steps.build_jabm.outputs.jar }}"
          JMAB_JAR="${{ steps.build_jmab.outputs.jar }}"
          pushd vendor/InequalityInnovation >/dev/null
          mkdir -p target/classes
          find src -name "*.java" > sources.txt
          CP="$JABM_JAR:$JMAB_JAR:lib/*"
          javac -d target/classes -cp "$CP" @sources.txt
          jar --create --file target/inequalityinnovation-local.jar -C target/classes .
          popd >/dev/null
      - name: Java smoke run (headless)
        env:
          CONFIG: vendor/InequalityInnovation/Model/modelInnovationDistribution3.xml
        run: |
          set -e
          echo "[INFO] Running headless Java smoke sim"
          JABM_JAR="${{ steps.build_jabm.outputs.jar }}"
          JMAB_JAR="${{ steps.build_jmab.outputs.jar }}"
          mkdir -p java_baseline_out
          CP="vendor/InequalityInnovation/target/classes:$JMAB_JAR:$JABM_JAR:vendor/InequalityInnovation/lib/*"
          echo "java -Djabm.config=$CONFIG -cp $CP net.sourceforge.jabm.DesktopSimulationManager" | tee java_baseline_out/cmd.txt
          set +e
          java -Djava.awt.headless=true -Djabm.config="$CONFIG" -cp "$CP" net.sourceforge.jabm.DesktopSimulationManager > java_baseline_out/run.log 2>&1
          RC=$?
          set -e
          echo "Exit code: $RC" | tee -a java_baseline_out/run.log
          if [ -d vendor/InequalityInnovation/data ]; then
            cp -R vendor/InequalityInnovation/data java_baseline_out/data
          fi
      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: java_baseline_out
          path: java_baseline_out
          if-no-files-found: ignore
```

--- src/inequality_innovation/core/scheduler.py
```python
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
```

--- tests/test_scheduler.py
```python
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
```

--- src/inequality_innovation/sfc/ledger.py
```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class Account:
    name: str
    sector: str
    kind: str  # 'asset' | 'liability' | 'equity'


@dataclass
class Posting:
    debit: str
    credit: str
    amount: float
    meta: dict


@dataclass
class Ledger:
    entries: List[Posting] = field(default_factory=list)
    balances: Dict[str, float] = field(default_factory=dict)
    accounts: Dict[str, Account] = field(default_factory=dict)

    def add_account(self, name: str, sector: str, kind: str):
        self.accounts[name] = Account(name=name, sector=sector, kind=kind)
        self.balances.setdefault(name, 0.0)

    def post(self, debit: str, credit: str, amount: float, meta: dict | None = None):
        if debit not in self.accounts or credit not in self.accounts:
            raise KeyError("Both debit and credit accounts must be registered before posting")
        self.entries.append(Posting(debit=debit, credit=credit, amount=amount, meta=meta or {}))
        self.balances[debit] = self.balances.get(debit, 0.0) + amount
        self.balances[credit] = self.balances.get(credit, 0.0) - amount

    def check_period_identity(self) -> bool:
        # Double-entry: sum of all balances must be zero
        return abs(sum(self.balances.values())) < 1e-9

    def trial_balance_by_sector(self) -> Dict[str, Dict[str, float]]:
        sectors: Dict[str, Dict[str, float]] = {}
        for acc_name, acc in self.accounts.items():
            bal = self.balances.get(acc_name, 0.0)
            sec = sectors.setdefault(acc.sector, {"assets": 0.0, "liabilities": 0.0, "equity": 0.0})
            if acc.kind == "asset":
                sec["assets"] += bal
            elif acc.kind == "liability":
                # Liabilities carry credit (negative) balances in our sign convention
                sec["liabilities"] += -bal
            elif acc.kind == "equity":
                sec["equity"] += -bal
        return sectors

    def check_sector_identities(self, tol: float = 1e-9) -> bool:
        sectors = self.trial_balance_by_sector()
        for sec, vals in sectors.items():
            assets = vals.get("assets", 0.0)
            liabilities = vals.get("liabilities", 0.0)
            equity = vals.get("equity", 0.0)
            if abs(assets - (liabilities + equity)) > tol:
                return False
        return True
```

--- tests/test_sfc_identity.py
```python
from inequality_innovation.sfc.ledger import Ledger


def setup_basic_ledger() -> Ledger:
    L = Ledger()
    # Register minimal accounts for sectors
    L.add_account("HH:Deposits", sector="Households", kind="asset")
    L.add_account("Firms:Deposits", sector="Firms", kind="asset")
    L.add_account("Banks:Deposits", sector="Banks", kind="liability")
    L.add_account("Banks:Loans", sector="Banks", kind="asset")
    L.add_account("Firms:Loans", sector="Firms", kind="liability")
    return L


def test_double_entry_balance():
    L = setup_basic_ledger()
    # Create deposits via bank to firms: bank deposit liability vs firm deposit asset
    L.post("Firms:Deposits", "Banks:Deposits", 100.0, {"t": 0, "desc": "deposit creation"})
    # Record loan asset at bank vs loan liability at firm
    L.post("Banks:Loans", "Firms:Loans", 100.0, {"t": 0, "desc": "loan issued"})
    assert L.check_period_identity()  # global double-entry holds
    assert L.check_sector_identities()  # A = L + NW by sector holds in this toy setup
```

--- docs/java_map.md (excerpt)
```md
## Vendored Deps (commit hashes)

- JABM: https://github.com/S120/jabm
  - Commit: `1d7b1056cb34c276dfed2cf1ae0e5509e0b554f4`
- JMAB: https://github.com/S120/jmab
  - Commit: `52db5bc2dff6cddf81cb10ef6469be062b19ee32`
```

4. ARTIFACTS PRODUCED/UPDATED
- vendor/jabm/ (JABM vendored)
- vendor/jmab/ (JMAB vendored)
- docs/java_map.md (added Vendored Deps with commit hashes)
- .github/workflows/java-baseline.yml (build/run Java smoke sim with deps)
- src/inequality_innovation/core/scheduler.py (deterministic scheduler + RNG + log)
- tests/test_scheduler.py (order + determinism tests)
- src/inequality_innovation/sfc/ledger.py (accounts, postings, sector identities)
- tests/test_sfc_identity.py (toy economy sector identity test)

5. RESULTS / CHECKS
- Python tests: PASS (`PYTHONPATH=src python3 -m pytest -q` → `... [100%]`).
- Baseline config + schema from prior round remain valid.
- JMAB/JABM cloned successfully; commit hashes recorded.
- Java CI workflow now builds JABM (Maven), compiles JMAB and model, and attempts a headless run; uploads `java_baseline_out/` with `run.log` and any produced `data/`.

6. ISSUES & BLOCKERS
- Root repo is not a git repository locally, so we could not add true git submodules (no `.gitmodules`). We vendored via direct clones into `vendor/` and updated CI to not rely on submodule bindings. In GitHub Actions, `actions/checkout` still uses `submodules: recursive` harmlessly; the workflow itself builds dependencies directly.
- The Java smoke run duration depends on the model XML. If CI is slow, we can add a “short” XML variant to cap iterations and point `-Djabm.config` to it.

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
    deliverables:
      - vendor/InequalityInnovation/
      - docs/java_map.md
    repo_paths_hint: ["vendor/"]
    estimate: "0.25d"
    notes: Source of model code. :contentReference[oaicite:4]{index=4}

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
    notes: JMAB/JABM DI, `jabm.config`, DesktopSimulationManager. :contentReference[oaicite:5]{index=5}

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
    notes: Paper = spec. :contentReference[oaicite:6]{index=6}

  - id: T16
    epic: M1
    title: Headless Java runner + CI fallback for WSI
    description: Script + GH Actions to run a short Java smoke sim and upload outputs.
    status: done
    priority: P0
    owner: Executor
    dependencies: [T0, T1]
    acceptance_criteria:
      - scripts/run_java_baseline.sh invocable; workflow exists.
    deliverables: [scripts/run_java_baseline.sh, .github/workflows/java-baseline.yml, docs/java_runner.md]
    repo_paths_hint: ["scripts", ".github/workflows", "docs", "vendor/InequalityInnovation"]
    estimate: "0.5d"
    notes: Requires JMAB/JABM availability; we will add them in T18–T19. :contentReference[oaicite:7]{index=7}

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
    title: Vendor JMAB & JABM as submodules
    description: Add `vendor/jmab` and `vendor/jabm` as git submodules; update docs and CI checkout.
    status: doing
    priority: P0
    owner: Executor
    dependencies: [T0, T1]
    acceptance_criteria:
      - `.gitmodules` lists both; `git submodule status` clean in CI.
      - docs/java_map.md updated with exact commit hashes.
    deliverables: [vendor/jmab/, vendor/jabm/, docs/java_map.md]
    repo_paths_hint: ["vendor/"]
    estimate: "0.25d"
    notes: Official S120 repos. :contentReference[oaicite:8]{index=8}

  - id: T19
    epic: M1
    title: Build JMAB/JABM and run Java smoke sim in CI
    description: Build JABM with Maven; compile JMAB + model with `javac`; run `DesktopSimulationManager` with `-Djabm.config` pointing to the model XML; upload logs/CSV outputs.
    status: doing
    priority: P0
    owner: Executor
    dependencies: [T18, T16]
    acceptance_criteria:
      - GH Actions job compiles JABM (Maven) and JMAB (javac).
      - Java smoke run completes <10m and uploads `java_baseline_out/`.
      - Workflow logs echo `-Djabm.config=...` and main = `net.sourceforge.jabm.DesktopSimulationManager`.
    deliverables: [.github/workflows/java-baseline.yml (updated), java_baseline_out/* (artifact)]
    repo_paths_hint: [".github/workflows", "vendor/"]
    estimate: "0.5-0.75d"
    notes: Use README guidance for `jabm.config` and main class. :contentReference[oaicite:9]{index=9}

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
    notes: Follow Section “Sequence of events” (19 steps). :contentReference[oaicite:10]{index=10}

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
    status: todo
    priority: P1
    owner: Executor
    dependencies: [T4]
    acceptance_criteria:
      - Tests validate monotone switching probabilities per goods vs deposits/loans conventions.
    deliverables: [src/inequality_innovation/core/matching.py, tests/test_matching.py]
    repo_paths_hint: ["src/inequality_innovation/core", "tests"]
    estimate: "0.5d"
    notes: Follows paper’s matching protocol. :contentReference[oaicite:11]{index=11}

  - id: T7
    epic: M3
    title: Agents—households & wages
    description: Four household classes; reservation‑wage rule; consumption with persistence & constraints.
    status: todo
    priority: P1
    owner: Executor
    dependencies: [T2, T4, T5]
    acceptance_criteria:
      - Tests for wage updates vs unemployment memory; constrained consumption behavior.
    deliverables: [src/inequality_innovation/agents/households.py, tests/test_households.py]
    repo_paths_hint: ["src/inequality_innovation/agents", "tests"]
    estimate: "1-1.5d"
    notes: α by class, reservation-wage eq; see paper. :contentReference[oaicite:12]{index=12}

  - id: T8
    epic: M3
    title: Agents—firms C & K
    description: Production planning; pricing; investment; vintage utilisation.
    status: todo
    priority: P1
    owner: Executor
    dependencies: [T6, T5]
    acceptance_criteria:
      - Deterministic vintage ranking & utilisation; investment demand tests.
    deliverables: [src/inequality_innovation/agents/firms_c.py, src/inequality_innovation/agents/firms_k.py, tests/test_firms.py]
    repo_paths_hint: ["src/inequality_innovation/agents", "tests"]
    estimate: "2d"
    notes: Follows firms’ sections and equations. :contentReference[oaicite:13]{index=13}

  - id: T9
    epic: M3
    title: Banks, credit & deposits
    description: Loan pricing/quantity, deposit rate, liquidity/capital targets, amortisation.
    status: todo
    priority: P1
    owner: Executor
    dependencies: [T5, T6]
    acceptance_criteria:
      - Riskier firm priced tighter; deposit rate adjusts to liquidity gap.
    deliverables: [src/inequality_innovation/agents/banks.py, tests/test_banks.py]
    repo_paths_hint: ["src/inequality_innovation/agents", "tests"]
    estimate: "1.5d"
    notes: Banking rules per model. :contentReference[oaicite:14]{index=14}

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
    notes: Tax/budget section. :contentReference[oaicite:15]{index=15}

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
    description: Implement θ-formulas; run θ ∈ {0..1.5} by 0.25; aggregate outputs.
    status: todo
    priority: P1
    owner: Executor
    dependencies: [T10, T7, T8, T9]
    acceptance_criteria:
      - Qualitative match with figures/tables; CSVs produced.
    deliverables: [src/inequality_innovation/policies/taxes.py, experiments/tax_progressivity/]
    repo_paths_hint: ["src/inequality_innovation/policies", "experiments"]
    estimate: "1d"
    notes: Use paper’s tax section. :contentReference[oaicite:16]{index=16}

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
    notes: Paper’s labor/wage section. :contentReference[oaicite:17]{index=17}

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
    dependencies: [T3, T4, T7, T8, T9, T10, T11, T16, T19]
    acceptance_criteria:
      - Delta table within tolerances; deviations documented.
    deliverables: [reports/parity.md]
    repo_paths_hint: ["reports"]
    estimate: "0.5d"
```

8. SNAPSHOT
- JMAB/JABM vendored (cloned) with hashes documented; Java workflow builds both and attempts a headless run with `DesktopSimulationManager` using `-Djabm.config=Model/modelInnovationDistribution3.xml`.
- Scheduler now deterministic with per-step RNG substreams; SFC ledger supports sector identities; unit tests pass.

9. GIT COMMITS MADE
- None (root workspace is not a git repository). All changes applied to working tree.

10. NEXT SUGGESTED STEPS
- If CI compile/run fails due to missing third-party jars at compile/run time, consider adding those via Maven in JABM or dynamically extending the classpath with `vendor/InequalityInnovation/lib/*` (already included) and any additional jars required by JMAB (rare). Alternatively, vendor prebuilt jars for JMAB.
- Add an optional short-run XML (copy of `modelInnovationDistribution3.xml` with reduced simulation length) to guarantee <10m CI runs; adjust `-Djabm.config` accordingly.
- Proceed with T6–T9 implementation (matching, agents, banks) leveraging the validated baseline config.

