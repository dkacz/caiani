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

