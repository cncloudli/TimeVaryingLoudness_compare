"""Build the six experimental stimuli and the two model-input sets.

Design
------
Three base sounds (realistic, complex, time-varying) taken from the ISO 532-1
Annex B.5 technical signals, one per category where the two loudness models are
most likely to disagree:

    A  impulsive          machine gun (TS17, 2.91 s)
    B  fluctuating broad  hairdryer  (TS16, 4.11 s)
    C  low-frequency/mod  propeller airplane (TS14, 13.15 s)

Each base sound is cut to the 2.5 s window with the highest RMS, faded with
100 ms raised-cosine ramps, and equalised to 60 dB SPL RMS (unweighted); a
-6 dB version is produced as well (6 stimuli in total).

Files are written as 32-bit float mono 48 kHz WAV whose sample values are
**sound pressure in pascal** (this is exactly what ISO 532-1 expects for a
float input).  From that single master:

  iso532_1/stimuli/in_532_1/  copy of the master (48 kHz, mono, float, Pa)
  iso532_3/stimuli/in_532_3/  48 -> 32 kHz (anti-aliased), divided by
                              sqrt(2)*2 Pa  (so that a full-scale sine is
                              100 dB SPL RMS), duplicated to two channels

Duration 2.5 s keeps both models inside their recommended range
(ISO 532-3: single value valid for sounds up to 5 s).
"""
from __future__ import annotations

import csv
import struct
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[2]          # TimeVaryingLoudness_compare
SRC = ROOT / "iso532_1" / "standards" / "ISO_532-1" / "Annex B.5"
MASTER = ROOT / "shared" / "stimuli" / "master"
IN1 = ROOT / "iso532_1" / "stimuli" / "in_532_1"
IN3 = ROOT / "iso532_3" / "stimuli" / "in_532_3"

DURATION = 2.5            # s
RAMP = 0.1                # s, raised-cosine at both ends
TARGET_DB = 60.0          # dB SPL RMS (unweighted), nominal
LEVEL_STEP = 6.0          # dB, the second level condition
P_REF = 20e-6             # Pa
FULL_SCALE_PA = P_REF * 10 ** (100 / 20) * np.sqrt(2)   # sine peak at 0 dBFS = 100 dB SPL rms
FS_MASTER = 48000
FS_MODEL3 = 32000

SOURCES = [
    ("A", "TS17", "machinegun", "Test signal 17 (machine gun).wav",
     "impulsive", "machine gun, 6 bursts"),
    ("B", "TS16", "hairdryer", "Test signal 16 (hairdryer).wav",
     "fluctuating broadband", "hairdryer"),
    ("C", "TS14", "propeller", "Test signal 14 (propeller-driven airplane).wav",
     "low-frequency / modulated", "propeller-driven airplane"),
]


# --------------------------------------------------------------------------
# minimal WAV writers (fmt + data only; the ISO 532-1 exe rejects extra chunks)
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


def best_window(x: np.ndarray, fs: int, dur: float) -> tuple[int, int]:
    """2.5 s window maximising RMS, staying >= 100 ms away from the edges."""
    n = int(round(dur * fs))
    guard = int(0.1 * fs)
    if len(x) <= n + 2 * guard:
        return 0, min(len(x), n)
    hop = max(1, fs // 100)                      # 10 ms
    best, best_start = -1.0, guard
    for s in range(guard, len(x) - n - guard + 1, hop):
        e = float(np.mean(x[s:s + n] ** 2))
        if e > best:
            best, best_start = e, s
    return best_start, best_start + n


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
    for tag, ts, slug, fname, category, desc in SOURCES:
        src = SRC / fname
        x, fs = read_wav_mono(src)
        if fs != FS_MASTER:
            raise RuntimeError(f"unexpected sample rate {fs} for {src}")
        s0, s1 = best_window(x, fs, DURATION)
        seg = apply_ramp(x[s0:s1], fs)
        seg = seg - seg.mean()                     # remove residual DC of the source
        rms = float(np.sqrt(np.mean(seg ** 2)))
        seg = seg * (P_REF * 10 ** (TARGET_DB / 20)) / rms     # now in Pa

        for lvl_tag, gain_db in (("L0", 0.0), ("Lm6", -LEVEL_STEP)):
            y = seg * 10 ** (gain_db / 20)
            base = f"{tag}_{ts}_{slug}_{lvl_tag}"
            # ---- master (Pa, 48 kHz, float) ----
            write_wav(MASTER / f"{base}.wav", y, FS_MASTER, "float32")
            # ---- ISO 532-1 input: identical (float = Pa) ----
            write_wav(IN1 / f"{base}.wav", y, FS_MASTER, "float32")
            # ---- ISO 532-3 input: 32 kHz, 0 dBFS = 100 dB SPL, stereo ----
            y32 = resample_poly(y, 2, 3)                      # 48k -> 32k
            y32 = y32 / FULL_SCALE_PA
            write_wav(IN3 / f"{base}.wav", np.column_stack([y32, y32]),
                      FS_MODEL3, "int24")

            peak = float(np.max(np.abs(y)))
            target_pa = P_REF * 10 ** ((TARGET_DB + gain_db) / 20)
            rows.append(dict(
                stimulus=base, tag=tag, category=category, description=desc,
                source_ts=ts, source_file=fname, source_fs=fs,
                window_start_s=round(s0 / fs, 4), window_end_s=round(s1 / fs, 4),
                duration_s=DURATION, ramp_s=RAMP,
                rms_pa=round(target_pa, 8),
                target_spl_db=TARGET_DB + gain_db,
                measured_rms_spl_db=round(db(float(np.sqrt(np.mean(y ** 2)))) - db(P_REF), 2),
                peak_pa=round(peak, 8), peak_spl_db=round(db(peak) - db(P_REF), 2),
                crest_db=round(db(peak) - db(np.sqrt(np.mean(y ** 2))), 2),
                master=str((MASTER / f"{base}.wav").relative_to(ROOT)),
                in_532_1=str((IN1 / f"{base}.wav").relative_to(ROOT)),
                in_532_3=str((IN3 / f"{base}.wav").relative_to(ROOT)),
            ))
            print(f"[ok] {base}: rms={target_pa:.5f} Pa "
                  f"({rows[-1]['measured_rms_spl_db']:.1f} dB SPL), "
                  f"peak={rows[-1]['peak_spl_db']:.1f} dB SPL, "
                  f"crest={rows[-1]['crest_db']:.1f} dB")

    out = MASTER.parent / "stimuli_manifest.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"manifest: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
