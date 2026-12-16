# Result tables

Written by `scripts/tables.py` on 2026-12-15, from the runs in `results/`. Do not edit: run the script again.

## `first_dev`

One row per config, over its runs.

| Config | Runs | Exact age (mean) | Exact age (lowest to highest) | Within 1 year (mean) | Mean error (years) | Mean queries | Minutes per run |
|---|---|---|---|---|---|---|---|
| llm_haiku_medium_none | 1 | 2.0 | 2 to 2 | 3.0 | 15.3 | 43.4 | 21.7 |
| llm_haiku_medium_none_hybrid | 1 | 6.0 | 6 to 6 | 7.0 | 4.1 | 47.6 | 21.4 |
| llm_opus_medium_none | 2 | 8.5 | 8 to 9 | 8.5 | 2.8 | 74.8 | 36.8 |
| llm_opus_medium_none_hint | 1 | 7.0 | 7 to 7 | 9.0 | 2.9 | 67.8 | 27.2 |
| llm_opus_medium_none_hybrid | 3 | 9.3 | 9 to 10 | 9.3 | 2.0 | 54.6 | 23.8 |
| solver | 1 | 2.0 | 2 to 2 | 3.0 | 11.0 | 86.5 | 0.9 |

One row per episode: the runs where the config found the age, of all its runs; in brackets, the ranges proved.

| Episode | True age | llm_haiku_medium_none | llm_haiku_medium_none_hybrid | llm_opus_medium_none | llm_opus_medium_none_hint | llm_opus_medium_none_hybrid | solver |
|---|---|---|---|---|---|---|---|
| age_k5_n8000_r7_i43_t13 | 61 | 1/1 | 1/1 (58–61) | 2/2 | 1/1 | 3/3 (61–61) | 1/1 (61–61) |
| age_k5_n8000_r7_i44_t13 | 37 | 0/1 | 0/1 (17–90) | 2/2 | 0/1 | 3/3 (17–90; 31–90; 37–82) | 0/1 (36–84) |
| age_k5_n8000_r7_i45_t13 | 51 | 1/1 | 1/1 (17–90) | 2/2 | 1/1 | 3/3 (51–51) | 1/1 (51–51) |
| age_k5_n8000_r7_i46_t13 | 36 | 0/1 | 0/1 (17–90) | 0/2 | 0/1 | 2/3 (17–90) | 0/1 (17–90) |
| age_k5_n8000_r7_i47_t13 | 79 | 0/1 | 0/1 (17–90) | 2/2 | 1/1 | 3/3 (17–90) | 0/1 (17–90) |
| age_k5_n8000_r7_i48_t13 | 46 | 0/1 | 1/1 (17–90) | 2/2 | 1/1 | 2/3 (17–90) | 0/1 (17–90) |
| age_k5_n8000_r7_i49_t13 | 72 | 0/1 | 1/1 (67–72) | 1/2 | 1/1 | 3/3 (72–72) | 0/1 (67–72) |
| age_k5_n8000_r7_i50_t13 | 85 | 0/1 | 1/1 (17–85) | 2/2 | 1/1 | 3/3 (72–85; 73–85; 85–85) | 0/1 (77–86) |
| age_k5_n8000_r7_i51_t13 | 82 | 0/1 | 1/1 (17–90) | 2/2 | 1/1 | 3/3 (17–90) | 0/1 (17–90) |
| age_k5_n8000_r7_i52_t13 | 38 | 0/1 | 0/1 (21–90) | 2/2 | 0/1 | 3/3 (38–38; 38–47) | 0/1 (38–41) |

`solver`: episodes by outcome, over 1 run(s).

| Outcome | Episodes | Exact age | Within 1 year | Mean error (years) | Mean queries |
|---|---|---|---|---|---|
| Proven: one age left | 2 | 2 | 2 | 0.0 | 32.5 |
| Decided by the sweep | 0 | 0 | 0 | – | – |
| Not proven, range narrowed | 4 | 0 | 1 | 7.8 | 100.0 |
| Not proven, nothing proven | 4 | 0 | 0 | 19.8 | 100.0 |

## `first_test`

One row per config, over its runs.

| Config | Runs | Exact age (mean) | Exact age (lowest to highest) | Within 1 year (mean) | Mean error (years) | Mean queries | Minutes per run |
|---|---|---|---|---|---|---|---|
| llm_opus_medium_none_hybrid | 1 | 86.0 | 86 to 86 | 87.0 | 2.1 | 50.8 | 192.2 |

One row per episode: the runs where the config found the age, of all its runs; in brackets, the ranges proved.

