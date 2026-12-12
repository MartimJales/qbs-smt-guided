from encoding import save_encoding
from model import Model
from queries import cut_plan, next_query

# The names a game with a binary secret gives to the two sides of its cut.
BINARY = {'<= 0': '0', '> 0': '1'}


def ask(view, query):
    """Send one count query to the game and return its answer."""
    conditions = dict(zip(view.attribute_names, query[0]))
    secret = BINARY.get(query[1], query[1])
    out, is_error = view.count(**conditions, secret=secret)
    assert not is_error, f'count refused {query}: {out}'
    return out['count']


def ask_until_proof(view, model, x, plan):
    """Ask the plan of the cut x query by query, checking after each answer.

    Stop as soon as one side of the cut is impossible, or when the budget
    or the queries are over. The first check comes before any query: the
    answers of earlier cuts may already decide this one.
    Return [can the secret be at most x?, can it be above x?].
    """
    can_be = model.possible(x)
    query = next_query(model, plan)
    while (can_be == [True, True] and query is not None
           and view.calls_left() > 0):
        model.add(query, ask(view, query))
        can_be = model.possible(x)
        query = next_query(model, plan)
    return can_be


def ask_queries(view, model, x, plan):
    """Ask the whole plan of the cut x if the budget allows, then check once.

    Return what ask_until_proof() returns.
    """
    query = next_query(model, plan)
    while query is not None and view.calls_left() > 0:
        model.add(query, ask(view, query))
        query = next_query(model, plan)
    return model.possible(x)


def find_range(view, model, ask_cut):
    """Cut the range of the secret until one value is left.

    Try the cuts of the range in the order of cut_plan(). `ask_cut`
    (ask_until_proof or ask_queries) says which sides of a cut are
    possible. With both possible the cut is stuck: try the next one. With
    one, cut the range to that side and start again on the new range.
    Return (decided_by, low, high): `proof` when one value is left,
    `unproven` when no cut is proven or the budget is over,
    `inconsistent` when no side of a cut is possible.
    """
    low, high = model.low, model.high
    while low < high:
        for x, plan in cut_plan(low, high):
            can_be = ask_cut(view, model, x, plan)
            if can_be != [True, True] or view.calls_left() == 0:
                break
        if can_be == [False, False]:
            return 'inconsistent', low, high
        if can_be == [True, True]:
            return 'unproven', low, high
        if can_be[0]:
            high = x
        else:
            low = x + 1
    return 'proof', low, high


def sweep_row(model, x, b, smallest):
    """For B = b, check every T that can fit: b <= T < smallest + b.

    `smallest` is the smallest answer above 0. Return (fits, t, secret):
    whether some T fits the answers, and the first T that proves a value
    with that value, x or x + 1 (None and x if no T does).
    """
    fits = False
    for t in range(b, smallest + b):
        fixed = (model.threshold == t, model.noise == b)
        can_be = model.possible(x, *fixed)
        if can_be[0] or can_be[1]:
            fits = True
        if can_be[0] != can_be[1]:
            return True, t, x + can_be.index(True)
    return fits, None, x


def sweep(model, x, max_noise):
    """Choose between the two values left, x and x + 1, by fixing B and T.

    Try B = 0, 1, 2, ... up to max_noise and stop at the first that fits.
    Return (result, secret): `sweep` with T and B if a T of that B proves
    a value, else `unproven` and x. With no answer above 0 there is no T
    to try, and the result is `unproven`.
    """
    positive = [a for a in model.answers.values() if a > 0]
    if not positive:
        return {'decided_by': 'unproven'}, x
    for b in range(max_noise + 1):
        fits, t, secret = sweep_row(model, x, b, min(positive))
        if t is not None:
            return {'decided_by': 'sweep', 'T': t, 'B': b}, secret
        if fits:
            return {'decided_by': 'unproven', 'B': b}, x
    return {'decided_by': 'unproven'}, x


def decide(view, model, settings):
    """Find the range of the secret, then sweep if two values are left.

    Return (result, secret): the result that is logged, with the proven
    range, and the value to guess: the middle of the range, or the value
    the sweep chose.
    """
    if settings.get('ask_all', False):
        decided_by, low, high = find_range(view, model, ask_queries)
    else:
        decided_by, low, high = find_range(view, model, ask_until_proof)
    result = {'decided_by': decided_by}
    secret = (low + high) // 2
    if decided_by == 'unproven' and low + 1 == high:
        result, secret = sweep(model, low, settings.get('max_noise', 10))
    result['range'] = [low, high]
    return result, secret


def play(view, settings):
    """Play one episode: the queries, the sweep if needed, the guess.

    Called by the game with `view` (count, guess, calls_left, n_records,
    attribute_names) and the version's settings. Return the result that
    is logged: decided_by, range, T and B if found, queries asked.
    Settings: `secret_values` (the lowest and highest value of the secret;
    default 0 and 1), `ask_all` (ask every query of a cut before checking;
    default: stop at the first proof), `encoding_file` (where to save the
    .smt2; default: not saved), `max_noise` (the largest B the sweep
    tries; default 10).
    """
    model = Model(view.n_records, *settings.get('secret_values', (0, 1)))
    result, secret = decide(view, model, settings)
    view.guess(secret=secret)
    result['queries'] = len(model.answers)
    if 'encoding_file' in settings:
        save_encoding(model, result, settings['encoding_file'])
    return result
