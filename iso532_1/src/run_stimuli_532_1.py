"""Compute the single-value loudness of the six experimental stimuli with the
ISO 532-1 reference implementation.

Input : iso532_1/stimuli/in_532_1/*.wav   (48 kHz, mono, float, values in Pa)
Output: shared/analysis/model_single_values_532_1.csv  (base condition)
        shared/analysis/model_single_values_532_1_<tag>.csv  (sensitivity runs)

Metrics (all in sone, computed on the N(t) series at 2 ms):
    N5        percentile loudness (value reached/exceeded in 5% of the time),
              standard-recommended overall value (6.4)
    Nmax      maximum of N(t)
    N_energy  energy mean of the loudness level  = (mean(N^3.322))^(1/3.322)
    N_cubic   cubic mean loudness                 = (mean(N^3))^(1/3)

The first 100 ms (raised-cosine fade-in) are excluded from N5/N_energy/N_cubic,
mirroring the standard's treatment of the 100 ms leading silence in Annex B.

Sensitivity runs (plan 7.4) change one thing at a time:

    python iso532_1/src/run_stimuli_532_1.py --field D --tag D_z0
    python iso532_1/src/run_stimuli_532_1.py --level-db -10 --tag F_m10
    python iso532_1/src/run_stimuli_532_1.py --level-db +10 --tag F_p10

`--level-db` rescales the float samples (still Pa) inside iso532_1/work/; the
files in stimuli/ are never modified.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wavio import write_wav

ROOT = Path(__file__).resolve().parents[1]           # ...\iso532_1
PROJ = ROOT.parent
STD = ROOT / "standards" / "ISO_532-1"
EXE = STD / "Annex C" / "ISO_532-1.exe"
CAL = STD / "Annex C" / "calibration signal sine 1kHz 60dB.wav"
IN = ROOT / "stimuli" / "in_532_1"
WORK = ROOT / "work"
OUTDIR = PROJ / "shared" / "analysis"

STIMULI = [
    "TS14_propeller", "TS16_hairdryer", "TS19_doorcreak",
    "TS20_coins", "TS21_jackhammer", "TS23_typewriter",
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


def input_for(name: str, level_db: float, tag: str) -> Path:
    """Original stimulus, or a level-shifted copy in work/ (never in stimuli/)."""
    src = IN / f"{name}.wav"
    if abs(level_db) < 1e-9:
        return src
    import soundfile as sf
    x, fs = sf.read(str(src), always_2d=False)
    dst = WORK / f"stim_{name}_{tag}" / f"{name}.wav"
    dst.parent.mkdir(parents=True, exist_ok=True)
    write_wav(dst, np.asarray(x, dtype=np.float64) * 10 ** (level_db / 20.0), fs)
    return dst


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", default="F", choices=["F", "D"],
                    help="sound field assumption (default F = free field)")
    ap.add_argument("--level-db", type=float, default=0.0,
                    help="level offset applied to the input (sensitivity only)")
    ap.add_argument("--tag", default="",
                    help="suffix for the work dir and the output CSV")
    args = ap.parse_args()

    out = OUTDIR / ("model_single_values_532_1" + (f"_{args.tag}" if args.tag else "") + ".csv")
    rows = []
    for name in STIMULI:
        src = input_for(name, args.level_db, args.tag or f"L{args.level_db:+.0f}")
        if not src.exists():
            print(f"[missing] {src}")
            continue
        wdir = WORK / (f"stim_{name}" + (f"_{args.tag}" if args.tag else ""))
        wdir.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run([str(EXE), "Time_varying", args.field, str(src)],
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

    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stimulus", "model", "metric", "value"])
        w.writeheader(); w.writerows(rows)
    print(f"field={args.field} level={args.level_db:+.0f} dB")
    print(f"written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
