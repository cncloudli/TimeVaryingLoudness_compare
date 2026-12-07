"""Check that every stimulus file satisfies the input requirements of the two
standards (plan section 4.3 / ISO 532-1 clause 4 and 6.2, ISO 532-3 clause 5
and Annex A).

Run from TimeVaryingLoudness_compare/:
    python shared/scripts/check_inputs.py

Output: shared/analysis/input_compliance.md (table + summary).
"""
from __future__ import annotations

import struct
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
MASTER = ROOT / "shared" / "stimuli" / "master"
IN1 = ROOT / "iso532_1" / "stimuli" / "in_532_1"
IN3 = ROOT / "iso532_3" / "stimuli" / "in_532_3"
OUT = ROOT / "shared" / "analysis" / "input_compliance.md"

STIMULI = [
    "A_TS17_machinegun_L0", "A_TS17_machinegun_Lm6",
    "B_TS16_hairdryer_L0", "B_TS16_hairdryer_Lm6",
    "C_TS14_propeller_L0", "C_TS14_propeller_Lm6",
]
P_REF = 20e-6
FULL_SCALE_PA = P_REF * 10 ** (100 / 20) * np.sqrt(2)   # sine peak at 0 dBFS = 100 dB SPL rms


def chunks(path: Path) -> list[str]:
    """Return the RIFF chunk ids in file order."""
    raw = path.read_bytes()
    out, off = [], 12
    while off + 8 <= len(raw):
        cid = raw[off:off + 4].decode("latin-1")
        size = struct.unpack("<I", raw[off + 4:off + 8])[0]
        out.append(cid.strip())
        off += 8 + size + (size & 1)
    return out


def db(v: float) -> float:
    return 20 * np.log10(v) if v > 0 else -np.inf


def check_master_or_in1(path: Path, expect_rms_pa: float) -> dict:
    info = sf.info(str(path))
    x, fs = sf.read(str(path), always_2d=True)
    x1 = x[:, 0]
    rms = float(np.sqrt(np.mean(x1 ** 2)))
    peak = float(np.max(np.abs(x1)))
    return dict(
        fs=fs, ch=x.shape[1], subtype=info.subtype, dur=len(x) / fs,
        rms=float(rms), peak_pa=float(peak),
        spl=db(float(np.sqrt(np.mean(x1 ** 2))) ) - db(P_REF),
        rms_err_db=db(rms) - db(expect_rms_pa),
        finite=bool(np.all(np.isfinite(x1))),
        dc=float(abs(np.mean(x1))),
        chunks="+".join(chunks(path)),
        checks=dict(
            fs_48k=(fs == 48000),
            mono=(x.shape[1] == 1),
            float32=(info.subtype == "FLOAT"),
            minimal_header=(chunks(path) == ["fmt", "data"]),
            in_pascal_range=(peak < 10.0),            # not normalised to +-1
            no_clip=(peak < 1.0),
            finite=bool(np.all(np.isfinite(x1))),
            rms_within_0p1db=(abs(db(rms) - db(expect_rms_pa)) <= 0.1),
            dc_negligible=(abs(float(np.mean(x1))) < 1e-6),
        ),
    )


def check_in3(path: Path, expect_rms_pa: float) -> dict:
    info = sf.info(str(path))
    x, fs = sf.read(str(path), always_2d=True)
    peak = float(np.max(np.abs(x)))
    rms_n = float(np.sqrt(np.mean(x ** 2)))
    left_eq_right = bool(np.allclose(x[:, 0], x[:, 1], atol=1e-7))
    return dict(
        fs=fs, ch=x.shape[1], subtype=info.subtype, dur=len(x) / fs,
        peak_norm=peak, rms_norm=rms_n,
        rms_pa_equiv=float(rms_n * FULL_SCALE_PA),
        rms_err_db=db(rms_n * FULL_SCALE_PA) - db(expect_rms_pa),
        peak_dbfs=db(peak), headroom_db=-db(peak),
        chunks="+".join(chunks(path)),
        checks=dict(
            fs_32k=(fs == 32000),
            stereo=(x.shape[1] == 2),
            pcm24=(info.subtype == "PCM_24"),
            minimal_header=(chunks(path) == ["fmt", "data"]),
            diotic=left_eq_right,
            no_clip=(peak < 0.99),
            headroom_ge_8db=(-db(peak) >= 8.0),   # ISO 532-3 Annex A (C code)
            rms_within_0p1db=(abs(db(rms_n * FULL_SCALE_PA) - db(expect_rms_pa)) <= 0.1),
        ),
    )


