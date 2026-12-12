"""Episodes with every possible answer computed in advance.

The episodes are built by game/episodes.py (QuerySnout's own code). Every
possible `count` query is asked here, to the real defense, and the answers
are written to a .js file, so an episode is played with no server:
main.py reads the answers from the file.

Two kinds of secret (--secret):
- binary (default): QuerySnout's random 0/1 secret. Conditions on it: 1, 0, any. Written to episodes.js.
- age: the same records, with a random age (17 to 90, uniform) in place of the 0/1 secret.
  Conditions on it: any, = x, != x, <= x, > x. Written to episodes_age.js.

Usage, from qbs-baselines:
  .envs/llm/bin/python3 ../qbs-smt-guided/scripts/make_episodes.py
           [--secret binary] [--records 100]
           [--attributes 2 3 4 5] [--repetition 0] [--targets 0:5] [--test-sample 0] [--mechanism table-builder]
"""
import argparse
import contextlib
import io
import itertools
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# qbs-baselines is the folder next to qbs-smt-guided (this file
# is in qbs-smt-guided/scripts).
ROOT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'qbs-baselines')
sys.path.insert(0, os.path.join(ROOT, 'game'))
import episodes  # noqa: E402

COND = {'E': 1, 'N': -1, '*': 0}    # attribute: equal to the target's value, not equal, any
SECRET = {'1': 1, '0': -1, '*': 0}  # binary secret: 1, 0, any
AGE_MIN, AGE_MAX = 17, 90           # the range of ages in the Adult data
AGE_OPS = {'=': 1, '!=': -1, '<=': -3, '>': 2}  # operator codes of QuerySnout's QBS.query
TABLE_BUILDER = {'threshold': 4, 'noise': 2}    # fixed in QuerySnout's TableBuilder


def episode_id(ep, prefix=''):
    return (f'{prefix}k{len(ep["attribute_names"])}_n{ep["n_records"]}_r{ep["repetition"]}'
            f'_i{ep["target_index"]}_t{ep["test_sample"]}')


def build(ep):
    k = len(ep['attribute_names'])
    data, target = ep['dataset'], ep['target_values']
    # Cell of every record: E or N for each attribute, then its secret. Example: 'EN1'.
    cells = {}
    for row in data:
        cell = ''.join('E' if row[j] == target[j] else 'N' for j in range(k)) + str(int(row[-1]))
        cells[cell] = cells.get(cell, 0) + 1
    answers, true_counts = {}, {}
    for q in itertools.product('EN*', repeat=k):
        for s in '10*':
            key = ''.join(q) + s
            conditions = tuple([COND[c] for c in q] + [SECRET[s]])
            got = [int(ep['qbs'].structured_query([ep['idx']], [conditions])[0]) for _ in range(2)]
            assert got[0] == got[1], f'{key}: the same query got {got}, the answers cannot be stored'
            answers[key] = got[0]
            true_counts[key] = sum(n for cell, n in cells.items()
                                   if all(c in ('*', x) for c, x in zip(key, cell)))
    return {'id': episode_id(ep), 'attribute_names': ep['attribute_names'], 'target_values': ep['target_values'],
            'n_records': ep['n_records'], 'mechanism': ep['qbs_type'], 'answers': answers,
            # Shown by the page only after the guess.
            'truth': {'secret': ep['secret'], 'cells': cells, 'true_counts': true_counts}}


