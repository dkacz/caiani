# Inequality Innovation (Python replication)

Python replication scaffold for Caiani–Russo–Gallegati (2017) "Does Inequality Hamper Innovation and Growth? An AB-SFC Analysis". The original Java model is vendored under `vendor/InequalityInnovation` for reference and parity checks.

Quick start
-----------
- CLI help: `python -m inequality_innovation --help`
- Run placeholder: `python -m inequality_innovation --periods 10 --seed 42`
- Tests: `PYTHONPATH=src pytest -q`

Java baseline
-------------
- Headless runner: `bash scripts/run_java_baseline.sh`
- Adjust `MAIN` and `CONFIG_PATH` as needed; see `docs/java_runner.md`.

Repo structure (selected)
-------------------------
- `src/inequality_innovation/` — Python package skeleton.
- `vendor/InequalityInnovation/` — vendored Java model (JMAB/JABM).
- `docs/` — mapping and runner notes.
- `scripts/` — helper scripts.
- `.github/workflows/` — CI workflows (Python tests + Java smoke run).

