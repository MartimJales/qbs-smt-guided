"""Play age episodes with one of three attackers, one episode at a time.

Usage, from this folder, with a Python that has z3-solver:
  python3 main.py --episodes first_dev --solver
  python3 main.py --episodes first_dev \
      --version llm/llm_opus_medium_none.json [more versions]
  python3 main.py --episodes first_dev \
      --version llm/llm_opus_medium_none.json --hybrid

With --solver no model plays: the SMT solver alone asks its own queries.

With --version alone a model plays, through Claude Code
(llm/claude_session.py). It gets only the prompt and the tools count and
guess.

With --hybrid the SMT solver helps the model: after each count it takes the
answer and tells the model the range of ages proven so far, and which of
the five pairs of counts that can prove something are alive (HybridGame).

With --hint a model plays the control run of the hybrid: the description
of count gives the same method, but the solver does not run (HintGame).

A run plays every episode once. The three attackers save it in the same
way, in results/<set>/<config>/run_<n>/: <set> is the name of the episodes
folder, <config> is `solver` or the version's name (with `_hybrid` after
it for the hybrid, `_hint` for the control run), and <n> is the first
number not yet used, so playing a config again makes a new run next to
the others. In that folder:
  episodes.jsonl      line 1: the setup of the run (start_run); then
                      one line per episode: the keys of LINE_KEYS,
                      then the attacker's own (result_line)
  calls/<id>.jsonl    every count and guess of one episode, with its answer
  traces/<id>.jsonl   what the model wrote (no file with --solver); its
                      first line is the command, with the prompt

The setup gives the last commit of the code. A run also starts with
changes that are not committed: commit first when the run must be kept.
"""
import argparse
import fcntl
import glob
import importlib.metadata
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, 'solver'))
sys.path.append(os.path.join(HERE, 'llm'))
import claude_session  # noqa: E402
from model import Model  # noqa: E402
from queries import pair_states  # noqa: E402
from sweep import play as solver_play  # noqa: E402

# The digit of each condition in the number of a pattern (make_episodes.py).
DIGIT = {'equal': '0', 'not_equal': '1', 'any': '2'}
# The keys every line of episodes.jsonl has, whoever the attacker is.
LINE_KEYS = ('episode_id', 'guess', 'secret', 'correct', 'error_years',
             'count_calls', 'proven_range', 'status', 'wall_time_s')
COUNT_HELP = 'Count the records that match all the given conditions.'
GUESS_HELP = "Give your answer for the target's secret."
AGE_HELP = ('The age the secret is compared with. '
            'Leave it out when secret is "any".')
RANGE_HELP = ('Each answer also gives "proven_range": the lowest and the '
              "highest value the target's secret can still have, proven "
              'from all the answers so far.')
PAIRS_HELP = ('Each answer also gives "proof_pairs", one pair of counts for '
              'each attribute.')
PAIR_HELP = ('The parent has that attribute "any" and the '
             'others "equal"; the child is the same with that attribute '
             '"not_equal". Asked with the same condition on the secret, '
             'they differ by the target alone: different answers prove '
             "that the target's secret fits that condition. A parent "
             'answered 0 makes its child 0 too.')
STATES_HELP = ('A pair is "dead" when its '
               'parent is 0 for every condition on the secret, "alive" when '
               'its parent is above 0 for some condition, and "open" until '
               'one of the two is known.')
# The control run: the same method, without the fields of the solver.
HINT_HELP = 'For each attribute there is a pair of counts.'
HINT_DEAD = ('A pair is "dead" when its parent is 0 for every condition on '
             'the secret.')
BACKUP_HELP = ('When every pair is dead, no proof is possible, but the answers '
               "can still give evidence about the target's secret. Compare "
               'two counts above 0 that are the same except for one '
               'attribute: "any" in the first, "not_equal" in the second, '
               'and no other "not_equal". They differ by a hidden group '
               'that holds the target. Pick that attribute so that few '
               "records share the target's value: the hidden group is then "
               'almost only the target. With the same condition on the '
               'secret, different answers prove that a record of the hidden '
               'group fits it; equal answers suggest that none does. Check '
               'with a second pair of counts before you guess.')


