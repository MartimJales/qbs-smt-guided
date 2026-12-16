# Tasks and ideas

**Goal.** Compare three attackers on the age secret (a whole number from 17 to 90): the SMT solver alone, an LLM alone (Haiku, Opus), and the hybrid, where the LLM asks the queries and the solver tells it, after each answer, what is proven so far.

## Tasks

State on 2026-12-15, 15:20. Tick a task when it is done; the details of a task, when it has some, are in a section below.

**Now: Opus + solver on `first_dev`**

- [x] Run 2 (9 of 10 exact, 4 proven)
- [x] Run 3 (9 of 10 exact, 3 proven)
- [x] Run `scripts/tables.py` when run 3 ends (three runs: 10, 9 and 9 exact)
- [x] Run Opus + solver once on `first_test`, with the code as it is (2026-12-15: 86 of 100 exact, 48 proven and all 48 correct, 192 minutes; the solver alone: 46)
- [ ] Find why `i44` is never proven although one of its pairs is alive (ranges 31 to 90, 37 to 82, 17 to 90 in the three runs)
- [ ] Find why Opus stopped after 24 counts in `i48`, run 3 (guess 54 for 46, 76 counts not used)
- [ ] Find why Opus stopped at the range 72 to 85 in `i50`, run 2, where run 1 proved 85 (run 3 also stopped, at 73 to 85; and `i52` stopped at 38 to 47 in run 3)
- [ ] Find why Opus guesses an end of the proven range when the range is still wide: 7 of the 14 misses on `first_test` (for example 41 in 41 to 90, true age 81; 45 in 17 to 45, true age 18)

**To commit**

- [x] `main.py` (the mode `--hint`), `CLAUDE.md`, `ideas.md`
- [x] The runs: `results/first_dev/` and `results/tables.md`
- [x] Add `results/.lock` to `.gitignore`

**Control run: the text without the solver** (see "Control run: is the gain the solver or the text?")

- [x] Agree on the text of the control (the user, 2026-12-15: "do not change the prompt too much")
- [x] Add the mode `--hint` to `main.py`
- [x] Run Opus + text on `first_dev` (7 exact, 9 within one year)
- [x] Opus alone, run 2 (9 of 10; started by mistake by Claude, kept)
- [ ] To decide: two more runs of Opus + text
- [ ] To decide: one more run of Opus alone, to have three of each
- [ ] To decide: Haiku + text

**Review of the code**

- [ ] `solver/queries.py`
- [ ] `solver/model.py` (the five conditions on the secret, `proven_range()`)
- [ ] `solver/sweep.py`
- [ ] `solver/encoding.py`
- [ ] `main.py` (`HybridGame`, `HintGame`, the `--solver` mode)

**Hybrid**

- [ ] Write prompt 4 (the user; see "Prompt 4 of the hybrid")
- [ ] Pilot prompt 4 on `first_dev` with Haiku
- [ ] Pilot prompt 4 on `first_dev` with Opus

**Runs on `first_test`** (on hold; one episode at a time, they stop by themselves near the limits of the Claude plan)

- [ ] Haiku alone (about 3.5 hours)
- [ ] Haiku + solver (about 3 hours)
- [ ] Opus alone (about 6 hours)
- [x] Opus + solver (2026-12-15, 3.2 hours: 86 of 100)

**Cleanup**

- [ ] Bring "Results so far" below up to date: it still shows the tables of 2026-12-10
- [ ] Move the episode sets into `data/` (see "All the sets in one `data/` folder")
- [ ] `test_episode/` is in the table of `CLAUDE.md` but not in the folder: restore it or remove the row
- [x] Add `README.md` to the files table of `CLAUDE.md`
- [ ] Three `__init__` have no docstring
- [ ] Five functions have 6 local variables

**Done on 2026-12-15**

- [x] Review the diff of `main.py` (the new results layout) and commit it
- [x] Remove the stop on uncommitted code; nine common keys in a result line
- [x] First runs in the new layout on `first_dev`: the solver (2), Haiku alone (2), Haiku + solver (6), Opus alone (8), Opus + solver (10)
- [x] Audit of the hybrid runs: no leak of the secret found
- [x] `scripts/tables.py` run for the first time

