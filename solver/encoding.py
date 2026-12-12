SHORT = {'equal': 'E', 'not_equal': 'N', 'any': '*'}
HEADER = [
    '; T: the threshold. B: the noise bound.',
    '; n_<5 letters>_<s>: how many records are equal (E) or not equal (N)',
    ';   to the target on each of the 5 attributes, with secret s.',
]
VERDICT = [
    '',
    '; First check: can the secret be at most {x}? Second: above {x}?',
    ';   sat, unsat: it is at most {x}.   unsat, sat: it is above {x}.',
    ';   sat, sat: nothing is proven.   unsat, unsat: inconsistent.',
]


def cell_name(cell, low):
    """Name of a cell: n_ENNNE_1 is attributes 1 and 5 equal, secret 1.

    `low` is the lowest value of the secret: cells 0 to 31 have it.
    """
    letters = ''.join('NE'[cell >> i & 1] for i in range(5))
    return f'n_{letters}_{low + (cell >> 5)}'


def query_text(query):
    """A query in short form: E E N * * | <= 40."""
    return ' '.join(SHORT[c] for c in query[0]) + ' | ' + query[1]


def smt_text(constraint):
    """A z3 constraint as one line of SMT-LIB."""
    return ' '.join(constraint.sexpr().split())


def check_lines(model, x, fixed):
    """The two checks of the cut x; `fixed` are extra assertions."""
    lines = []
    for operator in ('<=', '>'):
        side = smt_text(model.side(operator, x))
        lines += ['(push)', f'(assert {side})']
        lines += fixed + ['(check-sat)', '(pop)']
    return lines


def save_encoding(model, result, path):
    """Write the model as a commented .smt2 file. Run it: z3 <path>

    The file has the assertions the model added, in order, then the two
    checks of one cut with T and B unknown: the middle of the proven
    range (0 for a binary secret). If the sweep chose a T and a B, the
    two checks are repeated with those values.
    """
    # The highest value has no cut above it, so the cut stays below it.
    x = min(sum(result['range']) // 2, model.high - 1)
    lines = HEADER + ['(declare-const T Int)', '(declare-const B Int)']
    lines += [f'(declare-const {cell} Int)' for cell in model.cells]
    lines += model.lines + [line.format(x=x) for line in VERDICT]
    lines += check_lines(model, x, [])
    if 'T' in result:
        fixed = [f"(assert (= T {result['T']}))"]
        fixed.append(f"(assert (= B {result['B']}))")
        lines += ['', '; The same two checks with the T and B of the sweep.']
        lines += check_lines(model, x, fixed)
    with open(path, 'w') as file:
        file.write('\n'.join(lines) + '\n')
