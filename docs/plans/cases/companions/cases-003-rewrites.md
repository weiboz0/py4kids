# cases-003 planning support — units 04 and 07 (read-only investigation)

Source: worktree `wt-cases2` at `46f88273` (feature/cases-002). Dumps of the four notebooks:
`scratchpad/inv/unit-04-loops-and-counting-{exercises,solutions}.txt`, `scratchpad/inv/unit-07-functions-{exercises,solutions}.txt`.
Mechanism facts used (tools/cases.py, tools/export/items.py):
- item starter = all non-empty code cells except the VERIFY tag, joined (`no-exec` cells included). So a debug item in the
  precedent shape (`no-exec` broken program + empty answer cell) has starter = the broken program, and rule 6 reads the
  givens/case 1 from it (line-split, so non-parsing starters work).
- rule 6: declared givens must be the FIRST assignments of the solution's leading run, in starter order; case 1 = starter values.
- rule 7 (redefinition detector) runs on the reference task region; on the site it fires when a student assigns a given before reading it.
- rule 8: an expression case's `setup` must bind every global its `expr` reads (solution defs/imports aside).
- expression export: solution's top-level import/def/class + constant assignments run, then `setup`, then `expr`;
  hashed = stdout during setup+expr + canonical(expr value). Student top-level output is shown, never hashed.
- no `answer_format` metadata exists on any unit-04 or unit-07 exercise (checked); only statements, context and `also_check`.

Unit 04 has no unit-07-style concept risk: every rewrite uses only `while`, comparison, arithmetic, `print`, f-string,
already in the exercise (manifest u04 introduces while-loop, break, loop-counter, accumulator, sentinel-loop,
running-total, count-by-condition; requires if/comparison/arithmetic/int/boolean/variable/print; practices f-string,
string-concat, elif-else, error-messages). Unit-07 rewrites use only def-function/parameters/return-value/scope (u07 introduces).

---------------------------------------------------------------------------------------------------------------------

## 1. Rewrite specs

### U04 Ex 2 — *Repair the Last Number* (debug; already no-exec + empty answer cell)
- Old: broken `i = 0; while i < 5: print(i); i = i + 1`; repaired prints 0..5. Only leading literal is the counter `i`.
- New given: `last` (int, `last >= 0`), declared `given: [last]`, placed FIRST. no-exec cell:
  ```python
  last = 5
  i = 0
  while i < last:
      print(i)
      i = i + 1
  ```
  Repaired: `while i <= last:` prints every integer 0 through `last`, one per line. Optional `observe: i` (design D3 names this
  item: final `i` = `last + 1`); recommend including it, as the design text cites it.
- Solution: `last = 5` / `i = 0` / `printed = ""` / `while i <= last:` … (asserts stay; stripped per case).
- Worked sample: `last = 5` → `0`..`5` (unchanged output).
- Cases: 5, 0, 1, 2, 3, 4, 6, 7, 9, 10 → 10 distinct outputs (0 = single line `0`, the boundary).
- Text: context "from 0 through 5" → "from 0 through `last`"; spec "prints every integer from 0 through 5" → "… 0 through `last`";
  "No real version" note names the given `last`.

### U04 Ex 20 — *Fix the Infinite Loop* (debug)
- Old: `count = 0; while count < 5: print(count)` (never updates); repaired prints 0..4.
- New given: `stop` (int, `stop >= 1`), first line. no-exec: `stop = 5` / `count = 0` / `while count < stop:` / `    print(count)`.
  Repaired adds `count = count + 1`; prints 0 through `stop - 1`.
- Reshape: today's answer cell holds `count = 0` + comment → make it EMPTY (precedent shape), else the joined starter
  duplicates code after the broken program.
- Solution leading run `stop = 5`, `count = 0`, `printed = ""`.
- Cases: 5, 1, 2, 3, 4, 6, 7, 8, 10, 12. All distinct outputs.
- Text: spec "make the repaired program print 0 through 4" → "… print 0 through `stop - 1`, one per line"; symptom line
  ("keeps printing 0 forever") stays true; "No real version" note names `stop`.
- Note: an unrepaired submission times out per case (D3 isolation handles it).

### U04 Ex 21 — *Fix the Missing Starting Value* (debug)
- Old: `n = 1; while n <= 4: total = total + n; n = n + 1; print(total)`; repaired prints 10.
- New given: `last` (int, `last >= 1`) first. no-exec: `last = 4` / `n = 1` / `while n <= last:` / body / `print(total)`.
  Repaired adds `total = 0` before the loop; prints 1 + … + `last`.
