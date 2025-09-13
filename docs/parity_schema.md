# Parity CSV Schema (Java → Python)

This document outlines the expected CSV outputs from the Java baseline (InequalityInnovation) used for parity checks with the Python replication. The Java run is launched via `DesktopSimulationManager` with `-Djabm.config=...`. In CI we use a short-horizon XML to keep runtime bounded.

Sources
- Model Spring XML: `vendor/InequalityInnovation/Model/ModelInnovationDistribution3.xml`
- Reports wiring: `vendor/InequalityInnovation/Model/mainInnovationDistribution.xml` and `reports3.xml`
- CI short run: `vendor/InequalityInnovation/Model/mainInnovationDistribution_short.xml`

Key categories expected (per reports3.xml)
- Macro aggregates: GDP (nominal), Investment (nominal/real), Prices (consumption/capital), average loan/deposit rates.
- Labor: Unemployment aggregate and by class (workers, managers, top managers, researchers); wages and net incomes by class.
- Credit/finance: Micro/macro loans, deposits, bank profits/losses, leverage/ratios.
- Firms: Prices, outputs, inventories, capacity/utilization.
- Government/CB: Taxes by sector, bond/advance variables.

Common CSV structure
- Files are typically `*,csv` written under `data/` with headers including (indicatively):
  - `time` (period index)
  - `series` or `variable` (name of the reported variable)
  - `value` (observed value)
  - Optional: `run` or `replication` (MC index) if `numSimulations>1`.

Initial Java CI artifact checks
- CI uploads the `java_baseline_out/` folder, containing:
  - `run.log` — console logs from `DesktopSimulationManager` and model.
  - `cmd.txt` — exact command line used including `-Djabm.config`.
  - `tree.txt` / `data_tree.txt` — recursive listings to inspect emitted CSVs.
  - `data/` — copied outputs when present.

Action items for parity (M7)
- Stabilize CSV list using the short-horizon config; ensure consistent filenames and presence across runs.
- Map each CSV to a Python-side reader with the same column schema.
- In later tasks, create a side-by-side notebook to compute deltas and summary KPIs.

Note
- The original repo’s `data/` directory may be empty before execution. The presence of CSVs depends on the reports enabled in the chosen Spring XML; our short XML enables a minimal set (GDP + Unemployment) to ensure small artifacts.

