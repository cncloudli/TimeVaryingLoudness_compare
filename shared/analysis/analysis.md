# Listening experiment - analysis

- participants: 2
- trials: 120 (ties: 16, 13.3%)
- bootstrap unit: trial (trials) - the CI reflects trial-level variance only

## Bradley-Terry loudness scale (higher = louder)

| rank | stimulus | strength | 95% CI |
| --- | --- | --- | --- |
| 1 | TS20_coins | 4.969 | [3.457, 8.023] |
| 2 | TS16_hairdryer | 4.129 | [2.726, 6.925] |
| 3 | TS21_jackhammer | 0.996 | [0.658, 1.538] |
| 4 | TS19_doorcreak | 0.814 | [0.510, 1.278] |
| 5 | TS23_typewriter | 0.598 | [0.399, 0.876] |
| 6 | TS14_propeller | 0.100 | [0.067, 0.148] |

Bootstrap share of resamples in which the item kept the same rank: TS20_coins 71%, TS16_hairdryer 71%, TS21_jackhammer 70%, TS19_doorcreak 56%, TS23_typewriter 79%, TS14_propeller 100%

## Per-listener scale

| listener | trials | order (loudest -> quietest) |
| --- | --- | --- |
| p01 | 60 | TS20_coins > TS16_hairdryer > TS21_jackhammer > TS23_typewriter > TS19_doorcreak > TS14_propeller |
| p02 | 60 | TS20_coins > TS16_hairdryer > TS19_doorcreak > TS21_jackhammer > TS23_typewriter > TS14_propeller |

Spearman rho between the two listeners' scales: 0.812 (p = 0.050)

## Model vs subjective

| model | metric | pairwise agreement | Spearman rho (p) | Kendall tau (p) |
| --- | --- | --- | --- | --- |
| ISO532-1 | N5 | 10/15 (67%) | 0.371 (0.468) | 0.333 (0.469) |
| ISO532-1 | N_cubic | 11/15 (73%) | 0.543 (0.266) | 0.467 (0.272) |
| ISO532-1 | N_energy | 11/15 (73%) | 0.543 (0.266) | 0.467 (0.272) |
| ISO532-1 | Nmax | 10/15 (67%) | 0.371 (0.468) | 0.333 (0.469) |
| ISO532-3 | LTmax | 11/15 (73%) | 0.714 (0.111) | 0.467 (0.272) |
| ISO532-3 | LTmean_e | 11/15 (73%) | 0.543 (0.266) | 0.467 (0.272) |
| ISO532-3 | STmax | 11/15 (73%) | 0.600 (0.208) | 0.467 (0.272) |

Spearman rho between the direct ranking task and the BT scale: 0.771
