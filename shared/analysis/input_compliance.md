# 输入文件合规性检查

对照：计划 §4.3；ISO 532-1 第 4/6.2 条与 Annex A；ISO 532-3 第 5 条与 Annex A。
验收口径：532-1 由 exe 的实际读取要求决定；532-3 由 Matlab 参考实现的要求决定。

## ISO 532-1 输入（iso532_1/stimuli/in_532_1/）

| 文件 | fs | 声道 | 编码 | 时长 | RMS (dB SPL) | 峰值 (Pa) | 头部块 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TS14_propeller | 48000 | 1 | FLOAT | 2.000 s | 60.00 | 0.0460 | fmt+data | PASS |
| TS16_hairdryer | 48000 | 1 | FLOAT | 2.000 s | 60.00 | 0.0908 | fmt+data | PASS |
| TS19_doorcreak | 48000 | 1 | FLOAT | 2.000 s | 60.00 | 0.1105 | fmt+data | PASS |
| TS20_coins | 48000 | 1 | FLOAT | 2.000 s | 60.00 | 0.2280 | fmt+data | PASS |
| TS21_jackhammer | 48000 | 1 | FLOAT | 2.000 s | 60.00 | 0.2190 | fmt+data | PASS |
| TS23_typewriter | 48000 | 1 | FLOAT | 2.000 s | 60.00 | 0.3418 | fmt+data | PASS |

## ISO 532-3 输入（iso532_3/stimuli/in_532_3/）

| 文件 | fs | 声道 | 编码 | 时长 | 峰值 (dBFS) | 折算 RMS (dB SPL) | L==R | 余量 | 头部块 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TS14_propeller | 32000 | 2 | PCM_24 | 2.000 s | -35.8 | 60.00 | 是 | 35.8 dB | fmt+data | PASS |
| TS16_hairdryer | 32000 | 2 | PCM_24 | 2.000 s | -29.9 | 60.00 | 是 | 29.9 dB | fmt+data | PASS |
| TS19_doorcreak | 32000 | 2 | PCM_24 | 2.000 s | -28.2 | 60.00 | 是 | 28.2 dB | fmt+data | PASS |
| TS20_coins | 32000 | 2 | PCM_24 | 2.000 s | -21.7 | 59.99 | 是 | 21.7 dB | fmt+data | PASS |
| TS21_jackhammer | 32000 | 2 | PCM_24 | 2.000 s | -22.3 | 59.98 | 是 | 22.3 dB | fmt+data | PASS |
| TS23_typewriter | 32000 | 2 | PCM_24 | 2.000 s | -18.4 | 59.98 | 是 | 18.4 dB | fmt+data | PASS |

## 逐项结果

| 检查项 | 标准 | 结果 |
| --- | --- | --- |
| 532-1 采样率 48 kHz | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 单声道 | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 32-bit float | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 仅 fmt+data 块 | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 数值为 Pa（非归一化） | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 无削波 | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 无 NaN/Inf | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 RMS 与目标差 ≤0.1 dB | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 无直流偏移 | ISO 532-1 §4/§6.2 | 6/6 |
| 532-1 与母带逐字节相同 | ISO 532-1 §4/§6.2 | 6/6 |
| 532-3 采样率 32 kHz | ISO 532-3 §5/Annex A | 6/6 |
| 532-3 双声道 | ISO 532-3 §5/Annex A | 6/6 |
| 532-3 24-bit PCM | ISO 532-3 §5/Annex A | 6/6 |
| 532-3 仅 fmt+data 块 | ISO 532-3 §5/Annex A | 6/6 |
| 532-3 左右声道相同（diotic） | ISO 532-3 §5/Annex A | 6/6 |
| 532-3 无削波 | ISO 532-3 §5/Annex A | 6/6 |
| 532-3 峰值余量 ≥8 dB | ISO 532-3 §5/Annex A | 6/6 |
| 532-3 折算 RMS 与目标差 ≤0.1 dB | ISO 532-3 §5/Annex A | 6/6 |

> 文件本身**不编码**声场/传递函数：532-1 的 F/D 与 532-3 的 ff/df/ed 是计算时参数，
> 需在报告中声明（本实验主分析用 F 与 ff，敏感性分析用 D 与 df/ed）。
> 绝对声压级依赖实验室的播放校准（`shared/data/calibration.md`），文件只保证
> 在“0 dBFS 方正弦 = 100 dB SPL”的约定下与标称电平一致。
