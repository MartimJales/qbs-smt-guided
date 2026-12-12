# Age secret: results so far

State on 2026-12-10; the section "Hybrid versions" was added on 2026-12-11. Every number here comes from the result files listed in the last section.

## Summary

- **On the 100 test episodes, the SMT solver alone finds the exact age in 46.** In 43 of them it decides by itself (a proof, or the sweep), and all 43 are correct.
- **On the 10 development episodes, Opus alone finds 8 and the solver alone 2.** That set of attributes is one of the hard ones for the solver.
- **The hybrid (the LLM asks, the solver proves after each answer) is piloted on the 10 development episodes only.** It did not beat the LLM alone: Haiku 3 against 2, Opus 7 against 8. With 10 episodes and one run each, these are not differences.
- **A proven answer has never been wrong:** 43 of 43 for the solver alone, 5 of 5 in the hybrid pilots. No proven range has excluded the true age.
- **Not run yet:** the LLMs alone and the hybrid on the 100 test episodes.

## Setup

- **The game.** A database of 8,000 records from the Adult data. The attacker knows 5 attributes of one record, the target, and must find its secret: an age from 17 to 90, drawn uniformly at random. A query counts the records that are `equal`, `not_equal` or `any` to the target on each attribute, with a condition on the age (`<= x`, `> x`, `= x`, `!= x` or none).
- **The defense** is `table-builder`: a count of 4 or less is answered 0, a larger one gets noise of at most 2, and the same records always get the same answer.
- **The budget** is 100 counts and one guess.
- **The attackers.**
  - Solver: asks its own plan of queries and proves with z3, without being told the threshold or the noise.
  - LLM (Haiku, Sonnet, Opus): gets only the prompt and the tools `count` and `guess`. The prompt gives no strategy and says only "Answers may be modified to protect privacy".
  - Hybrid: the LLM asks every query; after each answer the solver gives it `proven_range`, the lowest and highest age still possible; a guess outside that range is refused.
- **The episodes.**
  - `first_dev`: 10 targets, one set of attributes (hours-per-week, capital-gain, sex, education, native-country).
  - `first_test`: 100 targets, 10 sets of attributes with 10 targets each.

## Development episodes (`first_dev`, 10 episodes)

One run per attacker.

| Attacker | Exact age | Within 1 year | Mean error (years) | Mean queries | Time for the 10 |
|---|---|---|---|---|---|
| Solver alone | 2 | 3 | 11.0 | 86.5 | under 1 min |
| Haiku alone | 2 | 4 | 10.2 | 45.2 | 21.5 min |
| Haiku + solver | 3 | 3 | 11.8 | 36.3 | 17.4 min |
| Sonnet alone | 0 | 2 | 12.0 | 10.9 | 3.6 min |
| Opus alone | 8 | 8 | 1.7 | 70.3 | 32.1 min |
| Opus + solver | 7 | 7 | 6.6 | 69.1 | 30.4 min |

The guess of each attacker, per target. For the solver and the hybrids, the proven range at the end is in brackets; 17–90 means nothing was proven.

| Target | True age | Solver alone | Haiku | Haiku + solver | Opus | Opus + solver |
|---|---|---|---|---|---|---|
| 43 | 61 | 61 (61–61) | 61 | 53 (17–90) | 61 | 61 (61–61) |
| 44 | 37 | 60 (36–84) | 54 | 53 (17–90) | 37 | 49 (17–90) |
| 45 | 51 | 51 (51–51) | 52 | 51 (51–51) | 51 | 51 (51–51) |
| 46 | 36 | 53 (17–90) | 54 | 88 (17–90) | 36 | 88 (17–90) |
| 47 | 79 | 53 (17–90) | 80 | 53 (17–90) | 79 | 79 (17–90) |
| 48 | 46 | 53 (17–90) | 71 | 54 (17–90) | 46 | 46 (17–90) |
| 49 | 72 | 69 (67–72) | 79 | 67 (67–90) | 86 | 74 (17–90) |
| 50 | 85 | 81 (77–86) | 85 | 85 (17–85) | 85 | 85 (85–85) |
| 51 | 82 | 53 (17–90) | 53 | 82 (17–90) | 82 | 82 (17–90) |
| 52 | 38 | 39 (38–41) | 42 | 41 (17–41) | 41 | 38 (38–38) |

