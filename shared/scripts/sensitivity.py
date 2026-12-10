"""Sensitivity analysis of the model-vs-subjective comparison (plan 7.4).

Reads the base and variant single-value tables produced by
    iso532_1/src/run_stimuli_532_1.py   (--field F/D, --level-db +-10)
    iso532_3/src/run_stimuli_532_3.m    (ff/df/ed, dBMax +-10)
and reports, for each condition, the ordering of the six stimuli, its Kendall
tau against the base condition, and Spearman rho / pairwise agreement against
the subjective Bradley-Terry scale.

One variable changes at a time: the sound field / transfer function at 0 dB,
and the level at the base field / filter.

Output: shared/analysis/sensitivity.md, shared/analysis/sensitivity.csv
"""
from __future__ import annotations

import csv
import itertools
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau, spearmanr

ROOT = Path(__file__).resolve().parents[2]
ANA = ROOT / "shared" / "analysis"

STIMULI = [
    "TS14_propeller", "TS16_hairdryer", "TS19_doorcreak",
    "TS20_coins", "TS21_jackhammer", "TS23_typewriter",
]
SHORT = {s: s.split("_", 1)[1] for s in STIMULI}

# (label, file, metric) -- the main metric of each model
SERIES = {
    "ISO532-1": [
        ("基准：自由场 F，60 dB", "model_single_values_532_1.csv", "N5"),
        ("扩散场 D，60 dB", "model_single_values_532_1_D_z0.csv", "N5"),
        ("自由场 F，50 dB", "model_single_values_532_1_F_m10.csv", "N5"),
        ("自由场 F，70 dB", "model_single_values_532_1_F_p10.csv", "N5"),
    ],
    "ISO532-3": [
        ("基准：ff，60 dB", "model_single_values_532_3.csv", "LTmax"),
        ("df，60 dB", "model_single_values_532_3_df_z0.csv", "LTmax"),
        ("ed，60 dB", "model_single_values_532_3_ed_z0.csv", "LTmax"),
        ("ff，50 dB", "model_single_values_532_3_ff_m10.csv", "LTmax"),
        ("ff，70 dB", "model_single_values_532_3_ff_p10.csv", "LTmax"),
    ],
}


def load(path: Path) -> dict[tuple[str, str], dict[str, float]]:
    out: dict[tuple[str, str], dict[str, float]] = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault((r["model"], r["metric"]), {})[r["stimulus"]] = float(r["value"])
    return out


def load_bt() -> dict[str, float]:
    with open(ANA / "bt_scale.csv", encoding="utf-8") as f:
        return {r["stimulus"]: float(r["strength"]) for r in csv.DictReader(f)}


def order(vals: dict[str, float]) -> list[str]:
    return sorted(STIMULI, key=lambda s: -vals[s])


def compare(vals: dict[str, float], bt: dict[str, float]) -> dict:
    m = np.array([vals[s] for s in STIMULI])
    b = np.array([bt[s] for s in STIMULI])
    agree = 0
    for i, j in itertools.combinations(range(len(STIMULI)), 2):
        agree += int(np.sign(m[i] - m[j]) == np.sign(b[i] - b[j]))
    rho, p = spearmanr(m, b)
    return dict(agree=agree, total=15, rho=float(rho), p=float(p),
                span=float(max(m) / min(m)))


def main() -> int:
    bt = load_bt()
    lines = ["# 敏感性分析（计划 7.4）", "",
             "每次只改一个变量；主指标为 532-1 的 N5、532-3 的 LTmax。",
             "`τ vs 基准` = 该条件下 6 个刺激的排序与基准排序的 Kendall τ；",
             "`ρ vs 主观` 与 `配对一致` 为与主观 BT 尺度的一致性（与 `analyze.py` 同一算法）。", ""]
    rows = []
    for model, conds in SERIES.items():
        base = None
        lines += [f"## {model}", "",
                  "| 条件 | 排序（响 → 轻） | τ vs 基准 | ρ vs 主观 (p) | 配对一致 | 量程 max/min |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for label, fname, metric in conds:
            vals = load(ANA / fname)[(model, metric)]
            if base is None:
                base = vals
            tau = 1.0 if vals is base else float(kendalltau(
                [vals[s] for s in STIMULI], [base[s] for s in STIMULI])[0])
            c = compare(vals, bt)
            rows.append(dict(model=model, metric=metric, condition=label,
                             tau_vs_base=round(tau, 3), rho=round(c["rho"], 3),
                             rho_p=round(c["p"], 3), agree=f"{c['agree']}/15",
                             span=round(c["span"], 2),
                             order=" > ".join(SHORT[s] for s in order(vals))))
            lines.append(
                f"| {label} | " + " > ".join(SHORT[s] for s in order(vals))
                + f" | {tau:.2f} | {c['rho']:.3f} ({c['p']:.3f}) | {c['agree']}/15 | {c['span']:.1f} |")
        lines.append("")

    # headline: does any condition change the qualitative conclusion?
    r1 = [r["rho"] for r in rows if r["model"] == "ISO532-1"]
    r3 = [r["rho"] for r in rows if r["model"] == "ISO532-3"]
    lines += ["## 结论", "",
              f"- 532-1 的 ρ 范围：{min(r1):.3f} … {max(r1):.3f}（主指标 N5）。",
              f"- 532-3 的 ρ 范围：{min(r3):.3f} … {max(r3):.3f}（主指标 LTmax）。",
              f"- 排序对电平最敏感的位置见上表 `τ vs 基准`：τ = 1.00 表示该变量完全不改变排序。",
              "",
              "> 注意：6 个刺激、2 名被试，ρ 的置信区间很宽（见 `analysis.md` 的 p 值）；",
              "> 本节只用于判断结论是否**定性**稳定，不作显著性结论。"]

    (ANA / "sensitivity.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(ANA / "sensitivity.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["model", "metric", "condition", "tau_vs_base",
                                          "rho", "rho_p", "agree", "span", "order"])
        w.writeheader(); w.writerows(rows)
    print("\n".join(lines))
    print(f"written: {ANA/'sensitivity.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
