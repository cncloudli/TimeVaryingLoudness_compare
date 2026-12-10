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
    TS14_propeller   low-frequency, slowly modulated
    TS16_hairdryer   steady broadband
    TS19_doorcreak   tonal, continuously changing
    TS20_coins       irregular broadband bursts
    TS21_jackhammer  periodic low-frequency impacts
    TS23_typewriter  rapid high-frequency transients
(all 2.0 s, 60 dB SPL RMS nominal; file values are sound pressure in Pa.)
Source: ISO 532-1 Annex B.5 test signals 14/16/19/20/21/23.

The listener only sees position codes ("first/second sound", "sound 1..6"),
never the source name or the level.

All responses are appended to shared/data/task_pairwise.csv (pairwise) or
shared/data/task_ranking.csv (ranking).  The playback gain is for the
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
CONFIG = DATA / "playback_config.json"
STIMULI = [
    "TS14_propeller", "TS16_hairdryer", "TS19_doorcreak",
    "TS20_coins", "TS21_jackhammer", "TS23_typewriter",
]
FS = 48000
P_REF = 20e-6                                  # Pa
# "0 dBFS sine = 100 dB SPL rms" (ISO 532-1 Annex B convention).
# The master files are in pascal, so playback must divide by this to get
# normalised samples; otherwise the digital peak is 9 dB higher than it should be.
FULL_SCALE_PA = P_REF * 10 ** (100 / 20) * np.sqrt(2)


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


def max_safe_gain() -> float:
    """Largest --gain-db for which the loudest stimulus still fits in FS."""
    import soundfile as sf
    peak = 0.0
    for s in STIMULI:
        x, _ = sf.read(str(MASTER / f"{s}.wav"), always_2d=False)
        peak = max(peak, float(np.max(np.abs(x))) / FULL_SCALE_PA)
    return 20 * np.log10(0.98 / peak) if peak > 0 else 99.0


def pick_device(arg):
    if arg is None:
        return None
    if isinstance(arg, int):
        return arg
    return int(arg) if str(arg).isdigit() else arg


def list_devices() -> None:
    """Show output devices with default rate and whether 48/44.1 kHz play."""
    import sounddevice as sd
    devs = sd.query_devices()
    apis = sd.query_hostapis()

    def support(i: int, rate: int) -> str:
        for ch, tag in ((1, "yes"), (2, "2ch")):
            try:
                sd.check_output_settings(device=i, samplerate=rate, channels=ch)
                return tag
            except Exception:
                continue
        return "no"

    print(f'{"idx":>3} {"out":>3} {"default":>8} {"48k":>4} {"44k":>4}  {"host API":<16} name')
    for i, d in enumerate(devs):
        if d["max_output_channels"] < 1:
            continue
        fs = int(round(d["default_samplerate"]))
        api = apis[d["hostapi"]]["name"]
        print(f'{i:>3} {d["max_output_channels"]:>3} {fs:>8} '
              f'{support(i, 48000):>4} {support(i, 44100):>4}  {api:<16} {d["name"]}')
    print()
    print("48k/44k = mono playback supported (yes), only stereo (2ch), or no.")
    print("Our stimuli are 48 kHz: prefer a device with 48k=yes.")
    print("'no' can also mean the device is busy (exclusive mode / another app).")


