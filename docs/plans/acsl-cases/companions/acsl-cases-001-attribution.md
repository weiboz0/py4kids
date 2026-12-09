# acsl-cases-001 — short-answer concept attribution (Phase A.4)

Companion to `docs/plans/acsl-cases/acsl-cases-001-flags-mechanism-units-00-03.md`, for the content gate.

**The rule.**
A unit short answer (`check-answer`) whose detected concepts are empty is attributed, at export, to its unit's `concepts.introduces`.
A unit that introduces none takes the book-owned concepts of its `practices:` (the ids in `acsl/curriculum/concepts.yaml`): units 06 and 14 give `code-tracing` and `acsl-pseudocode`, and unit 10 adds `grid-2d`.
Where that default is wrong, the item's heading cell carries `metadata.concepts`, which `tools/export/items.py` (`_attribute_concepts`) takes as is and `item_concept_findings` checks against this book's registry.
Checkpoint short answers are out of scope (`acsl-cases-005`).

**Counts.** 256 unit short answers: 202 take the default and 54 carry an override (unit-00 4, unit-03 14, unit-06 5, unit-09 13, unit-10 13, unit-14 5).
Every short answer measured today has no detected concepts, so the default applies to all 202 others.
`tests/test_acsl_short_answer_concepts.py` pins the 54 overrides, checks the exporter honours them, and checks that `acsl-pseudocode` goes exactly to the short answers that show an ACSL pseudocode program.

**How the overrides were chosen.**
- **unit-00** introduces `input-parse`, `str-split`, `tuple` and `complete-search`.
  Each short answer keeps only the concepts its traced program uses.
  *Count the Tens* uses all four (it splits and parses a line, tries every pair, and keeps a tuple), so it takes the default.
- **unit-03** introduces `code-tracing`, `grid-2d` and `acsl-pseudocode`.
  A trace with no 2D array drops `grid-2d`.
  A short answer gets `acsl-pseudocode` only when the student must read ACSL pseudocode; a Python-only trace takes `code-tracing` (plus `grid-2d` for a 2D grid). This reverses the first table's choice (content review, [codex] MUST 4).
- **unit-09** introduces `acsl-data-structures` and `tree-traversal`.
  Only the three items that ask for a traversal (11, 12, 20) keep `tree-traversal`.
- **unit-10** introduces nothing, so its default is `code-tracing`, `acsl-pseudocode` and `grid-2d`.
  A trace of a one-dimensional array drops `grid-2d`.
- **Units with one introduced concept** (01, 02, 04, 05, 07, 08, 11, 12, 13, 15) take it by default: every short answer there is a question on that concept.
  unit-04's conversions (infix, prefix and postfix) fall under `postfix-eval`, its only concept for the notation family.
- **Units 06 and 14** introduce nothing, so their default is `code-tracing` and `acsl-pseudocode`. It fits each ACSL pseudocode trace; each Python-only trace (unit-06 2, 5, 9, 13, 15; unit-14 2, 5, 9, 12, 15) carries an override, `code-tracing` alone.
- **unit-10**'s Python-only traces likewise drop `acsl-pseudocode` (2, 5, 9; 12 and 15 keep `grid-2d`).

**A departure from the plan text.**
The plan names "Quotient and Remainder", "Glue or Add?", "Trace the Sentinel Loop" and "Count the Tens" as fitting none of unit-00's concepts (`concepts: []`).
Their statements contradict that: all four read their input with unit-00's Lesson 2 patterns, and *Count the Tens* is the every-pair complete search of Lesson 3.
They are attributed by what each traced program uses (table below), for the content gate to confirm or reverse.

