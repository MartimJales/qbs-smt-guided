from operator import eq, gt, le, ne

import z3

from encoding import cell_name, query_text, smt_text

# How each condition on the secret compares a value with x.
COMPARE = {'=': eq, '!=': ne, '<=': le, '>': gt}

# The target is the only record equal on every attribute.
TARGET = ('equal',) * 5
# The bit a condition asks for in a pattern's number; `any` asks for nothing.
BIT = {'equal': 1, 'not_equal': 0}


def patterns_of(attributes):
    """Bitmask of the 32 patterns the conditions on the attributes accept.

    Bit i of a pattern's number says if attribute i is equal to the
    target's.
    """
    mask = 0
    for pattern in range(32):
        bits = [pattern >> i & 1 for i in range(5)]
        if all(c == 'any' or BIT[c] == b for c, b in zip(attributes, bits)):
            mask |= 1 << pattern
    return mask


def values_of(secret, low, high):
    """The values of the secret a condition accepts.

    The conditions of the game: `any`, `= x`, `!= x`, `<= x`, `> x`.
    """
    values = range(low, high + 1)
    if secret == 'any':
        return values
    name, x = secret.split()
    return [value for value in values if COMPARE[name](value, int(x))]


def fits(example, constraints):
    """Does an example (a database z3 found) fit every constraint?"""
    return all(z3.is_true(example.eval(c, model_completion=True))
               for c in constraints)


class Model:
    """The z3 solver, its unknowns, the answers so far and the examples."""

    def __init__(self, n_records, low, high):
        """Create the unknowns and add what is known before any query.

        The secret is a number from low to high, and there are 32 cells
        for each of its values. No size is negative, B <= T, the cells add
        up to n_records, and the target is one record.
        """
        self.solver = z3.Solver()
        self.low = low
        self.high = high
        n_cells = 32 * (high - low + 1)
        self.cells = [z3.Int(cell_name(c, low)) for c in range(n_cells)]
        self.threshold = z3.Int('T')
        self.noise = z3.Int('B')
        self.answers = {}
        self.lines = []
        self.examples = []
        self.state('Nothing is negative.', self.noise >= 0,
                   *[size >= 0 for size in self.cells])
        self.state('The noise is never larger than the threshold.',
                   self.noise <= self.threshold)
        self.state(f'The {n_cells} cells are the whole database: {n_records}.',
                   z3.Sum(self.cells) == n_records)
        self.state('The target is one record, with one value of the secret.',
                   self.side('<=', high))

    def cells_of(self, query):
        """Bitmask of the cells a query counts (bit c is set: cell c counts).

        A cell's number is its pattern, plus 32 for each value of the
        secret above the lowest: with a binary secret, cells 0 to 31 have
        secret 0 and cells 32 to 63 have secret 1.
        """
        patterns = patterns_of(query[0])
        mask = 0
        for value in values_of(query[1], self.low, self.high):
            mask |= patterns << 32 * (value - self.low)
        return mask

    def cell_sum(self, mask):
        """The z3 sum of the sizes of the cells in a bitmask."""
        return z3.Sum([n for c, n in enumerate(self.cells) if mask >> c & 1])

    def side(self, operator, x):
        """The constraint: the target's secret is at most x, or above x.

        The target is the only record equal on every attribute, so the
        query "all equal, secret <= x" counts 1 record when it is true.
        """
        query = (TARGET, f'{operator} {x}')
        return self.cell_sum(self.cells_of(query)) == 1

    def state(self, comment, *constraints):
        """Add constraints to z3 and keep them as commented SMT-LIB lines.

        The examples that do not fit the new constraints are dropped.
        """
        self.solver.add(*constraints)
        self.examples = [e for e in self.examples if fits(e, constraints)]
        self.lines.append('; ' + comment)
        for constraint in constraints:
            self.lines.append(f'(assert {smt_text(constraint)})')

    def add(self, query, answer):
        """Add one answer as constraints on the sizes of the cells."""
        # The cells this query counts, and the sum of their sizes.
        count = self.cell_sum(self.cells_of(query))
        number = len(self.answers) + 1
        self.lines.append(f'\n; === Query {number}: {query_text(query)}')
        if answer == 0:
            self.state('Answer 0, suppressed: at most T records.',
                       count <= self.threshold)
        else:
            self.state(f'Answer {answer}: more than T records, within B.',
                       count > self.threshold, count >= answer - self.noise,
                       count <= answer + self.noise)
        self.add_differences(query, answer)
        # Keep the answer: later queries are compared with it.
        self.answers[query] = answer

    def add_differences(self, query, answer):
        """Different answers mean different records: one line per query.

        For every earlier query with another answer, at least one record
        is in the cells that only one of the two queries counts.
        """
        numbers = []
        differ = []
        for number, other in enumerate(self.answers, 1):
            if self.answers[other] != answer:
                cells = self.cells_of(query) ^ self.cells_of(other)
                numbers.append(str(number))
                differ.append(self.cell_sum(cells) >= 1)
        if differ:
            self.state('Different answer, so different records, from query '
                       + ', '.join(numbers), *differ)

    def possible(self, x, *fixed):
        """[can the secret be at most x?, can it be above x?], so far.

        One check per side of the cut x. `fixed` are extra constraints for
        these checks only: none (T and B free, for a proof) or T == t and
        B == b (for the sweep).
        """
        can_be = []
        for operator in ('<=', '>'):
            wanted = (self.side(operator, x),) + fixed
            can_be.append(self.can_fit(wanted))
        return can_be

    def proven_range(self):
        """[lowest, highest] value the secret can still have, so far.

        For when there is nothing more to ask. "At most x" is impossible
        below the lowest value and possible from it on; "above x" is
        possible below the highest value and impossible from it on. If
        the answers contradict each other, lowest comes out above highest.
        """
        return [self.first_cut('<=', True), self.first_cut('>', False)]

    def first_cut(self, operator, wanted):
        """The lowest x where "the secret is `operator` x" is `wanted`.

        `wanted` is True (possible) or False (impossible). A binary search
        over the cuts: about 7 checks for 74 values.
        """
        first, last = self.low, self.high
        while first < last:
            x = (first + last) // 2
            if self.can_fit((self.side(operator, x),)) == wanted:
                last = x
            else:
                first = x + 1
        return first

    def can_fit(self, wanted):
        """Can `wanted` be true together with the answers so far?

        An example is a database z3 found in an earlier check; the ones
        kept fit every answer. If one also fits `wanted`, the answer is
        yes and z3 is not run. Otherwise z3 checks, with `wanted` passed
        as assumptions: they hold for this check only and are never added
        to the solver, the same effect as push, assert, check-sat, pop.
        A new example is kept. Only z3 can answer no (unsat).
        """
        for example in self.examples:
            if fits(example, wanted):
                return True
        result = self.solver.check(*wanted)
        if result == z3.sat:
            self.examples.append(self.solver.model())
        return result != z3.unsat