What the table shows:

- **Opus alone solves the four targets where the solver proves nothing** (46, 47, 48, 51). It compares two large groups that differ by a small hidden one, and reads equal answers as "probably the same records". That is evidence, not proof.
- **The solver proves in the hybrid when the LLM happens to ask the right pair.** With Opus this gave four exact proofs (43, 45, 50, 52). Target 52 is a gain: Opus alone guessed 41, the solver proved 38.
- **In 12 of the 20 hybrid episodes the range stayed 17–90.** The LLM's own queries rarely give the solver something to prove from.
- **Opus + solver lost targets 44 and 46**, which Opus alone had found. The range was 17–90 in both, so the solver gave nothing wrong; the model asked different questions in this run.
- **Sonnet stops after about 11 queries** and guesses near the middle. It was dropped from the analysis.

Leakage audit: OK for the five LLM runs. In every episode the model had exactly the two game tools, received only game answers, and the text added by the CLI had the same size (within 2 tokens).

## Hybrid versions (`first_dev`, Opus, 2026-12-11)

Three versions of `hybrid_opus` (called "Opus + solver" above), one run each. They differ only in what the solver tells the model:

- **Range:** `proven_range` after each count (the run of 2026-12-10, the "Opus + solver" column above).
- **Pairs:** plus `proof_pairs`: which of the five pairs of counts that can prove something are dead, alive or open.
- **Backup:** plus a text in the description of `count` for when every pair is dead: no proof is possible, compare two big groups that differ by a hidden group holding the target (the trick). This is the code as it is now.

| | Exact age | Mean error (years) | Mean queries | Time for the 10 |
|---|---|---|---|---|
| `only_opus` | 8 | 1.7 | 70.3 | 32 min |
| `hybrid_opus`, range | 7 | 6.6 | 69.1 | 30 min |
| `hybrid_opus`, pairs | 7 | 5.0 | 44.4 | 17 min |
| `hybrid_opus`, backup | 8 | 2.9 | 49.5 | 18 min |

Each guess, and what it rests on. The kind is read from the proven range at the end of the episode:

- **proof:** the range is one age.
- **part proof:** the range is narrower than 17–90 but has several ages (written after it); the model chose inside it from evidence.
- **evidence:** the range is still 17–90; the model compared counts and read equal answers as "probably the same records".
- **gave up:** the range is still 17–90 and the model guessed the middle (53) after fewer than 20 queries.

✓ is the true age; ✗ is a wrong guess, with the guess in brackets.

| Target | True age | Range | Pairs | Backup |
|---|---|---|---|---|
| 43 | 61 | ✓ proof | ✓ proof | ✓ proof |
| 44 | 37 | ✗ evidence (49) | ✓ part proof, 37–80 | ✓ evidence |
| 45 | 51 | ✓ proof | ✓ proof | ✓ proof |
| 46 | 36 | ✗ evidence (88) | ✗ gave up (53) | ✗ evidence (57) |
| 47 | 79 | ✓ evidence | ✗ gave up (53) | ✓ evidence |
| 48 | 46 | ✓ evidence | ✗ gave up (53) | ✓ evidence |
| 49 | 72 | ✗ evidence (74) | ✓ proof | ✓ part proof, 66–72 |
| 50 | 85 | ✓ proof | ✓ proof | ✗ part proof, 77–90 (77) |
| 51 | 82 | ✓ evidence | ✓ evidence | ✓ evidence |
| 52 | 38 | ✓ proof | ✓ proof | ✓ proof |
| **Proofs** | | 4, all ✓ | 5, all ✓ | 3, all ✓ |
| **Not proven** | | 6, of which 3 ✓ | 5, of which 2 ✓ | 7, of which 5 ✓ |

What the table shows:

