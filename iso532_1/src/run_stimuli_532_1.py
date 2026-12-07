"""Compute the single-value loudness of the six experimental stimuli with the
ISO 532-1 reference implementation.

Input : iso532_1/stimuli/in_532_1/*.wav   (48 kHz, mono, float, values in Pa)
Output: shared/analysis/model_single_values_532_1.csv

Metrics (all in sone, computed on the N(t) series at 2 ms):
    N5        percentile loudness (value reached/exceeded in 5% of the time),
              standard-recommended overall value (6.4)
    Nmax      maximum of N(t)
    N_energy  energy mean of the loudness level  = (mean(N^3.322))^(1/3.322)
    N_cubic   cubic mean loudness                 = (mean(N^3))^(1/3)

The first 100 ms (raised-cosine fade-in) are excluded from N5/N_energy/N_cubic,
mirroring the standard's treatment of the 100 ms leading silence in Annex B.
"""
from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]           # ...\iso532_1
PROJ = ROOT.parent
STD = ROOT / "standards" / "ISO_532-1"
EXE = STD / "Annex C" / "ISO_532-1.exe"
CAL = STD / "Annex C" / "calibration signal sine 1kHz 60dB.wav"
IN = ROOT / "stimuli" / "in_532_1"
WORK = ROOT / "work"
OUT = PROJ / "shared" / "analysis" / "model_single_values_532_1.csv"

STIMULI = [
    "A_TS17_machinegun_L0", "A_TS17_machinegun_Lm6",
    "B_TS16_hairdryer_L0", "B_TS16_hairdryer_Lm6",
    "C_TS14_propeller_L0", "C_TS14_propeller_Lm6",
]
SKIP_S = 0.1


def num(s: str) -> float:
    return float(s.strip().replace(",", "."))


def parse(path: Path) -> tuple[list[float], list[float]]:
    t, n = [], []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if s and s[0].isdigit() and ";" in s:
            a, b = s.split(";")[:2]
            t.append(num(a)); n.append(num(b))
    return t, n


def metrics(t: np.ndarray, n: np.ndarray) -> dict:
    m = t >= SKIP_S
    nn = n[m]
    return dict(
        N5=float(np.percentile(nn, 95)),
        Nmax=float(np.max(n)),
        N_energy=float(np.mean(nn ** 3.322) ** (1 / 3.322)),
        N_cubic=float(np.mean(nn ** 3) ** (1 / 3)),
    )


def main() -> int:
    rows = []
    for name in STIMULI:
        src = IN / f"{name}.wav"
        if not src.exists():
            print(f"[missing] {src}")
            continue
        wdir = WORK / f"stim_{name}"
        wdir.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run([str(EXE), "Time_varying", "F", str(src)],
                              cwd=wdir, capture_output=True, text=True,
                              errors="replace")
        if proc.returncode != 0:
            print(f"[FAIL] {name}: {proc.stderr[-300:]}")
            continue
        t, n = parse(wdir / "Loudness.csv")
        t = np.asarray(t); n = np.asarray(n)
        met = metrics(t, n)
        for k, v in met.items():
            rows.append(dict(stimulus=name, model="ISO532-1", metric=k,
                             value=round(v, 6)))
        print(f"[ok] {name}: " + ", ".join(f"{k}={v:.3f}" for k, v in met.items()))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stimulus", "model", "metric", "value"])
        w.writeheader(); w.writerows(rows)
    print(f"written: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