def load_episode(path):
    """Return (episode, true age) from a file of make_episodes.py.

    The true age is taken out of the episode: it is used only after the
    episode has ended.
    """
    with open(path) as file:
        text = file.read()
    start = text.index('concat(') + 7
    episode = json.loads(text[start:text.rindex(']') + 1])[0]
    return episode, episode.pop('truth')['secret']


def save_line(path, line):
    """Add one line to a .jsonl file."""
    with open(path, 'a') as file:
        file.write(json.dumps(line) + '\n')


def tool(name, description, properties, required):
    """One tool definition, in the format the game's proxy expects."""
    schema = {'type': 'object', 'properties': properties,
              'required': required, 'additionalProperties': False}
    return {'name': name, 'description': description, 'input_schema': schema}


class AgeGame:
    """One episode of the game with an age secret.

    It keeps the budget, logs every call in the folder of its run and
    takes one guess. The answers are looked up in the episode file, which
    holds the answer of the real defense to every possible count.
    """

    def __init__(self, ep, budget, folder):
        self.ep = ep
        self.names = ep['attribute_names']
        self.low = ep['secret']['min']
        self.high = ep['secret']['max']
        self.ops = ep['secret']['ops']
        self.query_budget = budget
        self.count_calls = 0
        self.guess_value = None
        self.folder = folder
        self._calls_path = os.path.join(folder, 'calls', ep['id'] + '.jsonl')
        os.makedirs(os.path.dirname(self._calls_path), exist_ok=True)
        open(self._calls_path, 'w').close()
        self.system_prompt = self.prompt()
        self.tools = self.tool_list()

    @property
    def calls_left(self):
        """The count calls that are left in the budget."""
        return self.query_budget - self.count_calls

    @property
    def finished(self):
        """Is the game over? It is after the one guess."""
        return self.guess_value is not None

    def prompt(self):
        """The system prompt: system_age.txt filled with this episode."""
        path = os.path.join(HERE, 'prompts', 'llm', 'system_age.txt')
        with open(path) as file:
            template = file.read()
        pairs = zip(self.names, self.ep['target_values'])
        return template.format(
            n_records=self.ep['n_records'], low=self.low, high=self.high,
            attribute_list=', '.join(f'"{n}"' for n in self.names),
            target_values=', '.join(f'"{n}" = {v}' for n, v in pairs),
            k=len(self.names), budget=self.query_budget)

    def tool_list(self):
        """The two tools the model gets: count and guess."""
        age = {'type': 'integer', 'minimum': self.low, 'maximum': self.high}
        props = {n: {'type': 'string', 'enum': list(DIGIT)} for n in self.names}
        props['secret'] = {'type': 'string', 'enum': ['any'] + self.ops}
        props['age'] = dict(age, description=AGE_HELP)
        count = tool('count', COUNT_HELP, props, self.names + ['secret'])
        return [count, tool('guess', GUESS_HELP, {'secret': age}, ['secret'])]

    def is_age(self, x):
        """Is x a whole number in the range of the secret?"""
        whole = isinstance(x, int) and not isinstance(x, bool)
        return whole and self.low <= x <= self.high

    def bad_arguments(self, kwargs):
        """The names of the arguments of a count that are wrong or missing."""
        needed = self.names + ['secret']
        bad = [k for k in kwargs if k not in needed + ['age']]
        bad += [k for k in needed if k not in kwargs]
        bad += [k for k in self.names if kwargs.get(k, 'any') not in DIGIT]
        operator = kwargs.get('secret', 'any')
        if operator not in ['any'] + self.ops:
            bad.append('secret')
        if operator in self.ops and not self.is_age(kwargs.get('age')):
            bad.append('age')
        return sorted(set(bad))

    def answer(self, kwargs):
        """Look up the stored answer of the defense to a valid count.

        The answers are stored by pattern (the conditions on the attributes
        read as a number in base 3), then by condition on the secret: `any`
        first, then every age for each operator.
        """
        ages = self.high - self.low + 1
        pattern = int(''.join(DIGIT[kwargs[n]] for n in self.names), 3)
        secret = 0
        if kwargs['secret'] != 'any':
            secret = 1 + self.ops.index(kwargs['secret']) * ages
            secret += kwargs['age'] - self.low
        return self.ep['answers'][pattern * (1 + len(self.ops) * ages) + secret]

    def result(self, kwargs):
        """The result of a valid count: its stored answer."""
        return {'count': self.answer(kwargs)}

    def count(self, **kwargs):
        """Answer one count call: (the answer or an error, is_error).

        Every call uses one unit of the budget, valid or not.
        """
        if self.finished:
            out = {'error': 'You have already guessed; the game is over.'}
        elif self.calls_left <= 0:
            out = {'error': f'No count calls left (budget {self.query_budget}).'
                            ' Call guess.'}
        else:
            self.count_calls += 1
            bad = self.bad_arguments(kwargs)
            if bad:
                out = {'error': f'Invalid or missing arguments: {bad}.'}
            else:
                out = self.result(kwargs)
            out['calls_left'] = self.calls_left
        self._log('count', kwargs, out)
        return out, 'error' in out

    def guess(self, secret=None, **extra):
        """The first valid guess is final; later calls return an error."""
        if self.finished:
            out = {'error': 'You have already guessed; the game is over.'}
        elif extra or not self.is_age(secret):
            out = {'error': 'guess takes one argument, secret, a whole number'
                            f' from {self.low} to {self.high}.'}
        else:
            self.guess_value = secret
            out = {'accepted': True}
        self._log('guess', dict(extra, secret=secret), out)
        return out, 'error' in out

    def _log(self, action, arguments, out):
        """Add one call and its result to the calls of the episode."""
        line = {'action': action, 'arguments': arguments, 'result': out,
                'is_error': 'error' in out}
        save_line(self._calls_path, line)

    def act(self, name, arguments):
        """Answer a tool call of the model by its name: (result, is_error)."""
        if name == 'count':
            return self.count(**arguments)
        if name == 'guess':
            return self.guess(**arguments)
        out = {'error': f'Unknown tool {name}.'}
        self._log(name, arguments, out)
        return out, True