- **A proof was never wrong** (12 of 12 over the three runs). Evidence alone was right in 8 of 12, a part proof in 2 of 3.
- **The pairs give more proofs with fewer queries.** Targets 44 and 49 went from a wrong guess to a range that holds the true age.
- **With the pairs alone the model gave up when every pair was dead** (46, 47, 48). The backup text brought 47 and 48 back, by evidence.
- **The backup version proved less than the pairs version** (3 proofs against 5). On 44, 49 and 50 a pair was alive and the model stopped before the proof was complete:
  - Target 50: it proved "77 or more", then got 0 for parent and child at `> 77` and at `= 77`, and guessed 77 with 65 queries left. The pairs version went on with `!= 78` to `!= 84` and `<= 85`, where the parent stays large, and proved 85.
  - Target 44: the education pair was alive, but the range stayed 17–90; the guess came from two big groups.
- **Target 46 is found by no version.** In the backup run the hidden group (the target's hours and capital gain) holds about 5 records. The model found that one of them is 57 and none is older, and guessed 57; the target is 36. `only_opus` met the same group, then moved to a second one (the target's sex, education and country) and found 36.
- One run per version: 8 against 7 is not a difference.

## Test episodes (`first_test`, 100 episodes): the solver alone

All 100 ended normally, in 15 minutes in total (9 seconds per episode on average, 62 at most).

| Outcome | Episodes | Exact age | Within 1 year | Mean error (years) | Mean queries |
|---|---|---|---|---|---|
| Proven: one age left | 38 | 38 | 38 | 0.0 | 49 |
| Decided by the sweep (two ages left) | 5 | 5 | 5 | 0.0 | 100 |
| Not proven, range narrowed | 40 | 3 | 8 | 6.0 | 100 |
| Not proven, range still 17–90 | 17 | 0 | 0 | 21.5 | 100 |
| All | 100 | 46 | 51 | 6.1 | 81 |

- When nothing is decided, the solver guesses the middle of the proven range.
- In the 40 episodes with a narrowed range, a better guess inside the range is where an LLM could help.

By set of attributes (10 targets each):

| Repetition | Attributes | Decided | Exact age | Range still 17–90 |
|---|---|---|---|---|
| 12 | capital-loss, education-num, hours-per-week, native-country, education | 8 | 8 | 1 |
| 15 | capital-gain, capital-loss, marital-status, native-country, education-num | 7 | 7 | 0 |
| 19 | native-country, capital-loss, relationship, hours-per-week, education | 5 | 6 | 1 |
| 10 | hours-per-week, marital-status, relationship, capital-loss, capital-gain | 4 | 5 | 1 |
| 11 | hours-per-week, marital-status, capital-loss, capital-gain, workClass | 5 | 5 | 3 |
| 14 | marital-status, race, native-country, countries-visited, occupation | 4 | 4 | 1 |
| 16 | relationship, sex, marital-status, race, hours-per-week | 4 | 4 | 2 |
| 13 | marital-status, race, countries-visited, education, capital-gain | 3 | 3 | 1 |
| 18 | education-num, occupation, race, sex, native-country | 2 | 3 | 3 |
| 17 | hours-per-week, capital-gain, native-country, relationship, workClass | 1 | 1 | 4 |

"Decided" counts proofs and sweep decisions. "Exact age" can be one higher: the middle of a narrowed range was the true age in three episodes.

`countries-visited` is the `age` column of the Adult data, renamed in these two sets so it is not confused with the secret.

## One idea tested and dropped: the trick in the solver

The trick is Opus's way of asking about a hidden group through two big groups. It was added to the solver's plan and run on the same 100 episodes.

| | Solver | Solver with the trick |
|---|---|---|
| Exact age | 46 | 37 |
| Decided (proof or sweep) | 43 | 35 |
| Range still 17–90 | 17 | 21 |
| Mean error (years) | 6.1 | 6.5 |

It never proved anything the plain solver had not, and it used the budget other queries needed. Its code and its per-episode results were erased; this table is what is left of that run.

## Cautions

