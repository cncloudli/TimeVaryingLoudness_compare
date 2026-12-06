"""Batch launcher for the ISO 532-1 reference implementation (Windows exe).

For every test signal the executable is run in its own working directory
(`iso532_1/work/<NAME>/`), because the program writes `Loudness.csv` and
`SpecLoudness.csv` into the current directory and auto-numbers them when the
name already exists.

Outputs per signal (iso532_1/results/models/<NAME>/):
    loudness.csv      time_s, N_sone           (time-varying; 2 ms grid)
    specloudness.csv  Bark, N_prime            (stationary; 0.1 Bark grid)
    run.json          method, sound field, parsed summary values, runtime
and one appended row in results/models/summary_532_1.csv.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # ...\iso532_1
STD = ROOT / "standards" / "ISO_532-1"
EXE = STD / "Annex C" / "ISO_532-1.exe"
CAL = STD / "Annex C" / "calibration signal sine 1kHz 60dB.wav"
WORK = ROOT / "work"
RES = ROOT / "results" / "models"

# name, relative path inside the package, method, sound field, time skip
SIGNALS = [
    # --- Annex B.3, stationary synthetic ---
    ("TS02", "Annex B.3/Test signal 2 (250 Hz 80 dB).wav",             "Stationary",   "F", 0.2),
    ("TS03", "Annex B.3/Test signal 3 (1 kHz 60 dB).wav",              "Stationary",   "F", 0.2),
    ("TS04", "Annex B.3/Test signal 4 (4 kHz 40 dB).wav",              "Stationary",   "F", 0.2),
    ("TS05", "Annex B.3/Test signal 5 (pinknoise 60 dB).wav",          "Stationary",   "F", 0.2),
    # --- Annex B.4, time-varying synthetic ---
    ("TS06", "Annex B.4/Test signal 6 (tone 250 Hz 30 dB - 80 dB).wav", "Time_varying", "F", None),
    ("TS07", "Annex B.4/Test signal 7 (tone 1 kHz 30 dB - 80 dB).wav",  "Time_varying", "F", None),
    ("TS08", "Annex B.4/Test signal 8 (tone 4 kHz 30 dB - 80 dB).wav",  "Time_varying", "F", None),
    ("TS09", "Annex B.4/Test signal 9 (pink noise 0 dB - 50 dB).wav",   "Time_varying", "F", None),
    ("TS10", "Annex B.4/Test signal 10 (tone pulse 1 kHz 10 ms 70 dB).wav",  "Time_varying", "F", None),
    ("TS11", "Annex B.4/Test signal 11 (tone pulse 1 kHz 50 ms 70 dB).wav",  "Time_varying", "F", None),
    ("TS12", "Annex B.4/Test signal 12 (tone pulse 1 kHz 500 ms 70 dB).wav", "Time_varying", "F", None),
    ("TS13", "Annex B.4/Test signal 13 (combined tone pulses 1 kHz).wav",    "Time_varying", "F", None),
    # --- Annex B.5, technical time-varying ---
    ("TS14", "Annex B.5/Test signal 14 (propeller-driven airplane).wav", "Time_varying", "F", None),
    ("TS15", "Annex B.5/Test signal 15 (vehicle interior 40 kmh).wav",   "Time_varying", "D", None),
    ("TS16", "Annex B.5/Test signal 16 (hairdryer).wav",                 "Time_varying", "F", None),
    ("TS17", "Annex B.5/Test signal 17 (machine gun).wav",               "Time_varying", "F", None),
    ("TS18", "Annex B.5/Test signal 18 (hammer).wav",                    "Time_varying", "F", None),
    ("TS19", "Annex B.5/Test signal 19 (door creak).wav",                "Time_varying", "F", None),
    ("TS20", "Annex B.5/Test signal 20 (shaking coins).wav",             "Time_varying", "F", None),
    ("TS21", "Annex B.5/Test signal 21 (jackhammer).wav",                "Time_varying", "F", None),
    ("TS22", "Annex B.5/Test signal 22 (ratchet wheel (large)).wav",     "Time_varying", "F", None),
    ("TS23", "Annex B.5/Test signal 23 (typewriter).wav",                "Time_varying", "F", None),
    ("TS24", "Annex B.5/Test signal 24 (woodpecker).wav",                "Time_varying", "F", None),
    ("TS25", "Annex B.5/Test signal 25 (full can rattle).wav",           "Time_varying", "F", None),
]


def _num(s: str) -> float:
    return float(s.strip().replace(",", "."))


def parse_loudness_csv(path: Path) -> dict:
    """Parse Loudness.csv written by the ISO 532-1 executable."""
    out = {"nmax": None, "n5": None, "n": None, "ln": None, "t": [], "N": [],
           "field": None}
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("Nmax / sone"):
            out["nmax"] = _num(line.split(";")[1])
            out["field"] = "free" if "free field" in line else "diffuse"
        elif line.startswith("N5 / sone"):
            out["n5"] = _num(line.split(";")[1])
        elif line.startswith("N / sone"):
            out["n"] = _num(line.split(";")[1])
        elif line.startswith("LN / phon"):
            out["ln"] = _num(line.split(";")[1])
        elif line[0].isdigit() and ";" in line:
            a, b = line.split(";")[:2]
            out["t"].append(_num(a))
            out["N"].append(_num(b))
    return out


def parse_specloudness_csv(path: Path) -> dict:
    """Parse SpecLoudness.csv; returns bark axis + 2-D array (time, bark)."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    bark, rows = None, []
    for line in lines:
        s = line.strip()
        if s.startswith("t / s \\ Bark"):
            bark = [_num(v) for v in s.split(";")[1:] if v.strip()]
        elif s and s[0].isdigit() and ";" in s:
            parts = s.split(";")
            rows.append([_num(v) for v in parts[1:] if v.strip()])
    return {"bark": bark, "data": rows}


