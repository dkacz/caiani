import os
from pathlib import Path

import subprocess


def test_cli_run_emits_csvs(tmp_path: Path):
    outdir = tmp_path / "out"
    # Run module with run subcommand
    cmd = [
        "python3",
        "-m",
        "inequality_innovation",
        "run",
        "--config",
        "baseline",
        "--periods",
        "10",
        "--seed",
        "123",
        "--out",
        str(outdir),
    ]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr

    gdp = outdir / "GDP.csv"
    unemp = outdir / "Unemployment.csv"
    assert gdp.exists() and unemp.exists()
    # Check headers and row count
    gdp_lines = gdp.read_text().strip().splitlines()
    unemp_lines = unemp.read_text().strip().splitlines()
    assert gdp_lines[0] == "time,series,value"
    assert unemp_lines[0] == "time,series,value"
    # 10 periods + header
    assert len(gdp_lines) == 11
    assert len(unemp_lines) == 11