def play(x: np.ndarray, fs: int, gain_db: float, device) -> None:
    """Play with a few fallbacks so that arbitrary sound cards work.

    The signal is normalised by FULL_SCALE_PA (file values are pascal under
    the 0 dBFS = 100 dB SPL convention), then the gain is applied.  If the
    result would exceed full scale the call raises: silently attenuating
    would invalidate the calibration and the relative levels.
    """
    import sounddevice as sd
    y = (x / FULL_SCALE_PA) * 10 ** (gain_db / 20.0)
    peak = float(np.max(np.abs(y)))
    if peak > 0.98:
        raise RuntimeError(
            f"signal would clip (peak {peak:.2f} FS at {gain_db:+.1f} dB gain); "
            f"lower --gain-db or recalibrate")
    sd.stop()

    info = sd.query_devices(device, kind="output")
    fs_dev = int(round(info["default_samplerate"]))
    candidates = [(y, fs)]
    if y.ndim == 1:
        candidates.append((np.column_stack([y, y]), fs))
    if fs_dev != fs:
        from math import gcd
        from scipy.signal import resample_poly
        g = gcd(fs, fs_dev)
        yr = resample_poly(y, fs_dev // g, fs // g)
        candidates.append((yr, fs_dev))
        if y.ndim == 1:
            candidates.append((np.column_stack([yr, yr]), fs_dev))

    last = None
    for data, rate in candidates:
        try:
            sd.play(data, rate, device=device, blocking=True)
            return
        except Exception as e:
            last = e
    raise RuntimeError(f"playback failed on device {device}: {last}")


def beep(fs: int = 48000, f: float = 1000.0, dur: float = 0.08, amp: float = 0.05):
    import sounddevice as sd
    t = np.arange(int(fs * dur)) / fs
    y = amp * np.sin(2 * np.pi * f * t) * np.hanning(len(t))
    sd.play(y, fs, blocking=True)


def wait_key(allowed: str, prompt: str, pause: float = 0.5):
    """Blocking single-key read (Windows); returns (key, time_of_press).

    The press time is captured immediately; `pause` seconds are then spent
    before returning, so the listener can register the key before playback
    continues - without inflating the recorded reaction time.
    """
    import msvcrt
    print(prompt, end="", flush=True)
    while msvcrt.kbhit():          # drop keys pressed during playback
        msvcrt.getwch()
    while True:
        k = msvcrt.getwch()
        if k in ("\x03",):
            raise KeyboardInterrupt
        if k.lower() in allowed:
            print(k)
            t_press = time.perf_counter()
            if pause > 0:
                time.sleep(pause)
            return k.lower(), t_press
        if k in ("\r", "\n"):
            continue


# --------------------------------------------------------------------------
def build_trials(seed: int, reps: int = 2, block_size: int = 10):
    """All 15 pairs in both orders (30 ordered trials) x `reps` repetitions.

    With few participants (course condition: two group members), reliability
    comes from repeating the whole set rather than from many listeners;
    `reps=2` gives 60 trials (~10-12 min), `reps=1` gives 30.
    """
    pairs = [(a, b) for i, a in enumerate(STIMULI) for b in STIMULI[i + 1:]]
    base = []
    for k, (a, b) in enumerate(pairs, 1):
        base.append(dict(pair_id=k, stim_x=a, stim_y=b, order="AB", is_repeat=0))
        base.append(dict(pair_id=k, stim_x=b, stim_y=a, order="BA", is_repeat=0))
    rng = random.Random(seed)
    trials = []
    for _ in range(max(1, reps)):
        block = [dict(t) for t in base]
        rng.shuffle(block)
        trials += block
    for i, t in enumerate(trials, 1):
        t["trial"] = i
        t["block"] = (i - 1) // max(1, block_size) + 1
    return trials


def ensure_csv(path: Path, header: list[str]) -> None:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(header)


def count_rows(path: Path, participant: str, session: str) -> int:
    """Rows already recorded for this participant+session (duplicate guard)."""
    if not path.exists():
        return 0
    n = 0
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("participant") == participant and r.get("session") == session:
                n += 1
    return n


def guard_duplicate(out: Path, args) -> int:
    """Return 2 (and print a hint) if this participant/session already exists."""
    if args.dry_run:
        return 0
    n = count_rows(out, args.participant, args.session)
    if n and not args.force:
        print(f"[error] {out.name} 已有 {n} 行 {args.participant}/session {args.session} 的记录；"
              f"继续会重复记录。")
        print("        换一个 --session，或加 --force 继续追加。")
        return 2
    return 0


def load_config() -> dict:
    """Playback settings saved after calibration (device + gain)."""
    if CONFIG.exists():
        try:
            return json.loads(CONFIG.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_config(device, gain_db: float) -> None:
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps({"device": device, "gain_db": float(gain_db)},
                                 ensure_ascii=False, indent=2),
                      encoding="utf-8")


def task_pairwise(args) -> None:
    stim = {} if args.dry_run else load_stimuli()
    trials = build_trials(args.seed, args.reps, args.block_size)
    out = DATA / ("_selftest_trials.csv" if args.dry_run else "task_pairwise.csv")
    header = ["timestamp", "participant", "session", "trial", "block", "pair_id",
              "stim_x", "stim_y", "order", "choice", "rt_ms", "replay", "is_repeat"]
    if args.dry_run:
        out.unlink(missing_ok=True)              # dry runs must not accumulate
    ensure_csv(out, header)
    rc = guard_duplicate(out, args)
    if rc:
        return rc

    print(f"\n=== 两两比较：被试 {args.participant} ===")
    print(f"共 {len(trials)} 试次，每 {args.block_size} 试次休息，两个声音间隔 {args.isi:.1f} s，增益 {args.gain_db:+.1f} dB，设备 {args.device}"
          + ("   [DRY RUN: 无音频，随机作答]" if args.dry_run else ""))
    print("按键：1 = 第一个更响，2 = 第二个更响，3 = 差不多，r = 重听一次，q = 退出\n")
    if not args.dry_run:
        wait_key("s", "按 s 开始：", args.post_pause)

    rng = random.Random(args.seed + 1)
    last_block = 0
    n_done = 0
    for t in trials:
        if t["block"] != last_block:
            last_block = t["block"]
            if t["block"] > 1:
                print(f"\n--- 第 {t['block']} 组 ---")
                if not args.dry_run:
                    wait_key("s", "休息一下，按 s 继续：", args.post_pause)
        print(f"\n[第 {t['trial']}/{len(trials)} 试次]  先后播放两个声音")
        replay = 0
        if args.dry_run:
            k = rng.choice("123")
            rt = 500.0
        else:
            while True:                          # playback + answer, replay allowed N times
                print("  第 1 个声音")
                play(stim[t["stim_x"]], FS, args.gain_db, args.device)
                time.sleep(args.isi)
                print("  第 2 个声音")
                play(stim[t["stim_y"]], FS, args.gain_db, args.device)
                t0 = time.perf_counter()
                again = False
                while True:                      # key handling
                    k, t_key = wait_key("123rq", "  请作答（1 = 第一个更响，2 = 第二个更响，3 = 差不多；r = 重听，q = 退出）：",
                                        args.post_pause)
                    if k == "q":
                        print("\n已保存，退出。")
                        return
                    if k == "r":
                        if replay < args.max_replay:
                            replay += 1
                            print(f"  （重听，第 {replay} 次）")
                            again = True
                            break
                        print(f"  每对最多重听 {args.max_replay} 次，请直接按 1/2/3")
                        continue
                    rt = (t_key - t0) * 1000
                    break
                if not again:
                    break
        choice = {"1": "x", "2": "y", "3": "equal"}[k]
        with open(out, "a", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow([
                dt.datetime.now().isoformat(timespec="seconds"), args.participant,
                args.session, t["trial"], t["block"], t["pair_id"],
                t["stim_x"], t["stim_y"], t["order"], choice,
                f"{rt:.0f}", replay, t["is_repeat"]])
        n_done += 1
    print(f"\n=== 完成：{n_done} 个试次已写入 {out.relative_to(ROOT)} ===")


def task_ranking(args) -> None:
    stim = {} if args.dry_run else load_stimuli()
    out = DATA / ("_selftest_ranking.csv" if args.dry_run else "task_ranking.csv")
    ensure_csv(out, ["timestamp", "participant", "session", "round", "stimulus",
                     "rank", "order_shown"])
    rc = guard_duplicate(out, args)
    if rc:
        return rc
    rng = random.Random(args.seed)

    def play_all(order):
        for i, s in enumerate(order, 1):
            print(f"  [{i}/6] 第 {i} 个声音")
            if not args.dry_run:
                play(stim[s], FS, args.gain_db, args.device)
                time.sleep(args.rank_isi)

    print(f"\n=== 排序任务：被试 {args.participant} ==="
          + ("   [DRY RUN]" if args.dry_run else ""))
    for rnd in (1, 2):
        order = STIMULI[:]
        rng.shuffle(order)
        print(f"\n--- 第 {rnd} 轮 ---  逐个播放 6 个声音")
        play_all(order)
        if args.dry_run:
            loud_order = rng.sample(range(1, 7), 6)
        else:
            while True:
                raw = input(
                    "请按【从最响到最轻】的顺序输入声音序号（空格分隔，例如 4 2 5 1 6 3）。\n"
                    "  r 3 = 重听第 3 个，r = 全部重听。\n"
                    "  顺序：").split()
                if raw and raw[0].lower() == "r":
                    if len(raw) == 2 and raw[1].isdigit() and 1 <= int(raw[1]) <= 6:
                        print(f"  （重听第 {int(raw[1])} 个）")
                        play(stim[order[int(raw[1]) - 1]], FS, args.gain_db, args.device)
                    else:
                        print("  （全部重听）")
                        play_all(order)
                    continue
                if len(raw) == 6 and sorted(raw) == [str(i) for i in range(1, 7)]:
                    # input is loudest->quietest; store quietest->loudest for ranks
                    loud_order = [int(v) for v in reversed(raw)]
                    time.sleep(args.post_pause)
                    break
                print("  输入无效：需要 1~6 的一个排列，例如 4 2 5 1 6 3")
        # rank of position p = its index in the quietest->loudest order
        ranks = [0] * 6
        for k, p in enumerate(loud_order, 1):
            ranks[p - 1] = k
        with open(out, "a", encoding="utf-8", newline="") as f:
            for s, r in zip(order, ranks):
                csv.writer(f).writerow([
                    dt.datetime.now().isoformat(timespec="seconds"),
                    args.participant, args.session, rnd, s, int(r),
                    "|".join(order)])
        print("  已保存。")
    print(f"\n=== 完成：{out.relative_to(ROOT)} ===")


def task_calibration(args) -> None:
    """Play a 1 kHz reference tone so that the chain can be measured."""
    import sounddevice as sd
    fs = FS
    dur = args.cal_seconds
    t = np.arange(int(fs * dur)) / fs
    # nominal 60 dB SPL sine under the 0 dBFS = 100 dB SPL convention
    p_rms = 20e-6 * 10 ** (60 / 20)
    x = p_rms * np.sqrt(2) * np.sin(2 * np.pi * 1000 * t)
    n = int(0.05 * fs)
    w = 0.5 * (1 - np.cos(np.pi * np.arange(n) / n))
    x[:n] *= w
    x[-n:] *= w[::-1]
    peak_dbfs = 20 * np.log10(np.max(np.abs(x)) / (20e-6 * 10 ** (100 / 20) * np.sqrt(2)))
    print("\n=== 声学校准 ===")
    print("参考信号：1 kHz 正弦，0.02 Pa rms，按文件约定 = 60.0 dB SPL rms")
    print(f"数字电平：峰值 {peak_dbfs:.1f} dBFS（余量 {-peak_dbfs:.1f} dB，--gain-db 不要超过这个余量-2 dB）")
    print(f"设备：{args.device}，播放增益 {args.gain_db:+.1f} dB（只影响余量，不改变目标读数）")
    print(f"播放 {args.cal_repeat} 次，每次 {dur:.0f} s。")
    print("用声级计/人工耳在耳道处测：调系统音量，使读数 = 60.0 dB SPL。")
    print("达到后保持 系统音量、--gain-db、耳机与佩戴位置 不变，")
    print("并把设备/音量/实测值记到 shared/data/calibration.md\n")
    wait_key("s", "按 s 开始播放：", args.post_pause)
    for _ in range(max(1, args.cal_repeat)):
        play(x, fs, args.gain_db, args.device)
        time.sleep(0.3)
    print("完成。若读数偏差 > 1 dB，调系统音量后重新运行本命令。")
    if not args.no_save_config:
        save_config(args.device, args.gain_db)
        print(f"已保存播放配置：device={args.device}, gain={args.gain_db:+.1f} dB"
              f" → {CONFIG.relative_to(ROOT)}")
        print("之后的 pairwise / ranking 不写 --device / --gain-db 也会自动用这套配置。")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", choices=["pairwise", "ranking", "calibration"],
                    default="pairwise")
    ap.add_argument("--participant", default="P00")
    ap.add_argument("--session", default="1")
    ap.add_argument("--gain-db", type=float, default=None,
                    help="playback gain in dB (default: from playback_config.json, else 0)")
    ap.add_argument("--device", default=None,
                    help="sounddevice output device id or name (default: from playback_config.json)")
    ap.add_argument("--seed", type=int, default=20261205)
    ap.add_argument("--reps", type=int, default=2,
                    help="repetitions of the 30 ordered trials (default 2 -> 60 trials)")
    ap.add_argument("--block-size", type=int, default=10,
                    help="trials per block before a break (default 10)")
    ap.add_argument("--post-pause", type=float, default=0.5,
                    help="pause after a key press before continuing (s)")
    ap.add_argument("--rank-isi", type=float, default=1.0,
                    help="gap between the six ranking sounds (s), first play and replay")
    ap.add_argument("--force", action="store_true",
                    help="append even if this participant/session already has rows")
    ap.add_argument("--isi", type=float, default=1.0,
                    help="silent gap between the two sounds (s)")
    ap.add_argument("--max-replay", type=int, default=1,
                    help="maximum number of replays per pair")
    ap.add_argument("--list-devices", action="store_true")
    ap.add_argument("--cal-seconds", type=float, default=10.0,
                    help="duration of the calibration tone (s)")
    ap.add_argument("--cal-repeat", type=int, default=3,
                    help="how many times the calibration tone is played")
    ap.add_argument("--no-save-config", action="store_true",
                    help="do not write the playback config after calibration")
    ap.add_argument("--dry-run", action="store_true",
                    help="no audio, random answers; writes _selftest_*.csv")
    args = ap.parse_args()

    if args.list_devices:
        list_devices()
        return 0

    cfg = load_config()
    if args.device is None:
        args.device = cfg.get("device")
    if args.gain_db is None:
        args.gain_db = float(cfg.get("gain_db", 0.0))
    args.device = pick_device(args.device)          # "4" -> 4 (index), names stay str
    if cfg and args.task != "calibration":
        print(f"[playback config] device={args.device}, gain={args.gain_db:+.1f} dB "
              f"({CONFIG.relative_to(ROOT)})")
    if not args.dry_run:
        try:
            import sounddevice as sd
            info = sd.query_devices(args.device, kind="output")
            api = sd.query_hostapis(info["hostapi"])["name"]
            print(f"[device] {info['name']} | {api} | default fs {info['default_samplerate']:.0f} Hz")
        except Exception as e:
            print(f"[error] 输出设备 {args.device!r} 不可用：{e}")
            print("        插拔过声卡/重启后设备编号可能变化。请：")
            print("          1) python shared\\scripts\\play_trial.py --list-devices")
            print("          2) 重新校准（会自动覆盖 playback_config.json）")
            print("        或删除 shared\\data\\playback_config.json 后重来。")
            return 2

    try:
        mg = max_safe_gain()
        print(f"[headroom] 本批刺激最大可用增益 {mg:.1f} dB（建议 ≤ {mg - 2:.1f} dB）")
        if not args.dry_run and args.gain_db > mg - 0.5:
            print(f"[error] --gain-db {args.gain_db:+.1f} dB 会让最响的刺激削波；"
                  f"请降到 ≤ {mg - 2:.1f} dB（音量不够就加系统音量）")
            return 2
    except FileNotFoundError:
        pass

    if args.task == "pairwise":
        return task_pairwise(args) or 0
    elif args.task == "ranking":
        return task_ranking(args) or 0
    else:
        task_calibration(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
