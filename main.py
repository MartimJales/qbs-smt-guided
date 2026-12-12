"""Play age episodes with one of three attackers, one episode at a time.

Usage, from this folder, with a Python that has z3-solver:
  python3 main.py --episodes first_dev --solver
  python3 main.py --episodes first_dev \
      --version llm/llm_opus_medium_none.json [more versions]
  python3 main.py --episodes first_dev \
      --version llm/llm_opus_medium_none.json --hybrid

With --solver no model plays: the SMT solver alone asks its own queries.
Results: results/solver/<set>/table-builder/, where <set> is the name of
the episodes folder.

With --version alone a model plays, through Claude Code
(llm/claude_session.py). It gets only the prompt and the tools count and
guess. Results: results/llm/<set>/<version>/table-builder/.

With --hybrid the SMT solver helps the model: after each count it takes the
answer and tells the model the range of ages proven so far, and which of
the five pairs of counts that can prove something are alive (HybridGame).
Results: results/hybrid/<set>/<version>/table-builder/.

A run always plays every episode and adds its lines to episodes.jsonl:
give a run a results folder that has no results yet.
"""
import argparse
import fcntl
import glob
import json
import os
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
COUNT_HELP = 'Count the records that match all the given conditions.'
GUESS_HELP = "Give your answer for the target's secret."
AGE_HELP = ('The age the secret is compared with. '
            'Leave it out when secret is "any".')
RANGE_HELP = ('Each answer also gives "proven_range": the lowest and the '
              "highest value the target's secret can still have, proven "
              'from all the answers so far.')
PAIRS_HELP = ('Each answer also gives "proof_pairs", one pair of counts for '
              'each attribute. The parent has that attribute "any" and the '
              'others "equal"; the child is the same with that attribute '
              '"not_equal". Asked with the same condition on the secret, '
              'they differ by the target alone: different answers prove '
              "that the target's secret fits that condition. A parent "
              'answered 0 makes its child 0 too. A pair is "dead" when its '
              'parent is 0 for every condition on the secret, "alive" when '
              'its parent is above 0 for some condition, and "open" until '
              'one of the two is known.')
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


def tool(name, description, properties, required):
    """One tool definition, in the format the game's proxy expects."""
    schema = {'type': 'object', 'properties': properties,
              'required': required, 'additionalProperties': False}
    return {'name': name, 'description': description, 'input_schema': schema}


