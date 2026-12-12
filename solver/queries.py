import itertools


def make_family(equal, secret):
    """One parent query and its children.

    Parent: the attributes in `equal` are `equal`, the others `any`.
    Children: the parent with one `any` attribute changed to `not_equal`,
    one child per such attribute.
    A parent is always asked; its children are asked only if the parent's
    answer is above 0 (next_query).

    Example: make_family((1, 2, 3), '> 40') gives
        parent    any, equal, equal, equal, any       | secret > 40
        children  not_equal, equal, equal, equal, any | secret > 40
                  any, equal, equal, equal, not_equal | secret > 40
    """
    parent = ['any'] * 5
    for i in equal:
        parent[i] = 'equal'
    children = []
    for i in range(5):
        if parent[i] == 'any':
            child = list(parent)
            child[i] = 'not_equal'
            children.append((tuple(child), secret))
    return (tuple(parent), secret), children


def pair_state(model, parent):
    """`dead`, `alive` or `open` for the parent of one proof pair.

    `dead`: the parent is inside a group answered 0, so it is 0 for every
    condition on the secret. `alive`: a group inside the parent (the
    parent with a condition on the secret, or its child) was answered
    above 0. `open`: not known yet.
    """
    cells = model.cells_of(parent)
    state = 'open'
    for query, answer in model.answers.items():
        asked = model.cells_of(query)
        if answer == 0 and asked & cells == cells:
            return 'dead'
        if answer > 0 and asked & cells == asked:
            state = 'alive'
    return state


def pair_states(model):
    """The state of the five proof pairs, in the order of the attributes.

    The parent of pair i has attribute i `any` and the four others
    `equal`; its child has attribute i `not_equal`. Asked with the same
    condition on the secret they differ by the target alone, so they are
    the only queries that prove a side of a cut.
    """
    states = []
    for i in range(5):
        equal = [j for j in range(5) if j != i]
        parent = make_family(equal, 'any')[0]
        states.append(pair_state(model, parent))
    return states


def query_plan(x, sizes):
    """The list of families (parent, children) for the cut x.

    A cut splits the values of the secret in two sides: above x (`> x`)
    and at most x (`<= x`). A binary secret has one cut, 0: `> 0` is
    secret 1 and `<= 0` is secret 0.
    `sizes` says how many attributes are `equal` in the parents, in order.
    For each set of attributes, the side above x and then the other. With
    every size, (4, 3, 2, 1, 0), no query appears twice: 62 parents and
    160 children.

    Example for x = 0, with E = equal, N = not_equal, * = any:
        1st family   parent E E E E * | > 0    child E E E E N | > 0
        2nd family   parent E E E E * | <= 0   child E E E E N | <= 0
        3rd family   parent E E E * E | > 0    child E E E N E | > 0
        ...
        last family  parent * * * * * | <= 0   children N * * * * | <= 0,
                     * N * * * | <= 0, and so on: 5 children
    """
    plan = []
    for size in sizes:
        for equal in itertools.combinations(range(5), size):
            for secret in (f'> {x}', f'<= {x}'):
                plan.append(make_family(equal, secret))
    return plan


def cut_plan(low, high):
    """The cuts to try for a secret from low to high, each with its plan.

    First every cut with its most specific queries only (4 attributes
    `equal`): the middle of the range, then the middles of its two
    halves, of its four quarters, and so on. A cut these queries do not
    prove is left for the next one. Last, the middle again with every
    query. A binary secret has one cut, 0.

    Example for 17 to 90: 53, 35, 72, 26, 44, 63, 81, ... and 53 again.
    Return a list of (x, plan of the cut x).
    """
    plans = []
    ranges = [(low, high)]
    # `ranges` grows while it is walked: the halves, then the quarters...
    for first, last in ranges:
        if first < last:
            x = (first + last) // 2
            plans.append((x, query_plan(x, (4,))))
            ranges += [(first, x), (x + 1, last)]
    x = (low + high) // 2
    plans.append((x, query_plan(x, (4, 3, 2, 1, 0))))
    return plans


def next_query(model, plan):
    """The next query to ask: the first of the plan with no answer yet.

    A parent is always asked. Its children are asked only if it got an
    answer above 0: a part of a suppressed group is suppressed too.
    The answers kept in the model say where we are in the plan, so each
    answer must be added to the model before the next call. Return None
    when the plan is over.
    """
    for parent, children in plan:
        if parent not in model.answers:
            return parent
        if model.answers[parent] > 0:
            for child in children:
                if child not in model.answers:
                    return child
    return None
