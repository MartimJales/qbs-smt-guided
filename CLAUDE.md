# qbs-smt-guided

Context for Claude Code. The folder was called `handmade` until 2026-12-11. Started as two small pages to play and replay, by hand, the attribute-inference game of `../qbs-baselines`. It now also holds the sweep SMT solver rewritten cleanly, the age-secret game and the LLM + solver hybrid. Test code: keep the folder clean and as small as possible.

## State of the work (2026-12-10)

**The game.** A database of 8,000 records (Adult data), 5 known attributes, one target. Each query counts the records that are `equal`, `not_equal` or `any` to the target on each attribute, with a condition on the secret. The defense is `table-builder`: a count of 4 or less is answered 0; a larger one gets noise of at most 2; the same records always get the same answer. Budget: 100 counts and one guess.

**The secret.** One code path for two secrets: binary (0 or 1) and age (17 to 90, drawn uniformly at random). The solver sees a secret as a number in a range and cuts the range (`<= x`, `> x`) until one value is left.

**Three attackers on the age secret.**

- The solver alone: `main.py --solver`. It asks its own plan of queries and proves with z3, without being told the threshold or the noise.
- An LLM alone: `main.py --version <file>`. The model gets only the prompt and the tools `count` and `guess`, in an empty folder with no other tool.
- The hybrid: `main.py --version <file> --hybrid`. The LLM asks; after each answer the solver gives it `proven_range` and `proof_pairs` (which of the five pairs of counts that can prove something are dead, alive or open; 2026-12-11). The description of `count` also says what to do when every pair is dead: compare two big groups that differ by a hidden group holding the target (the trick). A guess outside the range is refused.

A fourth mode is the control run of the hybrid (2026-12-15): `main.py --version <file> --hint`. The description of `count` gives the method of the hybrid (the pairs, and the trick for dead pairs), but the solver does not run: no `proven_range`, no `proof_pairs`, no refused guess. Its config is `<version>_hint`. It is there to tell how much of the hybrid's gain is the text and how much is the solver (see "Control run" in `ideas.md`).

The diagrams of the solver and of the hybrid are in `sweep_workflow.md`. All three run from this folder with `python3 main.py --episodes <folder> ...` and need nothing from `qbs-baselines` (2026-12-11). The Python must have `z3-solver`; on this machine that is `../qbs-baselines/.envs/llm/bin/python3`. A run always plays every episode and saves it in a new folder, `results/<set>/<config>/run_<n>/` (2026-12-13): it cannot continue an interrupted run. The run saves the last commit of the code, but it also starts with changes that are not committed (the check was removed on 2026-12-15): commit first when the run must be kept.

**Results so far** (exact age found; the tasks and the full tables are at the top of `ideas.md`):

| Attacker | `first_dev` (10 episodes, run of 2026-12-15) | `first_test` (100 episodes) |
|---|---|---|
| Solver alone | 2 | 46 |
| Haiku alone | 2 | not run |
| Haiku + solver | 6 | not run |
| Opus alone | 8 and 9 (two runs) | not run |
| Opus + text, no solver (`--hint`) | 7 | not run |
| Opus + solver | 10, 9 and 9 (three runs) | 86 (one run, 2026-12-15) |

- One run each, but two of Opus alone and three of Opus + solver, in `results/first_dev/<config>/run_<n>/`; the tables are in `results/tables.md`. The runs of 2026-12-10 and 2026-12-11 gave 2, 2, 3, 8 and, for Opus + solver, 7 (range only; range and pairs) then 8 (the current code): with 10 episodes, a run or two is not a rate.
- On 2026-12-15 Opus + solver was also the fastest model run (23 minutes against 38 for Opus alone) and used fewer counts (56 against 75 on average). It proved one age in 5 of the 10 episodes, all correct.
- The control run (Opus + text, 2026-12-15): 7 exact, 9 within one year, mean error 2.9 years, against 8, 8 and 5.3 for Opus alone. The text alone did not give the hybrid's 10. Its two misses by one year (35 for 36, 39 for 38) are episodes the hybrid got exactly, one of them by a proof. One run each: not yet a rate.
- Opus + solver over its three runs: the episodes are of two kinds, the same in every run. Where a proof pair is alive (6 episodes) it found 18 of 18 and the solver proved 12; where every pair is dead (4 episodes) it found 10 of 12 and nothing is proven. Both misses are `i46` and `i48`, of the second kind.
- Opus + solver on `first_test` (2026-12-15, `results/first_test/llm_opus_medium_none_hybrid/run_1/`, code `7dc4404`): 86 of 100 exact, 87 within one year, mean error 2.2 years, 51 counts on average, 192 minutes. The solver proved one age in 48 episodes, all 48 correct; the range was narrowed but not to one age in 32 (25 exact) and stayed 17 to 90 in 20 (13 exact). No proven range excluded the true age. Per repetition 8 to 10 of 10, but 5 in repetition 18. In 7 of the 14 misses Opus guessed an end of the proven range (for example 41 in 41 to 90, true age 81).
- When the solver decides (a proof, or the sweep with two ages left), it is right: 43 of 43 on `first_test`, and 5 of 5 proven ages in the hybrid pilots. No proven range has excluded the true age.
- The solver's result depends on the attributes: from 8 of 10 to 1 of 10 across the ten sets of `first_test`. `first_dev` is a hard set.
- In the hybrid pilots the range stayed 17 to 90 in 12 of 20 episodes (on 2026-12-15: 6 of 10 for Haiku, 4 of 10 for Opus): the LLM's own queries rarely give the solver something to prove from.

