# ISO 532-1 implementation check (official reference signals)

Reference: xlsx files shipped with ISO 532-1 (Annex B.3 / B.4 / B.5).
Criteria: 5.1 and 6.1 - max(5%, 0.1 sone); time functions on a 2 ms grid
with a +/-2 ms temporal tolerance; at most 1% of samples may fall in the
extended max(10%, 0.2 sone) band.

## Stationary (Annex B.3)

| signal | N ref (sone) | N meas (sone) | diff | pass total | max abs dN' | pass specific |
| --- | --- | --- | --- | --- | --- | --- |
| TS02 | 14.6545 | 14.6761 | +0.0216 | PASS | 0.0061 | PASS |
| TS03 | 4.0192 | 4.0257 | +0.0065 | PASS | 0.0017 | PASS |
| TS04 | 1.5494 | 1.5516 | +0.0022 | PASS | 0.0008 | PASS |
| TS05 | 10.4978 | 10.5143 | +0.0165 | PASS | 0.0009 | PASS |

## Time-varying (Annex B.4 / B.5)

| signal | Nmax ref | Nmax meas | pass | N5 ref | N5 meas | N5 rel diff | samples | outside 5% | outside 10% | max abs dev (sone) | lag (ms) | pass series |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TS06 | 14.3592 | 14.3807 | PASS | 11.8576 | 11.8272 | -0.26% | 5299 | 0.00% | 0 | 0.5569 | -2 | PASS |
| TS07 | 15.9534 | 15.9799 | PASS | 13.3789 | 13.2833 | -0.71% | 5299 | 0.00% | 0 | 0.8132 | -2 | PASS |
| TS08 | 23.9501 | 23.9881 | PASS | 20.2619 | 20.0973 | -0.81% | 5299 | 0.00% | 0 | 1.2356 | -2 | PASS |
| TS09 | 29.3141 | 29.3554 | PASS | 24.2216 | 24.1251 | -0.40% | 5299 | 0.00% | 0 | 1.0466 | -2 | PASS |
| TS10 | 4.2998 | 4.3063 | PASS | 0.7449 | 0.7602 | +2.06% | 499 | 0.00% | 0 | 1.0234 | -2 | PASS |
| TS11 | 5.9746 | 5.9836 | PASS | 4.1603 | 4.2518 | +2.20% | 499 | 0.00% | 0 | 1.0234 | -2 | PASS |
| TS12 | 8.0772 | 8.0891 | PASS | 7.6700 | 8.0858 | +5.42% | 499 | 0.00% | 0 | 1.0234 | -2 | PASS |
| TS13 | 9.9756 | 9.9919 | PASS | 3.2394 | 3.4231 | +5.67% | 499 | 0.00% | 0 | 1.7342 | -2 | PASS |
| TS14 | 22.6399 | 22.6785 | PASS | 18.0815 | 17.9065 | -0.97% | 6576 | 0.00% | 0 | 0.4893 | -2 | PASS |
| TS15 | 9.6059 | 9.6216 | PASS | 8.7550 | 8.7637 | +0.10% | 5767 | 0.00% | 0 | 0.334 | -2 | PASS |
| TS16 | 38.5363 | 38.5903 | PASS | 36.8876 | 36.8578 | -0.08% | 2053 | 0.00% | 0 | 3.0459 | -2 | PASS |
| TS17 | 11.2105 | 11.2277 | PASS | 9.7220 | 9.3630 | -3.69% | 1453 | 0.00% | 0 | 1.7434 | -2 | PASS |
| TS18 | 12.6468 | 12.6657 | PASS | 10.3915 | 10.2431 | -1.43% | 1082 | 0.00% | 0 | 2.2172 | -2 | PASS |
| TS19 | 10.8817 | 10.8986 | PASS | 10.0093 | 9.8056 | -2.04% | 1299 | 0.00% | 0 | 1.7593 | -2 | PASS |
| TS20 | 14.8802 | 14.9023 | PASS | 13.0926 | 12.7972 | -2.26% | 1299 | 0.00% | 0 | 1.671 | -2 | PASS |
| TS21 | 9.7188 | 9.7339 | PASS | 8.9998 | 8.9083 | -1.02% | 1299 | 0.00% | 0 | 1.7814 | -2 | PASS |
| TS22 | 8.9063 | 8.9196 | PASS | 8.1581 | 8.1361 | -0.27% | 924 | 0.00% | 0 | 2.0499 | -2 | PASS |
| TS23 | 11.1858 | 11.2028 | PASS | 10.4214 | 10.3145 | -1.03% | 1274 | 0.00% | 0 | 2.0493 | -2 | PASS |
| TS24 | 9.2751 | 9.2894 | PASS | 8.5189 | 8.5142 | -0.06% | 1199 | 0.00% | 0 | 1.5538 | -2 | PASS |
| TS25 | 7.2593 | 7.2706 | PASS | 5.7614 | 5.6124 | -2.59% | 1274 | 0.00% | 0 | 2.1158 | -2 | PASS |

Note on N5: the reference executable prints N5 over the whole file
(silent lead/tail included), while the xlsx reference values were
obtained with the silent intervals excluded.  ISO 532-1 6.1 defines
conformance on the N(t) function, which passes everywhere; N5 is
therefore reported for information only (largest deviation: the two
impulse signals TS12/TS13, about 5%).

## Check against an example given in the standard (Annex C)

- 1 kHz 40 dB (Annex C file): N = 1.00 sone (PASS, expected 1.00), LN = 40.0 phon (PASS, expected 40.0)
