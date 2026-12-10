# cases-004 planning support — units 9, 10 and 13 (read-only investigation)

Source: worktree `wt-cases3` at `5548c500` (feature/cases-003). Dumps:
`scratchpad/inv/unit-{09-strings,10-lists,13-objects}-{exercises,solutions}.txt`.
Mechanism facts used (tools/cases.py; design 015 D3):
- expression export: the solution cell's top-level import/def/class + constant assignments run, then `setup`, then `expr`;
  hashed = stdout during setup+expr + canonical(expr value). Student top-level output (sample calls, stand-in prints) is shown, never hashed.
- rule 8: `setup` must bind every global `expr` reads (solution defs aside). Setup names must not shadow a solution function.
- canonical() raises on a default object repr (also on a bound method): unit-13 cases never return an object; they observe
  method results or attributes.
- rule 5 coverage = every executable line of the function/method bodies across the 10 runs.
- No `answer_format` metadata exists on any unit-9, 10 or 13 exercise (checked). No case-able solution cell in these units has
  a top-level constant assignment (the `sample = [...]` / `scores_to_sort` lines are in check-self Ex 4, 10, 14, 36 of unit 10).

Counts confirmed: unit 9 29/29, unit 10 32/37 (self: 4, 10, 14, 36, 37), unit 13 4/24 (8, 16, 18, 19). All `check-asserts` → expression form.

---------------------------------------------------------------------------------------------------------------------

## 1. Rewrites

**None needed (D1 cases 1–5 checked):**
- zero-arg functions: none (every function takes arguments; unit-13 classes take constructor args).
- global state: none; no function reads a module global, so **no case needs `setup` for rule 8** except where we choose a setup to observe mutation (below).
- all-identical results / small domains: none; every function has an unbounded input space with varied results.
- randomness: none.
- solution ignores its input: none.
- functions that mutate their inputs: U10 16 `after_rush` and U10 24 `drop_seven` (by design) — handled by observation, not rewrite (§3).

**One statement fix that behaves like a rewrite (MUST): U10 Ex 16** — "The sample line starts with exactly the three names shown."
read literally makes `["Ada", "Ben", "Cal"]` the *only* legal input (a 1-case domain). The solution works for any list in which
`"Cal"` survives `pop(0)`; reword to a domain sentence (§2). No code change.

**One judgment item: U13 Ex 19** (*Fix the Attribute Typo*). A student can "repair" by making `volume` read `self.hieght`;
volume-only cases accept that. Recommended: add "Store the height as `self.height`." to the spec and observe `.height` in
2 cases (enforces the intended repair, task unchanged). Alternative: volume-only cases, no text change.

---------------------------------------------------------------------------------------------------------------------

## 2. Complete sample-text sweep

Expression form: sample calls (`f(x) -> y`) in statements are examples and fine. Flagged only: text asserting one result
as THE required behaviour, values that cases would contradict, or wording that makes a correct student fail a hashed case.