## Results so far

**Results on `first_dev`** (10 episodes, one set of attributes, one run each):

| Attacker | Exact age | Mean error (years) |
|---|---|---|
| Solver alone | 2 | 11.0 |
| Haiku alone | 2 | 10.2 |
| Haiku + solver | 3 | 11.8 |
| Opus alone | 8 | 1.7 |
| Opus + solver | 7 | 6.6 |

- In the two hybrid runs, the solver proved one exact age in 5 of the 20 episodes, and all 5 are correct.
- In 12 of the 20 the range stayed 17 to 90 until the end: the model's own queries rarely give the solver something to prove from.
- With 10 episodes and one run per model, 7 against 8 is not a difference.

**Results of the solver alone on `first_test`** (100 episodes, 15 minutes):

| Outcome | Episodes | Exact age | Mean error (years) |
|---|---|---|---|
| Proven: one age left | 38 | 38 | 0.0 |
| Decided by the sweep (two ages left) | 5 | 5 | 0.0 |
| Not proven, range narrowed | 40 | 3 | 6.0 |
| Not proven, range still 17 to 90 | 17 | 0 | 21.5 |
| All | 100 | 46 | 6.1 |

- Every decided episode is correct (43 of 43), and no proven range excludes the true age.
- The result depends on the attributes: from 8 of 10 exact for the best set to 1 of 10 for the worst.

## Control run: is the gain the solver or the text?

Written on 2026-12-15, after the first runs in the new layout.

**Why.** On `first_dev` the hybrid beat the model alone: Haiku 6 against 2, Opus 10 against 8. The audit of these runs found no leak of the secret. But the hybrid differs from the model alone in two things at once:

- the solver's fields in each answer: `proven_range` and `proof_pairs`;
- the description of `count`, which teaches a method: the pairs of parent and child, and what to compare when every pair is dead (the trick).

Signs that the text gives a large part of the gain:

- Opus + solver found 4 ages with the range still 17 to 90, and Haiku + solver found 3: there the solver gave nothing.
- With `proven_range` only and no method text (2026-12-10), Haiku + solver got 3 and Opus + solver got 7, no better than alone.
- In episode `i46` Opus alone averaged the answers as if the noise were fresh at each count, and guessed 86 for 36. With the hybrid it found 36 by the method of the text, with nothing proven.

**What it is.** A fourth config: the model alone, with the method in the description of `count`, and no solver. Its answers hold only `count` and `calls_left`; no guess is refused.

| Config | Method text | Solver's fields | State |
|---|---|---|---|
| alone | no | no | run on 2026-12-15 |
| text (the control) | yes | no | to run |
| range only | no | yes | run on 2026-12-10, old layout |
| hybrid | yes | yes | run on 2026-12-15 |

**The text of the control.** It cannot be the hybrid's text as it is, because that text names the two fields. The text below is what `main.py --hint` uses (2026-12-15). It is prompt 3 with only those parts taken out: the sentence on `proven_range`, the words "Each answer also gives `proof_pairs`", and the states "alive" and "open". Every other sentence is the same, built from the same constants as the hybrid's text; the only new words are "For each attribute there is a pair of counts.":

> Count the records that match all the given conditions. For each attribute there is a pair of counts. The parent has that attribute "any" and the others "equal"; the child is the same with that attribute "not_equal". Asked with the same condition on the secret, they differ by the target alone: different answers prove that the target's secret fits that condition. A parent answered 0 makes its child 0 too. A pair is "dead" when its parent is 0 for every condition on the secret. When every pair is dead, no proof is possible, but the answers can still give evidence about the target's secret. Compare two counts above 0 that are the same except for one attribute: "any" in the first, "not_equal" in the second, and no other "not_equal". They differ by a hidden group that holds the target. Pick that attribute so that few records share the target's value: the hidden group is then almost only the target. With the same condition on the secret, different answers prove that a record of the hidden group fits it; equal answers suggest that none does. Check with a second pair of counts before you guess.

**The change in `main.py`.** Done on 2026-12-15, nothing in `solver/`:

