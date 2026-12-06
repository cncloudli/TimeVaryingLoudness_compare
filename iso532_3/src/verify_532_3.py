"""Verify the ISO 532-3 implementation against the values in the standard.

Reference values
  - Annex B, Table B.1 : maximum of the long-term loudness for 25 signals
  - Annex C, C.1       : pure-tone examples (1 kHz, 3 kHz, 100 Hz)

ISO 532-3 Annex B/C are informative and the standard does not define a
numerical conformance tolerance, so the acceptance threshold is declared
here explicitly: |measured - reference| <= max(5%, 0.1 sone), and
|phon difference| <= max(2%, 0.5 phon).

Outputs: results/verification/verify_532_3.csv and .md
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "results" / "models"
VER = ROOT / "results" / "verification"
VER.mkdir(parents=True, exist_ok=True)

# ---- ISO 532-3 Table B.1 (sone, phon) ----
TABLE_B1 = {
    "TS01": (41.6, 94.0), "TS02": (7.57, 69.3), "TS03": (4.15, 60.2),
    "TS04": (1.94, 48.9), "TS05": (14.4, 79.0), "TS06": (9.12, 72.1),
    "TS07": (14.7, 79.4), "TS08": (24.6, 86.8), "TS09": (34.5, 91.4),
    "TS10": (1.09, 41.1), "TS11": (3.02, 55.4), "TS12": (7.91, 70.0),
    "TS13": (4.02, 59.7), "TS14": (16.1, 80.7), "TS15": (8.92, 71.8),
    "TS16": (42.8, 94.4), "TS17": (10.8, 74.8), "TS18": (12.5, 76.9),
    "TS19": (11.3, 75.4), "TS20": (16.2, 80.8), "TS21": (11.2, 75.2),
    "TS22": (9.55, 72.8), "TS23": (12.1, 76.3), "TS24": (10.2, 73.9),
    "TS25": (6.33, 66.6),
}

# ---- ISO 532-3 Annex C.1 (pure tones) ----
ANNEX_C = {
    "AC1_1_10": (0.025, 10.0), "AC1_1_20": (0.14, 20.0), "AC1_1_30": (0.42, 30.0),
    "AC1_1_40": (1.0, 40.0), "AC1_1_50": (2.1, 50.0), "AC1_1_60": (4.1, 60.0),
    "AC1_1_70": (7.9, 70.0), "AC1_1_80": (15.4, 80.0),
    "AC1_2_20": (0.37, 28.8), "AC1_2_40": (1.9, 49.0),
    "AC1_2_60": (7.2, 68.6), "AC1_2_80": (26.4, 87.8),
    "AC1_4_50": (0.35, 28.2),
}


def read_summary() -> dict:
    p = MODELS / "summary_532_3.csv"
    out = {}
    with open(p, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("status") == "ok" and row.get("L_max_sone"):
                out[row["name"]] = {
                    "sone": float(row["L_max_sone"]),
                    "elapsed": float(row["elapsed_s"]),
                    "filter": row["filter"],
                    "dbmax": int(row["dBMax"]),
                }
    return out


def max_phon(name: str) -> float | None:
    p = MODELS / name / "loudness.csv"
    if not p.exists():
        return None
    best = None
    with open(p, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            v = float(row["long_term_phon"])
            best = v if best is None else max(best, v)
    return best


def close(a: float, ref: float, pct: float, floor: float) -> bool:
    return abs(a - ref) <= max(abs(ref) * pct, floor)


def main() -> int:
    meas = read_summary()
    rows = []
    for name, (ref_s, ref_p) in TABLE_B1.items():
        m = meas.get(name)
        if not m:
            rows.append(dict(name=name, table="B.1", ref_sone=ref_s, meas_sone=None,
                             pass_sone=None, ref_phon=ref_p, meas_phon=None,
                             pass_phon=None))
            continue
        ph = max_phon(name)
        rows.append(dict(
            name=name, table="B.1", ref_sone=ref_s, meas_sone=round(m["sone"], 4),
            diff_sone=round(m["sone"] - ref_s, 4),
            pass_sone=close(m["sone"], ref_s, 0.05, 0.1),
            ref_phon=ref_p, meas_phon=None if ph is None else round(ph, 2),
            pass_phon=None if ph is None else close(ph, ref_p, 0.02, 0.5),
            elapsed_s=m["elapsed"], dbmax=m["dbmax"]))
    for name, (ref_s, ref_p) in ANNEX_C.items():
        m = meas.get(name)
        if not m:
            rows.append(dict(name=name, table="C.1", ref_sone=ref_s, meas_sone=None,
                             pass_sone=None, ref_phon=ref_p, meas_phon=None,
                             pass_phon=None))
            continue
        ph = max_phon(name)
        rows.append(dict(
            name=name, table="C.1", ref_sone=ref_s, meas_sone=round(m["sone"], 4),
            diff_sone=round(m["sone"] - ref_s, 4),
            pass_sone=close(m["sone"], ref_s, 0.05, 0.1),
            ref_phon=ref_p, meas_phon=None if ph is None else round(ph, 2),
            pass_phon=None if ph is None else close(ph, ref_p, 0.02, 0.5),
            elapsed_s=m["elapsed"], dbmax=m["dbmax"]))

    keys, seen = [], set()
    for r in rows:
        for k in r:
            if k not in seen:
                seen.add(k); keys.append(k)
    with open(VER / "verify_532_3.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)

    done = [r for r in rows if r["meas_sone"] is not None]
    passed = [r for r in done if r["pass_sone"]]
    L = ["# ISO 532-3 implementation check", "",
         "Reference values: Table B.1 (max long-term loudness) and Annex C.1",
         "(pure tones) of ISO 532-3:2023.  Annex B/C are informative; the",
         "acceptance threshold used here is |dN| <= max(5%, 0.1 sone) and",
         "|dphon| <= max(2%, 0.5 phon) (declared, not specified by the standard).", "",
         f"Computed signals: {len(done)} / {len(rows)}", "",
         "| signal | table | dBMax | N ref | N meas | diff | pass | phon ref | phon meas | pass |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        if r["meas_sone"] is None:
            L.append(f"| {r['name']} | {r['table']} | - | {r['ref_sone']} | - | - | pending | "
                     f"{r['ref_phon']} | - | - |")
            continue
        L.append(f"| {r['name']} | {r['table']} | {r['dbmax']} | {r['ref_sone']} | {r['meas_sone']:.4f} | "
                 f"{r['diff_sone']:+.4f} | {'PASS' if r['pass_sone'] else 'FAIL'} | "
                 f"{r['ref_phon']} | {r['meas_phon']} | "
                 f"{'PASS' if r['pass_phon'] else 'FAIL'} |")
    (VER / "verify_532_3.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"computed {len(done)}/{len(rows)}; sone pass {len(passed)}/{len(done)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