### Unit 9
| Ex | Where | Exact text | Proposed |
|---|---|---|---|
| hdr | cell [1] | "The worked calls and expected outputs are text to guide your own checks." | keep; optional add "Check also tries other inputs." |
| 8 | spec + also_check | "Print the stand-in report with `f\"Words: {count}\"`." (`count` is the function's local, so a literal reader prints **inside** `word_count`; that stdout is hashed → 0/10) | "In the stand-in, print `f\"Words: {word_count(line)}\"`; `word_count` itself does not print." (also_check tie updated) |
| 11 | spec + also_check | "Use `f\"Longest: {word}\"` for the stand-in report." (same ambiguity, `word` is the loop variable) | "In the stand-in, print `f\"Longest: {longest_word(line)}\"`; `longest_word` itself does not print." |
| 1 | context | "a three-character code piece" | keep; it is the domain (`len(code) >= 5`) — make explicit: "… for a code of at least five characters" |
| 4 | spec | (none) | add domain: "`ch` is a single character" (`""` and `"ae"` both return `"vowel"`) |
| 17 | context | "a fixed-width field" | add "`width` is at least `len(text)`" |
Clean: 2, 3, 5, 6, 7, 9, 10 ("Negative numbers are not accepted" is a rule), 12–16, 18–29 (19 "nonempty", 20 "positive k no
larger than the word length", 23 "at least two letters", 27 "`k >= 0`", 29 "`\"-3\"` is not accepted" are domains/rules).
Real-version lines: unchanged.

### Unit 10
| Ex | Where | Exact text | Proposed |
|---|---|---|---|
| 16 | spec | "The sample line starts with exactly the three names shown." | "`names` contains `\"Cal\"` somewhere after its first position; `remove` takes out only the first `\"Cal\"` left." (MUST) |
| 16 | real version | "reads the three starting names on one line" | "reads the starting names on one line" |
| 9 | spec + also_check | "print the result with an f-string label such as `Second largest: 12`" | keep ("such as"; stand-in, top-level) |
| 11 | spec + also_check | "Print `f\"Median: {m}\"` in the stand-in and real program." | keep; optional "`median` itself does not print" |
| 30 | spec + also_check | "In the stand-in and real program print `f\"Average: {average}\"`." | keep; optional same clause |
| 18 | spec | "with no trailing spaces" | keep; add domain "each value is at least 1" (value 0 leaves `"Mon "`) |
| 23 | spec | "the repaired call prints `6`" | broken program's own call, not hashed; keep (U07 18/19 precedent) |
| 24 | spec | "the repaired call prints `[4, 5]`" | keep (same) |
| 25 | spec | "The repaired call prints `9`." | keep (same) |
| hdr | cell [1] | "call the function with the shown inputs. The arrows show what each call must return." | keep (U07 wording) |
Clean: 1, 2, 3, 5, 6, 7, 8, 12, 13, 15, 17, 19–22, 26–29, 31–35. Ex 20/21 "row count 3" is a task constant.

### Unit 13 (8, 16, 18, 19)
Clean. 18/19's `print(Rect(3, 4).area())` / `print(Crate(2, 3, 4).volume())` belong to the broken programs (not hashed).
Only change: the optional U13 19 sentence (§1). Headers [0]/[1] fine.

---------------------------------------------------------------------------------------------------------------------

## 3. Per-exercise expression plans (case 1 = the first worked sample call)

General: no global reads anywhere → plain `expr` cases. **Mutation observation** uses `setup: x = [...]` + `expr: (f(x), x)`
(the tuple shows both the return and the argument after the call); identity uses `f(x) is x`.
**Printing functions:** only U09 7 `print_alphabet_scan` (stdout hashed, value None). Everything else returns, so
print-instead-of-return fails. Stand-in prints (U09 8, 11; U10 9, 11, 18, 30) are top-level and never hashed.
Floats: canonical 9 significant digits; prefer short binary fractions (x.5, x.25).

### Unit 9 (29)
| Ex | Under test | Case sketch | Subtlety / coverage |
|---|---|---|---|
| 1 | badge_line | ("Mira","Stone","AX742Q"), ("Leo","Park","ZZcat9"), ("Nia","Young","12SUN"), ("a","b","xxxxx"), long code "ABCDEFGHIJ", ("ann","lee","ab1234"), ("Q","R","99XYZ"), ("Z","Q","00000"), ("Ann","Lee","1234567") | len(code) ≥ 5, names nonempty |
| 2 | clean_route | 3 samples, "a", "x_y_z", "  plain  ", "already UPPER", "__", "one_two_three_four", "  _lead" | spaces only at ends (no tabs) |
| 3 | is_palindrome | "Taco cat", "python", "Level", "", "a", "ab", "abca", "Never odd or even", "nurses run", "Abba x" | `return False` and `return True` both; empty → True |
| 4 | classify_char | "U","m","7","a","E","z","Q"," ","!","y" | single char; all 3 branches |
| 5 | mask_vowels | "Rocket","SKY","A-OK!","","aeiou","AEIOU xyz","Hello, World","b","queue","123" | |
| 6 | position | ("banana","n"),("cocoa","o"),("planet","x"),("","a"),("a","a"),("abc","c"),("aaa","a"),("Abc","a"),("hello world"," "),("xyz","Z") | case-sensitive; ch single char |
| 7 | count_char, print_alphabet_scan | count_char("pepper","p"), count_char("pepper","z"), print_alphabet_scan("Bee"), scan(""), scan("Zebra Quiz"), scan("aaa"), count_char("Pepper","p"), count_char("","a"), scan("The quick brown fox jumps over the lazy dog"), count_char("mississippi","s") | scan prints 27 lines (hashed); count_char is case-sensitive, scan lowercases first |
| 8 | word_count | sample, "", "one", "  spaced   out  ", "a b c d e f g h", "tab\tsep", "Hello, world!", "x", "two words", "  " | §2 wording fix |
| 9 | initials | "grace brewster hopper", "ada", "", "alan mathison turing", "  bob  smith ", "Mary Jane", "x y z", "lowercase", "a b", "jo e" | |
| 10 | is_valid_pin | "4071","40a1","407","0000","12345","","-123","9999","12 4","abcd" | ASCII only (`"²"` isdigit) |
| 11 | longest_word | sample, "", "a", "tie tie", "ab abc abd", "one three", "short longest mid", "  x  ", "aa bb c", "zzz zz z" | first longest wins |
| 12 | is_sentence_palindrome | sample, "hello", "", "A", "Never odd or even", "ab", "Step on no pets", "abc cba", "Abc", "race car" | |
| 13 | rle | "aaabcc", "", "a", "abc", "aaaa", "aabbaa", "zzzzzzzzzzzz", "ab", "  ", "1122" | `return ""` needs "" case |
| 14 | atbash | "abc xyz!", "Abc!", "", "m", "n", "hello", "ABC", "a1z", "wizard", "the end." | |
| 15 | file_type | "game.py","notes.txt","image.png","py","a.py.txt","x.txt.py",".py","README","a.PY","notes.text" | all 3 branches |
| 16 | word_triangle | "CODE","A","AB","hello","xy","Python","123","ab cd","zzz" | len ≥ 1 (the `if i > 1` body needs len ≥ 2) |
| 17 | center_text | ("gnat",10),("gnat",9),("gnat",4),("gnat",5),("",3),("a",1),("hi",7),("title",12),("x",2),("odd",8) | width ≥ len(text) |
| 18 | spaced | "ROBOT","","a","ab","hello world","123","--","Py","xyz","A B" | |
| 19 | rotate_left | "nova","a","ab","hello","zz","Python","123","x y","ba","abcde" | nonempty |
| 20 | ends | ("telescope",3),("a",1),("ab",1),("ab",2),("hello",5),("planet",2),("xyzw",3),("rocket",1),("mississippi",4),("cat",3) | 1 ≤ k ≤ len |
| 21 | is_spammy | "You WIN a prize","See you at noon","FREE","free win","window","freedom","","winter is here","Fre e","no spam" | substring semantics |
| 22 | common_letters | ("thunder","under"),("abc","xyz"),("",""),("aabb","ab"),("hello","world"),("abc","cba"),("x",""),("banana","nab"),("Aa","a"),("same","same") | dedupe in result |
| 23 | word_box | "CODE","AB","ABC","HELLO","xy","racecar","1234","abcdef","zzz","PY" | len ≥ 2; loop body needs len ≥ 3 |
| 24 | first_vowel | "rhythm and blues","rhythm","","a","E","xyz","bcdO","Sky high","12a","why oh" | |
| 25 | has_digit | "launch42","nova","","7","abc1","a b c","x9y","!!!","one","2b" | |
| 26 | alternating_case | "python","moon base","A1b2!","","a","AB","HELLO","x y z","aBcDeF","12345" | |
| 27 | position, shift | position(alphabet,"q"), shift("Code 9!",2), shift("XYZ",3), shift("stay",0), position(alphabet,"!"), shift("abc",26), shift("hello",13), shift("",5), shift("z",1), shift("Hi!",52) | k ≥ 0; position's `return -1` covered via shift on non-letters; case 1 writes the alphabet literal in full |
| 28 | wrap | ("the quick brown fox jumps",10), ("",5), ("one",10), ("a b c d",1), ("supercalifragilistic is long",5), ("aa bb cc",5), ("aa bb",5), ("x",1), ("one two three four five six",9), ("  spaced   words  ",6) | width ≥ 1; inner `if result != ""` needs ≥ 3 output lines; long word alone |
| 29 | to_number | "42","4x","-3","0","007","","123456","4.5"," 7","99" | ASCII digits only |

### Unit 10 (32)
| Ex | Under test | Case sketch | Subtlety |
|---|---|---|---|
| 1 | score_snapshot | [6,9,4],[12],[-2,5,1,3],[0],[1,1,1,1],[100,-100],[5,5],[-3],[2,4,6,8,10],[7,0,0] | nonempty |
| 2 | scaled_scores | ([3,7,2],4),([-2,5,0],3),([],9),([1],0),([2,4],-1),([1,2,3],1),([10],0.5),([5,5,5],2); +2 setup cases `s=[1,2]`/`(scaled_scores(s,3), s)` | "new list": tuple cases catch in-place mutation |
| 3 | round_changes | [5,9,8,14],[20,15,10],[7],[1,1],[0,10],[3,3,3],[-5,5,-5],[1,2,4,8,16],[100,0],[2,9] | nonempty |
| 5 | position_of_largest | [14,22,17],[-8,-3,-10],[9,12,12,4],[5],[1,2,3],[3,2,1],[4,4,4],[0,-1],[-1,0],[7,1,7] | ties keep earliest; largest first/last |
| 6 | progress_totals | [4,6,3],[10,0,5,2],[],[1],[0,0],[-2,5],[1,1,1,1],[100],[3,-3,3],[7,8]; one tuple case | |
| 7 | above_average | [9,15,12,20],[4,4,4],[-6,-2,-4],[5],[1,2],[1,2,3],[0,0,10],[10,0,0],[2.5,3.5],[1,1,1,5]; one tuple case | float mean; strictly greater |
| 8 | parse_numbers | "4 9 2 15","-3 0","","7","  1   2  ","100 -100","0 0 0","42 7","-1","3 1 4 1 5" | ints only |
| 9 | second_largest | [7,19,4,19,12],[5,3],[3,5],[1,2,3],[2,2,1],[10,9,8,7],[-1,-5,-3],[4,4,6,6],[0,100,50,99],[8,1,8,1,5] | ≥ 2 distinct; `best = number` needs ≥ 3 distinct |
| 11 | median | [9,2,7,4,5],[8,3,6,1],[5],[1,2],[3,1,2],[4,4],[10,20,30,40],[-3,-1,-2],[1,2,3,4,100]; 1 tuple case `(median(m), m)` | odd → int (not 5.0); `sorted` required, tuple catches `.sort()` |
| 12 | mode | [4,2,4,7,2,4],[5],[1,2],[2,1,1,2],[3,3,1],[1,3,3],[7,7,7],[-1,-1,0],[0,1,2,0,1,2],[9,8,8,9,9] | first tied value wins |
| 13 | dedupe | [5,3,5,8,3,1],[],[1],[2,2,2],[1,2,3],[3,2,1,2,3],[0,0,1],[-1,1,-1],[4,4,5,5],[9,8,9,7,8] | |
| 15 | top_three | [14,3,27,9,18,21],[1,2,3],[3,2,1],[5,5,5],[10,9,8,7],[-1,-2,-3,-4],[0,100,50],[2,2,1,3],[7,7,8,6]; 1 tuple case | ≥ 3 items; `sorted` |
| 16 | after_rush (mutates) | `setup: q=["Ada","Ben","Cal"]`, `expr: (after_rush(q), q)` ×8 with varied q (["Zed","Cal"], ["Cal","Ben","Cal"], ["A","B","C","Cal","Cal"], ["Bo","Cal","Di"], …), + `after_rush(["Ada","Ben","Cal"])` (case 1 must be the sample call; put it first as a plain expr) + one `after_rush(q) is q` | "Cal" after position 0; choose q's with distinct results |
| 17 | seat_of | (["Kim","Lu","Max"],"Lu"),(…,"Zed"),([],"A"),(["A"],"A"),(["A","B","A"],"A"),(["x","y"],"y"),(["Kim"],"kim"),(["a","b","c","d"],"d"),(["Lu","Lu"],"Lu"),(["p","q"],"r") | duplicates → first index |
| 18 | bar_chart | sample, ([],[]), (["A"],[1]), (["Sat","Sun"],[10,1]), (["x","y","z"],[1,2,3]), (["Mon"],[7]), (["a","b"],[2,2]), (["Long label"],[4]), (["1","2","3","4"],[4,3,2,1]), (["Q"],[12]) | values ≥ 1; same length |
| 19 | grid_text | [[1,0,1],[0,1,0]], [], [[1]], [[0]], [[1,1],[1,1]], [[0,0,0]], [[1],[0],[1]], [[1,0],[0,1],[1,1]], [[0,1,1,0]], [[]] | values 0/1 only |
| 20 | winner | 3 samples, X column win, O column win, X anti-diagonal, O main diagonal, X bottom row, empty board "...", full draw | at most one mark wins (S); if both win the result depends on check order |
| 21 | is_magic | 2 samples, row-fail, column-fail `[[1,2,3],[2,3,1],[1,1,4]]`, diagonal-fail `[[1,2,3],[3,1,2],[2,3,1]]`, all-equal `[[5,5,5]]*3`-style literal, another magic (rotation `[[4,9,2],[3,5,7],[8,1,6]]`), negatives, zeros, magic-but-one-diag-off | each `return False` and the final return covered |
| 22 | running_max | [3,7,2,9,4],[5],[1,2,3],[3,2,1],[2,2],[-5,-1,-9],[0,10,5,20],[4,4,5,4],[9],[1,3,2,4] | nonempty |
| 23 | last_score | [8,5,6],[1],[1,2],[0,0,0,9],[-3],[5,4,3,2,1],[100,7],[2,2],[10,20,30] | nonempty |
| 24 | drop_seven (mutates) | case 1 `drop_seven([4, 5])`; then `setup: n=[…]`, `expr: (drop_seven(n), n)` for [7], [7,7], [1,7,2], [7,1,7], [], [4,5,6], [17,70]; one `drop_seven(n) is n` | removes only the first 7 (spec says guard with `if`) |
| 25 | total_of_line | "4 5","","7","1 2 3","-4 4","10 20 30","0","  3   3 ","100 -1","9 9 9 9" | ints only |
| 26 | smallest_gap | [15,3,9,22,11],[1,2],[5,1],[1,1,5],[10,20,30],[0,100,50,51],[-5,5,-4],[3,3],[1,4,9,16,17]; 1 tuple case | ≥ 2; "Sort a copy" → tuple catches `.sort()`; `best = gap` needs a later smaller gap |
| 27 | is_sorted | [2,5,5,9],[4,1,6],[],[1],[1,1],[2,1],[1,2,3,4],[1,3,2],[-2,-1,0],[5,5,4] | |
| 28 | long_words | sample, ([],3), (["a"],1), (["a"],2), (["hi","hello"],0), (["same","size"],4), (["abc","de"],3), (["x","yy","zzz"],2), (["word"],5), (["aa","bbb","aa"],2) | |
| 29 | common | ([3,8,5,12],[5,3,7]),([],[1]),([1],[]),([1,2,3],[3,2,1]),([1,1,2],[1]),([4,5],[6,7]),([0],[0]),([-1,2],[2,-1]),([9,8,9],[9]),([1,2],[2,2]) | duplicates in `first` kept |
| 30 | average_of | [12,15,9,20],[5],[1,2],[1,2,3],[0,0],[-4,4],[10,20,30,41],[2.5,3.5],[1,1,1,2],[100] | float result always (14.0) |
| 31 | keep_approved | 3 samples, ([],[1]), ([1],[]), ([1,2,3],[1,2,3]), ([5,5,5],[5]), ([1,2,1,2],[2]), ([0],[0,1]), ([-1,1],[1]) | repeats kept |
| 32 | position_of_longest | 3 samples, ["a"], ["a","bb"], ["bb","a"], ["aa","bb","ccc"], ["", "x"], ["tie","tie"], ["one","three","seven"] | ties earliest |
| 33 | vertical_bars | [2,4,1],[1],[3],[1,1],[0,2],[3,0,3],[1,2,3],[3,2,1],[5,0],[2,2,4] | max ≥ 1, values ≥ 0 |
| 34 | mine_counts | sample, ["."], ["*"], ["**","**"], ["...","...","..."], ["*.*"], ["*","."], [".*.","***",".*."], ["....",".*..","...*"], ["*...*"] | rectangular; corners/edges |
| 35 | life_step | sample (blinker), vertical blinker, block (still life), ["#"], ["...","...","..."], ["##.","#..","..."] (birth), ["###","###","###"] (crowding), ["#.#"], [".#.","###",".#."], ["#...","....","...#"] | survive/birth/else all hit |

### Unit 13 (4) — construct in `expr`; observe method results/attributes, never an object
| Ex | Under test | Case sketch | Subtlety |
|---|---|---|---|
| 8 | Rectangle.draw | Rectangle(4,2).draw(), (2,3), (1,1), (5,1), (1,4), (3,3), (10,2), (6,1); `setup: r=Rectangle(3,2)` / `expr: r.draw() + "|" + r.draw()` (draw has no side effect); `Rectangle(7,2).width` | width, height ≥ 1; only `self.width` is named in the spec — do not observe `.height` |
| 16 | Rectangle.area, total_area | total_area([Rectangle(2,3), Rectangle(4,5)]), total_area([Rectangle(1,7)]), total_area([]), Rectangle(6,7).area(), total_area([Rectangle(1,1), Rectangle(2,2), Rectangle(3,3)]), total_area([Rectangle(2.5,2)]), Rectangle(1,9).area(), total_area([Rectangle(10,10)]*2), `setup: rs=[Rectangle(2,2), Rectangle(3,1)]` / `(total_area(rs), len(rs))`, Rectangle(3,4).area() | the student's own class is used in expr; mixing lets a broken `area` fail independently |
| 18 | Rect.area | Rect(3,4).area(), Rect(2,8).area(), (1,1), (10,10), (2.5,4), (7,3), (6,5), (12,1), Rect(3,4).width, Rect(9,2).height | attributes are named in the shown program |
| 19 | Crate.volume | Crate(2,3,4).volume(), (1,5,2), (1,1,1), (3,3,3), (10,2,5), (5,1,9), (4,3,2), (2.5,2,2); + `Crate(2,3,4).height`, `Crate(6,7,8).height` only if §1's sentence is adopted, else 2 more volume cases | §1 judgment item |

---------------------------------------------------------------------------------------------------------------------

## 4. Domains (S = needs a C.4 domain-script check; cases-check cannot see it)
Unit 9: 1 names nonempty, len(code) ≥ 5 (S); 2 spaces only (no tabs/newlines) (S); 4 single character (S); 6 and 7 `ch` single
character (S); 10, 29 ASCII text only (S; `"²".isdigit()` is True and `int("²")` raises); 17 width ≥ len(text) (S);
19 nonempty (S); 20 1 ≤ k ≤ len(word) (S); 23 len ≥ 2 (S); 27 k ≥ 0 (S), position's first arg the alphabet;
28 width ≥ 1 (S). Others: any string.
Unit 10: 1, 3, 5, 11, 12, 22, 23, 30, 32, 33 nonempty; 9 ≥ 2 distinct values (S); 15 ≥ 3 items; 26 ≥ 2 items;
16 `"Cal"` present after position 0 (S); 18 equal lengths, values ≥ 1 (S); 19 values ∈ {0, 1} (S); 20 three length-3 rows
over X/O/., at most one winning mark (S); 21 3×3 integers (S); 33 values ≥ 0 with max ≥ 1 (S); 34/35 nonempty rectangular
boards over `*`/`.` resp. `#`/`.` (S); 8, 25 space-separated integers (S).
Unit 13: 8 width, height ≥ 1 (S); 16, 18, 19 non-negative sizes (recommend positive).

Awkward items: U10 16 statement (MUST, §2); U09 8/11 stand-in wording (a literal reader prints inside the function and
scores 0/10); U13 19 repair enforcement (judgment); U10 20 double-winner boards must be excluded.
