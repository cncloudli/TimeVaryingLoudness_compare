"""Analysis of the listening experiment + comparison with the two models.

Inputs
    shared/data/listening_trials.csv        (pairwise, appended by play_trial.py)
    shared/data/ranking_task.csv            (optional direct ranking)
    shared/analysis/model_single_values.csv (optional; produced after the data
                                             are locked - see the collector scripts)

Outputs
    shared/analysis/analysis.md
    shared/analysis/bt_scale.csv
    shared/analysis/pairwise_agreement.csv
    shared/analysis/fig_bt_scale.png

Method
    1. every pairwise response is converted to "item a beat item b" (ties = 1/2)
    2. Bradley-Terry strengths are fitted with the MM algorithm
    3. uncertainty: bootstrap over participants (or over trials if one person)
    4. for every model metric: pairwise concordance, Spearman rho and Kendall
       tau between the model values and the BT strengths
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "shared" / "data"
ANA = ROOT / "shared" / "analysis"
ANA.mkdir(parents=True, exist_ok=True)

STIMULI = [
    "A_TS17_machinegun_L0", "A_TS17_machinegun_Lm6",
    "B_TS16_hairdryer_L0", "B_TS16_hairdryer_Lm6",
    "C_TS14_propeller_L0", "C_TS14_propeller_Lm6",
]


# --------------------------------------------------------------------------
def load_trials(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r.get("choice") in ("x", "y", "equal")]


def outcome(t: dict) -> tuple[str, str, float]:
    """Return (winner, loser, weight) with ties as 0.5/0.5."""
    if t["choice"] == "x":
        return t["stim_x"], t["stim_y"], 1.0
    if t["choice"] == "y":
        return t["stim_y"], t["stim_x"], 1.0
    return t["stim_x"], t["stim_y"], 0.5


def wins_matrix(trials: list[dict], items: list[str]) -> tuple[np.ndarray, np.ndarray]:
    idx = {s: i for i, s in enumerate(items)}
    n = len(items)
    # weak symmetric prior: one pseudo-comparison per pair, split 0.5/0.5
    W = np.full((n, n), 0.5)
    N = np.full((n, n), 1.0)
    np.fill_diagonal(W, 0.0)
    np.fill_diagonal(N, 0.0)
    for t in trials:
        a, b, w = outcome(t)
        if a not in idx or b not in idx:
            continue
        i, j = idx[a], idx[b]
        W[i, j] += w
        W[j, i] += 1.0 - w
        N[i, j] += 1
        N[j, i] += 1
    return W, N


def bt_fit(W: np.ndarray, N: np.ndarray, iters: int = 5000) -> np.ndarray:
    """MM (Zermelo) algorithm for Bradley-Terry strengths."""
    n = W.shape[0]
    p = np.ones(n)
    w = W.sum(axis=1)
    for _ in range(iters):
        denom = np.zeros(n)
        for i in range(n):
            for j in range(n):
                if i != j and N[i, j] > 0:
                    denom[i] += N[i, j] / (p[i] + p[j])
        newp = np.where(denom > 0, w / np.maximum(denom, 1e-12), p)
        newp = np.maximum(newp, 1e-12)
        newp /= np.exp(np.mean(np.log(newp)))     # geometric mean = 1
        if np.max(np.abs(np.log(newp) - np.log(p))) < 1e-10:
            p = newp
            break
        p = newp
    return p


def bootstrap(trials: list[dict], items: list[str], n_boot: int = 1000,
              seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    parts = sorted({t["participant"] for t in trials})
    boot = []
    for _ in range(n_boot):
        if len(parts) > 1:
            pick = rng.choice(parts, size=len(parts), replace=True)
            sample = [t for p in pick for t in trials if t["participant"] == p]
        else:
            sample = [trials[i] for i in rng.integers(0, len(trials), len(trials))]
        W, N = wins_matrix(sample, items)
        boot.append(bt_fit(W, N))
    return np.array(boot)          # (n_boot, n_items)


def ranking_spearman(trials: list[dict], bt: np.ndarray, items: list[str]) -> float | None:
    path = DATA / "ranking_task.csv"
    if not path.exists():
        return None
    from scipy.stats import spearmanr
    ranks = {s: [] for s in items}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["stimulus"] in ranks:
                ranks[r["stimulus"]].append(float(r["rank"]))
    if not all(ranks[s] for s in items):
        return None
    subj = np.array([np.mean(ranks[s]) for s in items])   # 1 = quietest
    rho, _ = spearmanr(subj, np.log(bt))
    return float(rho)


def concordance(model_vals: dict[str, float], bt: np.ndarray, items: list[str]):
    from scipy.stats import spearmanr, kendalltau
    m = np.array([model_vals[s] for s in items])
    agree = total = 0
    pairs = []
    for i, j in itertools.combinations(range(len(items)), 2):
        pred = np.sign(m[i] - m[j])
        subj = np.sign(bt[i] - bt[j])
        ok = (pred == subj)
        agree += int(ok)
        total += 1
        pairs.append((items[i], items[j], int(ok), m[i], m[j], bt[i], bt[j]))
    rho, p_rho = spearmanr(m, bt)
    tau, p_tau = kendalltau(m, bt)
    return dict(agree=agree, total=total, frac=agree / total,
                spearman=float(rho), spearman_p=float(p_rho),
                kendall=float(tau), kendall_p=float(p_tau), pairs=pairs)


def load_model_values() -> dict[tuple[str, str], dict[str, float]]:
    p = ANA / "model_single_values.csv"
    out: dict[tuple[str, str], dict[str, float]] = {}
    if not p.exists():
        return out
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault((r["model"], r["metric"]), {})[r["stimulus"]] = float(r["value"])
    return out


def demo_trials() -> list[dict]:
    """Synthetic data for a dry run (strong level effect + weak spectrum effect)."""
    rng = np.random.default_rng(1)
    strength = {"A_TS17_machinegun_L0": 0.0, "A_TS17_machinegun_Lm6": -0.7,
                "B_TS16_hairdryer_L0": 0.55, "B_TS16_hairdryer_Lm6": -0.15,
                "C_TS14_propeller_L0": 0.30, "C_TS14_propeller_Lm6": -0.40}
    trials = []
    for part in ["P01", "P02", "P03"]:
        for a, b in itertools.combinations(STIMULI, 2):
            for x, y in ((a, b), (b, a)):
                diff = strength[x] - strength[y]
                p = 1 / (1 + math.exp(-2.5 * diff))
                trials.append(dict(participant=part, stim_x=x, stim_y=y,
                                   choice="x" if rng.random() < p else "y",
                                   is_repeat=0, order="AB" if x == a else "BA"))
    return trials


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="run on synthetic data")
    args = ap.parse_args()

    trials = demo_trials() if args.demo else load_trials(DATA / "listening_trials.csv")
    if not trials:
        print("no listening data yet:", DATA / "listening_trials.csv")
        return 1

    items = [s for s in STIMULI if any(s in (t["stim_x"], t["stim_y"]) for t in trials)]
    W, N = wins_matrix(trials, items)
    bt = bt_fit(W, N)
    boot = bootstrap(trials, items)
    lo = np.percentile(boot, 2.5, axis=0)
    hi = np.percentile(boot, 97.5, axis=0)

    order = np.argsort(-bt)
    lines = []
    lines.append("# Listening experiment - analysis" + (" (DEMO DATA)" if args.demo else ""))
    lines.append("")
    n_part = len({t["participant"] for t in trials})
    n_tri = len(trials)
    n_eq = sum(1 for t in trials if t["choice"] == "equal")
    lines += [f"- participants: {n_part}", f"- trials: {n_tri} "
              f"(ties: {n_eq}, {100*n_eq/n_tri:.1f}%)", ""]
    lines += ["## Bradley-Terry loudness scale (higher = louder)", "",
              "| rank | stimulus | strength | 95% CI |", "| --- | --- | --- | --- |"]
    for k, i in enumerate(order, 1):
        lines.append(f"| {k} | {items[i]} | {bt[i]:.3f} | "
                     f"[{lo[i]:.3f}, {hi[i]:.3f}] |")
    # rank stability from the bootstrap
    ranks = np.argsort(-boot, axis=1)
    stab = []
    for k, i in enumerate(order):
        stab.append(float(np.mean(ranks[:, k] == i)))
    lines += ["", "Bootstrap share of resamples in which the item kept the same rank: "
              + ", ".join(f"{items[i]} {100*s:.0f}%" for i, s in zip(order, stab)), ""]

    # model comparison
    models = load_model_values()
    agree_rows = []
    if models:
        lines += ["## Model vs subjective", "",
                  "| model | metric | pairwise agreement | Spearman rho (p) | Kendall tau (p) |",
                  "| --- | --- | --- | --- | --- |"]
        for (model, metric), vals in sorted(models.items()):
            if not all(s in vals for s in items):
                continue
            c = concordance(vals, bt, items)
            agree_rows.append(dict(model=model, metric=metric,
                                   agreement=c["agree"], total=c["total"],
                                   frac=round(c["frac"], 4),
                                   spearman=round(c["spearman"], 4),
                                   spearman_p=round(c["spearman_p"], 4),
                                   kendall=round(c["kendall"], 4),
                                   kendall_p=round(c["kendall_p"], 4)))
            lines.append(f"| {model} | {metric} | {c['agree']}/{c['total']} "
                         f"({100*c['frac']:.0f}%) | {c['spearman']:.3f} "
                         f"({c['spearman_p']:.3f}) | {c['kendall']:.3f} "
                         f"({c['kendall_p']:.3f}) |")
    else:
        lines += ["## Model vs subjective", "",
                  "`shared/analysis/model_single_values.csv` not found - run the",
                  "model collectors after the listening data are locked."]

    rho_rank = ranking_spearman(trials, bt, items)
    if rho_rank is not None:
        lines += ["", f"Spearman rho between the direct ranking task and the BT "
                  f"scale: {rho_rank:.3f}"]

    (ANA / "analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(ANA / "bt_scale.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stimulus", "strength", "ci_lo", "ci_hi", "rank"])
        for k, i in enumerate(order, 1):
            w.writerow([items[i], round(float(bt[i]), 6), round(float(lo[i]), 6),
                        round(float(hi[i]), 6), k])
    if agree_rows:
        with open(ANA / "pairwise_agreement.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(agree_rows[0].keys()))
            w.writeheader()
            w.writerows(agree_rows)

    # figure
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 3.2))
        ypos = np.arange(len(order))[::-1]
        ax.errorbar(bt[order], ypos,
                    xerr=[bt[order] - lo[order], hi[order] - bt[order]],
                    fmt="o", capsize=4)
        ax.set_yticks(ypos)
        ax.set_yticklabels([items[i] for i in order])
        ax.set_xlabel("Bradley-Terry strength (log scale, higher = louder)")
        ax.set_title("Subjective loudness scale" + (" (demo)" if args.demo else ""))
        ax.grid(axis="x", alpha=0.3)
        fig.tight_layout()
        fig.savefig(ANA / "fig_bt_scale.png", dpi=160)
        plt.close(fig)
    except Exception as e:
        lines.append(f"\n(figure not produced: {e})")

    print("\n".join(lines))
    print(f"\nwritten: {ANA/'analysis.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
