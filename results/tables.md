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

