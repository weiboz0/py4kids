# Plan sav-009 — Short-answer variants for ACSL Unit 00 (foundations)

**v1** (2026-12-30), the first draft.

**Origin:** the author's rollout choice of 2026-12-17. This is the last unit.
**Design:** design 018 D2 and D9, with a v21 amendment (Part 0).
**Base:** stacked on sav-008. **Autopilot** per AGENTS.md.

## Goal

A student on a short answer in Unit 00 can press "Try other values", get the same Python program with another input, and check an answer to it. It is practice only. With it, every ACSL unit with short answers is complete.

## Survey

Unit 00 has five short answers, all Python programs that read an Input block. **All five are registered**, and the unit gets `complete: true`. Its other items are judged programs, whose variants shipped with design 017.

## Part 0: design amendment v21

- **`program.output` is not built.** Design 018 D2 planned to run Unit 00's programs in a subprocess at build time. The language `python` of v19 and v20 reads and interprets them, with the same checks as the other units, so a second way is not needed. The paragraphs on `program.output` in D2, D9 and §3 are marked as replaced.
- **An input of several lines.** For `python`, the `text` fence after `**Input**` may hold several lines, each one whole number, for a program that reads `int(input())` more than once or in a loop. How many lines there are never changes. As before, each number is one literal, and every slot is one whole literal.
- For these five items the slots stand in the input alone. The program does not vary.

## Part 1: mechanism

`python` in `tools/variants/pythoncode.py` adds what the five programs use, and nothing more:

- `line = input()` and then `line.split()`; `for part in input().split()`;
- items of the split input: `parts[0]`, `int(parts[0])`, and `+` between two of them, which joins texts;
- `int(input())` several times, in a loop too;
- an assignment to two names from two values, `a, b = b, a`;
- a pair as a value, `(0, 0)` and `(i + 1, j + 1)`, kept in a name, and its items `last[0]` and `last[1]`.

A pair of another size, an item of a pair by anything but `0` or `1`, a pair inside a pair or a list, and an assignment to more than two names stay refused. The lexicon adds Unit 00 with the list of Unit 06.
No schema, runner or production site change.

## Part 2: content

1. **Who writes what** follows design D10: a packet without answers.
2. **Generator:** `acsl/variants/wdtpd.py` with its two modules grows by the forms of Part 1; the family stays `output`.
   - In `a, b = x, y` both values are worked out before either name changes.
   - Faults of the draw: input that runs out, and input that is left over when the program ends. Defects: `+` between a text and a number, an item of the split input used as a number without `int`.
   - No version of an earlier unit changes.
3. **Items.** Every rule was run against the authored questions. The versions were counted with the second method, up to 400 draws, after the own-answer guard; they are lower bounds.

   | Item | Varies | Rules besides `runs_cleanly` and `in_range` | Versions |
   |---|---|---|---|
   | a19d52eb "Quotient and Remainder" | 10–60 and 3–9 | the remainder is not 0; the quotient is not 2 and not equal to the remainder, so that the three printed numbers differ in meaning and value | 236 |
   | 19293a7c "Glue or Add?" | 10–99 and 1–20 | — | 400 |
   | cb202366 "Trace the Sentinel Loop" | four numbers 1–12; the closing 0 stays | one number at least is added and one is not; often: reading `>` as `>=` changes the answer | 400 |
   | 7919fee6 "Tuple Trouble" | three different numbers 1–12 | reading each double assignment as two single ones, one after the other, changes the answer | 400 |
   | 97e2a653 "Count the Tens" | six numbers 1–9 | one pair at least makes 10; often: two pairs or more | 397 |

   `count` is 10 for all.
4. **No statement, title, hint or answer is changed.**

## Part 3: tests

As in sav-007 and sav-008: a refusal for each limit of Parts 0 and 1; the five programs parse; parity with the site for an input of several lines; the second method, real Python in a subprocess, on every row, boundary fixture and 200 draws of each item; a second definition of every rule; every new fault and defect; no safe guess. The versions of all other units are compared before and after.
**Tests that change:** the pins that refuse the new forms in `tests/test_variants_programs_wdtpd.py`; the lexicon's units (12); 241 becomes 246 in `tests/test_site_answer_model.py` and `site/test/answer-variants.test.ts`, with 5 for Unit 00.
**Browser:** one item, with the input of several lines, at 390 px too.

## Phases

A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version and boundary fixture, and the dispatch record; F verification and release: `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version checked live. One full CI run and one PR may cover sav-007, sav-008 and sav-009, on the merged branch, as with sav-002 to sav-006.

## Out of scope

- Judged programs, and any change of a program's text.

## Dispatch record

## Plan Review

## Content Review

## Post-Execution Report