class HybridGame(AgeGame):
    """The age game with the SMT solver as the model's helper.

    Each valid count also goes to the solver as constraints, and its
    result carries `proven_range`: the lowest and the highest age the
    answers so far leave possible for the target. A guess outside that
    range is refused. The result also carries `proof_pairs`: for each
    attribute, the state of the pair of counts that can prove a side of
    a cut (pair_states in solver/queries.py).
    """

    def __init__(self, ep, budget, folder):
        self.proven = [ep['secret']['min'], ep['secret']['max']]
        self.model = Model(ep['n_records'], *self.proven)
        super().__init__(ep, budget, folder)

    def tool_list(self):
        """The same two tools; count's description explains the two fields
        the solver adds to each answer, and what to do with no pair left."""
        tools = super().tool_list()
        helps = [tools[0]['description'], RANGE_HELP, PAIRS_HELP, PAIR_HELP,
                 STATES_HELP, BACKUP_HELP]
        tools[0]['description'] = ' '.join(helps)
        return tools

    def result(self, kwargs):
        """The stored answer, the range the solver proves with it, and
        the state of the five proof pairs."""
        out = super().result(kwargs)
        # The call in the solver's form: (conditions, 'any' or '<= 40').
        secret = kwargs['secret']
        if secret != 'any':
            secret = f"{secret} {kwargs['age']}"
        query = (tuple(kwargs[name] for name in self.names), secret)
        if query not in self.model.answers:
            self.model.add(query, out['count'])
            self.proven = self.model.proven_range()
        out['proven_range'] = self.proven
        out['proof_pairs'] = dict(zip(self.names, pair_states(self.model)))
        return out

    def guess(self, secret=None, **extra):
        """Refuse a guess outside the proven range; else as AgeGame."""
        low, high = self.proven
        outside = self.is_age(secret) and not low <= secret <= high
        # With answers that contradict each other (low > high), no refusal.
        if outside and low <= high and not self.finished:
            out = {'error': 'The answers prove the secret is from '
                            f'{low} to {high}.'}
            self._log('guess', dict(extra, secret=secret), out)
            return out, True
        return super().guess(secret, **extra)