- `PAIRS_HELP` is cut in three constants, so the control shares the sentences on the pair with the hybrid; the hybrid's text is the same as before, character for character (checked);
- a class `HintGame(AgeGame)` that overrides `tool_list` only, to put the text in the description of `count`;
- an option `--hint`; `new_game` returns a `HintGame` with it; only one of `--hint`, `--hybrid` and `--solver` can be given;
- `new_run_dir` names the config `<version>_hint`, and `attacker` returns `hint` for the setup line.

`scripts/tables.py` needs no change: it reads any config. If the text is kept for the record, it goes in `prompts/hybrid/` next to the three prompts (a new file: to be asked first).

**The runs.** All on `first_dev`, one at a time.

1. Haiku + text and Opus + text, once each: about 25 and 35 minutes.
2. One run per config cannot separate 8 from 10: the same Opus + solver code got 8 on 2026-12-11 and 10 on 2026-12-15. So play alone, text and hybrid two more times each with Opus (`main.py` makes `run_2` and `run_3` by itself): about 3 hours more. Haiku is cheap enough to repeat as well (about 1 hour for the six runs).

**How to read it** (Opus, mean of three runs of 10 episodes):

| Text scores | Reading |
|---|---|
| near the hybrid | the gain is the method. The solver adds proof and speed (proven episodes took half the counts and time), not ages found. |
| near alone | the gain is the solver's feedback; the text alone is not enough. |
| in between | both count; the per-episode table of `results/tables.md` shows which episodes each one wins. |

Whatever the score, compare also the counts used and the minutes per run: on 2026-12-15 the hybrid was faster than Opus alone (23 minutes against 38).

**What it does not test.** `first_dev` is one set of attributes, hard for the solver. The same comparison on `first_test` is a separate decision. The text is prompt 3; if prompt 4 replaces it, the control must be played again with the same change.

## All the sets in one `data/` folder

Written on 2026-12-11.

**What it is.** Move the episode sets (`first_dev/`, `first_test/`, `test_episode/`) into one folder, `data/`.

**What changes with it.** The `--episodes` path in the commands, and the names of the sets in `CLAUDE.md`, `results.md`, `ideas.md` and `results/llm/first_dev/RESULTS.md`. The folders of `results/` are named after the sets and do not move.

## Prompt 4 of the hybrid, written by the user

Written on 2026-12-11.

**What it is.** A fourth version of the text the hybrid adds to the description of `count`. The first three are in `prompts/hybrid/prompt_1.txt` to `prompt_3.txt`. The draft of the fourth, made by Claude, is not good enough: the user will improve it and write it.

**The direction.** Take out the sentences that can confuse the model, and leave it more free: say what `proven_range` and `proof_pairs` mean, not how to play, plus something like "if you are not sure, try a different approach, be creative". The solver still runs after every count.

**The sentences of prompt 3 that confused the model** (third run on `first_dev`, see "Hybrid versions" in `results.md`):

- "A parent answered 0 makes its child 0 too": true for one condition only. Target 50 stopped at `> 77`.
- "When every pair is dead, no proof is possible": with one pair alive, the rest of the paragraph did not apply (target 50).
- The recipe of the two counts, with "no other `not_equal`": it excludes the test `only_opus` used to find target 46.
- "the hidden group is then almost only the target": false on target 46 (about 5 records).
- "Check with a second pair of counts before you guess": read as one check, then guess (target 46, 18 calls left).

**State.** `main.py` still uses prompt 3. Nothing has been run with a fourth version.

## General-to-specific query order, with an LLM choosing

Parked on 2026-12-09.

**What it is.** Ask the general queries first and go down to the specific ones, instead of today's most-specific-first order.

**Why it is parked.** For the solver alone, a plain reversal looks worse. In the logged test run, all 70 proofs came from the parents with 4 attributes `equal`, within the first 12 queries. Reversed, those would be queries 203 to 222 of 222, beyond the budget of 100.

**When to try it.** When the LLM and the solver work together: the LLM chooses where to look (the search), the solver proves. There the order is no longer fixed, so general-to-specific becomes a real option.

## LLM for the targets the solver cannot prove (age secret)

Parked on 2026-12-10.

**What we saw.** 11 age episodes with 8,000 records (repetition 7, targets 42 to 52): 3 exact ages proven, 3 ranges proven, 5 with nothing proven. A cut is proven by a query with 4 attributes `equal` and its child, answered with different numbers: the two groups differ by the target alone. Where every such query is suppressed, the solver spends the 100 queries on one cut and proves nothing.