| Unit | # | Title | Concepts | Source | Reason for the override |
|---|---|---|---|---|---|
| 00 | 1 | Quotient and Remainder | `input-parse`, `str-split` | override | It traces `input().split()` and `int()` on `17 5`: splitting and parsing, with no tuple and no search. |
| 00 | 3 | Glue or Add? | `input-parse`, `str-split` | override | It contrasts the joined string pieces with the parsed integers: splitting and parsing, with no tuple and no search. |
| 00 | 6 | Trace the Sentinel Loop | `input-parse` | override | It reads one integer per line until 0 (Lesson 2's *Reading until 0*): parsing only, with no split, tuple or search. |
| 00 | 9 | Tuple Trouble | `input-parse`, `str-split`, `tuple` | override | It parses a split line, then swaps with tuple assignment: no complete search. |
| 00 | 12 | Count the Tens | `input-parse`, `str-split`, `tuple`, `complete-search` | default |  |
| 01 | 1 | Binary to Decimal | `base-conversion` | default |  |
| 01 | 2 | Octal to Decimal | `base-conversion` | default |  |
| 01 | 3 | Binary to Octal | `base-conversion` | default |  |
| 01 | 4 | Binary to Hex | `base-conversion` | default |  |
| 01 | 5 | Binary Addition | `base-conversion` | default |  |
| 01 | 6 | Octal Subtraction | `base-conversion` | default |  |
| 01 | 7 | Which Is Largest? | `base-conversion` | default |  |
| 01 | 8 | How Much Green? | `base-conversion` | default |  |
| 01 | 9 | Count the Ones | `base-conversion` | default |  |
| 01 | 10 | Octal to Hex | `base-conversion` | default |  |
| 01 | 11 | Into Base 7 | `base-conversion` | default |  |
| 01 | 12 | Hex Subtraction | `base-conversion` | default |  |
| 01 | 13 | Times a Digit | `base-conversion` | default |  |
| 01 | 14 | The Inverse Colour | `base-conversion` | default |  |
| 01 | 18 | Octal Fraction | `base-conversion` | default |  |
| 01 | 19 | Hex Fraction | `base-conversion` | default |  |
| 01 | 20 | A Fraction in Binary (stretch) | `base-conversion` | default |  |
| 01 | 21 | The Mystery Base (stretch) | `base-conversion` | default |  |
| 02 | 1 | Step Down by Two | `recursion` | default |  |
| 02 | 2 | Odd, Even and Threes | `recursion` | default |  |
| 02 | 3 | Two Travellers | `recursion` | default |  |
| 02 | 4 | Branching Out | `recursion` | default |  |
| 02 | 6 | Divide by Three | `recursion` | default |  |
| 02 | 7 | Trace the Python Function | `recursion` | default |  |
| 02 | 10 | Back and Forth | `recursion` | default |  |
| 02 | 12 | Around Zero | `recursion` | default |  |
| 02 | 13 | Counting the Calls | `recursion` | default |  |
| 02 | 15 | Three Ways Down (stretch) | `recursion` | default |  |
| 03 | 1 | First True Branch | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 03 | 2 | Nested Decisions | `code-tracing`, `acsl-pseudocode` | override | It traces code with no array, so `grid-2d` does not apply. |
| 03 | 3 | Shuffled Digits | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 03 | 4 | Quotient and Leftover | `code-tracing`, `acsl-pseudocode` | override | It traces code with no array, so `grid-2d` does not apply. |
| 03 | 5 | Counting the True Tests | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 03 | 7 | One IF After Another | `code-tracing`, `acsl-pseudocode` | override | It traces code with no array, so `grid-2d` does not apply. |
| 03 | 8 | Stepping Down | `code-tracing`, `acsl-pseudocode` | override | It traces code with no array, so `grid-2d` does not apply. |
| 03 | 9 | Digit Sums Until One Digit | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 03 | 10 | Round Down, Even Below Zero | `code-tracing`, `acsl-pseudocode` | override | It traces code with no array, so `grid-2d` does not apply. |
| 03 | 11 | One Pass of Swaps | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 03 | 12 | Checkerboard Total | `code-tracing`, `grid-2d` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4); it walks a 2D grid. |
| 03 | 13 | Filling a Grid | `code-tracing`, `grid-2d`, `acsl-pseudocode` | default |  |
| 03 | 14 | Slices and Swaps | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 03 | 15 | Backwards and Pieces | `code-tracing`, `acsl-pseudocode` | override | It traces code with no array, so `grid-2d` does not apply. |
| 03 | 17 | Perfect Squares Only (stretch) | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 03 | 18 | A Walk on the Grid (stretch) | `code-tracing`, `grid-2d`, `acsl-pseudocode` | default |  |
| 04 | 1 | Evaluate Postfix | `postfix-eval` | default |  |
| 04 | 2 | Evaluate Prefix | `postfix-eval` | default |  |
| 04 | 3 | Infix to Postfix | `postfix-eval` | default |  |
| 04 | 4 | Infix to Prefix | `postfix-eval` | default |  |
| 04 | 5 | A Power in Postfix | `postfix-eval` | default |  |
| 04 | 6 | Prefix to Postfix | `postfix-eval` | default |  |
| 04 | 7 | Postfix to Prefix | `postfix-eval` | default |  |
| 04 | 8 | Prefix With a Power | `postfix-eval` | default |  |
| 04 | 9 | Left to Right | `postfix-eval` | default |  |
| 04 | 10 | Bigger Numbers | `postfix-eval` | default |  |
| 04 | 11 | A Power of a Sum | `postfix-eval` | default |  |
| 04 | 12 | Letters to Prefix | `postfix-eval` | default |  |
| 04 | 13 | Letters to Postfix | `postfix-eval` | default |  |
| 04 | 14 | Postfix to Prefix Directly | `postfix-eval` | default |  |
| 04 | 15 | Prefix to Postfix Directly | `postfix-eval` | default |  |
| 04 | 18 | A Non-Whole Answer | `postfix-eval` | default |  |
| 04 | 19 | A Long Postfix | `postfix-eval` | default |  |
| 04 | 20 | A Long Conversion | `postfix-eval` | default |  |
| 04 | 22 | Letters With Values (stretch) | `postfix-eval` | default |  |
| 05 | 1 | Flip Every Bit | `bitwise-ops` | default |  |
| 05 | 2 | Both Must Be On | `bitwise-ops` | default |  |
| 05 | 3 | Exclusive Or | `bitwise-ops` | default |  |
| 05 | 4 | Different Lengths | `bitwise-ops` | default |  |
| 05 | 5 | Slide Right | `bitwise-ops` | default |  |
| 05 | 6 | Round and Round | `bitwise-ops` | default |  |
| 05 | 7 | Which Goes First? | `bitwise-ops` | default |  |
| 05 | 8 | Right to Left | `bitwise-ops` | default |  |
| 05 | 9 | Lost Off the Edge | `bitwise-ops` | default |  |
| 05 | 10 | One Pattern | `bitwise-ops` | default |  |
| 05 | 11 | How Many Switches? | `bitwise-ops` | default |  |
| 05 | 12 | Undo the XOR | `bitwise-ops` | default |  |
| 05 | 15 | Symbols Only | `bitwise-ops` | default |  |
| 05 | 16 | Parentheses First | `bitwise-ops` | default |  |
| 05 | 17 | Two Moves Back | `bitwise-ops` | default |  |
| 05 | 18 | Spin and Mask | `bitwise-ops` | default |  |
| 05 | 20 | Two Copies of x (stretch) | `bitwise-ops` | default |  |
| 06 | 1 | Up in Threes | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 2 | Range Stops Early | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 06 | 3 | Counting Down | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 4 | Zero Passes or More? | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 5 | Digits Backwards | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 06 | 6 | The Best Remainder | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 8 | Distance From the Line | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 9 | Floor Division Below Zero | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 06 | 10 | Halving Past Zero | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 12 | Pairs That Add to Threes | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 13 | Stepping Down Inside | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 06 | 14 | Powers of Three | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 15 | Biggest Jump | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 06 | 16 | Doubling and Shrinking | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 18 | Divisors Counted Down (stretch) | `code-tracing`, `acsl-pseudocode` | default |  |
| 06 | 19 | Odd Digit Sums (stretch) | `code-tracing`, `acsl-pseudocode` | default |  |
| 07 | 1 | Arithmetic Warm-Up | `lisp-eval` | default |  |
| 07 | 2 | Symbols and Decimals | `lisp-eval` | default |  |
| 07 | 3 | Powers and Negatives | `lisp-eval` | default |  |
| 07 | 5 | Equal or Not? | `lisp-eval` | default |  |
| 07 | 6 | Is It Positive? | `lisp-eval` | default |  |
| 07 | 7 | Is It Negative? | `lisp-eval` | default |  |
| 07 | 8 | Moon and Stars | `lisp-eval` | default |  |
| 07 | 9 | One Left Over | `lisp-eval` | default |  |
| 07 | 10 | The Third Item | `lisp-eval` | default |  |
| 07 | 11 | Atom or List? | `lisp-eval` | default |  |
| 07 | 12 | Build, Then Turn Around | `lisp-eval` | default |  |
| 07 | 15 | Stored, Then Worked Out | `lisp-eval` | default |  |
| 07 | 16 | A Function Calls a Function | `lisp-eval` | default |  |
| 07 | 17 | Resolved Twice | `lisp-eval` | default |  |
| 07 | 18 | Rotate Twice | `lisp-eval` | default |  |
| 07 | 19 | Four Shortcuts | `lisp-eval` | default |  |
| 07 | 21 | Sum of Squares, Halved (stretch) | `lisp-eval` | default |  |
| 08 | 1 | True or False? | `boolean-algebra` | default |  |
| 08 | 2 | Build the Truth Table | `boolean-algebra` | default |  |
| 08 | 3 | Simplify | `boolean-algebra` | default |  |
| 08 | 4 | Count the Pairs | `boolean-algebra` | default |  |
| 08 | 5 | Which Are Equivalent? | `boolean-algebra` | default |  |
| 08 | 6 | Simplify Again | `boolean-algebra` | default |  |
| 08 | 7 | Pairs That Fail | `boolean-algebra` | default |  |
| 08 | 8 | Spot the Tautology | `boolean-algebra` | default |  |
| 08 | 9 | De Morgan at Work | `boolean-algebra` | default |  |
| 08 | 10 | A Real Paper | `boolean-algebra` | default |  |
| 08 | 11 | Three Variables, One Column | `boolean-algebra` | default |  |
| 08 | 12 | Shrink It | `boolean-algebra` | default |  |
| 08 | 13 | Two Bars | `boolean-algebra` | default |  |
| 08 | 14 | Every Triple | `boolean-algebra` | default |  |
| 08 | 15 | Exclusive or Not | `boolean-algebra` | default |  |
| 08 | 16 | Count the Triples | `boolean-algebra` | default |  |
| 08 | 17 | Translate, Then Solve | `boolean-algebra` | default |  |
| 08 | 20 | NOTs Inside NOTs | `boolean-algebra` | default |  |
| 08 | 21 | Sixteen Rows | `boolean-algebra` | default |  |
| 08 | 22 | Unpack the XNOR | `boolean-algebra` | default |  |
| 08 | 23 | Triples That Fail | `boolean-algebra` | default |  |
| 08 | 24 | A Flipped XOR | `boolean-algebra` | default |  |
| 08 | 26 | The Long Simplification (stretch) | `boolean-algebra` | default |  |
| 09 | 1 | Off the Top | `acsl-data-structures` | override | Stack or queue operations: no tree traversal. |
| 09 | 2 | Wait Your Turn | `acsl-data-structures` | override | Stack or queue operations: no tree traversal. |
| 09 | 3 | Nobody Left | `acsl-data-structures` | override | Stack or queue operations: no tree traversal. |
| 09 | 4 | The Library Tree | `acsl-data-structures` | override | It builds a binary search tree and measures it (depth, leaves or path length): no traversal. |
| 09 | 5 | Counting Leaves | `acsl-data-structures` | override | It builds a binary search tree and measures it (depth, leaves or path length): no traversal. |
| 09 | 6 | Three of a Kind | `acsl-data-structures` | override | It builds a binary search tree and measures it (depth, leaves or path length): no traversal. |
| 09 | 9 | Popped and Pushed | `acsl-data-structures` | override | Stack or queue operations: no tree traversal. |
| 09 | 10 | A Queue of Sums | `acsl-data-structures` | override | Stack or queue operations: no tree traversal. |
| 09 | 11 | Root First | `acsl-data-structures`, `tree-traversal` | default |  |
| 09 | 12 | Root Last | `acsl-data-structures`, `tree-traversal` | default |  |
| 09 | 13 | Outside the Tree | `acsl-data-structures` | override | It builds a binary search tree and measures it (depth, leaves or path length): no traversal. |
| 09 | 14 | The Bottom Row | `acsl-data-structures` | override | Heap insertions and removals: no tree traversal. |
| 09 | 15 | Where Did 15 Go? | `acsl-data-structures` | override | Heap insertions and removals: no tree traversal. |
| 09 | 18 | Pull Out the R | `acsl-data-structures` | override | It builds a binary search tree and measures it (depth, leaves or path length): no traversal. |
| 09 | 19 | Next in Line | `acsl-data-structures` | override | Heap insertions and removals: no tree traversal. |
| 09 | 20 | A New Branch (stretch) | `acsl-data-structures`, `tree-traversal` | default |  |
| 10 | 1 | Squares Minus Threes | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 10 | 2 | Bigger Than Its Position | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4); a one-dimensional array, so no `grid-2d`. |
| 10 | 3 | Mirror Differences | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 10 | 4 | Highest and Lowest From Zero | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 10 | 5 | One Pass of Swaps | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4); a one-dimensional array, so no `grid-2d`. |
| 10 | 6 | Round the Circle | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 10 | 7 | Shifting the Wrong Way | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 10 | 9 | Tally of Values | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4); a one-dimensional array, so no `grid-2d`. |
| 10 | 10 | Running Totals in Place | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 10 | 11 | Reverse, Then Weigh | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 10 | 12 | The Heaviest Row | `code-tracing`, `grid-2d` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4); it walks a 2D grid. |
| 10 | 13 | Both Diagonals | `code-tracing`, `acsl-pseudocode`, `grid-2d` | default |  |
| 10 | 15 | Mirror Across the Diagonal | `code-tracing`, `grid-2d` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4); it walks a 2D grid. |
| 10 | 16 | Equal Neighbours | `code-tracing`, `acsl-pseudocode`, `grid-2d` | default |  |
| 10 | 18 | Marking Multiples (stretch) | `code-tracing`, `acsl-pseudocode` | override | It traces a one-dimensional array, not a 2D grid, so `grid-2d` does not apply. |
| 10 | 19 | The Snake Grid (stretch) | `code-tracing`, `acsl-pseudocode`, `grid-2d` | default |  |
| 11 | 1 | Ending Right | `fsa-regex` | default |  |
| 11 | 2 | Where Does It Stop? | `fsa-regex` | default |  |
| 11 | 3 | Missing Moves | `fsa-regex` | default |  |
| 11 | 5 | Name That Language | `fsa-regex` | default |  |
| 11 | 6 | Star First | `fsa-regex` | default |  |
| 11 | 7 | Union Last | `fsa-regex` | default |  |
| 11 | 8 | Any Mixture | `fsa-regex` | default |  |
| 11 | 9 | Zero or More | `fsa-regex` | default |  |
| 11 | 10 | Capitals, Then Small | `fsa-regex` | default |  |
| 11 | 11 | Any Middle Letter | `fsa-regex` | default |  |
| 11 | 13 | Counting Accepted Strings | `fsa-regex` | default |  |
| 11 | 14 | Pick Every Description | `fsa-regex` | default |  |
| 11 | 15 | True or False Identities | `fsa-regex` | default |  |
| 11 | 16 | Groups and Classes | `fsa-regex` | default |  |
| 11 | 18 | Hidden Pattern (stretch) | `fsa-regex` | default |  |
| 12 | 1 | Three Steps from A | `acsl-graph-theory` | default |  |
| 12 | 2 | Round and Round | `acsl-graph-theory` | default |  |
| 12 | 3 | The Busiest Corner | `acsl-graph-theory` | default |  |
| 12 | 4 | One Stroke | `acsl-graph-theory` | default |  |
| 12 | 5 | Everybody Shakes Hands | `acsl-graph-theory` | default |  |
| 12 | 6 | All Roads to E | `acsl-graph-theory` | default |  |
| 12 | 7 | Two Steps Anywhere | `acsl-graph-theory` | default |  |
| 12 | 8 | Loops Through C | `acsl-graph-theory` | default |  |
| 12 | 9 | Two Triangles | `acsl-graph-theory` | default |  |
| 12 | 10 | One-Way Loops | `acsl-graph-theory` | default |  |
| 12 | 11 | Counted Once | `acsl-graph-theory` | default |  |
| 12 | 12 | Two Hops | `acsl-graph-theory` | default |  |
| 12 | 13 | Read the Matrix | `acsl-graph-theory` | default |  |
| 12 | 14 | Out and Back Again | `acsl-graph-theory` | default |  |
| 12 | 15 | Islands | `acsl-graph-theory` | default |  |
| 12 | 16 | A Forest of Trees | `acsl-graph-theory` | default |  |
| 12 | 19 | The Cheapest Ride | `acsl-graph-theory` | default |  |
| 12 | 20 | No Way Back | `acsl-graph-theory` | default |  |
| 12 | 21 | Just Enough Edges | `acsl-graph-theory` | default |  |
| 12 | 22 | Around the Loop | `acsl-graph-theory` | default |  |
| 12 | 24 | Back to A | `acsl-graph-theory` | default |  |
| 12 | 25 | Two New Roads (stretch) | `acsl-graph-theory` | default |  |
| 13 | 1 | Follow the Signal | `logic-gates` | default |  |
| 13 | 2 | Four Rows | `logic-gates` | default |  |
| 13 | 3 | When the Lamp Stays Off | `logic-gates` | default |  |
| 13 | 4 | Count the Lit Rows | `logic-gates` | default |  |
| 13 | 5 | Which Expressions? | `logic-gates` | default |  |
| 13 | 6 | Read the Sketch | `logic-gates` | default |  |
| 13 | 7 | Simplify the Circuit | `logic-gates` | default |  |
| 13 | 8 | The Missing Gate | `logic-gates` | default |  |
| 13 | 9 | The Unused Input | `logic-gates` | default |  |
| 13 | 13 | Sixteen Rows | `logic-gates` | default |  |
| 13 | 14 | The XNOR Chain | `logic-gates` | default |  |
| 13 | 15 | Four Inputs, Fewer Letters | `logic-gates` | default |  |
| 13 | 16 | Only NOR Gates | `logic-gates` | default |  |
| 13 | 17 | The FALSE Side | `logic-gates` | default |  |
| 13 | 19 | An XNOR From NANDs | `logic-gates` | default |  |
| 13 | 20 | Two Layers of NAND | `logic-gates` | default |  |
| 13 | 21 | Six Gates Deep (stretch) | `logic-gates` | default |  |
| 14 | 1 | Three Pieces | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 2 | Python's Own Slices | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 14 | 3 | The Same Word, ACSL's Rules | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 4 | From the Middle | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 5 | Esses and Eyes | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 14 | 6 | Backwards, Then Pieces | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 7 | Mirror Pairs | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 9 | The Latest Letter | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 14 | 10 | Chopping From the Front | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 11 | Two-Letter Pieces | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 12 | Front or Back | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 14 | 14 | Front Equals Back | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 15 | Closing In From Both Ends | `code-tracing` | override | It traces a Python program only, so it reads no ACSL pseudocode (content review, [codex] MUST 4). |
| 14 | 16 | Pairs in Order | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 18 | Hidden Palindromes (stretch) | `code-tracing`, `acsl-pseudocode` | default |  |
| 14 | 19 | The Perfect Shuffle (stretch) | `code-tracing`, `acsl-pseudocode` | default |  |
| 15 | 1 | Pocket Arithmetic | `acsl-assembly` | default |  |
| 15 | 2 | Rounding Toward Zero | `acsl-assembly` | default |  |
| 15 | 3 | Immediate Data | `acsl-assembly` | default |  |
| 15 | 5 | Which Way? | `acsl-assembly` | default |  |
| 15 | 6 | Odd Squares | `acsl-assembly` | default |  |
| 15 | 7 | Countdown | `acsl-assembly` | default |  |
| 15 | 8 | What Does It Print? | `acsl-assembly` | default |  |
| 15 | 9 | Read Until Zero | `acsl-assembly` | default |  |
| 15 | 12 | Subtract and Swap | `acsl-assembly` | default |  |
| 15 | 13 | What Does It Compute? | `acsl-assembly` | default |  |
| 15 | 14 | Halving | `acsl-assembly` | default |  |
| 15 | 15 | Loop Inside a Loop | `acsl-assembly` | default |  |
| 15 | 18 | Trial by Division (stretch) | `acsl-assembly` | default |  |