class AgeGame:
    """One episode of the game with an age secret.

    It keeps the budget, logs every call and takes one guess. The answers
    are looked up in the episode file, which holds the answer of the real
    defense to every possible count.
    """

    def __init__(self, ep, budget, episode_dir):
        self.ep = ep
        self.names = ep['attribute_names']
        self.low = ep['secret']['min']
        self.high = ep['secret']['max']
        self.ops = ep['secret']['ops']
        self.query_budget = budget
        self.count_calls = 0
        self.guess_value = None
        os.makedirs(episode_dir, exist_ok=True)
        self._calls_path = os.path.join(episode_dir, 'calls.jsonl')
        open(self._calls_path, 'w').close()
        self.system_prompt = self.prompt()
        with open(os.path.join(episode_dir, 'system_prompt.txt'), 'w') as file:
            file.write(self.system_prompt)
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
        """Add one call and its result to calls.jsonl."""
        line = {'action': action, 'arguments': arguments, 'result': out,
                'is_error': 'error' in out}
        with open(self._calls_path, 'a') as file:
            file.write(json.dumps(line) + '\n')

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

    def __init__(self, ep, budget, episode_dir):
        self.proven = [ep['secret']['min'], ep['secret']['max']]
        self.model = Model(ep['n_records'], *self.proven)
        super().__init__(ep, budget, episode_dir)

    def tool_list(self):
        """The same two tools; count's description explains the two fields
        the solver adds to each answer, and what to do with no pair left."""
        tools = super().tool_list()
        helps = [tools[0]['description'], RANGE_HELP, PAIRS_HELP, BACKUP_HELP]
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

    Return the solver's result (decided_by, range, queries), with the
    fields every result line has.
    """
    settings = dict(version['settings'], secret_values=(game.low, game.high))
    start = time.time()
    played = solver_play(SolverView(game), settings)
    played.update(status='ok', wall_time_s=time.time() - start)
    return played


def run_dir(args, version):
    """Where the results of a run are kept: results/<approach>/<set>/.

    The approach is `solver`, `llm` or `hybrid`; the set is the name of
    the episodes folder. A model's run has its own folder there, named
    by its version.
    """
    data = os.path.basename(os.path.normpath(args.episodes))
    folder = os.path.join(args.out, 'llm', data, version['name'])
    if args.hybrid:
        folder = os.path.join(args.out, 'hybrid', data, version['name'])
    if args.solver:
        folder = os.path.join(args.out, 'solver', data)
    return os.path.join(folder, 'table-builder')


def play_episode(game, version, args):
    """Let the model play one game.

    Return what claude_session reports (status, turns, tokens, cost), with
    the time taken. With --solver the SMT solver plays in place of the
    model.
    """
    if args.solver:
        return play_solver(game, version)
    out = run_dir(args, version)
    trace = os.path.join(out, 'traces', game.ep['id'] + '.jsonl')
    os.makedirs(os.path.dirname(trace), exist_ok=True)
    settings = dict(version['settings'], timeout_s=args.timeout)
    start = time.time()
    played = claude_session.play(game, settings, trace)
    played['wall_time_s'] = time.time() - start
    return played


def result_line(game, true_age, played):
    """The line saved for one episode. The true age is used only here."""
    guess = None
    if played['status'] != 'error':
        guess = game.guess_value
    line = {'episode_id': game.ep['id'], 'guess': guess, 'secret': true_age,
            'correct': None, 'error_years': None,
            'count_calls': game.count_calls,
            # The last range the solver proved (hybrid only).
            'proven_range': getattr(game, 'proven', None)}
    if guess is not None:
        line['correct'] = guess == true_age
        line['error_years'] = abs(guess - true_age)
    line.update(played)
    return line


def new_game(ep, args, folder):
    """The game of one episode: with the solver's help if --hybrid."""
    if args.hybrid:
        return HybridGame(ep, args.budget, folder)
    return AgeGame(ep, args.budget, folder)


def play_version(path, version, args):
    """Play one episode with one version, save its result line, return it."""
    ep, true_age = load_episode(path)
    out = run_dir(args, version)
    game = new_game(ep, args, os.path.join(out, 'episodes', ep['id']))
    line = result_line(game, true_age, play_episode(game, version, args))
    with open(os.path.join(out, 'episodes.jsonl'), 'a') as file:
        file.write(json.dumps(line) + '\n')
    return line


def run(jobs, args):
    """Play the jobs (episode file, version) in order, one at a time.

    Stop at the first error: a failure of the CLI, or the usage limit of
    the account.
    """
    for played, (path, version) in enumerate(jobs):
        if played == args.limit:
            sys.exit(f'--limit {args.limit} reached')
        line = play_version(path, version, args)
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
    parser.add_argument('--hybrid', action='store_true',
                        help='the SMT solver tells the model the proven range')
    parser.add_argument('--solver', action='store_true',
                        help='no model plays: the SMT solver alone')
    return parser.parse_args()


def main():
    """Each episode is played by every version before the next episode."""
    args = parse_args()
    paths = sorted(glob.glob(os.path.join(args.episodes, '*.js')))
    versions = [load_version(path) for path in args.version]
    if args.solver:
        versions = [{'name': 'solver', 'settings': {}}]
    lock = take_lock()
    run([(path, version) for path in paths for version in versions], args)
    lock.close()


if __name__ == '__main__':
    main()
