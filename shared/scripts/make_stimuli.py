"""Build the six experimental stimuli and the two model-input sets.

Design
------
Six DIFFERENT realistic, complex, time-varying sounds from the ISO 532-1
Annex B.5 technical signals (48 kHz / mono / 16-bit).  They were selected so
that every one has at least ~2 s of active content (no long silent gaps that
would be padded into the 2 s window) and so that the set spans the dimensions
where the two loudness models can disagree:

    TS14 propeller airplane   low-frequency, slowly modulated
    TS16 hairdryer            steady broadband
    TS19 door creak           tonal, continuously changing
    TS20 shaking coins        irregular broadband bursts
    TS21 jackhammer           periodic low-frequency impacts
    TS23 typewriter           rapid high-frequency transients

All six are cut to 2.0 s, faded (20 ms raised-cosine) at both ends, DC
removed and equalised to 60 dB SPL RMS (unweighted).  The 15 pairwise
comparisons of the six stimuli are therefore all between different sounds at
the same overall level, i.e. every pair is informative for the model
comparison.

Files are written as 32-bit float mono 48 kHz WAV whose sample values are
**sound pressure in pascal** (exactly what ISO 532-1 expects for a float
input).  From that single master:

  iso532_1/stimuli/in_532_1/  copy of the master (48 kHz, mono, float, Pa)
  iso532_3/stimuli/in_532_3/  48 -> 32 kHz (anti-aliased), divided by
                              sqrt(2)*2 Pa  (full-scale sine = 100 dB SPL),
                              duplicated to two channels
"""
from __future__ import annotations

import csv
import struct
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "iso532_1" / "standards" / "ISO_532-1" / "Annex B.5"
MASTER = ROOT / "shared" / "stimuli" / "master"
IN1 = ROOT / "iso532_1" / "stimuli" / "in_532_1"
IN3 = ROOT / "iso532_3" / "stimuli" / "in_532_3"

DURATION = 2.0            # s
RAMP = 0.02               # s, raised-cosine at both ends
GUARD = 0.02              # s, keep the window away from the file edges
TARGET_DB = 60.0          # dB SPL RMS (unweighted), nominal
P_REF = 20e-6             # Pa
FULL_SCALE_PA = P_REF * 10 ** (100 / 20) * np.sqrt(2)   # 0 dBFS sine = 100 dB SPL
FS_MASTER = 48000
FS_MODEL3 = 32000

# ts, slug, file, category, description
SOURCES = [
    ("TS14", "propeller",  "Test signal 14 (propeller-driven airplane).wav",
     "low-frequency / modulated", "propeller-driven airplane"),
    ("TS16", "hairdryer",  "Test signal 16 (hairdryer).wav",
     "steady broadband", "hairdryer"),
    ("TS19", "doorcreak",  "Test signal 19 (door creak).wav",
     "tonal / slowly changing", "door creak"),
    ("TS20", "coins",      "Test signal 20 (shaking coins).wav",
     "irregular broadband bursts", "shaking coins"),
    ("TS21", "jackhammer", "Test signal 21 (jackhammer).wav",
     "periodic low-frequency impacts", "jackhammer"),
    ("TS23", "typewriter", "Test signal 23 (typewriter).wav",
     "rapid high-frequency transients", "electric typewriter"),
]


# --------------------------------------------------------------------------
# minimal WAV writer (fmt + data only; the ISO 532-1 exe rejects extra chunks)
# --------------------------------------------------------------------------
def write_wav(path: Path, x: np.ndarray, fs: int, fmt: str = "float32") -> None:
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    nch = x.shape[1]
    if fmt == "float32":
        data = x.astype("<f4").tobytes()
        tag, bits, width = 3, 32, 4
    elif fmt == "int16":
        data = np.clip(np.round(x * 32767.0), -32768, 32767).astype("<i2").tobytes()
        tag, bits, width = 1, 16, 2
    elif fmt == "int24":
        v = np.clip(np.round(x * 8388607.0), -8388608, 8388607).astype(np.int32)
        data = v.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
        tag, bits, width = 1, 24, 3
    else:
        raise ValueError(fmt)
    n = len(data)
    align = width * nch
    hdr = b"RIFF" + struct.pack("<I", 36 + n) + b"WAVE"
    hdr += b"fmt " + struct.pack("<IHHIIHH", 16, tag, nch, fs, fs * align, align, bits)
    hdr += b"data" + struct.pack("<I", n)
    path.write_bytes(hdr + data)


def read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    import soundfile as sf
    x, fs = sf.read(str(path), always_2d=True)
    return x.mean(axis=1), fs


