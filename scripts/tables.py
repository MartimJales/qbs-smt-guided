"""Write results/tables.md from the result files: no number typed by hand.

Usage, from anywhere, with any Python 3:
  python3 scripts/tables.py

It reads every run saved by main.py, in
results/<set>/<config>/run_<n>/episodes.jsonl (line 1 is the setup of the
run, then one line per episode), and rewrites results/tables.md in full.
For each set of episodes it writes:
  - one row per config, over its runs;
  - one row per episode: in how many runs each config found the age, and
    the ranges it proved;
  - for a config that decides by itself (the solver): its episodes by
    outcome.

A run is counted only when it is finished: it has a line for every
episode file of its set (<set>/*.js in this repository), none with the
status `error`. The other runs are listed at the end.
"""
import glob
import json
import os
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(REPO, 'results')
# The range of the age secret: a proven range this wide proves nothing.
FULL_RANGE = [17, 90]
OUTCOMES = ('Proven: one age left', 'Decided by the sweep',
            'Not proven, range narrowed', 'Not proven, nothing proven')
CONFIG_HEADER = ['Config', 'Runs', 'Exact age (mean)',
                 'Exact age (lowest to highest)', 'Within 1 year (mean)',
                 'Mean error (years)', 'Mean queries', 'Minutes per run']
OUTCOME_HEADER = ['Outcome', 'Episodes', 'Exact age', 'Within 1 year',
                  'Mean error (years)', 'Mean queries']


def finished(run):
    """Has the run a line for every episode of its set, none an error?"""
    episodes = glob.glob(os.path.join(REPO, run['set'], '*.js'))
    played = [line for line in run['lines'] if line['status'] != 'error']
    return len(played) == len(episodes) > 0


def load_run(path):
    """One run from its episodes.jsonl: its set, config, name and lines.

    The first line of the file, the setup, is not an episode.
    """
    with open(path) as file:
        lines = [json.loads(line) for line in file]
    names = os.path.relpath(os.path.dirname(path), RESULTS).split(os.sep)
    run = {'set': names[0], 'config': names[1], 'name': names[2],
           'lines': lines[1:]}
    run['finished'] = finished(run)
    return run


def run_order(run):
    """The place of a run in the tables: set, config, number of the run."""
    return run['set'], run['config'], int(run['name'].split('_')[1])


def load_runs():
    """Every run under results/, in the order of the tables."""
    pattern = os.path.join(RESULTS, '*', '*', 'run_*', 'episodes.jsonl')
    runs = [load_run(path) for path in glob.glob(pattern)]
    return sorted(runs, key=run_order)


def group(runs, key):
    """The runs in lists, by their value of a key (`set` or `config`)."""
    groups = {}
    for run in runs:
        groups.setdefault(run[key], []).append(run)
    return groups


def all_lines(runs):
    """The episode lines of several runs, in one list."""
    return [line for run in runs for line in run['lines']]


def mean(numbers):
    """The mean of a list; None for an empty list."""
    if not numbers:
        return None
    return sum(numbers) / len(numbers)


def show(number):
    """A number with one decimal; a dash when there is none."""
    if number is None:
        return '–'
    return f'{number:.1f}'


def summary(lines):
    """Of some episode lines: exact ages, guesses within one year, mean
    error in years and mean number of counts.

    An episode with no guess is not exact and has no error.
    """
    errors = [line['error_years'] for line in lines
              if line['error_years'] is not None]
    return {'exact': sum(error == 0 for error in errors),
            'near': sum(error <= 1 for error in errors),
            'error': mean(errors),
            'queries': mean([line['count_calls'] for line in lines])}


def table(header, rows):
    """A Markdown table, as a list of lines."""
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    for row in rows:
        lines.append('| ' + ' | '.join(str(cell) for cell in row) + ' |')
    return lines