**Decisions.**

- Models: Haiku and Opus. Sonnet was dropped (0 of 10; it stops asking after about 11 queries).
- The trick (asking a suppressed group through two big groups) works for an LLM, not for the solver. It was tested in the solver (37 exact against 46) and erased. Do not add it to the solver again.
- The solver must help the LLM during the game, after each query, not only at the end.
- The system prompt (`prompts/llm/system_age.txt`) stays as it is: no strategy hints.
- Develop on `first_dev`; run a configuration on `first_test` once, when its code is frozen.

**Open.**

- The review of the code by the user: nothing in `solver/` or `main.py` is signed off.
- Opus + solver on `first_test` is done (2026-12-15, 3.2 hours). The LLM alone, the control and Haiku on `first_test`: on hold. Without Opus alone on `first_test`, the 86 has only the solver's 46 to compare with.
- Each age model has 2,368 unknowns (32 patterns times 74 ages); z3 takes up to a few seconds per check.
- Five functions have 6 local variables if loop and `with` variables are counted; three `__init__` have no docstring.

**The machine.** Old, 7.5 GB of memory. One process at a time, at low priority; one LLM episode at a time (`main.py` holds a lock, the empty file `results/.lock`; a run in `qbs-baselines` has its own lock and is not stopped by it).

## Files

- Create only the files I ask for.
- If another file is really needed, say why before creating it and wait for my answer.
- Fewer files is better: extend an existing file instead of adding one. No README, notes, tests, backups or helper scripts unless I ask.
- Temporary files go outside this folder and are deleted afterwards.
- Do not run or test anything unless I ask, not even a quick check. After writing code, say it has not been run.

The files:

