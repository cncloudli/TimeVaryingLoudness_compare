"""Merge the two per-model single-value files into one table used by analyze.py.

Inputs (written by the collectors, after the listening data are locked):
    shared/analysis/model_single_values_532_1.csv
    shared/analysis/model_single_values_532_3.csv
Output:
    shared/analysis/model_single_values.csv
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANA = ROOT / "shared" / "analysis"
FILES = ["model_single_values_532_1.csv", "model_single_values_532_3.csv"]
OUT = ANA / "model_single_values.csv"


def main() -> int:
    rows, missing = [], []
    for name in FILES:
        p = ANA / name
        if not p.exists():
            missing.append(name)
            continue
        with open(p, encoding="utf-8") as f:
            rows += list(csv.DictReader(f))

    if not rows:
        print("no model values found; run the collectors first")
        return 1

    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stimulus", "model", "metric", "value"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in ("stimulus", "model", "metric", "value")})

    stimuli = sorted({r["stimulus"] for r in rows})
    metrics = sorted({(r["model"], r["metric"]) for r in rows})
    print(f"merged {len(rows)} values from {len(FILES)-len(missing)} file(s)")
    print(f"stimuli ({len(stimuli)}): {', '.join(stimuli)}")
    for m, k in metrics:
        n = sum(1 for r in rows if r["model"] == m and r["metric"] == k)
        print(f"  {m:8s} {k:10s} {n} value(s)")
    if missing:
        print("missing files:", ", ".join(missing))
    print(f"written: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