def build_age(ep):
    """The same records as build(), with a random age in place of the 0/1 secret, and a new defense on them."""
    k = len(ep['attribute_names'])
    target = ep['target_values']
    data = np.array(ep['dataset']).astype(int)
    # Uniform and independent of everything else, like QuerySnout's random 0/1 secret.
    rng = np.random.RandomState([ep['repetition'], ep['tar_user'], ep['test_sample']])
    data[:, -1] = rng.randint(AGE_MIN, AGE_MAX + 1, size=len(data))
    qbs = episodes.init_qbs(data, ep['qbs_type'], ep['qbs_threshold'], ep['qbs_noise_scale'], ep['qbs_epsilon'],
                            ep['qbs_seed'])
    ages = list(range(AGE_MIN, AGE_MAX + 1))
    # Conditions on the age, in the order the readers of the file expect:
    # any, then every (operator, x).
    secret_conds = [(0, AGE_MIN)] + [(code, x) for code in AGE_OPS.values() for x in ages]
    patterns = list(itertools.product('EN*', repeat=k))
    values = [tuple(target + [x]) for _ in patterns for _, x in secret_conds]
    conditions = [tuple([COND[c] for c in q] + [code]) for q in patterns for code, _ in secret_conds]
    answers = [int(a) for a in qbs.query(values, conditions)]
    assert answers == [int(a) for a in qbs.query(values, conditions)], 'the same queries got different answers'

    # Check every answer against the true count and the rules of table-builder.
    equal = data[:, :k] == np.array(target)
    in_pattern = np.array([[all(c == '*' or (c == 'E') == e for c, e in zip(q, row)) for row in equal]
                           for q in patterns])
    age = data[:, -1]
    in_age = np.array([np.ones(len(age), bool)] + [m for op in AGE_OPS for x in ages
                                                   for m in [{'=': age == x, '!=': age != x,
                                                              '<=': age <= x, '>': age > x}[op]]])
    true = (in_pattern.astype(int) @ in_age.astype(int).T).ravel()
    t, b = TABLE_BUILDER['threshold'], TABLE_BUILDER['noise']
    bad = [(i, int(n), a) for i, (n, a) in enumerate(zip(true, answers))
           if not ((n <= t and a == 0) or (n > t and abs(a - n) <= b))]
    assert not bad, f'{len(bad)} answers do not follow the rules, e.g. (query, true count, answer) {bad[:3]}'

    records = [[''.join('E' if e else 'N' for e in row), int(a)] for row, a in zip(equal, age)]
    return {'id': episode_id(ep, 'age_'), 'attribute_names': ep['attribute_names'], 'target_values': target,
            'n_records': ep['n_records'], 'mechanism': ep['qbs_type'],
            'secret': {'type': 'age', 'min': AGE_MIN, 'max': AGE_MAX, 'ops': list(AGE_OPS)},
            # answers[p * (1 + ops * ages) + s]: p = the attribute pattern read in base 3 (E, N, *),
            # s = 0 for any, else 1 + operator index * ages + (x - min).
            'answers': answers,
            # Shown by the page only after the guess: each record's pattern and age.
            'truth': {'secret': int(age[ep['idx']]), 'records': records}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--secret', default='binary', choices=['binary', 'age'])
    ap.add_argument('--records', type=int, default=100)
    ap.add_argument('--attributes', type=int, nargs='+', default=[2], help='one or more numbers of attributes')
    ap.add_argument('--repetition', type=int, default=0)
    ap.add_argument('--targets', default='0:5', help='A:B, target indices A..B-1')
    ap.add_argument('--test-sample', type=int, default=0)
    ap.add_argument('--mechanism', default='table-builder', choices=['table-builder'])
    ap.add_argument('--out', help='default: episodes.js or episodes_age.js, next to this file')
    a = ap.parse_args()
    out_path = a.out or os.path.join(HERE, 'episodes.js' if a.secret == 'binary' else 'episodes_age.js')

    lo, hi = (int(x) for x in a.targets.split(':'))
    out = []
    for k in a.attributes:  # the attributes are drawn again for each k, as QuerySnout does
        p = dict(episodes.QS_DEFAULTS, dataset_name='adults', qbs_type=a.mechanism, num_target_users=100,
                 num_attributes=k, num_test_samples=500, target_dataset_size=a.records)
        with contextlib.redirect_stdout(io.StringIO()):  # QuerySnout prints while loading
            rep = episodes.repetition(p, a.repetition)
        assert hi <= len(rep['tar_users']), f'only {len(rep["tar_users"])} unique targets for {rep["attribute_names"]}'
        for i in range(lo, hi):
            ep = episodes.episode(rep, i, a.test_sample)
            out.append(build(ep) if a.secret == 'binary' else build_age(ep))
            print(out[-1]['id'], ep['attribute_names'], 'target', ep['target_values'],
                  f'{len(out[-1]["answers"])} answers', flush=True)
    with open(out_path, 'w') as f:
        f.write('// Written by qbs-smt-guided/scripts/make_episodes.py. '
                'Do not edit.\n')
        # Each file adds its episodes to the list window.EPISODES.
        f.write('window.EPISODES = (window.EPISODES || []).concat('
                + json.dumps(out, indent=1 if a.secret == 'binary' else None, separators=(',', ':')
                             if a.secret == 'age' else None) + ');\n')


if __name__ == '__main__':
    main()