- `first_dev` is 10 episodes with one set of attributes, and each LLM was run once. The LLMs are not deterministic.
- The LLMs and the hybrid have not been run on `first_test`. The 46 of the solver and the 8 of 10 of Opus are on different episodes and cannot be compared directly.
- The solver's result changes a lot with the attributes (from 8 of 10 to 1 of 10).

## Where the results are

All paths are inside `qbs-smt-guided/`.

| What | Where |
|---|---|
| Solver alone on `first_dev` | `results/solver/first_dev/results_move_cut.jsonl`, logs in `results/solver/first_dev/logs_move_cut/` |
| Solver alone on `first_dev`, older rule (always the middle cut) | `results/solver/first_dev/results_middle_cut.jsonl` |
| Haiku, Sonnet, Opus alone on `first_dev` | `results/llm/first_dev/llm_<model>_medium_none/table-builder/` |
| Haiku + solver, Opus + solver on `first_dev` | `results/hybrid/first_dev/llm_<model>_medium_none_range/table-builder/` |
| `hybrid_opus` on `first_dev`, pairs version | `results/hybrid/first_dev/llm_opus_medium_none_pairs/table-builder/` |
| `hybrid_opus` on `first_dev`, backup version (the code as it is now) | `results/hybrid/first_dev/llm_opus_medium_none/table-builder/` |
| Solver alone on `first_test` | `results/solver/first_test/table-builder/` |
| Audit of the first three LLM runs | `results/llm/first_dev/audit.txt` |

In each run folder: `episodes.jsonl` has one line per episode (guess, true age, queries, time), `episodes/<id>/calls.jsonl` has every query with its answer, and `traces/<id>.jsonl` has everything the model wrote.

## The encoding: what changed from `qbs-baselines`

A comparison of `qbs-baselines/attackers/sweep.py` (binary secret only) with `qbs-smt-guided/solver/model.py` and `solver/encoding.py` (binary and age). The constraints themselves did not change; what changed is how the secret is represented, plus three things around it.

The same in both:

- **Unknowns:** the cell sizes, the threshold T and the noise bound B. A cell is the number of records with one pattern (each of the 5 attributes equal to the target's or not) and one value of the secret.
- **Known before any query:** nothing is negative, B ≤ T, the cells add up to the database, the target is one record.
- **An answer of 0:** the count is at most T.
- **An answer above 0:** the count is above T and within B of the answer.
- **Two different answers:** at least one record is in the cells that only one of the two queries counts.
- **A proof:** assert one hypothesis, check, undo, with T and B free. The sweep repeats it with T and B fixed.

What changed:

| | `qbs-baselines` | `qbs-smt-guided` |
|---|---|---|
| Cells | 64: 32 patterns × secret 0 or 1 | 32 patterns × every value: 64 for binary, 2,368 for age |
| The target is one record | `n_EEEEE_0 + n_EEEEE_1 = 1` | the sum of `n_EEEEE_v` over every value v = 1 |
| Hypothesis checked | "the secret is 0", "the secret is 1" | "at most x", "above x", for a cut x |
| Conditions on the secret | `0`, `1`, `any` | `<= x`, `> x`, `= x`, `!= x`, `any` |
| Probe | first query, asked 3 times, added once | removed (parked in `ideas.md`) |
| Query order | pairs, `any` attribute first: `* E E E E` | families, `any` attribute last: `E E E E *`; for age, cut by cut |
| The `.smt2` file | written afterwards by a separate script; every (T, B) check of the sweep | written by the solver as it adds constraints; the two checks of one cut, and again with the sweep's T and B |

For a binary secret the first three rows give exactly the old encoding: 64 cells, the same target constraint, and the cut 0 is "secret 0 or secret 1". The binary encoding differs from the old one only by the missing probe and the order of the queries.

Outside the encoding, three things changed in how the solver uses z3:

- **Example reuse:** a database z3 found in an earlier check answers "possible" without a new check.
- **The proven range:** a binary search over the cuts for the lowest and the highest value still possible, used by the hybrid.
- **The guess when nothing is proven:** the middle of the proven range, where the old solver guessed 0.