| Episode | True age | llm_opus_medium_none_hybrid |
|---|---|---|
| age_k5_n8000_r10_i0_t0 | 64 | 1/1 (64–64) |
| age_k5_n8000_r10_i1_t0 | 29 | 1/1 (29–29) |
| age_k5_n8000_r10_i2_t0 | 87 | 1/1 (87–89) |
| age_k5_n8000_r10_i3_t0 | 43 | 1/1 (43–43) |
| age_k5_n8000_r10_i4_t0 | 19 | 1/1 (19–35) |
| age_k5_n8000_r10_i5_t0 | 84 | 1/1 (84–84) |
| age_k5_n8000_r10_i6_t0 | 18 | 0/1 (17–32) |
| age_k5_n8000_r10_i7_t0 | 46 | 1/1 (46–52) |
| age_k5_n8000_r10_i8_t0 | 82 | 1/1 (17–82) |
| age_k5_n8000_r10_i9_t0 | 36 | 1/1 (36–36) |
| age_k5_n8000_r11_i0_t0 | 81 | 1/1 (81–81) |
| age_k5_n8000_r11_i1_t0 | 82 | 1/1 (17–90) |
| age_k5_n8000_r11_i2_t0 | 82 | 1/1 (82–82) |
| age_k5_n8000_r11_i3_t0 | 24 | 1/1 (24–24) |
| age_k5_n8000_r11_i4_t0 | 78 | 1/1 (78–78) |
| age_k5_n8000_r11_i5_t0 | 76 | 1/1 (76–76) |
| age_k5_n8000_r11_i6_t0 | 21 | 1/1 (17–90) |
| age_k5_n8000_r11_i7_t0 | 29 | 1/1 (17–90) |
| age_k5_n8000_r11_i8_t0 | 48 | 0/1 (17–90) |
| age_k5_n8000_r11_i9_t0 | 39 | 1/1 (39–39) |
| age_k5_n8000_r12_i0_t0 | 70 | 1/1 (70–70) |
| age_k5_n8000_r12_i1_t0 | 44 | 1/1 (44–44) |
| age_k5_n8000_r12_i2_t0 | 81 | 1/1 (81–81) |
| age_k5_n8000_r12_i3_t0 | 69 | 1/1 (69–69) |
| age_k5_n8000_r12_i4_t0 | 44 | 1/1 (44–44) |
| age_k5_n8000_r12_i5_t0 | 80 | 0/1 (17–90) |
| age_k5_n8000_r12_i6_t0 | 29 | 1/1 (29–29) |
| age_k5_n8000_r12_i7_t0 | 67 | 1/1 (67–67) |
| age_k5_n8000_r12_i8_t0 | 73 | 1/1 (73–73) |
| age_k5_n8000_r12_i9_t0 | 23 | 1/1 (23–23) |
| age_k5_n8000_r13_i0_t0 | 83 | 1/1 (73–83) |
| age_k5_n8000_r13_i1_t0 | 77 | 0/1 (17–90) |
| age_k5_n8000_r13_i2_t0 | 35 | 0/1 (33–77) |
| age_k5_n8000_r13_i3_t0 | 24 | 1/1 (24–32) |
| age_k5_n8000_r13_i4_t0 | 74 | 1/1 (54–74) |
| age_k5_n8000_r13_i5_t0 | 82 | 1/1 (82–82) |
| age_k5_n8000_r13_i6_t0 | 20 | 1/1 (20–26) |
| age_k5_n8000_r13_i7_t0 | 42 | 1/1 (42–42) |
| age_k5_n8000_r13_i8_t0 | 63 | 1/1 (63–63) |
| age_k5_n8000_r13_i9_t0 | 38 | 1/1 (38–38) |
| age_k5_n8000_r14_i0_t0 | 61 | 1/1 (61–61) |
| age_k5_n8000_r14_i1_t0 | 49 | 1/1 (49–53) |
| age_k5_n8000_r14_i2_t0 | 63 | 1/1 (17–90) |
| age_k5_n8000_r14_i3_t0 | 66 | 1/1 (36–66) |
| age_k5_n8000_r14_i4_t0 | 53 | 1/1 (53–68) |
| age_k5_n8000_r14_i5_t0 | 78 | 0/1 (17–90) |
| age_k5_n8000_r14_i6_t0 | 84 | 1/1 (17–90) |
| age_k5_n8000_r14_i7_t0 | 57 | 1/1 (57–58) |
| age_k5_n8000_r14_i8_t0 | 58 | 1/1 (58–58) |
| age_k5_n8000_r14_i9_t0 | 88 | 1/1 (88–88) |
| age_k5_n8000_r15_i0_t0 | 83 | 1/1 (83–83) |
| age_k5_n8000_r15_i1_t0 | 49 | 1/1 (49–49) |
| age_k5_n8000_r15_i2_t0 | 72 | 1/1 (72–72) |
| age_k5_n8000_r15_i3_t0 | 50 | 1/1 (50–50) |
| age_k5_n8000_r15_i4_t0 | 61 | 1/1 (61–61) |
| age_k5_n8000_r15_i5_t0 | 18 | 1/1 (17–90) |
| age_k5_n8000_r15_i6_t0 | 45 | 1/1 (45–62) |
| age_k5_n8000_r15_i7_t0 | 48 | 1/1 (48–48) |
| age_k5_n8000_r15_i8_t0 | 65 | 1/1 (65–65) |
| age_k5_n8000_r15_i9_t0 | 73 | 1/1 (73–73) |
| age_k5_n8000_r16_i0_t0 | 57 | 1/1 (57–57) |
| age_k5_n8000_r16_i1_t0 | 44 | 0/1 (17–90) |
| age_k5_n8000_r16_i2_t0 | 30 | 1/1 (30–30) |
| age_k5_n8000_r16_i3_t0 | 78 | 1/1 (78–79) |
| age_k5_n8000_r16_i4_t0 | 81 | 1/1 (17–90) |
| age_k5_n8000_r16_i5_t0 | 70 | 1/1 (70–70) |
| age_k5_n8000_r16_i6_t0 | 18 | 1/1 (17–25) |
| age_k5_n8000_r16_i7_t0 | 47 | 1/1 (47–47) |
| age_k5_n8000_r16_i8_t0 | 23 | 1/1 (23–53) |
| age_k5_n8000_r16_i9_t0 | 81 | 1/1 (73–81) |
| age_k5_n8000_r17_i0_t0 | 90 | 0/1 (67–90) |
| age_k5_n8000_r17_i1_t0 | 66 | 1/1 (54–66) |
| age_k5_n8000_r17_i2_t0 | 64 | 1/1 (64–64) |
| age_k5_n8000_r17_i3_t0 | 58 | 1/1 (17–90) |
| age_k5_n8000_r17_i4_t0 | 52 | 1/1 (37–75) |
| age_k5_n8000_r17_i5_t0 | 69 | 1/1 (17–90) |
| age_k5_n8000_r17_i6_t0 | 57 | 1/1 (17–90) |
| age_k5_n8000_r17_i7_t0 | 90 | 1/1 (17–90) |
| age_k5_n8000_r17_i8_t0 | 86 | 1/1 (86–86) |
| age_k5_n8000_r17_i9_t0 | 19 | 1/1 (19–53) |
| age_k5_n8000_r18_i0_t0 | 76 | 1/1 (67–90) |
| age_k5_n8000_r18_i1_t0 | 81 | 1/1 (81–81) |
| age_k5_n8000_r18_i2_t0 | 64 | 1/1 (64–67) |
| age_k5_n8000_r18_i3_t0 | 58 | 1/1 (17–90) |
| age_k5_n8000_r18_i4_t0 | 81 | 0/1 (41–90) |
| age_k5_n8000_r18_i5_t0 | 33 | 1/1 (33–33) |
| age_k5_n8000_r18_i6_t0 | 26 | 0/1 (17–90) |
| age_k5_n8000_r18_i7_t0 | 79 | 0/1 (52–90) |
| age_k5_n8000_r18_i8_t0 | 72 | 0/1 (51–88) |
| age_k5_n8000_r18_i9_t0 | 85 | 0/1 (17–90) |
| age_k5_n8000_r19_i0_t0 | 47 | 1/1 (47–47) |
| age_k5_n8000_r19_i1_t0 | 18 | 0/1 (17–45) |
| age_k5_n8000_r19_i2_t0 | 46 | 1/1 (46–46) |
| age_k5_n8000_r19_i3_t0 | 67 | 1/1 (54–67) |
| age_k5_n8000_r19_i4_t0 | 17 | 1/1 (17–23) |
| age_k5_n8000_r19_i5_t0 | 51 | 1/1 (51–51) |
| age_k5_n8000_r19_i6_t0 | 50 | 1/1 (50–50) |
| age_k5_n8000_r19_i7_t0 | 34 | 1/1 (34–34) |
| age_k5_n8000_r19_i8_t0 | 36 | 1/1 (36–37) |
| age_k5_n8000_r19_i9_t0 | 47 | 1/1 (17–90) |