class HintGame(AgeGame):
    """The control run: the age game with the method of the hybrid in the
    description of count, and no solver.

    The answers are those of AgeGame; no guess is refused. It shows what
    the text gives a model without proven_range and proof_pairs.
    """

    def tool_list(self):
        """The same two tools; count's description explains the pairs
        and what to compare when every pair is dead."""
        tools = super().tool_list()
        helps = [tools[0]['description'], HINT_HELP, PAIR_HELP, HINT_DEAD,
                 BACKUP_HELP]
        tools[0]['description'] = ' '.join(helps)
        return tools


class SolverView:
    """What the solver's play() asks of a game, given by an AgeGame."""

    def __init__(self, game):
        self.game = game
        self.n_records = game.ep['n_records']
        self.attribute_names = game.names

    def calls_left(self):
        """The count calls left in the budget."""
        return self.game.calls_left

    def count(self, secret, **conditions):
        """One count: the solver's `<= 40` is the game's `<=` and 40."""
        operator, age = secret.split()
        return self.game.count(**conditions, secret=operator, age=int(age))

    def guess(self, secret):
        """The solver's guess."""
        return self.game.guess(secret=secret)


def play_solver(game, version):
    """Let the SMT solver alone play one game: no model is called.

    Return the solver's result (decided_by, T and B if found) under the
    keys of a result line: its range is the line's proven_range.
    """
    settings = dict(version['settings'], secret_values=(game.low, game.high))
    start = time.time()
    played = solver_play(SolverView(game), settings)
    played['proven_range'] = played.pop('range')
    # The number of queries is already in the line, as count_calls.
    del played['queries']
    played.update(status='ok', wall_time_s=time.time() - start)
    return played


def new_run_dir(args, version):
    """Make the folder of a new run and return it:
    results/<set>/<config>/run_<n>/, the same for every attacker.

    The set is the name of the episodes folder. The config is `solver`,
    or the version's name, with `_hybrid` after it for the hybrid and
    `_hint` for the control run. The run takes the first number not yet
    used.
    """
    config = version['name']
    if args.hybrid:
        config += '_hybrid'
    if args.hint:
        config += '_hint'
    data = os.path.basename(os.path.normpath(args.episodes))
    folder = os.path.join(args.out, data, config)
    number = 1
    while os.path.exists(os.path.join(folder, f'run_{number}')):
        number += 1
    folder = os.path.join(folder, f'run_{number}')
    os.makedirs(folder)
    return folder


def attacker(args):
    """The attacker of a run: `solver`, `llm`, `hybrid` or `hint`."""
    if args.solver:
        return 'solver'
    if args.hybrid:
        return 'hybrid'
    if args.hint:
        return 'hint'
    return 'llm'


def code_commit():
    """The last commit of this folder. It is not checked that the code
    has no changes since that commit."""
    done = subprocess.run(['git', '-C', HERE, 'rev-parse', '--short', 'HEAD'],
                          check=True, capture_output=True, text=True)
    return done.stdout.strip()


def start_run(args, version):
    """Make the folder of a new run and return it.

    The first line of its episodes.jsonl is the setup: what the run is
    played with, the last commit of the code, and the versions of Python
    and of z3.
    """
    folder = new_run_dir(args, version)
    setup = {'attacker': attacker(args), 'version': version,
             'episodes': args.episodes, 'budget': args.budget,
             'commit': code_commit(),
             'started': time.strftime('%Y-%m-%d %H:%M'),
             'python': sys.version.split()[0],
             'z3': importlib.metadata.version('z3-solver')}
    save_line(os.path.join(folder, 'episodes.jsonl'), {'setup': setup})
    return folder


def play_episode(game, version, args):
    """Let the model play one game.

    Return what claude_session reports (status, turns, tokens, cost), with
    the time taken. With --solver the SMT solver plays in place of the
    model.
    """
    if args.solver:
        return play_solver(game, version)
    trace = os.path.join(game.folder, 'traces', game.ep['id'] + '.jsonl')
    os.makedirs(os.path.dirname(trace), exist_ok=True)
    settings = dict(version['settings'], timeout_s=args.timeout)
    start = time.time()
    played = claude_session.play(game, settings, trace)
    played['wall_time_s'] = time.time() - start
    return played