def main() -> int:
    rows, n_fail = [], 0
    for name in STIMULI:
        target = 60.0 if name.endswith("_L0") else 54.0
        rms_pa = P_REF * 10 ** (target / 20)
        m = check_master_or_in1(MASTER / f"{name}.wav", rms_pa)
        a = check_master_or_in1(IN1 / f"{name}.wav", rms_pa)
        c = check_in3(IN3 / f"{name}.wav", rms_pa)
        # master and in_532_1 must be the same file
        same = (MASTER / f"{name}.wav").read_bytes() == (IN1 / f"{name}.wav").read_bytes()
        m["checks"]["same_as_master"] = True
        a["checks"]["same_as_master"] = same
        rows.append((name, target, m, a, c))
        n_fail += sum(1 for d in (a["checks"], c["checks"]) for ok in d.values() if not ok)

    L = ["# 输入文件合规性检查", "",
         "对照：计划 §4.3；ISO 532-1 第 4/6.2 条与 Annex A；ISO 532-3 第 5 条与 Annex A。",
         f"验收口径：532-1 由 exe 的实际读取要求决定；532-3 由 Matlab 参考实现的要求决定。",
         "", "## ISO 532-1 输入（iso532_1/stimuli/in_532_1/）", "",
         "| 文件 | fs | 声道 | 编码 | 时长 | RMS (dB SPL) | 峰值 (Pa) | 头部块 | 结论 |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, target, m, a, c in rows:
        ok = all(a["checks"].values())
        L.append(f"| {name} | {a['fs']} | {a['ch']} | {a['subtype']} | {a['dur']:.3f} s | "
                 f"{a['spl']:.2f} | {a['peak_pa']:.4f} | {a['chunks']} | "
                 f"{'PASS' if ok else 'FAIL'} |")
    L += ["", "## ISO 532-3 输入（iso532_3/stimuli/in_532_3/）", "",
          "| 文件 | fs | 声道 | 编码 | 时长 | 峰值 (dBFS) | 折算 RMS (dB SPL) | L==R | 余量 | 头部块 | 结论 |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, target, m, a, c in rows:
        ok = all(c["checks"].values())
        L.append(f"| {name} | {c['fs']} | {c['ch']} | {c['subtype']} | {c['dur']:.3f} s | "
                 f"{c['peak_dbfs']:.1f} | {db(c['rms_pa_equiv']) - db(P_REF):.2f} | "
                 f"{'是' if c['checks']['diotic'] else '否'} | {c['headroom_db']:.1f} dB | "
                 f"{c['chunks']} | {'PASS' if ok else 'FAIL'} |")
    L += ["", "## 逐项结果", ""]
    keys1 = ["fs_48k", "mono", "float32", "minimal_header", "in_pascal_range",
             "no_clip", "finite", "rms_within_0p1db", "dc_negligible", "same_as_master"]
    keys3 = ["fs_32k", "stereo", "pcm24", "minimal_header", "diotic", "no_clip",
             "headroom_ge_8db", "rms_within_0p1db"]
    L += ["| 检查项 | 标准 | 结果 |", "| --- | --- | --- |"]
    for k in keys1:
        n = sum(1 for _, _, m, a, c in rows if a["checks"].get(k))
        label = {"fs_48k": "采样率 48 kHz", "mono": "单声道", "float32": "32-bit float",
                 "minimal_header": "仅 fmt+data 块", "in_pascal_range": "数值为 Pa（非归一化）",
                 "no_clip": "无削波", "finite": "无 NaN/Inf",
                 "rms_within_0p1db": "RMS 与目标差 ≤0.1 dB", "dc_negligible": "无直流偏移",
                 "same_as_master": "与母带逐字节相同"}[k]
        L.append(f"| 532-1 {label} | ISO 532-1 §4/§6.2 | {n}/6 |")
    for k in keys3:
        n = sum(1 for _, _, m, a, c in rows if c["checks"].get(k))
        label = {"fs_32k": "采样率 32 kHz", "stereo": "双声道", "pcm24": "24-bit PCM",
                 "minimal_header": "仅 fmt+data 块", "diotic": "左右声道相同（diotic）",
                 "no_clip": "无削波", "headroom_ge_8db": "峰值余量 ≥8 dB",
                 "rms_within_0p1db": "折算 RMS 与目标差 ≤0.1 dB"}[k]
        L.append(f"| 532-3 {label} | ISO 532-3 §5/Annex A | {n}/6 |")
    L += ["", "> 文件本身**不编码**声场/传递函数：532-1 的 F/D 与 532-3 的 ff/df/ed 是计算时参数，",
          "> 需在报告中声明（本实验主分析用 F 与 ff，敏感性分析用 D 与 df/ed）。",
          "> 绝对声压级依赖实验室的播放校准（`shared/data/calibration.md`），文件只保证",
          "> 在“0 dBFS 方正弦 = 100 dB SPL”的约定下与标称电平一致。"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")

    print(f"failures: {n_fail}")
    print(f"written: {OUT}")
    for name, target, m, a, c in rows:
        bad_a = [k for k, v in a["checks"].items() if not v]
        bad_c = [k for k, v in c["checks"].items() if not v]
        if bad_a or bad_c:
            print(f"  {name}: 532-1 {bad_a} | 532-3 {bad_c}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
