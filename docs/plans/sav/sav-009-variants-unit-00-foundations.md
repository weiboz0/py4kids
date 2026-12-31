# Plan sav-009 — Short-answer variants for ACSL Unit 00 (foundations)

**Plan gate CLOSED (consensus, round 2, 2026-12-30).** v2.1 folds its last points.
**v2** (2026-12-30) folded plan-review round 1 ([codex] REJECT, [opus] APPROVE WITH NITS): the new forms as an exact list, the input tied to the program, both targets of a double assignment, the places in the design, the tests that change.
**v1** (2026-12-30) was the first draft.

**Origin:** the author's rollout choice of 2026-12-17. This is the last unit.
**Design:** design 018 D2 and D9, with a v21 amendment (Part 0).
**Base:** stacked on sav-008. **Autopilot** per AGENTS.md.

## Goal

A student on a short answer in Unit 00 can press "Try other values", get the same Python program with another input, and check an answer to it. It is practice only. With it, every ACSL unit with short answers is complete.

## Survey

Unit 00 has five short answers, all Python programs that read an Input block. **All five are registered**, and the unit gets `complete: true`. Its other items are judged programs, whose variants shipped with design 017.

## Part 0: design amendment v21

- **`program.output` is not built.** Design 018 planned to run Unit 00's programs in a subprocess at build time. The language `python` of v19 and v20 reads and interprets them, under the same checks as the other units, so a second way is not needed; real Python in a subprocess remains the tests' second method. Marked as replaced: the paragraphs on it in D2 and D9, its sentence in D10 (so this unit's generator falls **under** the independence rule), and its tests in §3. D3.1's "designated Input fence" points to the input rule of v19 and v21. The requirement of §3 that all five items are found, with the line boundaries and the closing `0` of the Sentinel item kept, stays; the grammar and parity tests of Part 3 meet it.
- **An input of several lines.** For `python`, the `text` fence after `**Input**` may hold several lines, each one whole number. The program decides the form, one per program:
  - `int(input())` k times, all outside every block: exactly k lines;
  - `int(input())` with one of them in a `while` body: one line or more, and the run decides whether they fit;
  - `input().split()`, or `line = input()` with `line.split()`: one line of whole numbers with single spaces;
  - `input()` alone as a text: one word, as in v20.
  A program that mixes two of these, or reads twice in the last two forms, is refused. How many numbers and lines there are never changes, and every slot is one whole numeral, as before.
- For these five items the slots stand in the input alone. The program does not vary.

## Part 1: mechanism

`python`, in the mechanism (`tools/variants/pythoncode.py`) and in the generator's reader alike, adds these forms. Everything else stays refused.

1. **A split line.** `line = input()` where `line` is used once more, as `line.split()`, and for nothing else; `for part in input().split()`.
2. **An item of a split line,** `parts[k]` with `k` a numeral, in two places only: `int(parts[k])`, and `parts[k] + parts[m]` as the whole right side of an assignment, which joins the two texts. Printing or comparing one, joining three, or joining one with anything else is refused.
3. **`int(input())`** as the whole right side of an assignment to one name, several times, outside every block or directly in a `while` body. In an `if`, a `for` or a function it is refused.
4. **A double assignment,** `a, b = x, y`: two different plain names, two number expressions, **outside every loop, `if` and function**. So no counter or bound of a loop can change inside the loop through it. Both values are read before either name gets one, and then **both** names have a new value: after a loop over `i`, `x, i = 1, 2` makes `i` readable again. `a, b = pair`, a box as a target, one name twice and three names are refused.
5. **A pair,** `last = (x, y)`: two number expressions, the whole right side of an assignment to one name. The name holds pairs throughout, and is used only as `last[0]` or `last[1]`, written so. Printing, measuring, comparing, joining or changing a pair, going through one, passing one to a function, and a pair inside anything are refused.

The lexicon adds Unit 00 with the list of Unit 06. `INPUT_FORMS` and the docstrings that say "one line" are brought up to date.
No schema, runner or production site change.

## Part 2: content

1. **Who writes what** follows design D10: a packet without answers.
2. **Generator:** `acsl/variants/wdtpd.py` with its two modules grows by the forms of Part 1; the family stays `output`.
   - In `a, b = x, y` both values are worked out before either name changes.
   - **Faults of the draw:** input that runs out; an item past the end of the split line; **input left over when the program ends**. For the authored question `check_params` still names left-over input as a problem of its own.
   - **Defects:** input of another form (it raises, as before), and everything that Part 1 refuses.
   - No version of an earlier unit changes.
3. **Items.** Every rule was run against the authored questions, the two "often" rules too.

   | Item | Varies | Rules besides `runs_cleanly` and `in_range` | Versions |
   |---|---|---|---|
   | a19d52eb "Quotient and Remainder" | 10–60 and 3–9 | the remainder is not 0; the three printed numbers differ | 238 |
   | 19293a7c "Glue or Add?" | 10–99 and 1–20 | — | 1,800 |
   | cb202366 "Trace the Sentinel Loop" | four numbers 1–12; the closing 0 stays | 1 to 3 of the four are added; often: reading `>` as `>=` changes the answer; `weights`: the totals 10 to 30 equally, without the authored 14 | 8,856 |
   | 7919fee6 "Tuple Trouble" | three different numbers 1–12 | the three differ, so that two single assignments, one after the other, always give another answer (tested, not a rule of its own) | 1,320 |
   | 97e2a653 "Count the Tens" | six numbers 1–9 | one pair at least makes 10; often: two pairs or more, so that keeping the first pair would show | 429,181 |

   `count` is 10 for all. The versions are all there are after the own-answer guard, counted in full by both reviewers.
   The third number of a19d52eb may be negative (`11 9` gives `1 2 -7`): the pattern allows the sign, and one such pair is a boundary fixture, which a parameter beside `tie_fixture` asks for. The number of pairs in 97e2a653 may have two digits.
   In cb202366 the first printed number is always 4, since the program reads four numbers. Should the fixed seeds give one answer to more than a third of the versions of an item, the remedy is `weights`, not a looser test.
4. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Grammar:** a refusal for each limit of Parts 0 and 1, among them `x, i = i, x` in a loop, `n, x = 1, 2` in a loop over `n`, `a, a = 1, 2`, `last[0] = 5`, `print(last)`, `len(last)`, `print(parts[0])`, `parts[0] * 2`, `line[0]` beside `line.split()`, three reads with two or four lines, two forms of input in one program, a read in an `if`; `x, i = 1, 2` after a loop over `i` is accepted, and `x, y = i, 2` there is refused. The five programs parse.
- **Faults and defects:** a sentinel too early and one that is missing, a split line that is too short, a number that is no numeral.
- **Second method,** real Python in a subprocess, on every row, boundary fixture and 200 draws of each item. Python does not mind input that is left over, so the method checks that itself.
- **Rules:** a second definition of each and a refused value for each. In the shipped versions of the Sentinel and the Tens items, at least three catch the mistake of their "often" rule. No safe guess.
- **Parity with the site** for an input of several lines.
- **Earlier units:** all their versions are compared before and after.
- **Tests that change:** `tests/test_variants_programs_wdtpd.py` (the pins of the new forms, each with a nearby malformed case kept; `for i, j in A:` stays refused), the lists of defects and units and the count of trace files in `tests/test_variants_acsl_wdtpd.py` and its helpers, the sweep in `tests/test_variants_markdown.py`, the lexicon's 12 units in `tests/test_variants_spec.py`. The total of `tests/test_site_answer_model.py` and `site/test/answer-variants.test.ts` goes from sav-008's 241 to 246, with 5 for Unit 00.
- **Browser:** one item, with the input of several lines, at 390 px too.

## Phases

A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version and boundary fixture, and the dispatch record; F verification and release: `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version checked live. One full CI run and one PR may cover sav-007, sav-008 and sav-009, on the merged branch, as with sav-002 to sav-006.

## Out of scope

- Judged programs, and any change of a program's text.

## Dispatch record

- Phase A (Parts 0 and 1 and their tests): an Opus 5.6 subagent, 2026-12-30, in this branch's worktree.
- Phase B, the packet: written by the active session, 2026-12-30, outside the repository; it holds no authored answer.
- Phase B, the generator: the Opus 5.6 subagent that wrote sav-008's, given only that folder. It has seen no answer of Unit 00. Its first command compared the folder with its own workspace of sav-008, which it reported itself; that folder holds nothing of Unit 00.
- Phase C, the second method: that of sav-007 and sav-008, which runs these five programs as they are and gives every authored answer.
- Phase C, the comparison (2026-12-30): on the first build every answer of the interpreter equalled the authored one, for all five items, with no finding. The second method agrees on all 56 rows and boundary fixtures. The 76 items of Units 02, 03, 06, 10 and 14 are the same as before. One change after it, as Part 2 foresaw: `weights` for "Trace the Sentinel Loop", whose authored line came up too often.
- Phases C and D, the remaining tests: an Opus 5.6 subagent, 2026-12-30.

## Plan Review

### Round 1 (v1, 4fa68960)

- [codex] gpt-6.3-astra: **REJECT** (1 Must Fix, 3 Should Fix, 1 Nit). [opus] Opus 5.6: **APPROVE WITH NITS** (6 Should Fix, 7 Nits). Both: the five items work, and leaving out `program.output` is sound.

Folded, by subject:
1. `[FIXED]` The new forms had no exact limits → a list of five forms, in both readers.
2. `[FIXED]` A double assignment could change a loop's counter unseen → only outside loops, `if` and functions.
3. `[FIXED]` The input of several lines was not tied to the program → one form per program.
4. `[FIXED]` Left-over input, a short line, a missing sentinel → faults of the draw, with tests; the authored question keeps its own message.
5. `[FIXED]` "Often" does not promise a version that catches the mistake → a test on the shipped versions.
6. `[FIXED]` Places in the design, tests that change, exact counts, negative and two-digit numbers.

### Round 2 (v2, a52e6451) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS** (1 Should Fix, 1 Nit). [opus] Opus 5.6: **APPROVE WITH NITS** (1 Should Fix, 2 Nits). All findings of round 1 are closed.
  1. `[FIXED]` A double assignment after a loop must give both names a value again → said, with tests.
  2. `[FIXED]` `10 9` breaks the item's own rule → `11 9`, and the parameter that asks for it.
  3. `[FIXED]` Nits: a read inside an `if`; "after the own-answer guard".

## Content Review

### Round 1 (97e3e240) and confirmation — CONSENSUS

- **Blind solve,** every version and boundary fixture (56 rows): [codex] 56 of 56, [opus] 56 of 56.
- [opus] Opus 5.6: **APPROVE WITH NITS** (1 Nit). Its evaluator agrees on 36,621 value sets and 3,005 random programs; 178 bad programs and inputs, 170 refused by the mechanism, 6 stopped by the generator, 2 the nit below; 44 slot cases right; the 76 items of the other units unchanged. 5 of 9 shipped Sentinel versions and 7 of 9 Tens versions catch the mistake of their "often" rule.
- [codex] gpt-6.1-terra: **REJECT** (1 Must Fix, 1 Should Fix), then **APPROVE** on the answers below.
  1. `[WONTFIX]` The generator's reader alone accepts `last[(0)]` → the mechanism refuses it, and a program must pass both.
  2. `[FIXED]` The packet did not show what a slot may cover → shown; no change of code.
  3. `[WONTFIX]` [opus] Nit: `p = ((1, 2))` and `p = (1, 2,)` pass both readers → the same pair in Python, with the right answer.
  4. `[WONTFIX]` Notes that ask for another number of inputs or for easier and harder values → the number of inputs never varies, and every item has versions that catch its mistake.

**Content gate closed.** No `[OPEN]` items.

## Post-Execution Report

Branch `feature/sav-009-variants-unit-00`, which holds sav-007 and sav-008 too. One full CI run and one PR cover the three.

### What shipped

- **5 more short answers with variants,** in ACSL Unit 00. The book now has 246, and all 16 units with short answers are complete: the rollout of design 018 is done.
- **Mechanism and interpreter:** split lines and their items, `int(input())` several times, a double assignment, pairs, and an input of several lines (design 018 v21). `program.output` was not needed.
- **Tests:** the five items in every table of the family (71 items), one item in the browser test, and a test that every unit with short answers is complete. No statement, title, hint or authored answer changed, and no production site file.

### Verification

- Before full CI: all 4,264 tests of `tests/test_variants_*.py`, the site answer model's audit of the 246 items, vitest (38 passed; the 13 checks of a built site run in CI), tsc. The versions of the other units are the same as before, and digests pin them.
- `scripts/ci-local.sh --all-books` (one run for sav-007, sav-008 and sav-009, on `e33967cf`, 2026-12-31 03:24 to 05:40): ALL GREEN.
  7,447 unit tests and 82 runner harness tests passed; vitest 773 and 43; browser 456, offline 26 (9 skipped) and hooks 10; solvers 1,682 cases with 0 mismatches.
  The first run, on `f5c9d71b`, failed in one outdated browser test (sav-009, deviation 3).
- Comparison with the deployed build: in the four Python and contest books, only `variants` on the 71 ACSL items of the three plans and the release fields (`pdfs`, `content_hash`, `tag`) differ.

### Deviations from the plan

1. The negative boundary fixture is `10 6` (`1 4 -2`), which the generator finds first; `11 9` is tested with the second method.
2. "Trace the Sentinel Loop" has `weights`, as Part 2 foresaw.
3. The first full CI run (2026-12-31, on `f5c9d71b`) failed in one browser test, `site/e2e/variants.spec.ts` "controls".
   It looked for a typed ACSL Try-it without variants as an example of an item without the case controls, and this plan gave the last ones variants.
   The site was right and the example was gone; the test now takes a typed exercise that is exempt (`f.item.kind === 'unit'`).
   All other tests of that run passed (451 in the browser).

### Follow-ups

- The work folder and the worktrees of the rollout can go after the deploy.
