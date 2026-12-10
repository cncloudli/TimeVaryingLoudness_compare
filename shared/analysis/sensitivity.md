# 敏感性分析（计划 7.4）

每次只改一个变量；主指标为 532-1 的 N5、532-3 的 LTmax。
`τ vs 基准` = 该条件下 6 个刺激的排序与基准排序的 Kendall τ；
`ρ vs 主观` 与 `配对一致` 为与主观 BT 尺度的一致性（与 `analyze.py` 同一算法）。

## ISO532-1

| 条件 | 排序（响 → 轻） | τ vs 基准 | ρ vs 主观 (p) | 配对一致 | 量程 max/min |
| --- | --- | --- | --- | --- | --- |
| 基准：自由场 F，60 dB | jackhammer > typewriter > coins > hairdryer > doorcreak > propeller | 1.00 | 0.371 (0.468) | 10/15 | 4.8 |
| 扩散场 D，60 dB | typewriter > jackhammer > coins > hairdryer > doorcreak > propeller | 0.87 | 0.257 (0.623) | 9/15 | 5.1 |
| 自由场 F，50 dB | typewriter > jackhammer > coins > hairdryer > doorcreak > propeller | 0.87 | 0.257 (0.623) | 9/15 | 6.5 |
| 自由场 F，70 dB | jackhammer > typewriter > coins > hairdryer > doorcreak > propeller | 1.00 | 0.371 (0.468) | 10/15 | 3.8 |

## ISO532-3

| 条件 | 排序（响 → 轻） | τ vs 基准 | ρ vs 主观 (p) | 配对一致 | 量程 max/min |
| --- | --- | --- | --- | --- | --- |
| 基准：ff，60 dB | jackhammer > hairdryer > coins > typewriter > doorcreak > propeller | 1.00 | 0.714 (0.111) | 11/15 | 7.9 |
| df，60 dB | jackhammer > hairdryer > coins > typewriter > doorcreak > propeller | 1.00 | 0.714 (0.111) | 11/15 | 8.3 |
| ed，60 dB | coins > hairdryer > jackhammer > typewriter > doorcreak > propeller | 0.60 | 0.943 (0.005) | 14/15 | 6.9 |
| ff，50 dB | jackhammer > hairdryer > typewriter > coins > doorcreak > propeller | 0.87 | 0.486 (0.329) | 10/15 | 13.7 |
| ff，70 dB | jackhammer > hairdryer > coins > typewriter > doorcreak > propeller | 1.00 | 0.714 (0.111) | 11/15 | 5.5 |

## 结论

- 532-1 的 ρ 范围：0.257 … 0.371（主指标 N5）。
- 532-3 的 ρ 范围：0.486 … 0.943（主指标 LTmax）。
- 排序对电平最敏感的位置见上表 `τ vs 基准`：τ = 1.00 表示该变量完全不改变排序。

> 注意：6 个刺激、2 名被试，ρ 的置信区间很宽（见 `analysis.md` 的 p 值）；
> 本节只用于判断结论是否**定性**稳定，不作显著性结论。
