"""Overview figure of the six experimental stimuli (waveform + RMS envelope)."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
MASTER = ROOT / "shared" / "stimuli" / "master"
OUT = ROOT / "shared" / "analysis" / "fig_stimuli.png"

ITEMS = [("TS14_propeller", "TS14 propeller airplane"),
         ("TS16_hairdryer", "TS16 hairdryer"),
         ("TS19_doorcreak", "TS19 door creak"),
         ("TS20_coins", "TS20 shaking coins"),
         ("TS21_jackhammer", "TS21 jackhammer"),
         ("TS23_typewriter", "TS23 typewriter")]


def envelope(x: np.ndarray, fs: int, win: float = 0.02) -> tuple[np.ndarray, np.ndarray]:
    n = max(1, int(win * fs))
    k = len(x) // n
    e = np.sqrt(np.mean(x[:k * n].reshape(k, n) ** 2, axis=1))
    t = (np.arange(k) + 0.5) * win
    return t, e


def main() -> int:
    fig, axes = plt.subplots(3, 2, figsize=(10, 6.5), sharex=True, sharey=True)
    for ax, (name, title) in zip(axes.ravel(), ITEMS):
        x, fs = sf.read(str(MASTER / f"{name}.wav"), always_2d=False)
        t = np.arange(len(x)) / fs
        t50, e50 = envelope(x, fs, 0.02)
        ax.plot(t, x * 1e3, lw=0.3, color="0.7")
        ax.plot(t50, e50 * 1e3, lw=1.4, color="C3")
        ax.set_title(title, fontsize=9)
        ax.grid(alpha=0.25)
        if ax is axes[-1, 0]:
            ax.set_ylabel("pressure (mPa)")
        if ax in (axes[-1, 0], axes[-1, 1]):
            ax.set_xlabel("time (s)")
    fig.suptitle("Experimental stimuli: waveform (grey) and 20 ms RMS envelope (red); "
                 "all six normalized to equal RMS (60 dB SPL)", fontsize=10)
    fig.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160)
    plt.close(fig)
    print(f"written: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