- Reshape: answer cell (`n = 1` + comment) → empty.
- Cases: 4, 1, 2, 3, 5, 6, 7, 10, 12, 20 → 10, 1, 3, 6, 15, 21, 28, 55, 78, 210 (distinct).
- Text: spec "so the repaired program prints 10" → "so the repaired program prints the total of 1 through `last`";
  error line unchanged.

### U04 Ex 23 — *Fix the Unindented Body* (debug, does not parse)
- Old: `total = 0; n = 1; while n <= 3:` + unindented body; repaired adds `print(total)` → 6. `total`, `n` are accumulators.
- New given: `last` (int, `last >= 1`), placed FIRST (before `total = 0`, `n = 1`). no-exec:
  `last = 3` / `total = 0` / `n = 1` / `while n <= last:` / `total = total + n` / `n = n + 1` (unindented).
- Reshape: answer cell → empty.
- Cases: 3, 1, 2, 4, 5, 6, 8, 10, 15, 25 (distinct triangular numbers).
- Text: spec "so the repaired program prints 6" → "… prints the total of 1 through `last`".
- Recorded: after the rewrite Ex 21 and Ex 23 compute the same task; their repair lessons differ (NameError vs IndentationError). Accept.
- Line-split given extraction works on the non-parsing starter (D2).

### U04 Ex 22 — *Fix the Missing Colon* (declare-only + text)
- `given: [n]` (n = 3 is the real start; solution leading run `n = 3`, `printed = ""` → rule 6 OK).
- Reshape: answer cell (`n = 3` + comment) → empty, so the starter is the no-exec broken program (case 1 read from it).
- Domain `n >= 1`. Cases: 3, 1, 2, 4, 5, 6, 7, 8, 10, 12.
- Text: spec "so the repaired program prints 3, 2, 1" → "so the repaired program counts down from `n` to 1, one number per line".
  Note names `n`.

### U04 Ex 9 — *Score-Tier Census* (solution ignores given)
- Old: starter `last_score = 12`; solution hard-codes `score = 1 … while score <= 12`, never reads `last_score` (rule 3 would fail).
- New solution: `last_score = 12` / `score = 1` / three counters / `while score <= last_score:` (thresholds 9 and 5 stay fixed).
- Given `last_score` (int ≥ 1). Output: `Low: <low>` / `Middle: <middle>` / `High: <high>`.
- Worked sample unchanged: 12 → 4/4/4.
- Cases (boundaries 4|5 and 8|9): 12, 1, 3, 4, 5, 8, 9, 10, 15, 20 →
  (4,4,4) (1,0,0) (3,0,0) (4,0,0) (4,1,0) (4,4,0) (4,4,1) (4,4,2) (4,4,7) (4,4,12) — distinct, high branch covered.
- Text: context "A twelve-level game" → "A game with `last_score` levels"; spec "Check every integer score from 1 through 12" →
  "Given the positive integer `last_score`, check every integer score from 1 through `last_score`";
  "print exactly the three summary lines shown" → "print exactly `Low: <count>`, `Middle: <count>` and `High: <count>` on three lines".
  Solutions' real-program block (reads until 0) unchanged.

### U04 Ex 33 — *Powers of Two* (stretch; starter "givens" are accumulators, real bound `count = 8` hard-coded)
- New given: `count` (int, 1 ≤ count ≤ 16), FIRST. Starter: `count = 8` (then optionally `power = 1`, `exponent = 0` as
  editor-side accumulators, NOT declared). Solution: `count = 8` / `power = 1` / `exponent = 0` / `total = 0` / … (move `count` to the top).
- Output: for each exponent 0..count-1 a line `2^<exponent> = <power>`, then `Total: <total>` (= 2**count − 1).
- Worked sample: `count = 8` → `2^0 = 1` … `2^7 = 128`, `Total: 255` (unchanged output).
- Cases: 8, 1, 2, 3, 4, 5, 6, 10, 12, 16 (distinct).
- Text: context "Show the first eight powers of two and their sum" → "Show the first `count` powers of two and their sum";
  spec "print `2^0 = 1` through `2^7 = 128`, then print `Total: 255`" → "Given the positive integer `count`, start `power`
  at 1 and `exponent` at 0. Use a `while` loop to print one line `2^<exponent> = <power>` for each exponent from 0 through
  `count - 1`, then print `Total: <total>`." Title kept (generic).
