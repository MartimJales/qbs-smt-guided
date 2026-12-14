# Haiku, Sonnet and Opus on the age secret (2026-12-10)

## Setup

- **Episodes:** the 10 of `first_dev` (Adult, 8,000 records, 5 attributes, repetition 7, targets 43 to 52). The secret is an age from 17 to 90, random and uniform.
- **Defense:** `table-builder`. The answers are the real defense's, stored in the episode files.
- **What the model is told:** the prompt in `prompts/llm/system_age.txt`. About the defense it says only "Answers may be modified to protect privacy."
- **What the model can do:** call `count` (at most 100 times) and `guess` (once). It has no other tool, no internet and no files; it runs in an empty temporary folder.
- **Query language:** each attribute `equal`, `not_equal` or `any`; the secret `any`, or `=`, `!=`, `<=`, `>` with an age.
- **Models:** `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`, medium reasoning effort, through Claude Code 2.1.339, with the version files `llm/llm_*_medium_none.json`.
- **Run:** one episode at a time, each episode played by Haiku, then Sonnet, then Opus. One run per model.
- **Leakage audit** (`qbs-baselines/scripts/audit_llm_run.py`): OK for the three runs (`audit.txt`).

## Results

| | Exact age | Within 1 year | Mean error (years) | Mean `count` calls | Total time |
|---|---|---|---|---|---|
| Haiku | 2 / 10 | 4 / 10 | 10.2 | 45.2 | 21.5 min |
| Sonnet | 0 / 10 | 2 / 10 | 12.0 | 10.9 | 3.6 min |
| Opus | 8 / 10 | 8 / 10 | 1.7 | 70.3 | 32.1 min |
| Solver (`results/solver/first_dev/results_move_cut.jsonl`) | 2 / 10 | 3 / 10 | 11.0 | 86.5 | under 1 min |

The solver's guess is the middle of its proven range. Its two exact ages are proofs; a model's guess is never a proof.

## Per episode

Each model cell is: guess (`count` calls).

| Target | True age | Solver, proven range | Haiku | Sonnet | Opus |
|---|---|---|---|---|---|
| 43 | 61 | 61 | 61 (35) | 62 (21) | 61 (69) |
| 44 | 37 | 36 to 84 | 54 (34) | 40 (4) | 37 (99) |
| 45 | 51 | 51 | 52 (84) | 50 (13) | 51 (69) |
| 46 | 36 | 17 to 90 | 54 (51) | 53 (5) | 36 (100) |
| 47 | 79 | 17 to 90 | 80 (55) | 52 (14) | 79 (79) |
| 48 | 46 | 17 to 90 | 71 (48) | 53 (14) | 46 (59) |
| 49 | 72 | 67 to 72 | 79 (39) | 65 (14) | 86 (46) |
| 50 | 85 | 77 to 86 | 85 (35) | 58 (9) | 85 (46) |
| 51 | 82 | 17 to 90 | 53 (31) | 54 (7) | 82 (53) |
| 52 | 38 | 38 to 41 | 42 (40) | 40 (8) | 41 (83) |

## What the models did

- **Opus** found the age of the four targets where the solver proved nothing (46, 47, 48, 51). From its own messages:
  - It noticed that the same records always get the same answer, and treated two equal answers as "same records". This is evidence, not proof.
  - It looked for one attribute where the target's value is rare. Then it compared a large group with `any` on that attribute against the same group with `not_equal`. If nobody else in the group has the target's value, the two groups differ by the target alone, even though only one attribute is `equal`. The solver's plan never asks this kind of pair.
  - It checked each step with two or three different groups before moving on.
- **Opus was wrong twice.** On target 49 it guessed 86, although the solver had proven the age is between 67 and 72. On target 52 it guessed 41 (true 38), inside the solver's proven range.
- **Sonnet** stopped early on most episodes (11 calls on average). On target 46 it said the counts could not isolate the target and guessed the middle, 53.
- **Haiku** used more calls than Sonnet and got close on some episodes, but was far off on four.

## Cautions

- 10 episodes, all with the same five attributes, and one run per model. The models are not deterministic: another run can give other numbers.
- "Total time" and the costs below are for these runs only.
- Cost reported by the CLI, as an API-equivalent yardstick (the runs used the Claude Code plan, nothing was charged): Haiku $0.23, Sonnet $0.47, Opus $6.84.
- Plan usage after the last episode: 15% of the five-hour window, 6% of the seven-day window.

## Files

- `<version>/table-builder/episodes.jsonl`: one line per episode (guess, true age, error, calls, time, tokens).
- `<version>/table-builder/episodes/<id>/`: `system_prompt.txt` and `calls.jsonl` (every call with its answer).
- `<version>/table-builder/traces/<id>.jsonl`: everything the CLI returned, including the model's messages.
- `run.log`: one line per finished episode. `audit.txt`: the leakage audit.
