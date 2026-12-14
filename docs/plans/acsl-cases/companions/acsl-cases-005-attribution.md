# acsl-cases-005: checkpoint short-answer attribution

Each checkpoint short answer carries an authored `metadata.concepts` list on its heading cell: the book concepts (`acsl/curriculum/concepts.yaml`) the question actually tests.
The unit default (a unit's `introduces:`) does not fit checkpoints: they introduce nothing, and their `practices:` lists hold about 30 concepts each.
Every id is introduced by a unit before its checkpoint (`cases-check`'s taught-before check, coverage-map order).
Concepts are not check data, so no short answer's revision changes: earlier correct answers still count, now toward these concepts.

**Counts.** 31 short answers: checkpoint 01 7, checkpoints 02–04 8 each. The four program questions keep their scan or authored attribution (checkpoint 01 `q8`: `base-conversion`, `complete-search`).

## checkpoint-01-contest-1-practice

| Question | Concepts | Reason |
|---|---|---|
| 1 | `base-conversion` | converts base 16 to base 8 |
| 2 | `base-conversion` | multiplies in base 16 |
| 3 | `recursion` | evaluates a recursive function |
| 4 | `recursion` | evaluates a two-call recursive function |
| 5 | `code-tracing`, `input-parse`, `str-split` | traces Python that reads input().split() and int() |
| 6 | `code-tracing`, `acsl-pseudocode` | traces ACSL pseudocode branches |
| 7 | `code-tracing`, `acsl-pseudocode`, `grid-2d` | traces ACSL pseudocode over a 2D array |

## checkpoint-02-contest-2-practice

| Question | Concepts | Reason |
|---|---|---|
| 1 | `postfix-eval` | converts infix to postfix |
| 2 | `postfix-eval` | evaluates a prefix expression |
| 3 | `bitwise-ops` | evaluates a bit-string expression |
| 4 | `bitwise-ops` | solves a bit-string equation |
| 5 | `code-tracing` | traces Python nested loops |
| 6 | `code-tracing`, `acsl-pseudocode` | traces an ACSL pseudocode loop |
| 7 | `lisp-eval` | evaluates LISP with SETQ and DEFUN |
| 8 | `lisp-eval` | evaluates LISP list functions |

## checkpoint-03-contest-3-practice

| Question | Concepts | Reason |
|---|---|---|
| 1 | `boolean-algebra` | simplifies a Boolean expression |
| 2 | `boolean-algebra` | solves a Boolean expression |
| 3 | `acsl-data-structures` | runs queue operations |
| 4 | `acsl-data-structures` | builds a BST and finds its internal path length |
| 5 | `code-tracing` | traces Python list code |
| 6 | `code-tracing`, `acsl-pseudocode`, `grid-2d` | traces ACSL pseudocode over a 2D array |
| 7 | `fsa-regex` | runs an FSA |
| 8 | `fsa-regex` | compares regular expressions |

## checkpoint-04-contest-4-practice

| Question | Concepts | Reason |
|---|---|---|
| 1 | `acsl-graph-theory` | counts the cycles of a directed graph |
| 2 | `acsl-graph-theory` | counts paths with the adjacency matrix |
| 3 | `logic-gates` | solves a gate circuit |
| 4 | `logic-gates`, `boolean-algebra` | writes a circuit's expression and simplifies it as a sum of products; unit 13's circuit-simplification items carry `logic-gates` alone, but this question asks for the SOP simplification explicitly, which is `boolean-algebra`'s skill (content review 1) |
| 5 | `code-tracing`, `acsl-pseudocode` | traces ACSL pseudocode substrings |
| 6 | `code-tracing` | traces Python string code |
| 7 | `acsl-assembly` | traces ACSL assembly |
| 8 | `acsl-assembly` | traces an ACSL assembly loop with READ |