def db(v: float) -> float:
    return 20 * np.log10(v) if v > 0 else -np.inf


def choose_window(x: np.ndarray, fs: int, dur: float, guard: float) -> tuple[int, int]:
    """2 s window with maximal RMS, starting in a locally quiet spot.

    The start is moved (within +/-150 ms of the RMS maximum) to the point with
    the smallest 20 ms amplitude, so that the fade-in does not land on a
    transient; the window is not allowed to lose more than 1 dB of RMS.
    """
    n = int(round(dur * fs))
    g = int(round(guard * fs))
    if len(x) <= n + 2 * g:
        return 0, min(len(x), n)
    hop = max(1, fs // 1000)                     # 1 ms
    best_s, best_e = g, -1.0
    for s in range(g, len(x) - n - g + 1, hop):
        e = float(np.mean(x[s:s + n] ** 2))
        if e > best_e:
            best_e, best_s = e, s
    w = int(0.02 * fs)
    lo = max(g, best_s - int(0.15 * fs))
    hi = min(len(x) - n - g, best_s + int(0.15 * fs))
    cand = []
    for s in range(lo, hi + 1, hop):
        q = float(np.max(np.abs(x[s:s + w])))
        cand.append((q, s))
    cand.sort()
    best_rms = np.sqrt(best_e)
    for q, s in cand:
        if np.sqrt(np.mean(x[s:s + n] ** 2)) >= best_rms * 10 ** (-1 / 20):
            return s, s + n
    return best_s, best_s + n


def apply_ramp(x: np.ndarray, fs: int, t: float = RAMP) -> np.ndarray:
    y = x.copy()
    n = int(round(t * fs))
    w = 0.5 * (1 - np.cos(np.pi * np.arange(n) / n))
    y[:n] *= w
    y[-n:] *= w[::-1]
    return y


def main() -> int:
    for d in (MASTER, IN1, IN3):
        d.mkdir(parents=True, exist_ok=True)

    rows = []
    for ts, slug, fname, category, desc in SOURCES:
        src = SRC / fname
        x, fs = read_wav_mono(src)
        if fs != FS_MASTER:
            raise RuntimeError(f"unexpected sample rate {fs} for {src}")
        s0, s1 = choose_window(x, fs, DURATION, GUARD)
        seg = apply_ramp(x[s0:s1], fs)
        seg = seg - seg.mean()                      # remove residual DC
        rms = float(np.sqrt(np.mean(seg ** 2)))
        seg = seg * (P_REF * 10 ** (TARGET_DB / 20)) / rms

        base = f"{ts}_{slug}"
        write_wav(MASTER / f"{base}.wav", seg, FS_MASTER, "float32")
        write_wav(IN1 / f"{base}.wav", seg, FS_MASTER, "float32")
        y32 = resample_poly(seg, 2, 3) / FULL_SCALE_PA      # 48k -> 32k
        write_wav(IN3 / f"{base}.wav", np.column_stack([y32, y32]), FS_MODEL3, "int24")

        peak = float(np.max(np.abs(seg)))
        rows.append(dict(
            stimulus=base, category=category, description=desc,
            source_ts=ts, source_file=fname, source_fs=fs,
            window_start_s=round(s0 / fs, 4), window_end_s=round(s1 / fs, 4),
            duration_s=DURATION, ramp_s=RAMP,
            rms_pa=round(P_REF * 10 ** (TARGET_DB / 20), 8),
            target_spl_db=TARGET_DB,
            measured_rms_spl_db=round(db(float(np.sqrt(np.mean(seg ** 2)))) - db(P_REF), 2),
            peak_pa=round(peak, 8), peak_spl_db=round(db(peak) - db(P_REF), 2),
            crest_db=round(db(peak) - db(float(np.sqrt(np.mean(seg ** 2)))), 2),
            master=str((MASTER / f"{base}.wav").relative_to(ROOT)),
            in_532_1=str((IN1 / f"{base}.wav").relative_to(ROOT)),
            in_532_3=str((IN3 / f"{base}.wav").relative_to(ROOT)),
        ))
        print(f"[ok] {base:18s} window={s0/fs:.2f}-{s1/fs:.2f}s  "
              f"rms={rows[-1]['measured_rms_spl_db']:.2f} dB SPL  "
              f"peak={rows[-1]['peak_spl_db']:.1f} dB SPL  crest={rows[-1]['crest_db']:.1f} dB")

    out = MASTER.parent / "stimuli_manifest.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"manifest: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
