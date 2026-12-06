"""Minimal WAV I/O helpers.

The ISO 532-1 reference executable only accepts plain RIFF/WAVE files whose
`fmt ` chunk is immediately followed by `data`.  Files written by libsndfile
or scipy contain extra chunks (`fact`, `PEAK`, `LIST` ...), which make the
reading routine fail with "invalid header".  These helpers therefore write
the canonical 44-byte header manually.
"""
from __future__ import annotations

import struct
from pathlib import Path

import numpy as np


def write_wav(path: str | Path, samples: np.ndarray, fs: int, fmt: str = "float32") -> None:
    """Write a mono WAV with a minimal header (fmt + data only).

    fmt: "float32" (IEEE float, 32 bit) or "int16" (PCM 16 bit).
    samples: 1-D array; for int16 give physical amplitude in [-1, 1).
    """
    x = np.asarray(samples, dtype=np.float64).ravel()
    if fmt == "float32":
        data = x.astype("<f4").tobytes()
        tag, bits, align = 3, 32, 4
    elif fmt == "int16":
        data = np.clip(np.round(x * 32767.0), -32768, 32767).astype("<i2").tobytes()
        tag, bits, align = 1, 16, 2
    else:
        raise ValueError(fmt)

    n = len(data)
    header = b"RIFF" + struct.pack("<I", 36 + n) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, tag, 1, fs, fs * align, align, bits)
    header += b"data" + struct.pack("<I", n)
    Path(path).write_bytes(header + data)


def wav_info(path: str | Path) -> dict:
    """Return sample rate, channels, subtype, frames, peak and RMS dBFS."""
    import soundfile as sf

    info = sf.info(str(path))
    x, fs = sf.read(str(path), always_2d=True)
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    rms = float(np.sqrt(np.mean(x ** 2))) if x.size else 0.0
    db = lambda v: 20 * np.log10(v) if v > 0 else -np.inf
    return dict(
        fs=fs, channels=x.shape[1], subtype=info.subtype, frames=len(x),
        duration=len(x) / fs, peak=peak, rms=rms, peak_dbfs=db(peak), rms_dbfs=db(rms),
    )