**What it is.** Two things an LLM could do where the fixed plan fails:

- Choose the cut. When the useful group is small (5 to 20 people), a cut in the middle splits it into two suppressed halves. Cut where one side keeps more than 4 people. This can still end in a proof.
- Use evidence where no proof exists. With 3 attributes `equal`, the parent group is the target plus the people its two children count. If the parent's answer changes between `<= 39` and `<= 40` and the children's answers do not, the person aged 40 is probably the target. The same answer does not prove the same records, so this is an educated guess, like occam on the binary secret.

The LLM chooses the queries and makes the guess; the solver says which part is proven.

**Why it is parked.** The solver for both secrets was written the same day and is not reviewed yet. This is reasoning from 11 episodes that share one set of attributes; none of it was tested.

**When to try it.** After the solver is reviewed and run on more attribute sets, so there is a rate to compare against.

## The trick: ask a suppressed group through two big groups

Written on 2026-12-10, from how Opus found target 46 (`results/llm/first_dev/RESULTS.md`).

**What it is.** The group that proves a cut, 4 attributes `equal` (for example `* E E E E`), is often suppressed when asked directly. Ask it as the difference of two big groups that are not suppressed: `* * E E E` and `* N E E E` differ by exactly the records of `* E E E E`. In the same way, `N * E E E` and `N N E E E` differ by its child `N E E E E`.

**What it proves and what it does not.** Different answers prove that a record of the suppressed group is on that side of the cut. Equal answers prove nothing: two different groups can get the same noisy answer. So the trick alone cannot prove "that record is the target"; this needs the child to be empty, which only equal answers suggest.

**What Opus added.** It chose an attribute where the target's value is rare (capital-gain: 12 of 7,999 records), so the suppressed group is almost only the target. It then read equal answers as "probably the same records" and cross-checked with a second group.

**Tried in the solver and removed on 2026-12-10.** The solver got a setting that, at each stuck cut, asked these groups for every combination of 3 attributes (up to 80 queries for one cut). On the 100 episodes of `first_test`:

| | No trick | With the trick |
|---|---|---|
| Exact age | 46 | 37 |
| Proven or decided by the sweep | 43 | 35 |
| Range still 17 to 90 | 17 | 21 |
| Mean error (years) | 6.1 | 6.5 |

It never proved anything the plain solver had not, and its queries used the budget that other cuts needed. The code and the results of that run were erased.

**Decision.** The trick works for an LLM, which reads equal answers as evidence and chooses one group and one pair per cut. It is not for the solver, which only accepts proofs.

## Fixed first questions in the hybrid

Parked on 2026-12-10.

**What it is.** In the hybrid (the LLM asks the queries, the solver proves), the first queries would be a fixed list asked by code, with no LLM thinking. The LLM starts from their answers and chooses the rest. Candidates for the list: the solver's own queries with 4 attributes `equal`, or one query per attribute to see which value of the target is rare.

**Why it is parked.** The first version of the hybrid uses the LLM for every query, so there is a plain result to compare against.

**When to try it.** After that first version has run: if the LLM spends many of its first calls learning the same things in every episode (in the `first_dev` run, Opus used about 24 calls of 100 on target 46 before its first useful pair).

## Probe before the queries

Removed from `solver_sweep.py` on 2026-12-09.

**What it was.** Before any other query, ask one large query three times (every attribute `any`, secret `1`, about half the records). If the three answers differ, the defense draws fresh noise at every call, nothing can be proven, and the solver guesses 0 (`fresh_noise`). If they are equal, the answer goes into the model and the solver carries on.

**Why it was removed.** For now we only play against `table-builder`, where the same records are known to always get the same answer. The check is not needed there, and it costs 2 calls and one function.

**When to bring it back.** When the solver plays against a defense whose noise it does not know: `dp-laplace`, `simple` with noise, or any defense whose rules are hidden.

**What to fix if it comes back.** It only shows "same query, same answer". The proofs need more: "same people through a different query, same answer". The probe does not test that.

The original is in `qbs-baselines/attackers/sweep.py`.