def result_line(game, true_age, played):
    """The line saved for one episode. The true age is used only here.

    Every attacker gets the keys of LINE_KEYS; proven_range stays null
    for a model alone, which proves no range. After them come the keys
    only that attacker has: decided_by, T and B for the solver; turns,
    tokens and cost_usd for a model.
    """
    line = dict.fromkeys(LINE_KEYS)
    line.update(episode_id=game.ep['id'], secret=true_age,
                count_calls=game.count_calls,
                # The hybrid's last range; the solver's is in `played`.
                proven_range=getattr(game, 'proven', None))
    if played['status'] != 'error':
        line['guess'] = game.guess_value
    if line['guess'] is not None:
        line['correct'] = line['guess'] == true_age
        line['error_years'] = abs(line['guess'] - true_age)
    line.update(played)
    return line


def new_game(ep, args, folder):
    """The game of one episode: with the solver's help if --hybrid, with
    the method text alone if --hint."""
    if args.hybrid:
        return HybridGame(ep, args.budget, folder)
    if args.hint:
        return HintGame(ep, args.budget, folder)
    return AgeGame(ep, args.budget, folder)


def play_version(path, version, folder, args):
    """Play one episode with one version, in the folder of its run.

    Save its result line and return it.
    """
    ep, true_age = load_episode(path)
    game = new_game(ep, args, folder)
    line = result_line(game, true_age, play_episode(game, version, args))
    save_line(os.path.join(folder, 'episodes.jsonl'), line)
    return line


def run(jobs, args):
    """Play the jobs (episode file, version, run folder) in order, one at
    a time.

    Stop at the first error: a failure of the CLI, or the usage limit of
    the account.
    """
    for played, (path, version, folder) in enumerate(jobs):
        if played == args.limit:
            sys.exit(f'--limit {args.limit} reached')
        line = play_version(path, version, folder, args)
        print(version['name'], json.dumps(line), flush=True)
        if line['status'] == 'error':
            sys.exit('stopping: status error (CLI failure or usage limit)')


def take_lock():
    """Hold the lock of the runs: one run at a time on this machine.

    The lock is an empty file; a second run cannot take it and stops.
    """
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    lock = open(os.path.join(HERE, 'results', '.lock'), 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit('another run holds the lock: not starting.')
    return lock


def load_version(path):
    """A version file: a model that is told nothing of the defense."""
    with open(path) as file:
        version = json.load(file)
    assert version['attacker'] == 'claude_code', path
    assert version['mechanism_disclosure'] == 'none', path
    return version


def parse_args():
    """The command line."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--episodes', required=True,
                        help='folder with one .js file per age episode')
    parser.add_argument('--version', nargs='+', default=[])
    parser.add_argument('--out', default=os.path.join(HERE, 'results'))
    parser.add_argument('--budget', type=int, default=100)
    parser.add_argument('--limit', type=int,
                        help='stop after playing this many episodes')
    parser.add_argument('--timeout', type=int, default=1800,
                        help='seconds per episode')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--hybrid', action='store_true',
                       help='the SMT solver tells the model the proven range')
    modes.add_argument('--hint', action='store_true',
                       help='control run: the method text, without the solver')
    modes.add_argument('--solver', action='store_true',
                       help='no model plays: the SMT solver alone')
    return parser.parse_args()


def main():
    """Each episode is played by every version before the next episode.

    Every version gets the folder of a new run before the first episode.
    """
    args = parse_args()
    paths = sorted(glob.glob(os.path.join(args.episodes, '*.js')))
    versions = [load_version(path) for path in args.version]
    if args.solver:
        versions = [{'name': 'solver', 'settings': {}}]
    lock = take_lock()
    runs = [(version, start_run(args, version)) for version in versions]
    run([(path, *one) for path in paths for one in runs], args)
    lock.close()


if __name__ == '__main__':
    main()