def config_row(config, runs):
    """One row of the first table of a set: a config over its runs."""
    lines = all_lines(runs)
    total = summary(lines)
    exact = [summary(run['lines'])['exact'] for run in runs]
    minutes = sum(line['wall_time_s'] for line in lines) / 60
    return [config, len(runs), show(total['exact'] / len(runs)),
            f'{min(exact)} to {max(exact)}', show(total['near'] / len(runs)),
            show(total['error']), show(total['queries']),
            show(minutes / len(runs))]


def episode_cell(runs, episode_id):
    """How a config did on one episode: `found/runs`, then in brackets
    the ranges its runs proved, each one once."""
    lines = [line for line in all_lines(runs)
             if line['episode_id'] == episode_id]
    text = f"{summary(lines)['exact']}/{len(lines)}"
    ranges = sorted({tuple(line['proven_range']) for line in lines
                     if line['proven_range']})
    if ranges:
        shown = '; '.join(f'{low}–{high}' for low, high in ranges)
        text += f' ({shown})'
    return text


def episode_rows(by_config):
    """One row per episode of a set: its true age, then how each config
    did on it."""
    rows = []
    # A finished run has every episode of the set, in order.
    for line in list(by_config.values())[0][0]['lines']:
        cells = [episode_cell(runs, line['episode_id'])
                 for runs in by_config.values()]
        rows.append([line['episode_id'], line['secret']] + cells)
    return rows


def outcome(line):
    """How the solver ended an episode: one of OUTCOMES."""
    if line['decided_by'] == 'proof':
        return OUTCOMES[0]
    if line['decided_by'] == 'sweep':
        return OUTCOMES[1]
    if line['proven_range'] != FULL_RANGE:
        return OUTCOMES[2]
    return OUTCOMES[3]


def outcome_section(config, runs):
    """The episodes of a config by outcome, over all its runs; nothing
    for a config that does not decide by itself (a model): only the
    solver's lines have `decided_by`."""
    lines = all_lines(runs)
    if 'decided_by' not in lines[0]:
        return []
    rows = []
    for name in OUTCOMES:
        some = [line for line in lines if outcome(line) == name]
        total = summary(some)
        rows.append([name, len(some), total['exact'], total['near'],
                     show(total['error']), show(total['queries'])])
    title = f'`{config}`: episodes by outcome, over {len(runs)} run(s).'
    return ['', title, ''] + table(OUTCOME_HEADER, rows)


def set_section(name, runs):
    """The part of tables.md for one set of episodes."""
    by_config = group(runs, 'config')
    lines = [f'## `{name}`', '', 'One row per config, over its runs.', '']
    lines += table(CONFIG_HEADER, [config_row(config, some)
                                   for config, some in by_config.items()])
    lines += ['', 'One row per episode: the runs where the config found '
              'the age, of all its runs; in brackets, the ranges proved.', '']
    lines += table(['Episode', 'True age'] + list(by_config),
                   episode_rows(by_config))
    for config, some in by_config.items():
        lines += outcome_section(config, some)
    return lines + ['']


def unfinished_section(runs):
    """The runs that are not counted, with the episodes each one has."""
    if not runs:
        return []
    lines = ['## Runs not counted', '', 'Not finished: a line is missing '
             'for some episode of the set, or has the status `error`.', '']
    for run in runs:
        path = '/'.join([run['set'], run['config'], run['name']])
        lines.append(f"- `{path}`: {len(run['lines'])} episode(s)")
    return lines


def save(lines):
    """Rewrite results/tables.md with these lines."""
    with open(os.path.join(RESULTS, 'tables.md'), 'w') as file:
        file.write('\n'.join(lines) + '\n')


def main():
    """Read every run and rewrite results/tables.md."""
    runs = load_runs()
    lines = ['# Result tables', '', 'Written by `scripts/tables.py` on '
             + time.strftime('%Y-%m-%d') + ', from the runs in `results/`. '
             'Do not edit: run the script again.', '']
    done = group([run for run in runs if run['finished']], 'set')
    for name, some in done.items():
        lines += set_section(name, some)
    lines += unfinished_section([run for run in runs if not run['finished']])
    save(lines)


if __name__ == '__main__':
    main()
