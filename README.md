# qbs-smt-guided

An attribute-inference attack on a query-based system (QBS), guided by an SMT solver.

**The game.** A database of 8,000 records (Adult data). The attacker knows 5 attributes of one record, the target, and must find its secret: an age from 17 to 90. A query counts the records that are `equal`, `not_equal` or `any` to the target on each attribute, with a condition on the secret. The defense, `table-builder`, answers 0 for a count of 4 or less and adds noise of at most 2 to a larger one. The budget is 100 counts and one guess.

**Three attackers.**

- The solver alone: it asks its own plan of queries and proves the secret with z3, without being told the threshold or the noise.
- An LLM alone: the model gets only the prompt and the tools `count` and `guess`.
- The hybrid: the LLM asks the queries; after each answer the solver tells it the range of ages proven so far.

## Structure

```
qbs-smt-guided/
├── main.py              plays the episodes with one of the three attackers
├── solver/              the sweep SMT solver
│   ├── queries.py
│   ├── model.py
│   ├── sweep.py
│   └── encoding.py
├── llm/                 the LLM attacker, through Claude Code
│   ├── claude_session.py
│   ├── tools.py
│   └── llm_<model>_medium_none.json
├── prompts/
│   ├── llm/system_age.txt
│   └── hybrid/prompt_<n>.txt
├── scripts/
│   └── make_episodes.py
├── first_dev/           the development set: 10 episodes
├── first_test/          the test set: 100 episodes
├── results.md           the results of every run so far
├── ideas.md             the tasks and the ideas parked for later
├── sweep_workflow.md    diagrams of the solver and of the hybrid
├── CLAUDE.md            context and rules for Claude Code
└── LICENSE
```

## What each file does

### Entry point

| File | What it does |
|---|---|
| `main.py` | Plays every episode of a folder, one at a time, with one attacker. `--solver`: the SMT solver alone. `--version <file>`: a model alone. `--version <file> --hybrid`: the model with the solver's help (after each count it gets `proven_range` and `proof_pairs`; a guess outside the proven range is refused). It holds the game: it reads the answers from the episode file, counts the budget, and writes the results. |

### `solver/`: the sweep solver

The solver sees the secret as a number in a range and cuts the range (`<= x`, `> x`) until one value is left.

| File | What it does |
|---|---|
| `solver/queries.py` | What to ask: the plan of queries. Builds the families (a parent query and its children), the list of cuts, and the next query to ask. Also gives the state of each proof pair (dead, alive, open) to the hybrid. |
| `solver/model.py` | What the answers mean: the z3 model. Holds the unknown counts of each group of records, adds one constraint per answer, and checks which values of the secret are still possible. |
| `solver/sweep.py` | How to play: the entry point `play`. Asks the plan of each cut query by query, checks the model after each answer, cuts the range, and guesses. |
| `solver/encoding.py` | Writes the model as a commented `.smt2` file, to read or to check outside Python. |

### `llm/`: the LLM attacker

| File | What it does |
|---|---|
| `llm/claude_session.py` | Starts one Claude Code session (`claude -p`) for one episode, with the game's system prompt, no built-in tools, and one MCP server. Reads what the model does. It runs on the logged-in account, not on API credits. |
| `llm/tools.py` | The MCP server that gives the model its two tools, `count` and `guess`. A thin proxy: it passes each call to `main.py`, so no process under the model holds the data or the secret. |
| `llm/llm_haiku_medium_none.json`<br>`llm/llm_sonnet_medium_none.json`<br>`llm/llm_opus_medium_none.json` | The version files: the model name and the reasoning effort of each LLM attacker. Given to `main.py` with `--version`. |

### `prompts/`

| File | What it does |
|---|---|
| `prompts/llm/system_age.txt` | The system prompt of the age game. It gives no strategy. |
| `prompts/hybrid/prompt_1.txt`<br>`prompts/hybrid/prompt_2.txt`<br>`prompts/hybrid/prompt_3.txt` | The description of the tool `count` in each version of the hybrid: 1 (the range), 2 (plus the proof pairs), 3 (plus the text for dead pairs; what `main.py` uses now). Copies for the record: `main.py` does not read them. |

### `scripts/`

| File | What it does |
|---|---|
| `scripts/tables.py` | Writes `results/tables.md` from the runs in `results/<set>/<config>/run_<n>/`: per set of episodes, one row per config over its runs, one row per episode, and the solver's episodes by outcome. Run it again after a run: no number in that file is typed by hand. It needs no z3. |
| `scripts/make_episodes.py` | Generates the episode files. It asks every possible count query to the real defense and writes the answers to a `.js` file, so an episode is played with no server. The only code here that needs the `qbs-baselines` repository (the defense and the Adult data). |

### Documents

| File | What it is |
|---|---|
| `results.md` | The results of every run so far, in tables, and where the result files are. |
| `ideas.md` | The tasks, then the ideas parked for later, with date and reason. |
| `sweep_workflow.md` | Diagrams of the solver's workflow and of the hybrid. |
| `CLAUDE.md` | Context for Claude Code: the state of the work, the decisions, and the code rules. |

## Running

`main.py` needs a Python with `z3-solver`; the runs so far used Python 3.9 and `z3-solver` 5.3.3.0, and each new run saves both versions in its setup. The LLM and hybrid attackers also need the Claude Code CLI, logged in.

```
python3 main.py --episodes first_dev --solver
python3 main.py --episodes first_dev --version llm/llm_opus_medium_none.json
python3 main.py --episodes first_dev --version llm/llm_opus_medium_none.json --hybrid
```

A run plays every episode of the folder once and saves it in a new folder, `run_<n>`: playing the same configuration again makes a new run next to the others. It cannot continue an interrupted run. Each run saves the last commit of the code. A run also starts with changes that are not committed: commit first when the run must be kept.

## Episodes and results

`main.py` reads the episodes from the folder given with `--episodes` and writes under `results/`. An episode is one `.js` file, named by its id, with 8,000 records and the answer to every possible count.

| Folder | What it is |
|---|---|
| `first_dev/` | The development set: 10 age episodes, one set of 5 attributes (repetition 7, targets 43 to 52). |
| `first_test/` | The test set: 100 age episodes, 10 sets of 5 attributes with 10 targets each (repetitions 10 to 19, targets 0 to 9). |

Not in this repository: `test_episode/` (one age episode and its `.smt2` encoding) and `results/`.

| Folder | What it is |
|---|---|
| `results/<set>/<config>/run_<n>/` | One run, saved in the same way by the three attackers. `<config>` is `solver`, the version's name for a model alone, or that name with `_hybrid` for the hybrid. |
| `.../run_<n>/episodes.jsonl` | Line 1: the setup of the run (attacker, version, episodes, budget, commit of the code, versions of Python and z3). Then one line per episode: nine keys of the game that the three share (`episode_id`, `guess`, `secret`, `correct`, `error_years`, `count_calls`, `proven_range`, `status`, `wall_time_s`), then the attacker's own: `decided_by`, `T`, `B` for the solver; `turns`, `tokens`, `cost_usd` for a model. |
| `.../run_<n>/calls/<id>.jsonl` | Every count and guess of one episode, with its answer. |
| `.../run_<n>/traces/<id>.jsonl` | What the model wrote in one episode (none for the solver). Its first line is the command given to the model, with the prompt. |

The episode files are made with `scripts/make_episodes.py`, run from `qbs-baselines`.