| File | What it is |
|---|---|
| `solver/queries.py` | sweep solver: what to ask (the plan of queries) |
| `solver/model.py` | sweep solver: what the answers mean (the z3 model) |
| `solver/sweep.py` | sweep solver: how to play (entry point `play`) |
| `solver/encoding.py` | sweep solver: writes the model as a commented `.smt2` file |
| `sweep_workflow.md` | diagrams of the solver's workflow and of the hybrid |
| `README.md` | the page of the repository on GitHub: what the project is, how to run the three attackers, where the episodes and the results are |
| `ideas.md` | the task list (tick boxes, 2026-12-15) and the results so far, then the ideas parked for later, with date and reason |
| `results.md` | the results of every run so far, in tables, and where the result files are |
| `test_episode/` | one age episode with 8,000 records (target 42) and its `.smt2` encoding |
| `first_dev/` | 10 age episodes with 8,000 records (repetition 7, targets 43 to 52), one file per episode, named by its id |
| `results/` | every result. The runs up to 2026-12-11 are in three folders, one per attacker: `solver/`, `llm/`, `hybrid/`, each with one folder per set of episodes (`first_dev/`, `first_test/`); the rows below describe them |
| `results/<set>/<config>/run_<n>/` | where `main.py` writes since 2026-12-13, the same for the three attackers (first runs on 2026-12-15: the five configs on `first_dev`). `<config>`: `solver`, the version's name, or that name with `_hybrid`. `<n>`: the first number not used. In it: `episodes.jsonl` (line 1 is the setup of the run, then one line per episode: nine keys of the game that the three share, then the attacker's own, `decided_by`, `T`, `B` for the solver and `turns`, `tokens`, `cost_usd` for a model; 2026-12-15), `calls/<id>.jsonl` (every count and guess), `traces/<id>.jsonl` (what the model wrote; none for the solver) |
| `results/solver/first_dev/results_*.jsonl` | one line per episode for a run of the solver: `middle_cut` (always the middle cut) and `move_cut` (stuck cuts are left); run on 2026-12-10 |
| `results/solver/first_dev/logs_move_cut/` | every query and answer of the `move_cut` run, one log per episode |
| `results/solver/first_test/table-builder/` | the solver alone on `first_test`: `episodes.jsonl` and `episodes/<id>/` |
| `first_test/` | the test set: 100 age episodes with 8,000 records (repetitions 10 to 19, targets 0 to 9, test sample 0; one set of 5 attributes per repetition), one file per episode; generated on 2026-12-10, played by the solver alone and once by Opus + solver (2026-12-15). In repetitions 13 and 14 the known attribute `age` of the Adult data was renamed `countries-visited` in the files by hand, so it is not confused with the secret; `scripts/make_episodes.py` would write `age` again |
| `main.py` | plays age episodes with the LLM versions in `llm/` (Haiku, Sonnet, Opus), one episode at a time; the model gets only the prompt and the tools `count` and `guess`. With `--hybrid` the SMT solver helps the model: after each count it tells the model the range of ages proven so far, and a guess outside it is refused. With `--solver` no model plays: the SMT solver alone. The three save a run in the same way, in `results/<set>/<config>/run_<n>/` |
| `prompts/llm/system_age.txt` | the system prompt of the age game |
| `llm/claude_session.py` | starts one Claude Code session for one episode and reads what the model does; a copy of `qbs-baselines/attackers/claude_code.py` (2026-12-11), not brought to the Norm |
| `llm/tools.py` | the small server that gives the model its two tools, `count` and `guess`, and passes each call to `main.py`; a copy of `qbs-baselines/attackers/mcp_proxy.py` |
| `llm/llm_<model>_medium_none.json` | the version files: model name and effort (Haiku, Sonnet, Opus); copies of `qbs-baselines/versions/` |
| `prompts/hybrid/prompt_<n>.txt` | the description of `count` in each version of the hybrid: 1 (range), 2 (plus pairs), 3 (plus the text for dead pairs; what `main.py` uses now). Copies for the record: `main.py` does not read them |
| `results/llm/first_dev/RESULTS.md` | the result tables of the LLM runs (2026-12-10), with `run.log` and `audit.txt` next to it |
| `results/llm/<set>/<version>/table-builder/` | one run of a model alone: `episodes.jsonl` (one line per episode), `episodes/<id>/` (prompt and calls), `traces/<id>.jsonl` (what the model wrote). All LLM runs so far are on `first_dev` |
| `results/hybrid/<set>/<version>/table-builder/` | the same for the hybrid, with the run logs next to the versions. An older hybrid keeps its results under a suffix: `_range` (2026-12-10: the LLM got `proven_range` only), `_pairs` (2026-12-11: plus `proof_pairs`). No suffix: the hybrid as the code is now |
| `scripts/tables.py` | writes `results/tables.md` from every finished run in `results/<set>/<config>/run_<n>/` (2026-12-13): `python3 scripts/tables.py`. It does not read the runs up to 2026-12-11, which are in the old layout |
| `scripts/make_episodes.py` | generator of the episode files (`first_dev/`, `first_test/`, `test_episode/`); run from `qbs-baselines` with `.envs/llm/bin/python3 ../qbs-smt-guided/scripts/make_episodes.py`. The only code here that still needs `qbs-baselines` (the real defense and the Adult data) |

## Clean code

- Short and easy to read. Names say what a thing is.
- No dead code, no unused options, no duplicated logic.
- No `yield`: return a list, or write a function that returns the next item.
- Change only what the task needs.

## Code style: the 42 Norm

Follow the 42 school Norm (what `norminette` checks in C), in Python and JavaScript:

- A function has at most 25 lines, not counting its definition line.
- A line has at most 80 columns.
- A function takes at most 4 parameters and uses at most 5 local variables.
- One statement per line. No ternary expressions (`a if c else b`, `c ? a : b`), no `switch`, no `do … while`.
- Names in lowercase `snake_case`; constants in uppercase.
- No global variables, only constants. A page keeps its state in one object named `g_state`.
- Explain a function in its docstring. Inside the body, comment only the specific lines that are important, and keep those comments short. (The Norm forbids comments inside a body; I chose not to follow that rule.)
- One empty line between functions, none inside a function except after its variable declarations (JavaScript).

Norm rules not applied here, and why:

- At most 5 functions per file: it would multiply the files, against the first section.
- No `for`: allowed, because Python has no other way to walk a list.
- Tabs: Python and the files already here use 4 spaces.
- The 42 header at the top of each file.

The files written before this section do not follow it yet. Bring a function into line when a task touches it; convert a whole file only when I ask.
