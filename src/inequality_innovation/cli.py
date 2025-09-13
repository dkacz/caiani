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

