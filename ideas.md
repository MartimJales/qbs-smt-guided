# Ideas for later

## Plan for the age secret: state on 2026-12-10, 14:00

**Goal.** Compare three attackers on the age secret (a whole number from 17 to 90): the SMT solver alone, an LLM alone (Haiku, Opus), and the hybrid, where the LLM asks the queries and the solver tells it, after each answer, the range of ages proven so far.

**State.** Eight of the ten steps are done or closed. What is left is the code review and the LLM runs on the 100 test episodes, which are on hold.

| # | Step | State |
|---|---|---|
| 1 | Generate 100 test episodes | Done. `first_test/`: 10 sets of 5 attributes, 10 targets each, 8,000 records. |
| 2 | Review of the solver files | Left. |
| 3 | Leakage check of the LLM runs | Done. The audit is OK on every run; traces are saved for every episode. |
| 4 | Prompt and tool descriptions: no strategy hints | Done. The hybrid adds one sentence, on what `proven_range` is. |
| 5 | Write the hybrid | Done. `main.py --hybrid`. |
| 6 | Review of all the code | Left. |
| 7 | Pilots of the hybrid on the 10 episodes of `first_dev` | Done. |
| 8 | The 100 with the solver alone | Done. |
| 9 | The 100 with Haiku alone, and with Haiku + solver | On hold. About 7 hours. |
| 10 | The 100 with Opus alone, and with Opus + solver | On hold. About 11 hours. |

Sonnet was dropped from the analysis after the first run (0 of 10 exact; it stops asking after about 11 queries).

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

**What is left.**

- The review of the code changed on 2026-12-10: `solver/model.py` (the five conditions on the secret, `proven_range()`), `main.py` (`HybridGame`, the `--solver` mode).
- Steps 9 and 10, when decided. They run one episode at a time and stop by themselves near the limits of the Claude plan.

**Where things are.** Test episodes: `first_test/`. Runs: `results/llm/<set>/<version>/` for a model alone, `results/hybrid/<set>/<version>/` for the hybrid, `results/solver/<set>/` for the solver alone.

## To do: all the sets in one `data/` folder

Written on 2026-12-11.

**What it is.** Move the episode sets (`first_dev/`, `first_test/`, `test_episode/`) into one folder, `data/`.

**What changes with it.** The `--episodes` path in the commands, and the names of the sets in `CLAUDE.md`, `results.md`, `ideas.md` and `results/llm/first_dev/RESULTS.md`. The folders of `results/` are named after the sets and do not move.

## To do: prompt 4 of the hybrid, written by the user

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
