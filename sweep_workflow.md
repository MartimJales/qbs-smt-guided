# Sweep solver: main workflow

Against `table-builder`: the same records always get the same answer, so there is no probe. The threshold T and the noise bound B are still unknown to the solver.

The secret is a number in a range: 0 to 1 for a binary secret, 17 to 90 for an age. The solver cuts the range until one value is left.

```mermaid
flowchart TD
    A["play()<br>new Model: facts known before any query<br>range = every value of the secret"] --> C["find_range()<br>cut_plan(): the cuts of the range, in order"]
    C --> X["next cut x of the list,<br>with its plan of parents and children"]
    X --> E{"Model.possible(x)<br>can the secret be at most x?<br>can it be above x?<br>with T and B unknown"}
    E -->|only one side| R["cut the range to that side<br>proven"]
    R --> O{"one value left?"}
    O -->|yes| P["guess it<br>proof"]
    O -->|no| C
    E -->|no side| Z["guess the middle of the range<br>inconsistent"]
    E -->|both sides| G{"calls left?"}
    G -->|yes| Q{"queries left for this cut?"}
    Q -->|yes| N["next_query()<br>a parent, or a child of a parent<br>that answered above 0"]
    N --> K["ask()<br>send the query to the game"]
    K --> D["Model.add()<br>the answer becomes constraints"]
    D --> E
    Q -->|no: the cut is stuck| L{"another cut in the list?"}
    L -->|yes| X
    L -->|no| V{"two values left?"}
    G -->|no| V
    V -->|yes| S["sweep()<br>B = 0, 1, 2 ...<br>sweep_row(): every T that can fit"]
    S --> H{"first B that fits:<br>does some T prove a value?"}
    H -->|yes| W["guess it<br>sweep"]
    H -->|no| U["guess the middle of the range<br>unproven"]
    V -->|no| U
```

The loop on one cut, from `Model.possible(x)` to `Model.add()`, is `ask_until_proof()`.

## The hybrid: an LLM asks, the solver proves

`main.py --hybrid` (class `HybridGame`). The LLM chooses every query. The solver asks nothing: it takes each answer and tells the LLM the range of ages proven so far, and the state of the five proof pairs (`pair_states()`): the parents with 4 attributes `equal`, each with its child. A pair is `dead` when its parent is inside a group answered 0, `alive` when a group inside its parent was answered above 0, `open` until then. The description of `count` also tells the LLM what to do when every pair is dead: no proof is possible, so it compares two big groups that differ by a hidden group holding the target, for evidence.

```mermaid
flowchart TD
    A["main.py --hybrid<br>HybridGame: new Model<br>proven range = 17 to 90"] --> B["the LLM gets the prompt<br>and two tools: count and guess"]
    B --> C{"the LLM calls"}
    C -->|count| D["the stored answer of the defense"]
    D --> E["Model.add()<br>the answer becomes constraints"]
    E --> F["Model.proven_range()<br>lowest and highest age still possible"]
    F --> G["the LLM receives<br>count, calls_left, proven_range, proof_pairs"]
    G --> C
    C -->|guess| H{"inside the proven range?"}
    H -->|no| I["refused, with the range"]
    I --> C
    H -->|yes| J["accepted: the episode ends<br>the true age is read only now"]
```

After 100 counts the game refuses more counts and the LLM must guess.

## The cuts

A cut x splits the range in two sides: at most x (`<= x`) and above x (`> x`). A binary secret has one cut, 0: `<= 0` is secret 0 and `> 0` is secret 1.

`cut_plan()` lists the cuts to try for a range:

- First every cut with its most specific queries only (parents with 4 attributes `equal`): the middle of the range, then the middles of its two halves, of its four quarters, and so on. For 17 to 90: 53, 35, 72, 26, 44, 63, 81, ...
- A cut these queries do not prove is stuck, and the next one is tried.
- Last, the middle again with every query.

When a cut is proven, the range is cut to the proven side and the list starts again on the new range.

## The queries of a cut: parents and children

`query_plan()` lists families. A family is one parent and its children: the parent with one `any` changed to `not_equal`.

```
parent:    any, E, E, E, any | > 40
children:  N,   E, E, E, any | > 40
           any, E, E, E, N   | > 40
```

- The parent is always asked. Its children are asked only if it answered above 0.
- For each set of attributes, the side above x and then the side at most x.
- With 4 attributes `equal`: 10 parents, one child each. With every size (4, 3, 2, 1, 0): 62 parents and 160 children, 222 queries, none twice. The budget is 100.