def run_one(name: str, rel: str, method: str, field: str, skip) -> dict:
    src = STD / rel
    if not src.exists():
        return {"name": name, "status": "missing", "file": str(src)}
    wdir = WORK / name
    wdir.mkdir(parents=True, exist_ok=True)
    outdir = RES / name
    outdir.mkdir(parents=True, exist_ok=True)

    args = [str(EXE), method, field, str(src), str(CAL), "60"]
    if method == "Stationary":
        args.append(str(skip))

    t0 = time.perf_counter()
    proc = subprocess.run(args, cwd=wdir, capture_output=True, text=True,
                          errors="replace")
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        return {"name": name, "status": "error", "returncode": proc.returncode,
                "stderr": proc.stderr[-2000:], "stdout": proc.stdout[-2000:]}

    loud = parse_loudness_csv(wdir / "Loudness.csv")
    spec = parse_specloudness_csv(wdir / "SpecLoudness.csv")

    # persist
    with open(outdir / "loudness.csv", "w", encoding="utf-8", newline="") as f:
        f.write("time_s,N_sone\n")
        for t, v in zip(loud["t"], loud["N"]):
            f.write(f"{t:.4f},{v:.6f}\n")
    with open(outdir / "specloudness.csv", "w", encoding="utf-8", newline="") as f:
        bark = spec["bark"] or []
        f.write("bark," + ",".join(f"{b:.4f}" for b in bark) + "\n")
        for r in spec["data"]:
            f.write(",".join(f"{v:.6f}" for v in r) + "\n")

    meta = {
        "name": name, "file": rel, "method": method, "field": field,
        "time_skip": skip, "calibration_file": CAL.name, "calibration_level_db": 60,
        "nmax": loud["nmax"], "n5": loud["n5"], "n": loud["n"],
        "ln_phon": loud["ln"], "n_time_samples": len(loud["N"]),
        "n_bark_bins": len(spec["bark"] or []), "elapsed_s": round(elapsed, 3),
        "exe": EXE.name, "status": "ok",
    }
    (outdir / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
    return meta


def main() -> int:
    RES.mkdir(parents=True, exist_ok=True)
    summary = RES / "summary_532_1.csv"
    if not summary.exists():
        summary.write_text(
            "name,method,field,file,nmax,n5,n,ln_phon,n_time_samples,elapsed_s,status\n",
            encoding="utf-8")
    only = sys.argv[1:] or None
    results = []
    for name, rel, method, field, skip in SIGNALS:
        if only and name not in only:
            continue
        r = run_one(name, rel, method, field, skip)
        results.append(r)
        if r.get("status") == "ok":
            with open(summary, "a", encoding="utf-8", newline="") as f:
                f.write(f'{name},{method},{field},"{rel}",'
                        f'{r["nmax"]},{r["n5"]},{r["n"]},{r["ln_phon"]},'
                        f'{r["n_time_samples"]},{r["elapsed_s"]},ok\n')
            print(f'[ok] {name:5s} method={method:12s} field={field}  '
                  f'Nmax={r["nmax"]}  N5={r["n5"]}  N={r["n"]}  '
                  f'LN={r["ln_phon"]}  ({r["elapsed_s"]:.2f}s)')
        else:
            with open(summary, "a", encoding="utf-8", newline="") as f:
                f.write(f'{name},{method},{field},"{rel}",,,,,,,{r.get("status")}\n')
            print(f'[FAIL] {name}: {r}')
    print(f"done: {len(results)} signal(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
