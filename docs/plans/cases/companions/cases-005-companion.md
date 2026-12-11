# cases-005 planning support — units 6, 8, 11 and 12 (read-only investigation)

Source: worktree `wt-cases4` at `783aa287` (feature/cases-004). Dumps:
`scratchpad/inv/unit-{06-turtle-geometry,08-randomness,11-dictionaries,12-files}-{exercises,solutions}.txt`.
Mechanism facts used (tools/cases.py; runner/py/case_norm.py; tools/export/answers.py; design 015 D1–D3):
- expression export: the solution cell's top-level import/def/class + constant assignments run, then `setup`, then `expr`.
  A top-level `random.seed(4)` statement in a solution cell is **not** run (it is not an import, def or constant).
- every case starts with `CASE_PRELUDE` = `random.seed(case_seed(n))`, and `case_seed(n) == n` (case_norm.py:361-374), in the export and in the browser.
  In the browser, the student's whole cell (including their sample calls and any top-level `random.seed(4)`) runs after the prelude and before `expr`.
- isolation: each case runs in a fresh `TemporaryDirectory` (answers.py:1256) holding only the item's mounted files and the entry's `files:`.
  Calls inside one case share that directory.
- `_safe_path` (cases.py:137-141) checks only `files:` keys (relative, no `/` prefix, no `\`, no empty or dot-leading segment). **Paths written inside `expr` strings are not checked by any tool.**
- rule 8 (`globals_read`) excludes builtins, so `open("p.txt").read()` in an `expr` needs no setup (checked: `globals_read('(f([1], "a.txt"), open("a.txt").read().splitlines())') == ['f']`).
- `canonical()` sorts dict entries by key: **the key order of a returned dict is never observed**. Input-dict order (ties, "dictionary order") is preserved, because the dict literal is in the `expr`.
- floats: 9 significant digits; floats formatted *inside a returned string* (U11 28 `f"{name} {average}"`, U12 none) are not rounded, so choose exact averages.
- No `answer_format` metadata on any exercise in units 6, 8, 11, 12 (checked).

Counts confirmed:
- **Unit 6: 18 exercises, 0 case-able** — every one is `check-self` (turtle). No `cases.yaml` entries; `complete: true` with no entries (as unit 13's self-check items are simply absent).
- **Unit 8: 17 of 20** (self: 7, 16, 17 — turtle).
- **Unit 11: 27 of 28** (predict: 21).
- **Unit 12: 27 of 28** (predict: 24).
All case-able items are `check-asserts` → expression form.

---------------------------------------------------------------------------------------------------------------------

## 1. Rewrites (D1)

### U08 Ex 8 *Die Face Art* — small domain (6 inputs) → MUST
- New signature **`die_face(n, pip)`**: `pip` is the one character drawn for each pip (the rows use `.` for blanks). The six patterns are unchanged with `o` read as "the pip".
- Statement: "Define `die_face(n, pip)` for faces 1 through 6 and a one-character `pip` that is not `.`. … these rows, where `o` stands for `pip`: …".
- Samples: `die_face(1, "o") -> "...\n.o.\n..."`, `die_face(5, "o") -> …`, `die_face(6, "o") -> …` (results unchanged); add `die_face(4, "#") -> "#.#\n...\n#.#"` so the pip's role is visible.
- Starter comment `# Define die_face(n, pip), then try all sample calls.`; real version reads a face and a pip character.
- Solution (separate session): rows built by concatenation (`pip + "." + pip`, `"." + pip + "."`, `".." + pip`); concept closure unchanged (unit 1 concatenation, unit 3 if/elif).
- `also_check` "Use an `if`/`elif` chain on `n`" stays.

### U08 Ex 9 *Roll Until Six* — small domain (target 1–6) → MUST
- Under seed 4 the six results are `[3, 1, 2, 5, 12, 4]` (target 1…6): only 6 valid cases.
- New signature **`rolls_until(target, seed)`**: "Inside the function, call `random.seed(seed)` before the first roll." Sample `rolls_until(6, 4) -> 4` and `print("Rolls:", rolls_until(6, 4)) -> Rolls: 4` (unchanged results).
- The unit header's "call `random.seed(4)`" gets "(Exercise 9 uses the seed it is given)".
- Measured results (target 1…6): seed 1 `[3,1,4,6,2,9]`, seed 2 `[1,5,4,17,10,6]`, seed 3 `[10,1,5,7,2,8]`, seed 5 `[9,11,2,10,1,3]`, seed 6 `[2,7,4,3,1,8]`, seed 7 `[5,2,1,3,7,4]` — ample distinct results.
- Alternative (judgment, not recommended): a `times` parameter (roll until the target has appeared `times` times) keeps seed 4 but changes the task more.

### U11 Ex 1 *Planet Day Lookup* — small domain (3 keys) → MUST
- Recommended: keep the in-function dictionary `{'Mercury': 4223, 'Earth': 24, 'Mars': 25}` and the square-bracket lookup; add **`days`**: `day_hours(planet, days)` returns `hours[planet] * days` (Earth hours in `days` of that planet's days). Samples `day_hours("Earth", 1) -> 24`, `day_hours("Mars", 2) -> 50`, `day_hours("Mercury", 1) -> 4223`. Domain: `planet` is one of the three keys; `days` a whole number ≥ 0. Real version reads a planet and a day count. `also_check` unchanged.
- Alternatives: (b) enlarge the table to ten bodies (8 planets + Moon + Pluto) — exactly 10 valid inputs, no slack, and adds factual-accuracy burden; (c) pass the dictionary in — duplicates Ex 2 and drops the "make the dictionary" skill.
- Its statement sentence "Each sample uses a key that exists." becomes the domain sentence "`planet` is always one of the three keys."

### U12 Ex 22 *Fix the Missing File* and Ex 23 *Fix the Write Mode* — constant result → MUST
- Both write a fixed text, so only `path` varies and all 10 results are identical (rule 4).
- Ex 22: **`read_saved(score, path)`** writes `f"{score}\n"` with `"w"`, reopens with `"r"`, returns the stripped text. Sample `read_saved(12, "ex22_scores.txt") -> "12"` plus a separate `print(read_saved(12, "ex22_scores.txt")) -> 12`. The broken program and its error stay verbatim.
- Ex 23: **`write_score(score, path)`** (same shape; the repair is the `"w"` mode). Sample `write_score(5, "ex23_mode.txt") -> "5"` plus a separate print line. Broken program verbatim.
- Renaming is needed because `read_saved_twelve(12, …)`/`write_five(…)` would contradict the new parameter. Number, title, task (repair: create the file first / write in `"w"`) and concepts are unchanged. `also_check` texts ("writes `12` and a newline", "The repaired call prints `12`") are rewritten to name `score` (§2).
- Domain: `score` is an integer.

### Not rewrites, but checked
- **U08 random functions all reseed** (`random.seed(4)` as their first statement; Ex 11 reseeds once per bar inside its total loop). Ex 8 and Ex 13 use no randomness. **No function relies on the case seed**, so every expected result is independent of `case_seed(n)`. The case prelude only matters to a student function that *fails* to reseed.
- **The reseed trap (MUST, cases + header):** a student who writes `random.seed(4)` once at the top of the cell (the header's "Seeded functions begin with `import random` and call `random.seed(4)`" invites this) and never reseeds inside the function passes **every** single-call case in the browser (their top-level seed runs after the prelude) as long as they print no samples. Measured: top-level-seed mutant `roll_total(4), roll_total(4)` → `12, 11`. So every randomised U08 exercise (1–6, 9, 10, 11, 12, 14, 15, 18, 19, 20) needs **at least one case with two calls in one `expr`**, e.g. `(roll_total(4), roll_total(4))` or `(roll_total(7), roll_total(3))`. The header sentence becomes: "Each seeded function calls `random.seed(4)` itself, as its first step inside the function, so every call — not only the first — repeats the samples."
- **Exact random-call sequence:** the cases replay seed 4, so a student must make exactly the specified random calls, in order and in number. CPython equivalences mean `random.randint(0, 1)` ≡ `random.choice(range(2))`, `randint(1, 20)` ≡ `choice(range(1, 21))`, `alphabet[randint(0, 31)]` ≡ `choice(alphabet)` (verified for the first; all use `_randbelow`), so those variants pass; `random.random()` or `randrange` with a step does not. Add to the header: "The checks replay seed 4, so make exactly the random calls the specification names, in that order." Ex 6's x-then-y order is stated; Ex 11's two calls per pair are stated.
- **U08 small result ranges (keep, no rewrite):** Ex 12 `pig_turn(goal)` under seed 4 gives only `2` (goal 1–2), `5` (3–5) and `0` (≥ 6); Ex 10 `longest_heads` gives 0, 1, 3, 4 (4 for every n ≥ 10). Inputs are unbounded, so 10 distinct cases with non-identical results exist (D1 is about distinct inputs). Judgment: Ex 12 could also take a `seed` parameter like Ex 9 for richer cases; not required.
- **U12 file exercises:** every function writes its own path (`"w"`) before reading it, so **no `files:` entry is needed**, and the case directory is fresh per case. Student sample calls in the browser create the sample-path file before `expr` runs; that is harmless for correct code (initial `"w"`), and it helps expose an `"a"`-for-`"w"` mutant when a case reuses the sample path.

---------------------------------------------------------------------------------------------------------------------

## 2. Complete sample-text sweep

### Unit 8
| Ex | Where | Exact text | Proposed |
|---|---|---|---|
| hdr | cell [0] | "Seeded functions begin with `import random` and call `random.seed(4)` before their first choice, so the samples repeat." | "Each seeded function calls `random.seed(4)` itself, as its first step inside the function, so every call repeats the samples (Exercise 9 uses the seed it is given). The checks replay that seed, so make exactly the random calls the specification names, in that order." (MUST, §1 trap) |
| 5 | spec | "Seed with 4 and count rolls from `random.randint(1, 6)` that are divisible by 2." (never says how many rolls) | "Seed with 4, roll `random.randint(1, 6)` exactly `trials` times, and count the rolls divisible by 2." Domain: `trials` ≥ 0. |
| 8 | spec, samples, starter, real version | §1 rewrite | §1 |
| 9 | spec, samples, starter, real version, also_check | "Inside the function, call `random.seed(4)` before a choice." | §1 (`random.seed(seed)`); `also_check` texts unchanged |
| 19 | spec | (no domain for `n`; `n = 0` divides by zero) | add "`n` is from 1 through 20" |
| 4 | spec | "Assume `target` is from 1 through 6." | keep (domain) |
| 9, 10, 12–15, 20 | spec | "The real program prints `Rolls: <count>`" etc., samples already split into `f(x) -> v` and `print(...) -> …` | keep (no print-inside-function trap; 11 and 20 "The real program prints the returned string/it") |
| 16, 17 | samples | `random.seed(4); sides = …` | check-self, not case-able; keep |
Clean: 1, 2, 3, 6, 10, 11, 12, 13, 14, 15, 18, 20 (sample calls are examples).

### Unit 11
| Ex | Where | Exact text | Proposed |
|---|---|---|---|
| 1 | spec | "Each sample uses a key that exists." | §1 rewrite; domain sentence "`planet` is always one of the three keys" |
| 1 | starter | "# Define day_hours(planet), then try all three sample calls." | `day_hours(planet, days)` |
| 7 | spec | "The sample scores are unique." (sample-scoped; reads as if other inputs may tie) | "The scores are unique." (domain; cases use unique scores — with ties `[score, name]` would sort by name, which the statement never promises) |
| 8 | spec | "For each uppercase letter, append its code" | add domain "The message uses only the table's six letters." |
| 27 | spec | — | add "The message holds only codes from the table, separated by single spaces." |
| 20 | spec | "Use it to repair the printed lookup" + samples already split | keep; the function returns (spec says "to return"), the print is top-level |
| hdr | cells [0]/[1] | "try every worked sample call" | keep |
Clean: 2–6, 9–19, 22–26, 28 (every remaining domain is already a sentence: 4 non-empty/non-negative, 11 unique values, 13 all priced, 17/26 unique winner, 18 positive total, 28 non-empty lists). Real-version lines: only Ex 1 changes. Print traps: none (no U11 statement asks for a print beside a returned value except Ex 20, already split).

### Unit 12
| Ex | Where | Exact text | Proposed |
|---|---|---|---|
| 1–23, 25–28 | spec | "Use `exN_….txt`." (27 statements; Ex 22 "Use `ex22_scores.txt` for your function.") | MUST: "The samples use `exN_….txt`; your function must save to whatever `path` it is given." Cases vary the path and observe that file (§3), so a function that hard-codes the sample filename fails. One header sentence in cell [1] may carry the second half; each statement keeps "The samples use …". |
| 14 | spec, sample, also_check | "In the stand-in and real program print `f\"Average: {average}\"`." / "`saved_average([70, 80, 96], …) -> 82.0; printed: Average: 82.0`" | MUST (print trap; a literal reader prints inside the function and `expr` stdout is hashed → 0/10): "Outside the function, print `f\"Average: {saved_average(...)}\"`; `saved_average` itself does not print." Split the sample into `saved_average(…) -> 82.0` and `print(f"Average: {saved_average(…)}") -> Average: 82.0`. `also_check` follows. |
| 22 | spec, sample, also_check | "The repaired call prints `12`." / "`-> \"12\"; printed: 12`" | MUST (same trap + rewrite): "Outside the function, `print(read_saved(12, \"ex22_scores.txt\"))` shows `12`; `read_saved` itself does not print." Split sample. |
| 23 | spec, sample, also_check | "The repaired call prints `5`." / "`-> \"5\"; printed: 5`" | MUST: same pattern with `write_score`. |
| 16, 17 | spec | — | add domain "`source` and `target` are different paths" (same path: `"w"` on the target truncates the file being read) |
| 27 | spec | — | add "`path_a` and `path_b` are different paths" |
| 24 | sample | "printed on two lines: 2 / 3" | predict, not case-able; keep |
| hdr | cell [0] | "Every file exercise supplies its own known data before reading, so you can run it again safely." | keep |
Clean otherwise: 4, 5, 26 "at least one score", 10 "at least one record in `name,points` form … 0 or more", 12 "nonempty", 28 "at least three starting scores" are domains.
Statement code blocks: the U12 22/23 broken programs and 24's traced program are verbatim and stay; no statement code block mirrors a starter (all starters are one comment line), so only the comment lines of U08 8, 9, U11 1, U12 22, 23 change.

---------------------------------------------------------------------------------------------------------------------

## 3. Ten-case sketches (case 1 = the first worked sample call)

General: no function in these units reads a module global → plain `expr`; `setup` only to observe mutation.
**Printing functions:** none in units 8, 11, 12 (all return). Stand-in prints are top-level, never hashed.

### Unit 8 (17) — every randomised entry includes ≥ 1 two-call case (reseed trap, §1)
| Ex | Under test | Case sketch | Subtlety / coverage |
|---|---|---|---|
| 1 | roll_total | 4, 7, 10, 1, 2, 3, 20, 50, `(roll_total(4), roll_total(4))`, `(roll_total(7), roll_total(3))` | rolls ≥ 1 |
| 2 | count_heads | 6, 14, 20, 1, 0, 2, 9, 40, `(count_heads(6), count_heads(6))`, 100 | tails branch needs flips ≥ 2 |
| 3 | bonus_score | 5, 8, 12, 1, 0, 2, 3, 30, two-call, 100 | 1 → −1 (the `else`) |
| 4 | count_targets | (12,3), (30,6), (50,1), (1,2), (1,1), (6,5), (20,4), (100,2), two-call `(count_targets(12,3), count_targets(12,4))`, (0,6) | target 1–6 |
| 5 | even_percent | 10, 25, 100, 0, 1, 3, 7, 40, two-call, 1000 | 0 → 0.0 (`max(trials,1)`) |
| 6 | estimate_pi | 20, 200, 2000, 0, 1, 2, 5, 50, two-call `(estimate_pi(20), estimate_pi(20))`, 500 | floats rounded |
| 8 | die_face (rewritten) | (1,"o"), (5,"o"), (6,"o"), (2,"o"), (3,"*"), (4,"#"), (1,"@"), (6,"x"), (2,"O"), (5,"+") | all 6 branches; pip ≠ "." |
| 9 | rolls_until (rewritten) | (6,4), (5,4), (1,4), (2,4), (4,2), (6,1), (1,3), (3,1), (2,5), two-call `(rolls_until(6,4), rolls_until(6,4))` | target 1–6; any seed |
| 10 | longest_heads | 20, 0, 1, 3, 8, 9, 10, 40, 100, two-call `(longest_heads(20), longest_heads(8))` | results 0, 1, 3, 4 |
| 11 | two_dice_histogram | 36, 0, 1, 2, 5, 10, 12, 100, 360, two-call `(two_dice_histogram(1), two_dice_histogram(1))` | reseed per bar; a once-only reseed mutant fails 36 |
| 12 | pig_turn | 20, 2, 1, 3, 5, 6, 4, 100, 7, two-call `(pig_turn(20), pig_turn(3))` | results only 0/2/5 (§1); both branches by 1 and 20 |
| 13 | first_player_wins | 12, 13, 4, 1, 2, 3, 8, 15, 100, 0 | no random; boundary multiples of 4 |
| 14 | flips_to_streak | 3, 2, 1, 4, 5, 6, 7, 8, 9 (855 flips, fast), two-call `(flips_to_streak(3), flips_to_streak(3))` | keep length ≤ 9 |
| 15 | average_roll | 10, 1, 2, 3, 4, 8, 16, 100, two-call, 7 | float result (`2.0`); rolls ≥ 1 |
| 18 | highest_roll | 3, 10, 30, 1, 0, 2, 5, 100, two-call `(highest_roll(3), highest_roll(3))`, 1000 | 0 → 0 |
| 19 | count_multiples | (10,4), (25,5), (40,3), (1,4), (5,1), (20,20), (30,2), (0,7), two-call `(count_multiples(10,4), count_multiples(10,4))`, (100,7) | n 1–20 (§2) |
| 20 | random_password | 6, 2, 0, 1, 3, 10, 20, 32, two-call `(random_password(6), random_password(6))`, 50 | 0 → "" |

### Unit 11 (27)
Mutation/new-dict observation `setup: d = {...}`, `expr: (f(d, …), d)`: **2** and **20** ("do not change the dictionary": a missing name, mutant `d[name] = 0`/`setdefault`), **11** and **18** ("new dictionary": in-place mutant), plus the cheap ones **7** (input dict), **22** (mapping), **28** (score lists not sorted in place).
| Ex | Under test | Case sketch | Subtlety |
|---|---|---|---|
| 1 | day_hours (rewritten) | ("Earth",1), ("Mars",2), ("Mercury",1), ("Earth",0), ("Mars",1), ("Mercury",3), ("Earth",7), ("Mars",10), ("Mercury",2), ("Earth",365) | keys only (a missing key is a KeyError in the reference too) |
| 2 | snack_count | 3 samples, ({"a":0},"a"), ({"a":1},"A"), ({"x":2,"y":3},"y"), ({"k":-1},"k"), ({"p":4},""), 2 tuple cases (present key, missing key) | missing → 0; zero-valued present key |
| 3 | total_supplies | 3 samples, {"a":0}, {"a":1,"b":1}, {"x":100,"y":-5}, {"p":3,"q":4,"r":5,"s":6}, {"z":42}, {"a":0,"b":0}, {"m":7,"n":13} | empty → 0 |
| 4 | busiest_station | 3 samples, {"A":0}, {"A":0,"B":0}, {"A":1,"B":2,"C":3}, {"A":3,"B":2,"C":1}, {"A":5,"B":9,"C":9}, {"X":2,"Y":8,"Z":8,"W":1}, {"P":10,"Q":11} | ties → first; 0 counts beat −1 |
| 5 | word_counts | 3 samples, ["a"], ["A","a","b","B","b"], ["Hi","hI"], ["x","y","z"], ["Dog","CAT","dog","cat","Dog"], [""], ["MiXeD"] | key order unobservable (canonical) |
| 6 | shelve_by_first | 3 samples, ["a"], ["ab","ac","ad"], ["Apple","apple"], ["b","a","b"], ["x1","y2","x3","y4"], ["zebra"], ["one","two","three","four"] | non-empty words; case-sensitive keys; in-group order observed |
| 7 | score_board | 3 samples, {"A":-1}, {"A":2,"B":1}, {"Z":0,"Y":5,"X":3}, {"A":100,"B":10,"C":1}, {"Ana":7}, {"P":4,"Q":-4}, tuple `(score_board(s), s)` | unique scores (§2) |
| 8 | to_morse | 2 samples, "", "A", "E", "TEN", "NEAT", "STONE", "AAA", "OASES" | table letters only |
| 9 | roman_to_int | 2 samples, "I", "IV", "IX", "XL", "XC", "CXLIV", "LVIII", "CCCXC" | all three branches (needs ≥ 2 symbols with a subtraction) |
| 10 | tally_chart | sample, "", "a", "aaa", "abc", "abab", "banana", "zzzyz", "mississippi", "ab" | first-appearance order observed in the string |
| 11 | invert | sample, {}, {"a":"b"}, {"x":1,"y":2}, {1:"one",2:"two"}, {"k":"v","v":"k"}, {"cold":"C"}, {"a":True,"b":False}, {"p":"q","r":"s","t":"u"}, tuple `(invert(m), m)` | unique values; key order unobservable |
| 12 | is_anagram | 2 samples, ("",""), ("a","a"), ("ab","ba"), ("aab","abb"), ("abc","abcd"), ("Tea","eat"), ("evil","vile"), ("aabbcc","abcabc") | case-sensitive |
| 13 | cart_total | sample, ({"a":1},[]), ({"a":1},["a"]), ({"a":2,"b":3},["b","b","b"]), ({"x":0},["x","x"]), ({"p":5,"q":7},["q","p"]), ({"a":1,"b":10,"c":100},["a","b","c"]), ({"z":-3},["z"]), ({"k":4},["k","k","k","k"]), ({"m":9},["m","m"]) | every item priced |
| 14 | luhn_valid | 2 samples, "", "0", "18", "59", "4539578763621486", "1234567812345678", "79927398711", "00" | digits only; `digit > 9` needs a doubled digit ≥ 5 at an odd position |
| 15 | parse_records | sample, [], ["A 1"], ["A 1","A 2","A 3"], ["A 5","B 5"], ["X -2","X 2"], ["Bo 0"], ["P 10","Q 20","P 30","Q 40"], ["Z 7","Y 8"], ["A 100"] | `name score`, int score |
| 16 | group_by_length | sample, [], ["a"], ["ab","cd"], ["a","bb","ccc"], ["ccc","a","bb","a"], ["", "x"], ["same","size","word"], ["hi","hello","yo"], ["one"] | in-group order |
| 17 | top_letter | sample, "a", "aab", "abb", "zzz", "banana", "missssippi", "abcc", "xyzzy", "hello" | unique winner ("mississippi" ties s/i — out of domain) |
| 18 | percentages | sample, {"a":1}, {"a":1,"b":1}, {"a":1,"b":3}, {"a":1,"b":2}, {"x":0,"y":5}, {"p":3,"q":3,"r":2}, {"a":7,"b":1}, {"m":10,"n":30}, tuple | floats rounded by canonical (1/3 fine) |
| 19 | translate | sample, ("",{}), ("a",{}), ("a",{"a":"b"}), ("a a",{"a":"x"}), ("x y z",{"y":"Y"}), ("hi there",{"hi":"hola","there":"alli"}), ("red",{"Red":"rojo"}), ("  spaced  out ",{"out":"fuera"}), ("cat dog",{"cat":"dog","dog":"cat"}) | split collapses spaces |
| 20 | safe_stock | sample `safe_stock({"nails": 40}, "screws")`, ({"nails":40},"nails"), ({},"x"), ({"a":0},"a"), ({"a":1,"b":2},"b"), ({"a":1},"A"), ({"k":-5},"k"), ({"p":3},""), 2 tuple cases | debug; as Ex 2 |
| 22 | sorted_keys | sample, {}, {"a":1}, {"b":1,"a":2}, {"B":1,"a":2}, {"x":0,"y":0,"z":0}, {"pear":1,"apple":2,"fig":3}, {"10":1,"9":2}, {"same":5}, tuple | string keys only (mixed int/str keys raise on `.sort()`) |
| 23 | low_stock | sample, ({},5), ({"a":5},5), ({"a":4},5), ({"a":1,"b":2,"c":3},3), ({"a":9,"b":0},1), ({"x":-1},0), ({"p":10,"q":20},100), ({"p":10},0), ({"z":2,"y":1,"x":0},2) | strict `<`; order observed |
| 24 | missing_prices | sample, ({},[]), ({},["a"]), ({"a":1},["a"]), ({"a":1},["b","b"]), ({"a":1,"b":2},["c","a","d"]), ({"x":0},["X","x"]), ({"p":1},["q"]), ({"m":2},["m","n","m","n"]), ({"a":1,"b":1},[]) | repeats kept |
| 25 | qualifiers | 3 samples, ({},5), ({"A":5},5), ({"A":4},5), ({"A":1,"B":2,"C":3},2), ({"X":0},0), ({"P":-1,"Q":1},0), ({"Z":10,"Y":20,"X":30},25) | `>=` boundary |
| 26 | word_winner | 3 samples, ["a","A","b"], ["B","b","B","c"], ["x","y","y"], ["Up","up","UP","down"], ["one","two","two"], ["Zed","zed","alpha"], ["q","Q","q","r","R"] | unique winner |
| 27 | from_morse | sample, "", ".", "-", ".- -. -", "... --- ...", "--- -. .", "- . .- ...", ". . .", "-. --- - ." | table codes only |
| 28 | report_card | sample, {"A":[1]}, {"A":[1,2]}, {"B":[4],"A":[2]}, {"a":[3],"B":[5]}, {"Zed":[90,91],"Amy":[80,85,90,95]}, {"X":[0,0,0]}, {"Q":[7,8,9,10]}, {"Mo":[50,51]}, tuple `(report_card(s), s)` | exact averages (x.0/x.5/x.25); uppercase sorts before lowercase |

### Unit 12 (27) — observe the return **and the file**
General U12 recipe:
- Case 1 is the sample call with the sample path (plain expr).
- **At least 3 cases use a non-sample path and observe the file**: `(f(…, "r2.txt"), open("r2.txt").read().splitlines())`. This fails a function that hard-codes the sample filename (FileNotFoundError) or skips the write and computes from the list. Use `.read()` (exact bytes) only where the spec pins the bytes: Ex 1 (already returned), 7 (`f"{name}\n"`), 18 (`LOG` + newline, event + newline), 22/23 (`score` + newline). Elsewhere `.splitlines()` tolerates a missing final newline.
- **At least 1 double-call case on one path** for every exercise whose first write is `"w"`: `(f([1, 2], "p.txt"), f([3], "p.txt"))` catches an `"a"`-for-`"w"` mutant in the export and the browser alike.
- Paths in `expr` are bare relative names matching `_safe_path` (e.g. `"r2.txt"`, `"p.txt"`; no `/`, no leading `.`, no `..`); the tool does not check them (§4).
- **Reading cannot be observed** (a student who writes the file but returns a value computed from the list passes): stays an `also_check`/reviewer item. Where the spec strips, a value with surrounding spaces makes the reload differ from the list (used in Ex 9, 12, 17 below).
| Ex | Under test | Case sketch (beyond case 1 / file-observing / double-call) | Subtlety |
|---|---|---|---|
| 1 | score_text_with_header | samples 2–3, [], [0], [-5, 5], [1,2,3,4,5]; file obs ×2 (`.read()`); double-call | `[]` → header only |
| 2 | score_list_round_trip | samples, [], [0], [-3, 7], [1, 1, 1, 1]; file obs ×3; double-call | integers |
| 3 | saved_ticket_report | samples, ([],5), ([5],5), ([4],5), ([0,10,20],10), ([-1,1],0); file obs; double-call | `>=` boundary |
| 4 | saved_score_summary | samples, [-4], [3,3,3], [1,2,3,4], [10,-10]; file obs; double-call | non-empty |
| 5 | highest_saved_score | samples, [5,4,3], [3,4,5], [-9,-2,-5], [7,7]; file obs; double-call | best = first / last / middle |
| 6 | player_record_summary | samples, ("A",0,0), ("Bo",10,-5), ("Kai Lee",2,30), ("Q",99,1000); file obs `.read().splitlines()`; double-call | name has no newline; level/points ints |
| 7 | save_and_find_player | samples, ([],"A"), (["A"],"A"), (["A","A"],"A"), (["Kai"],"kai"), (["A","B","C"],"C"), (["Jo","Joe"],"Jo"); file obs `.read()`; double-call | early return; `[]` → not found |
| 8 | append_round_trip | sample, ([],1), ([0],0), ([1,2,3],-4), ([5],5); file obs ×3; double-call `(f([1],2,"p.txt"), f([3],4,"p.txt"))` → second must be `[3, 4]` | `"w"` then `"a"` |
| 9 | map_round_trip | sample, [], ["#"], ["..",".."], ["#.# "] (trailing space stripped on reload), ["a","b","c","d"]; file obs; double-call | strip changes a padded row |
| 10 | best_team | sample, ["A,0"], ["A,5","B,5"], ["A,1","B,2"], ["A,2","B,1"], ["X,0","Y,0","Z,1"], ["Long Name,30","B,29"]; file obs; double-call | ties keep first; points ≥ 0 |
| 11 | long_word_count | sample, [], [""], ["abc"], ["abcd"], ["a bb ccc dddd eeeee"], ["  wide   spaced words  "]; file obs; double-call | `> 3` boundary |
| 12 | longest_line | sample, ["a"], ["ab","cd"], ["a","bb","ccc"], ["ccc","bb","a"], ["  x  ","yy"] (stripped "x" < "yy"); file obs; double-call | ties first; strip before length |
| 13 | numbered | sample, [], ["a"], ["x","y"], ["", "z"], ["one two","three"]; file obs; double-call | `[]` → "" |
| 14 | saved_average | sample, [5], [1,2], [1,2,3,4], [-2,2], [7,8]; file obs; double-call | float; non-empty; stand-in print not in function (§2) |
| 15 | grade_report | sample, [], [90], [89], [80], [79], [70], [69,100]; file obs; double-call | all four bands + boundaries |
| 16 | shout_copy | sample, [], ["a"], ["MiXeD"], ["x y","z"], ["1st place!"]; obs both files `open(s).read().splitlines(), open(t).read().splitlines()` ×3; double-call | distinct source/target |
| 17 | keep_todo | sample, [], ["done"], ["TODO"], ["todo x"], ["  TODO pad"] (stripped text kept), ["TODO a","TODO b"]; obs both files ×3; double-call | case-sensitive; distinct paths |
| 18 | log_events | sample, [], ["a"], ["x","y"], ["LOG"], ["one two"]; file obs `.read()` ×3; double-call `(f(["a"],"p.txt"), f(["b"],"p.txt"))` → `['LOG','b']` | header rewrite |
| 19 | first_long_word | sample, ([],1,…), (["a"],1), (["a"],2), (["ab","cd"],2), (["x","yyy"],0), (["abc"],4); file obs; double-call | `"none"` fallback; `>=` |
| 20 | line_of | 2 samples, ([],"A"), (["A"],"A"), (["A","B","A"],"A"), (["a"],"A"), (["P","Q","R","S"],"S"); file obs; double-call | first match; −1 |
| 21 | chart_from_file | sample, [], [0], [1], [0,2,0], [5,4,3,2,1]; file obs; double-call | values ≥ 0 |
| 22 | read_saved (rewritten) | sample (12,"ex22_scores.txt"), (0,…), (-7,…), (100,…), (5,…); `(read_saved(9,"a.txt"), open("a.txt").read())` ×3; double-call `(read_saved(1,"p.txt"), read_saved(2,"p.txt"))` | file bytes `"9\n"` |
| 23 | write_score (rewritten) | as 22 | the repair is `"w"` |
| 25 | replace_and_load_scores | 3 samples, ([],[1]), ([1],[]), ([1,2,3],[1,2,3]), ([5],[6]); file obs ×2; double-call | `([1],[])` → `[]` |
| 26 | saved_total_and_best | 3 samples, [-5], [-3,-1,-2], [4,4], [1,2,3,4]; file obs; double-call | best first/last |
| 27 | merge_files | sample, ([],[]), ([1],[]), ([],[1]), ([3,1],[2]), ([5,5],[5]), ([-1,10],[0]); obs both files + `(merge_files(a,b,pa,pb), a, b)` with setup lists (input lists unsorted, not mutated); double-call | distinct paths |
| 28 | update_high_scores | sample, ([1,2,3],0), ([1,2,3],4), ([5,5,5],5), ([10,20,30,40],25), ([3,1,2],2); file obs (top three); `setup: s=[…]`, `(update_high_scores(s, 9, "p.txt"), s)` (mutant appends to `s`); double-call | ≥ 3 scores; ties |

---------------------------------------------------------------------------------------------------------------------

## 4. Domains (S = needs a C.4 domain-script check; cases-check cannot see it)
Unit 8: 1, 15 rolls ≥ 1 (S); 4 target 1–6 (S); 5, 6, 18 trials ≥ 0; 8 n 1–6, pip one character not `.` (S); 9 target 1–6 (S), seed an int; 14 length 1–9 (keep the loop short); 19 n 1–20 (S, new sentence); 12 goal ≥ 1; 20 length ≥ 0.
Unit 11: 1 planet ∈ the 3 keys, days ≥ 0 int (S); 4 non-empty, counts ≥ 0 (S); 6 words non-empty (S); 7 unique scores (S); 8 letters ⊂ AENOST (S); 9 valid numerals over IVXLC (S); 11 unique values (S); 13 every item priced (S); 14 digits only (S); 15 `name score` with int score (S); 17, 26 unique winner (S); 18 non-empty, positive total (S); 22 string keys; 27 codes from the table (S); 28 non-empty score lists (S).
Unit 12: every text value has no newline (S); 2–5, 8, 14, 15, 21, 22, 23, 25–28 integer values (S); 4, 5, 12, 14, 26 non-empty (S); 10 one comma, points ≥ 0 (S); 16, 17 source ≠ target, 27 path_a ≠ path_b (S); 21 values ≥ 0 (S); 28 ≥ 3 scores (S); **every path in an `expr` is a bare relative name satisfying `_safe_path`** (S — a new C.4 check, since `tools/cases.py` only validates `files:` keys).

## Awkward items
1. **U08 reseed trap** (header MUST + a two-call case in all 14 randomised entries; named mutant "seed once at top level" must fail ≥ 1 case).
2. **U12 hard-coded path / skipped file**: return values alone cannot see it; file-observing cases with non-sample paths plus the "The samples use …" rewording are needed (named mutants: hard-coded sample filename; return computed from the list without writing; `"a"` for the first `"w"`). Reading the file stays unobservable.
3. **Three print traps**: U12 14, 22, 23 (`printed:` samples).
4. **Rewrites rename two functions** (U12 22 `read_saved`, 23 `write_score`) and add parameters to U08 8, 9 and U11 1; the solutions session must change those five cells.
5. Dict key order in returned dicts is unobservable (canonical sort); no specification currently depends on it.
