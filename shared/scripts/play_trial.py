"""Listening experiment driver (pairwise comparison / ranking / calibration).

Usage (run from TimeVaryingLoudness_compare/):

    python shared/scripts/play_trial.py --list-devices
    python shared/scripts/play_trial.py --task calibration --gain-db 20
    python shared/scripts/play_trial.py --task pairwise --participant P01 --gain-db 20
    python shared/scripts/play_trial.py --task ranking  --participant P01 --gain-db 20

Keys during a pairwise trial:
    1 = X louder     2 = Y louder     3 = about the same
    r = replay the pair (allowed once)          q = quit and save

The six stimuli are the equal-RMS masters in shared/stimuli/master/:
    A_L0 A_Lm6 B_L0 B_Lm6 C_L0 C_Lm6
(A = machine gun, B = hairdryer, C = propeller airplane; L0 = 60 dB SPL RMS
nominal, Lm6 = 54 dB SPL nominal; file values are sound pressure in Pa.)

All responses are appended to shared/data/listening_trials.csv (pairwise) or
shared/data/ranking_task.csv (ranking).  The playback gain is for the
headphone chain only - the model inputs are always the unmodified Pa files.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[2]
MASTER = ROOT / "shared" / "stimuli" / "master"
DATA = ROOT / "shared" / "data"
STIMULI = ["A_L0", "A_Lm6", "B_L0", "B_Lm6", "C_L0", "C_Lm6"]
LABEL = {
    "A_L0": "A (machine gun, 0 dB)", "A_Lm6": "A (machine gun, -6 dB)",
    "B_L0": "B (hairdryer, 0 dB)",   "B_Lm6": "B (hairdryer, -6 dB)",
    "C_L0": "C (propeller, 0 dB)",   "C_Lm6": "C (propeller, -6 dB)",
}
FS = 48000


# --------------------------------------------------------------------------
def load_stimuli() -> dict[str, np.ndarray]:
    import soundfile as sf
    out = {}
    for s in STIMULI:
        x, fs = sf.read(str(MASTER / f"{s}.wav"), always_2d=False)
        if fs != FS:
            raise RuntimeError(f"{s}.wav has fs={fs}, expected {FS}")
        out[s] = np.asarray(x, dtype=np.float64)
    return out


def pick_device(arg: str | None):
    import sounddevice as sd
    if arg is None:
        return None
    return int(arg) if arg.isdigit() else arg


def play(x: np.ndarray, fs: int, gain_db: float, device) -> None:
    import sounddevice as sd
    y = x * 10 ** (gain_db / 20.0)
    peak = float(np.max(np.abs(y)))
    if peak > 0.98:                      # never clip
        y = y * (0.98 / peak)
        print(f"  [warning] gain reduced to avoid clipping (peak {peak:.3f})")
    sd.stop()
    try:
        sd.play(y, fs, device=device, blocking=True)
    except Exception:
        # some devices only accept their own default rate -> resample once
        from scipy.signal import resample_poly
        info = sd.query_devices(device, kind="output")
        fs_dev = int(round(info["default_samplerate"]))
        from math import gcd
        g = gcd(fs, fs_dev)
        y2 = resample_poly(y, fs_dev // g, fs // g)
        sd.play(y2, fs_dev, device=device, blocking=True)


def beep(fs: int = 48000, f: float = 1000.0, dur: float = 0.08, amp: float = 0.05):
    import sounddevice as sd
    t = np.arange(int(fs * dur)) / fs
    y = amp * np.sin(2 * np.pi * f * t) * np.hanning(len(t))
    sd.play(y, fs, blocking=True)


def wait_key(allowed: str, prompt: str) -> str:
    """Blocking single-key read (Windows)."""
    import msvcrt
    print(prompt, end="", flush=True)
    while True:
        k = msvcrt.getwch()
        if k in ("\x03",):
            raise KeyboardInterrupt
        if k.lower() in allowed:
            print(k)
            return k.lower()
        if k in ("\r", "\n"):
            continue


# --------------------------------------------------------------------------
def build_trials(seed: int, n_repeat: int = 3):
    pairs = [(a, b) for i, a in enumerate(STIMULI) for b in STIMULI[i + 1:]]
    trials = []
    for k, (a, b) in enumerate(pairs, 1):
        trials.append(dict(pair_id=k, stim_x=a, stim_y=b, order="AB", is_repeat=0))
        trials.append(dict(pair_id=k, stim_x=b, stim_y=a, order="BA", is_repeat=0))
    rng = random.Random(seed)
    reps = rng.sample(trials, n_repeat)
    for t in reps:
        trials.append(dict(pair_id=t["pair_id"], stim_x=t["stim_x"],
                           stim_y=t["stim_y"], order=t["order"], is_repeat=1))
    rng.shuffle(trials)
    for i, t in enumerate(trials, 1):
        t["trial"] = i
        t["block"] = (i - 1) // 11 + 1
    return trials


def ensure_csv(path: Path, header: list[str]) -> None:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(header)


def task_pairwise(args) -> None:
    stim = {} if args.dry_run else load_stimuli()
    trials = build_trials(args.seed)
    out = DATA / ("_selftest_trials.csv" if args.dry_run else "listening_trials.csv")
    header = ["timestamp", "participant", "session", "trial", "block", "pair_id",
              "stim_x", "stim_y", "order", "choice", "rt_ms", "replay", "is_repeat"]
    ensure_csv(out, header)

    print(f"\n=== pairwise task, participant {args.participant} ===")
    print(f"{len(trials)} trials, gain {args.gain_db:+.1f} dB, device {args.device}"
          + ("   [DRY RUN: no audio, random answers]" if args.dry_run else ""))
    print("Keys: 1 = X louder, 2 = Y louder, 3 = same, r = replay once, q = quit\n")
    if not args.dry_run:
        wait_key("s", "Press s to start (s = start): ")

    rng = random.Random(args.seed + 1)
    last_block = 0
    n_done = 0
    for t in trials:
        if t["block"] != last_block:
            last_block = t["block"]
            if t["block"] > 1:
                print(f"\n--- block {t['block']} ---")
                if not args.dry_run:
                    wait_key("s", "Take a short break. Press s to continue: ")
        print(f"\n[trial {t['trial']}/{len(trials)}]  "
              f"{LABEL[t['stim_x']]}   vs   {LABEL[t['stim_y']]}")
        replay = 0
        if args.dry_run:
            k = rng.choice("123")
            rt = 500.0
        else:
            while True:
                play(stim[t["stim_x"]], FS, args.gain_db, args.device)
                time.sleep(0.5)
                play(stim[t["stim_y"]], FS, args.gain_db, args.device)
                t0 = time.perf_counter()
                k = wait_key("123rq", "  Your answer (1/2/3, r=replay, q=quit): ")
                rt = (time.perf_counter() - t0) * 1000
                if k == "r" and replay == 0:
                    replay = 1
                    print("  (replay)")
                    continue
                if k == "q":
                    print("\n[quit] progress saved.")
                    return
                break
        choice = {"1": "x", "2": "y", "3": "equal"}[k]
        with open(out, "a", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow([
                dt.datetime.now().isoformat(timespec="seconds"), args.participant,
                args.session, t["trial"], t["block"], t["pair_id"],
                t["stim_x"], t["stim_y"], t["order"], choice,
                f"{rt:.0f}", replay, t["is_repeat"]])
        n_done += 1
    print(f"\n=== done: {n_done} trials written to {out.relative_to(ROOT)} ===")


def task_ranking(args) -> None:
    stim = {} if args.dry_run else load_stimuli()
    out = DATA / ("_selftest_ranking.csv" if args.dry_run else "ranking_task.csv")
    ensure_csv(out, ["timestamp", "participant", "session", "round", "stimulus",
                     "rank", "order_shown"])
    rng = random.Random(args.seed)
    print(f"\n=== ranking task, participant {args.participant} ==="
          + ("   [DRY RUN]" if args.dry_run else ""))
    for rnd in (1, 2):
        order = STIMULI[:]
        rng.shuffle(order)
        print(f"\n--- round {rnd} ---  listen to each sound, note its letter+level")
        for i, s in enumerate(order, 1):
            print(f"  [{i}/6] {LABEL[s]}")
            if not args.dry_run:
                play(stim[s], FS, args.gain_db, args.device)
                time.sleep(0.5)
        if args.dry_run:
            ranks = [str(v) for v in rng.sample(range(1, 7), 6)]
        else:
            while True:
                raw = input("Enter ranks 1-6 for:\n  " +
                            "\n  ".join(f"{LABEL[s]}" for s in order) +
                            "\n(space separated, 1 = quietest, 6 = loudest): ").split()
                if len(raw) == 6 and sorted(raw) == [str(i) for i in range(1, 7)]:
                    ranks = raw
                    break
                print("  invalid input, try again")
        with open(out, "a", encoding="utf-8", newline="") as f:
            for s, r in zip(order, ranks):
                csv.writer(f).writerow([
                    dt.datetime.now().isoformat(timespec="seconds"),
                    args.participant, args.session, rnd, s, int(r),
                    "|".join(order)])
        print("  saved.")
    print(f"\n=== done: {out.relative_to(ROOT)} ===")


def task_calibration(args) -> None:
    """Play a 1 kHz reference tone so that the chain can be measured."""
    import sounddevice as sd
    fs = FS
    dur = 3.0
    t = np.arange(int(fs * dur)) / fs
    # nominal 60 dB SPL sine under the 0 dBFS = 100 dB SPL convention
    p_rms = 20e-6 * 10 ** (60 / 20)
    x = p_rms * np.sqrt(2) * np.sin(2 * np.pi * 1000 * t)
    n = int(0.05 * fs)
    w = 0.5 * (1 - np.cos(np.pi * np.arange(n) / n))
    x[:n] *= w
    x[-n:] *= w[::-1]
    print("\n=== calibration ===")
    print(f"reference: 1 kHz sine, nominal 60.0 dB SPL rms (0 dBFS = 100 dB SPL)")
    print(f"device: {args.device}, playback gain {args.gain_db:+.1f} dB")
    print("Measure the SPL at the ear (artificial ear / SPL meter) while it plays.")
    print("Adjust the system volume so that the reading is 60.0 dB SPL; then")
    print("keep that volume for every participant and record it in")
    print("shared/data/calibration.md\n")
    wait_key("s", "Press s to play the reference (s = start): ")
    play(x, fs, args.gain_db, args.device)
    print("done.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", choices=["pairwise", "ranking", "calibration"],
                    default="pairwise")
    ap.add_argument("--participant", default="P00")
    ap.add_argument("--session", default="1")
    ap.add_argument("--gain-db", type=float, default=0.0)
    ap.add_argument("--device", default=None,
                    help="sounddevice output device id or name")
    ap.add_argument("--seed", type=int, default=20261205)
    ap.add_argument("--list-devices", action="store_true")
    ap.add_argument("--dry-run", action="store_true",
                    help="no audio, random answers; writes _selftest_*.csv")
    args = ap.parse_args()

    if args.list_devices:
        import sounddevice as sd
        print(sd.query_devices())
        return 0

    if args.task == "pairwise":
        task_pairwise(args)
    elif args.task == "ranking":
        task_ranking(args)
    else:
        task_calibration(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