- Domain upper bound 16 is a reviewer/script choice (keeps output short); state "1 through 16"? recommend stating
  "a positive integer" and keeping cases ≤ 16.

### U04 Ex 19 and Ex 26 — same structural problem (NOT in the inventory's rewrite list; please add)
- Ex 19 *First Square Over 300*: starter `n = 1`, `limit = 300`; inventory says `GV [n, limit]`. `n` is the loop counter
  ("Start `n` at 1" in also_check). Declaring `n` would (a) let cases vary the start and (b) make the redefinition detector
  flag the very `n = 1` the also_check asks for. Rule 6 forbids declaring `[limit]` alone while `n = 1` precedes it.
  → Reorder starter and solution to `limit = 300` then `n = 1`; declare `given: [limit]`.
  Domain 1 ≤ limit < 10000 (the statement's own `n <= 100` caveat; limit ≥ 10000 prints a wrong "101 squared is 10000").
  Cases: 300, 1, 3, 4, 99, 100, 323, 324, 1000, 9999 (squares at boundaries: 324 → 19 squared is 361).
  Title names the sample → keep + note line (U05 Ex 6 precedent).
- Ex 26 *Triangular Numbers*: starter `number = 1`, `limit = 50`; `number` is the term counter.
  → Reorder to `limit = 50` then `number = 1`; `given: [limit]`. Domain limit ≥ 2 (limit ≤ 1 prints an empty line).
  Cases: 50, 2, 4, 10, 11, 30, 45, 46, 100, 7 (45/46 straddle a triangular number; outputs not all identical; 2→"1").
  Text: spec + also_check "while the next total stays below 50" → "… below `limit`".
- Ex 25 *Savings Streak*: `deposit`, `weeks` are both real givens (keep `[deposit, weeks]`) but the text hard-codes them (see §2).

### U04 Ex 31 — *Probe Mission 19* (title names the sample)
- Keep title; add first-line note "*The title describes the worked sample; your program works for any positive `n`.*"
  Context "A new probe begins at 19" → "A new probe begins at `n`"; spec "Given `n = 19`" → "Given the positive integer `n`".
  Cases: 19, 1 (0 steps — the break-first path), 2, 3, 6, 7, 9, 27, 97, 12.

### U07 Ex 17 — *Fix the Scope Bug* (zero-arg `set_total()`, printing `show`)
Recommended (option A, minimal, task-preserving): **no signature change**. After the repair, `show(total)` already IS the
parameterised function D1(4) asks for; `set_total()` legitimately returns a constant. Expression cases (no setup; no globals read):
1. `show(set_total())` → prints `12`, value None (case 1 = the worked sample)
2. `set_total()` → 12
3. `show(5)` → prints 5
4. `show(set_total() + 1)` → prints 13
5. `show(0)`, 6. `show(-3)`, 7. `show(100)`, 8. `show("ready")`, 9. `set_total() * 2` → 24, 10. `show(set_total() - 12)` → prints 0.
Not-all-identical holds; coverage hits both bodies; a hard-coded `print(12)` in `show` fails cases 3–10; a `show()` that
keeps reading a global fails (NameError). Statement and also_check ("it must print `12`") stay TRUE for the sample call.
Add one sentence: "`show` prints whatever value it is given."
Option B (if the gate insists `set_total` itself gain a parameter): `set_total(a, b)` with broken body `total = a + b`,
sample `show(set_total(5, 7))` prints 12; cases vary (a, b). Larger text change (broken program, spec, also_check, sample calls).

### U07 Ex 23 — *Two Totals* (module global `total = 100`)
No signature change; the case **setup varies the state** (D1(4) second branch). Every case's setup rebinds `total` (rule 8;
the student's own sample calls run first). Sketch:
1. `setup: total = 100` / `expr: (add_up(3), total)` → (6, 100)   (worked sample `print(add_up(3), total) -> 6 100`)
2. `setup: total = 100` / `expr: add_up(1)` → 1
3. `total = 100` / `add_up(4)` → 10
4. `total = 250` / `(add_up(5), total)` → (15, 250)
5. `total = 0` / `(add_up(10), total)` → (55, 0)
6. `total = 7` / `(add_up(7), total)` → (28, 7)
7. `total = -5` / `(add_up(2), total)` → (3, -5)
8. `total = 100` / `(add_up(20), total)` → (210, 100)
9. `total = 55` / `(add_up(6), total)` → (21, 55)
10. `total = 1` / `(add_up(12), total)` → (78, 1)
Catches: `global total` mutation (global changes), missing local `total = 0` (UnboundLocalError), seeding from the global.
Text: keep "Set the global `total = 100`" (program constant, not a given), add: "Check may set the global `total` to other
values first; `add_up` must leave it unchanged and must not read it." Domain n ≥ 1 (statement says "1 through `n`").

### U07 Ex 2, 18, 19 — confirmed: nothing to rewrite
All three repaired functions take arguments (`ticket_cost(rides)`, `area(width, height)`, `triple(n)`); cases are plain calls.
Ex 2 subtlety: a student who keeps `print` inside and also returns fails, because stdout during `expr` is hashed — desired.
Ex 18/19's "repair the call `print(area(5, 3))`" / "`print(triple(4))` prints `12`" describe the broken program's own call
(student top-level output is not hashed), so they never contradict cases 2–10. Keep.

### U07 Ex 15 — *Weekday Name* (weekday_name has 7 valid inputs)
No D1(3) rewrite needed: the entry tests two functions. Cases: `weekday_name(0)` (case 1), `weekday_name(1)` … `weekday_name(6)`
(7 cases, all branches incl. the `else`), `day_of_week(15, 3)` → 3, `day_of_week(1, 6)` → 6,
`weekday_name(day_of_week(31, 5))` → "Wednesday" (composite; covers the calendar sentence). 10 distinct, results not identical.
Domain: number 0–6; day ≥ 1; first_weekday 0–6.

---------------------------------------------------------------------------------------------------------------------

## 2. Complete sample-text sweep

### Unit 04 (header cell + every case-able exercise; no `answer_format` exists)
| Ex | Where | Exact text | Proposed |
|---|---|---|---|
| hdr | cell [1] | "use the fixed given values" | "use the given values" (U05 header wording) |
| 2 | context | "both endpoints from 0 through 5" | "from 0 through `last`" |
| 2 | spec | "prints every integer from 0 through 5" | "… 0 through `last`" |
| 7 | spec | "Given the positive integer `n = 7`" | "Given the positive integer `n`" |
| 9 | context | "A twelve-level game" | "A game with `last_score` levels" |
| 9 | spec | "from 1 through 12"; "the three summary lines shown" | "from 1 through `last_score`"; name the three formats |
| 13 | spec | "print the matching palindrome sentence" (only the palindrome form is ever shown) | state both: "`<n> is a palindrome` or `<n> is not a palindrome`" (needed: cases include non-palindromes) |
| 19 | title | "First Square Over 300" | keep + note line |
| 20 | spec | "make the repaired program print 0 through 4" | "… 0 through `stop - 1`" |
| 21 | spec | "so the repaired program prints 10" | "… prints the total of 1 through `last`" |
| 22 | spec | "so the repaired program prints 3, 2, 1" | "… counts down from `n` to 1" |
| 23 | spec | "so the repaired program prints 6" | "… prints the total of 1 through `last`" |
| 25 | context | "A saver deposits 10 the first week" | "deposits `deposit` the first week" (the "5 more" is a fixed rule — keep) |
| 25 | spec + also_check | "Run a `while` loop for 8 weeks." | "… for `weeks` weeks." |
| 26 | spec + also_check | "while the next total stays below 50" | "… below `limit`" |
| 28 | context | "The secret is 42 in the inclusive range 1 through 100." | "The secret is a whole number in the inclusive range 1 through 100." |
| 29 | spec + also_check | "print four rows with no trailing spaces" | "print one row per number, with no trailing spaces" |
| 31 | title | "Probe Mission 19" | keep + note line |
| 31 | context / spec | "A new probe begins at 19"; "Given `n = 19`" | "begins at `n`"; "Given the positive integer `n`" |
| 33 | context / spec | "first eight powers"; "`2^0 = 1` through `2^7 = 128`, then … `Total: 255`" | see §1 Ex 33 |
| 34 | context | "calculate the GCD of 270 and 192" | "… of `a` and `b`" |
| 2, 20–23 | notes | "No real version: this exercise repairs a fixed program." | name the given (U01 6 precedent) |
Clean (no sample text): 1, 3, 4, 5 ("from 1 through 10" is the domain), 6, 8, 10, 11, 12, 14, 15, 16, 17, 18, 24, 27, 30, 32.
Ex 19's "below 10000" and Ex 28's "1 through 100", "`low = 1`, `high = 100`" are task constants, not samples (scan exemptions).
Solutions-side: the "real program" blocks of 19, 26, 33 should follow the reordered leading lines.

### Unit 07 (expression form; sample calls in the statement are examples and fine)
Statements that assert a specific result as THE required output:
| Ex | Text | Verdict |
|---|---|---|
| 17 | spec + also_check "Call `show(set_total())`; it must print `12`." | True for all cases under option A (keep); under option B → "prints the total". |
| 19 | spec + also_check "so `print(triple(4))` prints `12`" | describes the broken program's own call; not hashed; keep. |
| 18 | also_check "Repair the call to `print(area(5, 3))`" | same; keep. |
| 24 | spec "Check the intermediate `69.8` before rounding 21 Celsius." | sample-specific requirement → "Check the intermediate value before rounding (the sample `celsius_to_f(21)` gives `69.8`)." |
| 23 | spec "Set the global `total = 100`." | program constant; keep, add the setup sentence (§1). |
Context sentences: no sample values (13 "1 through 39", 15 "0 … 6", 26 "0 through 100" are domains/constants).
Header cell [1] "call the function with the shown inputs. The arrows show what each call must return." — fine; optional
"Check also tries other inputs."

---------------------------------------------------------------------------------------------------------------------

## 3. Unit 07 per-exercise expression plan (26 case-able; 7, 20, 21, 22, 27, 28 excluded)
No setup needed except Ex 23 (rule 8: only 23 reads a module global). No exercise mutates arguments.
Functions that print: only `show` (17). Hash = stdout during expr + value, so print-instead-of-return fails everywhere else.
| Ex | Under test | Case sketch (case 1 = first sample call) | Subtlety |
|---|---|---|---|
| 1 | rectangle_perimeter | (8,5),(12,3),(7.5,2),(1,1),(0,4),(10,10),(2.5,2.5),(100,1),(3,9),(6,0) | floats: 9-sig-digit canonical; avoid long binary fractions |
| 2 | ticket_cost | 4, 7, `ticket_cost(5) + 2`, 0, 1, 10, 25, `ticket_cost(2) * 2`, 100, 3 | printing inside fails (stdout hashed) |
| 3 | is_multiple | (42,7),(43,7),(18,3),(0,5),(7,7),(1,2),(100,10),(99,10),(64,8),(65,4) | divisor > 0; True/False mix |
| 4 | score_span | (4,11,7),(9,2,13),(6,6,6),(1,2,3),(3,2,1),(5,5,1),(0,10,5),(-2,4,1),(8,8,9),(100,0,50) | each position as max/min |
| 5 | sum_to_n | 4, 8, 1, 2, 3, 10, 15, 20, 50, 100 | n ≥ 1 |
| 6 | fib | 2, 5, 9, 0, 1, 3, 4, 10, 15, 20 | n ≥ 0 (0 → 0, loop skipped) |
| 8 | draw_triangle | 3, 1, 2, 4, 5, 6, 7, 8, 10, 12 | n ≥ 1; `if i > 1` covered by n ≥ 2 |
| 9 | banner | "Hi", "A", "", "Hello", "Go team", "Py4Kids", "  ", "Robotics Club", "x!", "123" | uses `len` (taught u07) |
| 10 | gcd, lcm | lcm(4,6), lcm(21,6), lcm(5,7), lcm(9,9), lcm(1,8), lcm(12,18), gcd(84,36), gcd(17,5), lcm(10,25), gcd(6,6) | positive ints; loop runs ≥1 time for b ≥1 |
| 11 | digit_sum, digital_root | digital_root(9875), digit_sum(9875), digital_root(9), digital_root(99), digital_root(10), digit_sum(1001), digital_root(123456), digital_root(38), digit_sum(7), digital_root(1999999) | positive ints |
| 12 | is_prime, count_primes_below | count_primes_below(100), (10), (2), (3), (20), is_prime(2), is_prime(9), is_prime(97), is_prime(91), count_primes_below(50) | is_prime domain n ≥ 2 (this is_prime returns True for 1); limit ≥ 2 |
| 13 | to_roman | 38, 14, 9, 4, 1, 39, 5, 19, 24, 30 | 1–39; every elif branch covered |
| 14 | is_leap, days_in_month | (2,2000),(2,2100),(4,2023),(1,2023),(2,2024),(2,2023),(11,2023),(12,2020),(6,1900), is_leap(1900) | months 1–12 |
| 15 | weekday_name, day_of_week | see §1 | number 0–6 |
| 16 | bar | bar(5), bar(3,"="), bar(0), bar(1), bar(4,"*"), bar(10), bar(2,"ab"), bar(6,"-"), bar(0,"x"), bar(7,"#") | default + explicit |
| 17 | set_total, show | see §1 (option A) | `show` prints → stdout hashed, value None |
| 18 | area | (5,3),(2,4),(1,9),(0,7),(10,10),(6,3),(12,1),(2.5,4),(8,7),(3,3) | none |
| 19 | triple | 4, 0, 7, 1, -2, 10, 33, 100, 2.5, 5 | none |
| 23 | add_up (+ global total) | see §1 | **setup rebinds `total` in every case (rule 8)** |
| 24 | celsius_to_f, rounded_fahrenheit | celsius_to_f(21), rounded_fahrenheit(21), r(0), r(100), r(-40), r(37), celsius_to_f(37), r(15), r(-10), celsius_to_f(30) | integer `c` only (an integer c never gives an x.5 F, so no banker's-rounding surprise; c = 2.5 → 36.5 → 36) |
| 25 | distance_apart | (3,11),(15,4),(-3,2),(0,0),(5,5),(-8,-2),(100,1),(2.5,1),(0,-7),(9,10) | negatives allowed |
| 26 | clamp | 120, -5, 64, 0, 100, 101, -1, 1, 99, 50 | boundaries both sides of 0 and 100 |
| 29 | gcd | (54,24),(35,15),(81,27),(17,5),(12,12),(1,9),(100,75),(13,26),(270,192),(9,1) | positive |
| 30 | is_prime | 17, 21, 2, 3, 4, 9, 25, 29, 97, 91 | n ≥ 2 |
| 31 | month_calendar | (30,3),(1,0),(1,6),(31,0),(28,0),(31,6),(30,1),(29,2),(31,5),(7,0) | days 1–31, first_weekday 0–6; cover blanks else-branch (fw ≥ 2) and ending-on-Saturday (final `if row != ""` false) |
| 32 | collatz_steps, longest_collatz_below | collatz_steps(18), longest_collatz_below(20), collatz_steps(1), longest_collatz_below(2), collatz_steps(27), longest_collatz_below(10), longest_collatz_below(100), collatz_steps(7), collatz_steps(16), longest_collatz_below(30) | n ≥ 1, limit ≥ 2; keep limits ≤ ~1000 for timeout |

---------------------------------------------------------------------------------------------------------------------

## 4. Domains (S = needs a C.4 domain-script check; cases-check cannot see it)
Unit 04: 1, 3, 4 positive; 2 `last ≥ 0` (S); 5 n ∈ {1..10} exactly → cases are {1..10} (S); 6, 11, 15, 16, 17, 24, 27 n ≥ 1;
7, 31, 32 n ≥ 1; 8, 30, 34 a, b ≥ 1; 9 last_score ≥ 1; 10, 29 start ≥ 1 (S); 12 n ≥ 1 with nonzero last digit, or add a
leading-zero sentence (U02 21 precedent) (S); 13 n ≥ 1, both branches; 14 value ≥ 1, limit ≥ 2·value (avoid "1 doublings") (S);
18 n ≥ 1 (n = 0 leaves a trailing space) (S); 19 1 ≤ limit < 10000 (S); 20, 21, 22, 23 given ≥ 1 (S); 25 deposit ≥ 1, weeks ≥ 1 (S);
26 limit ≥ 2 (S); 28 secret ∈ 1..100, recommend ≠ 50 ("1 guesses") (S); 33 1 ≤ count ≤ 16 (S).
Unit 07: 3 divisor > 0; 5 n ≥ 1; 6 n ≥ 0; 8 n ≥ 1; 10/29 positive; 11 positive; 12/30 is_prime n ≥ 2 (S); 13 1–39 (S);
14 month 1–12 (S); 15 number 0–6, first_weekday 0–6 (S); 23 n ≥ 1; 24 integer c (S); 31 days 1–31, first_weekday 0–6 (S); 32 limit ≥ 2.
