# Design 015 — Concept-first lesson pages: clear sections and a TOC, ten test cases per exercise, in-class Try-its, a local mastery map

**Status:** APPROVED v7.3 (2026-12-06; v7.3 amends D5, D6 and §3 per plan cases-001 Phase G: per-revision bests are derived from revisioned events, with no new IndexedDB store, which stays at version 2.) Earlier: v7.2 (2026-12-06; v7.2 corrects the D4 opening-taught example and the D7 aio-chip sentence to match plan site-ux-001's measurements). Design-gate consensus in round 5: [codex] gpt-6.2-sol APPROVE WITH NITS and [opus] APPROVE WITH NITS, with the nits folded into v7.1. Autopilot is authorised by the author (§1a: "Everything, all units"; "go ahead with autopilot").
- v7.3 (plan cases-001 Phase G, reviewed in that plan's gates): D6 has no new progress store (bests derived from events, IndexedDB stays at version 2); D5 names every attempt producer and the not-stopped rule; §3 tests the unchanged store.
- v7.1 folds the round-5 nits.
- v7 folds design-gate round 4 ([codex] APPROVE WITH NITS: 3 NIT; [opus] REJECT: 1 MUST, 5 NIT).
- v6 folds design-gate round 3 ([codex] REJECT: 2 MUST, 2 NIT; [opus] REJECT: 3 MUST, 7 NIT).
- v5 folds design-gate round 2 ([codex] REJECT: 1 BLOCKER, 3 MUST; [opus] REJECT: 1 BLOCKER, 4 MUST, 4 NIT).
- v4 folds design-gate round 1 ([codex] gpt-6.2-sol REJECT: 1 BLOCKER, 5 MUST; [opus] REJECT: 2 BLOCKER, 7 MUST, 2 NIT) and the author's new requirement 7.
- v3 folded a pre-gate Codex review (gpt-6-sol, REJECT: 1 BLOCKER, 5 MUST).
- v2 folded the author's answers (§1a).

**First book:** `python-concepts` (*Python, Concept by Concept*), for the content parts (D1–D5). `python-projects` follows in a later design round. The page formatting and TOC (D7, D8) apply to every site book.

## 1. Purpose and agreed understanding

The author used *Python, Concept by Concept* in class and found that, in notebooks, concepts are hard to track over time:
where a concept is taught, and how far each student has got.
The author wants the fix on the website (design 012). The author's direction, in their words (2026-12-06):

1. "can the website have mastery map for student, local browser only."
2. "can we extend the website to contain multiple test cases. currently some code are pre written to past down initial settings, like score = 95. easy way to replace the initial block? and have other test cases tested"
3. "Let's use standard number 10 cases per exercise, so we can calculate the percentage. the python concept by concept first."
4. "I also want in class exercises. they can be similar or duplicated (with different conditions or inputs) from the current exercises, but i want student to do instant practices when a concept is taught."
5. "formatting wise, make the topic more obvious in the website page. currently it is hard to separate concept or teaching points"
6. "also provide toc at the right or left vertically for navigation"
7. "On web site, we should show progress on each concept under the title section" (D5)

(Quotes are lightly corrected for spelling only.)

### 1a. The author's answers (2026-12-06, before going away)

The author asked that every requirement be settled before autonomous building ("I won't be around to answer questions").
The answers are binding on the plans:

| Question | Answer |
|---|---|
| Exercises with no inputs (fixed picture or message, debug) | **Rewrite them to take inputs** (a given block), so they get 10 cases too. `check-predict` and `check-self` stay single (D1). |
| How many Try-its | **At least one per concept a unit introduces** (about 62 across the book, 4–6 per unit) (D4). |
| What a failed case shows | **The case's given values, pass/fail, and what the student's code printed.** The expected output stays hidden, except case 1 (the worked sample) (D3). |
| How far autopilot goes | **Everything, all units:** the design gate, then every plan of §4 through merge, each with its own gates and CI. |
| Which books get the formatting and TOC | **All site books** (D7, D8). |
| TOC side | **Left** (D8). |
| When a unit counts as done | **Every core (non-stretch) exercise has a best score ≥ 80%.** "In progress" once anything is attempted. Challenges never block "done" (D5). |
| Try-its in the printed editions | **Yes, boxed:** the Student Edition prints the Try-it, and the Teacher Edition adds its solution. Cases stay site-only (D4). |

Defaults not put to the author (conservative, recorded here so reviewers can test them):
- Notebooks keep working offline unchanged in shape. The 10-case Check is a site feature; a notebook runs case 1.
- A debug exercise gets its given block on the broken program, and its cases test the repaired program.
- Case sets are authored by an Opus subagent and reviewed in the content gate. Expected outputs are always computed from the reference solution.

What exists today (measured on `main` at `68c74183`):
- **345 exercises** in 13 units:
  - by check: 162 `check-asserts`, 126 `check-expected-output`, 50 `check-self` and 7 `check-predict`;
  - by starter: 111 parse with a leading run of literal assignments (for example `score = 95`), and 5 debug starters do not parse; none reads `input()` (design 003: `input()` forms are shown, not run).
- An `expected-output` check hashes the reference solution's output for the **one** given sample.
  So `print("Gold")` passes *Medal Ladder* (unit 3, Exercise 5), and so can a wrong threshold order.
- The site already has an on-device **mastery map** (`site/src/lib/mastery.ts`) driven only by quiz-card Leitner boxes.
  Exercise results are stored on the device (the progress store, `site/src/lib/progress.ts`) but never reach the map.
  Nothing leaves the browser except a student-initiated progress export.
- Lessons teach each concept as a graduated ladder (Minimal → One twist → Realistic, books 1 design 003) in 190 teaching sections (203 `###` headings, less 13 "You will learn").
  There is no practice inside the lesson: the student practices only in `exercises.ipynb`, after the whole unit.


## 2. Decisions

- **D1 — Ten cases, a percentage score.**
  - Every *case-able* exercise carries exactly **10 cases**.
    - Its score is `passed / 10`, shown as a percentage and as one row per case.
    - Case 1 is always the worked sample already in the statement, so the student's first Check shows a known answer.
  - **Case-able:** every exercise except `check-predict` and `check-self`. Those two stay single-check and score 0% or 100%. D4 lists the only single-check Try-its; every rule below that says "10 cases" exempts them.
    A `check-self` ticked done counts as 100%.
  - **Task-preserving rewrites** (the author's answer, §1a) make an exercise case-able when it is not. The rewrite keeps the exercise's number, title, task and concept closure, and its worked sample becomes case 1. Rewrites are content changes, through the content gate. The cases are:
    1. *No inputs* (a fixed picture or message):
       - the exercise takes given values, for example a picture's sizes, counts or colours;
       - about 11 exercises: unit-01 6, 14, 17, 18; unit-02 18; unit-05 2, 3, 4, 7, 27, 28 (measured at `f5e07114`).
    2. *Debug* ("repair this"): the broken program's values become given values, and the cases test the repaired program.
       Where the only leading literal is a loop counter and the real bound sits inside the loop condition (unit-04 2, 20, 21, 23), the bound becomes the given value.
    3. *Small domain:*
       - when the givens admit fewer than 10 distinct valid cases, the exercise gains another given value so that 10 distinct cases exist;
       - examples: unit-03 Exercise 19, a single bool; *Weekend Label*, 7 day names.
    4. *Zero-argument or global-state functions* (unit-07 exercises 17 and 23): the function gains a parameter, or the case setup varies the state it reads (D3).
    5. *A solution that ignores its given*: the solution is fixed so that it reads the given. Example: unit-04 Exercise 9 hard-codes `12` and never reads `last_score`.
  - Each case-set plan lists its rewrites by number before writing them.
- **D2 — Givens are declared data, separate from the student's code.**
  - **Declared, not inferred.** Each given-values exercise's `cases.yaml` entry names its givens, for example `given: [score]`.
    - The givens are the starter's leading assignments to exactly those names. The starter is split line by line, so a debug starter that does not parse still splits.
    - In the solution, the declared names must be the **first** assignments of its leading run, in the starter's order. Accumulators may follow them (unit-04 3: `last_amount, amount, total`) and stay part of the task.
    - The values must be Python literals (`ast.literal_eval`), including negative numbers, tuples and nested lists or dicts.
    - Accumulator setup such as `total = 0`, or a broken program's own variables, is never a given unless it is declared.
    - Today 111 starters parse with a leading run of literal assignments, and 5 debug starters fail `ast.parse` (unit-01 6, 20; unit-03 6; unit-04 22, 23). Declaring givens removes the guesswork for both groups.
  - The notebook keeps its shape: the starter still opens with `score = 95`, so it runs offline, on case 1.
  - **On the site:**
    - the declared givens render as a locked **Given** panel above the editor, which holds only the code below them;
    - Run uses case 1's values;
    - **Check** runs the student's code once per case, with that case's givens in the panel's place.

    The student's code is never edited or pattern-replaced.
  - **Redefinition detector.**
    - If the student's code assigns a given name before reading it, every case would see the student's value. For example, `score = 95` typed again.
    - Check reports this ("your code sets `score` itself; remove that line so each case can supply it") instead of scoring.
    - An assignment whose right side reads the name first (`n = n // 10`) is a read, not a redefinition.
    - CI also runs the detector on every reference task region, so no reference solution redefines its own givens.
- **D3 — Cases, how answers are computed, and how a case runs.**
  - **Where cases live:** a per-unit `cases.yaml` beside `exercises.ipynb`. It is keyed by exercise number, and by Try-it id under `try-its:`. Each entry has one of two forms:
    - **given-values:** `given: [names]` and 10 value sets;
    - **expression:** 10 cases, each an optional `setup` (a few lines of reference-authored, visible code) and an `expr` (a Python expression), evaluated after the student's code.
      - This form covers function calls (`rectangle_perimeter(8, 5)`), methods (`Rect(3, 4).area()`), several functions, and state checks after a mutation (`setup: inventory = {...}; add_item(inventory, "pen")`, `expr: inventory`).
      - It also covers module globals (`expr: total`) and object identity as a predicate (`setup: pts = [...]`, `expr: closest_point(pts, (0, 0)) is pts[2]`).
    - **stdin:** 10 cases, each a list of input lines, fed non-interactively to `input()`, the way the contest judge already feeds fixtures.
      - `input`'s prompt text is not part of the observed output. One shared `input` override in the `runner/py` normalisation module (used by the exporter and in the browser) reads the case's lines and drops the prompt. Today `answers.py` runs programs with stdin from `/dev/null`, so this override is new work.
      - Allowed only for entries whose concepts include `input`. This is how the `input` concept is practised without a person typing; interactive typing stays a non-goal (§5).
    - An entry may also list `files:` (name and text) that each case starts with, for the unit-12 file exercises.
    - A given-values or stdin entry may add **`observe:`**, an expression evaluated after the program. Its canonical value joins the observation, so output and final state are checked together (unit-04 *Repair the Last Number* checks `printed` and the final `i`).
      The turtle concepts observe `turtle_segments()`, the drawing recorded by `runner/py/fake_turtle.py`.
      - The case namespace binds `turtle_segments` to `fake_turtle.segments()`.
      - The case runner calls `fake_turtle.reset()` before each case, because the recorder is module-level.
      - The same binding serves the export host.
  - **What is observed and hashed:**
    - **given-values and stdin:** the program's normalised stdout, plus the `observe:` value when present;
    - **expression:** only the stdout produced while `setup` and `expr` run, plus the canonical form of `expr`'s value.
      - The student's own top-level code runs first. Its output, such as the sample calls 130 of the 162 function starters ask for, or a statement-required `print`, is captured and shown, but never hashed.
      - So a correct student who also prints the samples scores 100%.
      - Because the student's sample calls may change module-level state, an expression entry's `setup` must rebind every global its `expr` reads. CI checks the names with `ast`.

    Canonical form means:
    - `repr`;
    - floats rounded to 9 significant digits, recursively;
    - dict and set entries sorted by the canonical form of their keys (mixed-type keys never raise);
    - an object without a value-based `repr` canonicalises as an error, so a case must observe it through a predicate or an attribute.

    The **same Python function** (one module in `runner/py/`, imported by the exporter) does this normalisation in the export and in the browser, so the two can never disagree.
  - **No expected output is written by hand.** The export runs the reference solution per case through the existing `tools/export/answers.py` machinery (fixed seed, run twice for stability, timeout):
    - **Given-values:** the solution cell's leading assignments to the declared names are replaced by the case's values, and **every top-level `assert` is removed** from the cell (sample-specific asserts, wherever they sit). The rest runs as it is. CI requires the solution's leading givens to be exactly the declared names.
    - **Expression:** the solution cell's top-level `import`/`def`/`class` statements and constant assignments run first; then the case's `setup`; then its `expr`.
    - The verbatim solution still runs once as today, so its sample asserts keep guarding case 1.
  - **Isolation.** Every case, in the export and in the browser:
    - runs in a fresh namespace;
    - runs in a fresh case-local working directory holding only the entry's `files:`;
    - runs with a fixed per-case random seed and its own timeout.

    An error or timeout fails that case with its message, and the next case still runs.
    Tests cover a file exercise that writes then reads, and a failing or timed-out case followed by a passing one.
  - **What the client receives.** Each case ships its **hash** and the inputs of its form, never an expected text or an assert:
    - given-values: the given values;
    - expression: `setup` and `expr`;
    - stdin: the input lines.

    Any form may also carry its entry's `files:` and its `observe:` expression.
    - The typed case projection admits only those fields, enforced by the schema and by a build test that rejects any other field.
    - The existing `asserts` projection (`site/src/lib/checks.ts`) remains only for exercises that stay single-check.
    - The free-text leak check is **provenance-scoped:** it flags a case-k (k ≥ 2) expected text in that item's shipped pages only when the text does not already appear in the item's own statement or starter.
      *Medal Ladder*'s statement legitimately names all four medals, and short answers ("4", "True") are public vocabulary.
    - Existing answer projections (`checks.ts:185-190`) keep their current rules.
    - As with today's `expected-output` hashes (design 012), a hash stops casual reading, not a determined brute force of a short answer. That is accepted for practice that carries no marks.
  - **What a result row shows** (the author's answer): the case's givens, or its setup and expression, pass or fail, and what the student's code printed or returned. Cases 2–10 never show the expected result; case 1's is in the statement.
  - **CI rules** (`tools/`), per case-able exercise and Try-it:
    1. exactly 10 cases, distinct;
    2. the transformed solution runs clean on all 10;
    3. every declared given name is read in the solution's task region;
    4. the 10 expected results are **not all identical**;
    5. **coverage:** the 10 runs together execute every executable line of the measured region: the task region for a given-values or stdin entry, the function or method bodies for an expression entry. "Executable line" means a line in the compiled code objects' line tables (`co_lines`), so `else:`, comments and blank lines are never counted. Lines are traced with `sys.settrace`. A line that is genuinely unreachable from valid inputs may be listed under `unreachable:` with a reason, which the content gate must accept.

    Boundary values for numeric thresholds are a reviewer duty, not a CI rule.
- **D4 — In-class Try-its.**
  - A **Try-it** is a short exercise placed **inside `lesson.ipynb`, right after the section that teaches a concept**, for instant practice the moment the concept is taught.
    - It may duplicate or vary an existing exercise (same task, different conditions or inputs).
    - It is case-able (D1–D3, 10 cases) and small: one to eight lines of student code.
    - Each Try-it declares in `cases.yaml` its id, its `concept:` (one id) and, for the single-check Try-its only, its check kind. CI checks the rule below against these declarations.
    - A Try-it's concepts, for attribution in D5, are its declared `concept:` plus whatever detection finds. 23 of the 62 introduced concepts have no detected item evidence in their own unit, so without the declared concept the strip under the unit title would ignore those concepts' Try-its.
    - It uses the stdin form only when its concept is `input` (D3); otherwise it reads no input.
    - **Concept-specific forms:**
      - `input`: the stdin form;
      - `error-messages`: a repair Try-it, whose broken program is given and whose cases test the repaired one;
      - `import-statement`, `turtle-basics`, `turtle-drawing`: given sizes or counts, observing `turtle_segments()`;
      - **Single-check Try-its (the complete list):**
        - `print` and `string-literal`: these are taught before `variable` (unit 1, Lesson 1), so a given block would break the ordered closure. Their Try-it is a single `expected-output` check, an exact print task scored 0% or 100%;
        - `run-program`, `comment` and `naming`: they have no observable result, so their Try-it is a single `check-self`.
    - **Placement (a CI rule).** A concept's Try-it sits after that concept's `teaches:` marker, before the earlier of the next `teaches:` marker and the end of that marker's `## Lesson N` band. It never sits in another lesson, in `## Final build` or in `### Recap`.
    - **Starters run clean.** `lesson.ipynb` is executed by CI, so a Try-it starter must parse and run, with these exceptions:
      - a repair Try-it's starter whose error is the point carries the existing `error-demo` tag, as today's demos do;
      - the `input` Try-it's starter reads `input()`, so it carries the existing `no-exec` tag for interactive lesson cells (`tools/notebooks.py`).
    - **Notebook verification of the special forms** (narrow exceptions, authorised here):
      - The `input` Try-it's solution cell in `lesson-solutions.ipynb` carries a new `stdin-case` tag. With that tag, and only when `cases.yaml` declares the stdin form for it, the cell is exempt from the interactive-solution rule (`tools/notebooks.py`). It is verified by the case machinery on all 10 stdin cases instead of by notebook execution.
      - **Turtle Try-its**, following the two existing unit-6 conventions:
        - the lesson starter that imports `turtle` is tagged `no-exec`, as unit-6 lesson cells are (`tools/notebooks.py` requires GUI lesson cells to be tagged);
        - its solution in `lesson-solutions.ipynb` installs the stub through `assets/` and `run_path`, as `solutions.ipynb` does;
        - its cases observe `turtle_segments()` (D3).
      - **The `lesson-solutions.ipynb` policy is defined explicitly by tryit-001,** not inherited by name:
        - an assert floor scaled to the number of case-checked Try-its, since unit 8 has one Try-it and the `check-self` Try-its have none;
        - the turtle stub route above;
        - `stdin-case` cells dropped from nbclient execution, where `input()` would raise;
        - a structure rule that mirrors the lesson's `#### Try it:` headings, as `## Exercise N` is mirrored today.
      - tryit-001 implements and verifies both exceptions on one pilot each (the unit-1 `input` Try-it and one unit-6 turtle Try-it), before any bulk authoring.
    - **Coverage enforcement is staged:**
      - in a pilot, each Try-it present is validated, but a unit's completeness is not yet required;
      - once a unit's Try-it plan merges, every introduced concept of that unit must have its Try-it;
      - after the last Try-it plan, completeness is enforced book-wide.
    - Unit 6's three existing `### Try it yourself` sections become D4 Try-its in unit 6's Try-it plan. Until then they render as plain cards.
  - **Rule** (the author's answer): every concept in a unit's `introduces:` gets at least one Try-it, after its teaching section. That is 62 in the book.
  - **Teaching markers (the ledger).**
    - Each teaching section's opening markdown cell, the cell that **begins** with its `###` heading, carries cell metadata `teaches: [concept-id, ...]`.
    - **A concept taught in a lesson's opening**, before its first `###` (for example unit 13's `methods`, taught in Lesson 2's opening with the `area` example; unit 1's `run-program`, `variable` and `string-concat` sit under their own `###` headings once site-ux-001 splits their cells), takes its marker on the `## Lesson N` heading cell. The band then shows that concept's chip, and the Try-it sits in the opening, before the band's first `###`.
    - Today 28 of the 203 `###` headings sit mid-cell, after the previous section's trailing text. site-ux-001 splits those cells at the heading. The text is unchanged and only the cell boundary moves; this is a declared content change, through its content gate. After the split, every `###` heading opens a cell.
      The exporter already splits those cells into `#2` blocks (for example `python-concepts/unit-03-decisions/lesson/u03l005#2`). Their keys disappear after the split, so site-ux-001 maps each one in `site/ids/python-concepts-retired.yaml`, as `tools/export/ids.py` requires.
    - CI requires every `introduces:` id to be taught **exactly once**, in a section after the unit's opening hook and its "You will learn" block.
    - Concept detection is only a cross-check, and it warns. It cannot be the source: 19 of the 62 introduced concepts are never detected in their own unit, and the project hook is where detection first sees unit 3's concepts.
    - The markers are added in site-ux-001 (D7 uses them) and reviewed in its content gate.
    - Try-it cells never earn teaching credit.
  - **Ordered closure.**
    - A Try-it's starter and solution may use only:
      - the unit's `requires:`;
      - concepts from earlier units;
      - concepts whose teaching marker comes before the Try-it.
    - The check uses the existing concept detection on the Try-it's code. A Try-it before its concept's marker fails.
    - Ids in `tools/concept_scan.py`'s `MANUAL_ONLY` set are exempt from the **automated** ordered check only, because detection cannot see them reliably. Their closure is still enforced, by the reviewers.
    - **Unit 1's Lesson-1 exception (narrow):** the `run-program`, `print` and `comment` Try-its may use `print` and string literals, as the lesson's own demos before them do (`print("Name")`). Otherwise `string-literal`, which detection reports for any string constant and which is taught later in that lesson, would forbid every natural print task. The Try-its use only the syntax those demos show, and they do not require independent mastery of `string-literal`. No other Try-it gets this exception, and no assessed item ever does.
    - A concept that detection cannot see is the reviewer's duty.
    - This ordered check is a tryit-001 deliverable. Today's prereq check (`tools/curriculum.py`) advances per whole entry and cannot see order inside a lesson.
  - **Notebook form:**
    - a markdown cell tagged `try-it` (heading `#### Try it: <title>`, statement, worked sample), then one starter code cell;
    - solutions in a new `lesson-solutions.ipynb`, which joins the solution-notebook execution and hygiene checks under its own explicit policy (below); the student-facing lesson never holds a solution;
    - cases in `cases.yaml` under `try-its:`;
    - `teacher-notes.md` pacing gains the Try-it minutes.
  - **Site form:**
    - an inline editor with Run and Check in the lesson's reading view, with result rows and the percentage in place;
    - in the slide view, one slide with the statement (the class does it together, and the editor stays in the reading view).
  - **Editions** (the author's answer): the Student Edition prints the Try-it boxed, where it sits in the lesson; the Teacher Edition adds its solution. Cases are site-only.
  - Try-its are practice, not assessment: they never gate progress and are excluded from checkpoints.
- **D5 — Progress and mastery, on the device only.**
  - **Formula.** A concept's mastery is a weighted mean over everything attributed to it:
    - **cards:** weight `1/k` for a card attributed to k concepts (design 012 D8); score 1 if its Leitner box is at least 3, else 0;
    - **exercises and Try-its:** weight `1/k` over the item's k concepts; score = the best score on the item's **current revision** (0–1); a `check-self` marked done scores 1;
    - **mastery** = Σ weight × score / Σ weight, over **all** the concept's attributed cards and items. An unreviewed card and an unattempted item count as 0, so the bar shows progress through the concept's practice, not only accuracy.
    - A concept with nothing attempted shows "not started" instead of a 0% bar.

    **Projection:** `mastery.json` gains each item's concepts and covers **every** concept that a unit introduces or practises.
    - There is no `MIN_ATTRIBUTED` threshold and no `mode` filter (today, `mastery.ts` drops 22 of the 62 introduced concepts that way).
    - A concept with no attributed evidence at all shows "no practice yet" and a link to its teaching section.
  - **Revisions.**
    - Every item's revision is `sha256("py4kids/check-rev/1\n" + canonical JSON)` of the item's **own check data** in the bundle: its check kind, its hash or asserts, its cases (inputs and hashes), its `observe:`, its files and its `answer_format` (the bundle field of that name).
      - The canonical JSON has sorted keys and no insignificant whitespace. It **omits the item's absent or empty top-level check fields**, so a field that a schema step adds but an item does not use leaves the revision unchanged. Values inside a field (a case's `stdin: ""`, for example) are kept exactly.
      - It is never computed from the client projection, so a reshaped projection or a schema step cannot change it.
      - The site computes it at build time for every item, including single-check items and units not yet converted, so no bundle field is needed.
      - A §3 test rebuilds the book at each plan's merge base and head (including the 2.2.0 and 3.0.0 steps). Every item whose content did not change must keep a byte-identical revision.
    - Every attempt producer records that revision on its progress event: the multi-case Check, the single Check, a typed answer, and checklist completion (a self-check list, or an `also_check` list). Adding cases changes it.
    - Only a run that was not stopped is scored: a case item's best counts only events with exactly 10 case results. A stopped Check is recorded with the cases it ran, and never scored.
    - **Attempts recorded before revisions existed** (no revision in the event) are **history only**. They are shown as "passed an earlier version" and never count, because a revisionless event cannot prove which check it passed.
    - Best scores are derived per revision (from the recorded events), and only the current revision counts toward mastery and done.
    - A pass on an earlier single-sample check is kept in history and shown as "passed an earlier version". It is not counted, so it never stands in for the 10-case evidence.
    - Import keeps the same rule.
  - **Concept progress under each unit's title** (author, 2026-12-06: "On web site, we should show progress on each concept under the title section"):
    - it uses the same formula **scoped to that unit's own evidence**: the unit's exercises, Try-its and cards attributed to the concept.
      - A student with every unit item at 100% and every unit card known sees full bars. (Unit "done" stays the separate 80%-of-core rule.)
      - With book-wide scope, that same student would see `if-statement` at about 20%;
    - the book page's map keeps the book-wide scope;
    - each unit's page shows, directly under its title, one row per concept the unit **introduces**: the concept name, a progress bar with its mastery, and a link to its teaching section (the D4 marker's anchor);
    - the concepts it **practises** follow, smaller and also with their mastery;
    - it updates after every Check and card review.
  - **The book page's map:** each concept row links to where it is introduced (unit and section), where it is practised (manifests' `practices:`), and its exercises and Try-its.
  - **Unit status** (the author's answer): **done** when every core (non-stretch) exercise's current-revision best is at least 80%; **in progress** once anything in the unit is attempted; challenges never block done.
  - **All state stays in the browser's existing IndexedDB store** (`progress.ts`):
    - no account, no server, and no request beyond the static, same-origin `mastery.json`;
    - the existing export and import carry scores and revisions.
- **D6 — Schema, in three steps.**
  - **site-ux-001 → 2.1.0 (additive).** It adds:
    - entry metadata: `concepts: {introduces, practices}`;
    - a lesson block's optional `teaches`.

    These are what the title strip and the chips need. This follows the 1.1.0 `cpu_ms` precedent, where new optional fields were a minor version.
  - **cases-001 → 2.2.0 (additive).** It adds the optional item fields `given` and `cases` (the typed projection of D3).
  - **tryit-001 → 3.0.0 (breaking).** It adds the `try-it` item kind to the closed `kind` enum, as plan aio-003 treated its enum change (2.0.0).
  - **Each step updates every producer and reader:**
    - the schema, `tools/export/__init__.py`'s schema id and `tools/export/check.py`;
    - the site's bundle loader, which binds the schema id (`site/src/lib/bundle.ts`), its `types.ts` and `checks.ts`;
    - the offline manifests (`site/scripts/offline-manifest.ts`);
    - the runner harness;
    - the aio adapter, which emits no cases or Try-its.
  - **Progress store (v7.3):** no new store. Events already hold every case result (`detail.cases`) and are indexed by `item_key`, so per-revision bests are derived from revisioned events. The IndexedDB schema keeps version 2, and no record is lost. A pre-cases (1.0.0) export still imports.
  - **Progress events:** `tools/export/schema/progress-event.schema.json` (`py4kids/progress-event/1.0.0`) has a closed top level, a closed `detail` and a closed `kind` enum, and `progress-io.ts` validates every imported event.
    - cases-001 bumps it to **1.1.0**, adding only `revision`. `detail.cases {n, pass}` already exists in 1.0.0.
    - The enclosing `progress-export.schema.json` pins event 1.0.0, and `progress-io.ts` rejects other ids. It moves to **1.1.0** in the same plan and still imports 1.0.0 exports, with a mixed-version round-trip test.
    - Try-its record as the existing item-attempt kind with their item key, so tryit-001 needs no new event kind.
    - `validateEvent` and `EventDetail` (`progress.ts`) are updated in the same plan, and a legacy-import test imports 1.0.0 events.
  - Without `cases.yaml`, every bundle exports byte-identically apart from the version string, checked as in plan aio-003 H.4.
- **D7 — Make each concept and teaching point visibly separate.**
  Author (2026-12-06): "make the topic more obvious in the website page. currently it is hard to separate concept or teaching points."
  - Today a lesson page renders as one flat run of sibling blocks.
    - A section heading is only an `<h3>` inside a prose block.
    - The ladder labels are plain bold text.
    - Only *Notice* gets a panel.
  - The reading view instead groups blocks at build time, by these rules:
    - **Opening:** the blocks before the first band (the hook and `### You will learn`) form an untitled opening section, styled as the unit's introduction, with no card chrome.
    - **Lesson band:**
      - a `## Lesson N` heading, with `:`, `—`, `–` or `-` after the number (python-concepts and python-projects use `:`; usaco-bronze and acsl use `—`), becomes a full-width band;
      - other `##` headings (`Final build`, `Project`) become bands with their own titles;
      - aio books band each `lesson.parts[]` entry (already titled, `site/src/lib/lesson-blocks.ts`).
    - **Section card:**
      - each `###` heading inside a band becomes a bordered card with an accent rule. It holds all of the section's blocks, so where one teaching point ends and the next begins is unmistakable.
      - A band with no `###` heading (for example, usaco-bronze's lessons, which teach under `##`) gets a single card holding the band's blocks.
    - **Concept label and chips:** a card whose opening cell carries a D4 `teaches:` marker shows a "Concept" label and chips with the registry names. Other cards (`You will learn`, `Recap`) are plain.
      - Markers exist only for python-concepts in this design. The other py4kids books get bands and cards without chips.
      - aio manifests carry only unit-level concepts (`concepts_taught`, `concepts_used`), so aio part bands carry no chips; an aio unit's concepts appear once, in the strip under its title (clarified by plan site-ux-001).
    - **Teaching steps:** the ladder labels (**Minimal:**, **One twist:**, **Realistic:**, **Real input:**) become step badges with a vertical connector.
    - **Panels:** Notice, error demo and Try-it get distinct panels with their own label and colour token, in light and dark themes.
  - No content changes, apart from python-concepts' `teaches:` markers and the 28 cell splits (D4).
  - **Structure report.**
    - The build writes a structure report for all six site books: per lesson, its bands, cards and chips, or "flat" with the reason.
    - site-ux-001's post-execution report includes it.
    - Every flat lesson is either fixed in the parser or accepted there with its reason.
    - python-projects' coarser structure (8 `###` headings in 10 lesson entries, no ladder labels) is expected to show as bands with few cards, and is accepted as such.
  - The slide view is unchanged, apart from a concept chip on a teaching section's first slide.
- **D8 — A vertical table of contents.**
  Author (2026-12-06): "also provide toc at the right or left vertically for navigation."
  - **Wide screens** (≥ 1100 px): every site book's lesson page gets a sticky vertical TOC on the **left** (the author's answer).
    - It lists the bands, the cards under each, and the Try-its with their best score once attempted.
    - It highlights the card in view, using an `IntersectionObserver`.
    - Bands collapse to their cards.
  - **Narrow screens:** a "Contents" button opens the same list as a disclosure at the top, with no horizontal scroll at phone width (the 16 px gutter rule).
  - **The practice page** gets the same TOC over its exercises, with each exercise's best percentage.
  - **Accessibility:**
    - `<nav aria-label="On this page">`;
    - `aria-current="location"` on the entry in view;
    - keyboard reachable;
    - axe clean in both themes.
  - It ships no inline script or style (the CSP).

## 3. Verification (for the plans implementing this design)

- **Tooling tests:**
  - declared-given splitting, including the 5 unparsable debug starters, and the redefinition detector, with `n = n // 10` treated as a read;
  - per-case solution runs:
    - *Medal Ladder* on four cases, one per medal;
    - *Garden Border* calls;
    - a class method expression;
    - an identity predicate;
    - a global-state expression;
    - a file exercise that writes then reads;
    - a failing or timed-out case followed by a passing one;
    - a correct function solution that also prints its sample calls scores 100% (its own output is shown, not hashed);
    - a stdin case for `input`, an `observe:` case, and a turtle `turtle_segments()` case;
  - identical normalisation in the exporter and the browser (one module);
  - the D3 CI rules: count, distinct, clean runs, givens read, not all identical, coverage with `unreachable:`;
  - the typed case projection and the provenance-scoped leak check, which must pass on *Medal Ladder* and fail on an injected hidden case answer;
  - the `teaches:` marker rule (exactly once, after the opener) and the ordered Try-it closure, including a misplaced Try-it that must fail;
  - schema 2.1.0, 2.2.0 and 3.0.0 readers, progress-event 1.1.0, the progress store unchanged at version 2 (no IndexedDB upgrade, v7.3), site-computed revisions, and the legacy-import rule;
  - the cell-split check (every `###` opens a cell), the retired-id mapping, the per-Try-it `concept:` rule and the Try-it placement rule;
  - revision stability across rebuilds with unchanged content, including each schema step;
  - the unit-1 Lesson-1 exception (allowed for the three named Try-its, rejected elsewhere) and the `MANUAL_ONLY` skip;
  - the `stdin-case` exemption and the turtle Try-it pilot.
- **Site tests:**
  - a 10-case Check reports `n/10`;
  - `print("Gold")` on *Medal Ladder* scores 10%, and a correct solution 100%;
  - re-assigning `score` is reported, not scored;
  - a Try-it runs inline in the reading view;
  - the concept progress under the unit title and the book map move after a Check, and survive a reload; all of unit 3 at 100% shows full bars under unit 3's title;
  - an old-revision pass shows as "earlier version" and does not count;
  - no request leaves the origin (the existing no-network e2e);
  - axe on all new UI;
  - the D7 structure report for all six books, with one sampled e2e page per book showing bands, cards and, where present, chips and step badges, plus CSP and axe;
  - the TOC lists every card, its anchors resolve, scroll spy marks the card in view, and the phone-width layout has no horizontal scroll.
- **Content gates:** every case set, rewrite, marker and Try-it goes through the content-review gate. Reviewers solve Try-its blind and judge the case sets' boundary coverage and every `unreachable:` reason.
- `ci-local.sh` green, `pre-merge-guard --pr` and a post-execution report, as always.

## 4. Rollout

Autopilot runs every row through merge (the author's answer), in order. Each row is its own plan with its own gates and CI.

| Plan | Scope | Verification |
|---|---|---|
| **site-ux-001** Concept-first pages | D7 opening, bands, cards, chips, step badges and panels; D8 TOC; the 28 python-concepts cell splits and the `teaches:` markers (62, exactly once), with their reader and CI rule; schema **2.1.0** and its readers; the unit-title concept strip and map links of D5, covering every concept with no threshold, on card-only evidence until cases-001. **All six site books.** | the D7 structure report for six books; sampled e2e per book; axe and CSP; marker rule; slide audit unchanged |
| **cases-001** Cases mechanism + pilot | D2/D3 tooling (given-values, expression, stdin, `observe:`), schema **2.2.0** and all its readers, progress-event **1.1.0**, the Given panel, the multi-case Check and percentage, isolation, the redefinition detector, D5's formula with exercise scores, revisions and the done rule; **pilot:** unit 3's `cases.yaml` and its rewrites, plus one unit-05 no-input rewrite to prove that path | §3 tooling and site tests; bundles unchanged without `cases.yaml` |
| **cases-002…** Case sets | the other 12 units' `cases.yaml` and their D1 rewrites (listed per plan), three or four units per plan; case sets and rewritten statements by one Opus subagent, rewritten solutions by a separate fresh Opus session (AGENTS.md); answers computed automatically | D3 CI rules; content gate |
| **tryit-001** Try-it mechanism + pilot | the `try-it` kind (schema **3.0.0** and all its readers), `lesson-solutions.ipynb` in the execution and hygiene checks, the ordered closure and placement checks, the `stdin-case` exemption, the inline editor, the slide and edition rendering; **pilots:** unit 3's Try-its, the unit-1 `input` Try-it and one unit-6 turtle Try-it | tooling, site and edition tests; content gate, blind solving |
| **tryit-002…** Try-its | the other 12 units' Try-its (62 in total with unit 3's), three or four units per plan; statements and solutions in separate Opus sessions (AGENTS.md) | content gate, blind solving |

Volume: about 288 case-able exercises after the rewrites, so about 2,880 cases, plus 62 Try-its (620 cases).

## 5. Non-goals

- Server-side tracking, accounts, a teacher dashboard or any class-wide view (the repo is public and student data never leaves the device; a teacher view would need its own design and the author's trust decision).
- Interactive `input()` that a person types into (design 003 keeps the `input()` forms as shown text). Non-interactive stdin cases are allowed only for the `input` concept (D3).
- Changing the contest books' fixtures judge, or the aio books' content (they get only D7/D8's layout).
- Grading: percentages are for the student's own feedback and the mastery map, not marks.

## Design Review

### Pre-gate review — Codex gpt-6-sol (2026-12-06; old roster, recorded but not a gate verdict)
- **Verdict**: REJECT (1 BLOCKER, 5 MUST).
1. `[FIXED]` BLOCKER: function cases would ship expected values in assert source (`site/src/lib/checks.ts:172-175`). → D3: cases ship only hashes; the canonicalised return value is hashed; the client-artifact leak scan.
2. `[FIXED]` MUST: no rule for running a solution per case (Medal Ladder's solution hard-codes `score = 95` and asserts "Gold"). → D3: given block, task region and trailing sample asserts are split per case; function exercises run only their definitions; a four-medal regression.
3. `[FIXED]` MUST: the coverage rule had no measured region. → D3: the task region or function bodies, traced with `sys.settrace`; `unreachable:` with a reason, accepted by the content gate.
4. `[FIXED]` MUST: the existing prereq check is per entry and cannot order Try-its (`tools/curriculum.py:492-524`). → D4: a new cell-level ledger is a tryit-001 deliverable.
5. `[FIXED]` MUST: a new item kind in a closed enum is not a minor bump. → D6: schema 3.0.0, the readers listed, and the progress migration.
6. `[FIXED]` MUST: layout verification covered only python-concepts; aio parts and python-projects' `### Recap` need rules. → D7: per-model heading rules, concept chips only for sections that teach, and a structure report for all six books.

### Round 1 — [codex] gpt-6.2-sol (2026-12-06), on v3 `f5e07114`
- **Verdict**: REJECT (1 BLOCKER, 5 MUST). Pre-gate finding 3 confirmed closed.
1. `[FIXED]` BLOCKER: stdout and return-value comparison cannot express object identity or state (unit-13 *Closest Point*). → D3 expression cases: `setup` + `expr`, with identity as a predicate; non-value `repr` is an error; task-preserving rewrites authorised (D1).
2. `[FIXED]` MUST: concept detection is not teaching (`tools/concept_scan.py`; naming, comments, error messages). → D4: reviewed `teaches:` markers, detection only a cross-check, Try-its earn no credit, starter and solution checked against the preceding markers, no `input()` Try-its.
3. `[FIXED]` MUST: a global expected-text scan is unsatisfiable (*Medal Ladder* names every medal). → D3: a typed projection plus a provenance-scoped free-text check.
4. `[FIXED]` MUST: per-case isolation unspecified (the harness keeps its session directory; unit-12 files). → D3 isolation: fresh namespace, case-local directory with declared `files:`, per-case seed and timeout, error continues; shared normalisation module.
5. `[FIXED]` MUST: §4 contradicted D6 and D7; D7 depended on a later ledger. → §4 rewritten: site-ux-001 adds the markers; 2.1.0 in cases-001, 3.0.0 in tryit-001, with every reader named.
6. `[FIXED]` MUST: no policy for old passes after cases are added. → D5 revisions: `check_revision`, per-revision bests, earlier passes shown but not counted.

### Round 1 — [opus] Opus 5.5 (2026-12-06), on v3 `f5e07114`
- **Verdict**: REJECT (2 BLOCKER, 7 MUST, 2 NIT).
1. `[FIXED]` BLOCKER: 19 of 62 introduced concepts are never detected in their unit, and the unit-3 hook is "first taught". → D4 `teaches:` markers (as [codex] 2).
2. `[FIXED]` BLOCKER: the leak scan fails on the pilot. → D3 provenance-scoped check (as [codex] 3).
3. `[FIXED]` MUST: given and split rules fail on 67 of 111 solutions (accumulators, mid-task asserts, 5 unparsable debug starters; 115 was wrong). → D2 declared `given:`, line-based split; D3 removes every top-level assert for cases; §1 counts corrected.
4. `[FIXED]` MUST: unit-04 Exercise 9's solution ignores its given. → D3 rules 3 and 4 (givens read, results not all identical); D1 rewrite case 5.
5. `[FIXED]` MUST: argument tuples do not fit 15 function exercises (several `def`s, classes, zero-arg, globals, printing functions). → D3 expression form, stdout always observed; D1 rewrite case 4.
6. `[FIXED]` MUST: small domains cannot give 10 distinct cases. → D1 rewrite case 3.
7. `[FIXED]` MUST: §4 and D6 disagreed on the bump. → D6 two steps, 2.1.0 then 3.0.0.
8. `[FIXED]` MUST: the D5 formula was unspecified, and so was `check-self`. → D5 formula; `check-self` done = 1; `mastery.json` gains item concepts.
9. `[FIXED]` MUST: D7 misread usaco-bronze (`## Lesson N —`, teaching under `##`) and python-projects. → D7 lesson-heading rule accepts `—`; a band without `###` gets one card; python-projects' coarse structure accepted in the report.
10. `[FIXED]` NIT: the pilot did not exercise a true no-input rewrite. → cases-001 adds one unit-05 rewrite.
11. `[FIXED]` NIT: `n = n // 10`, negative and tuple literals, `lesson-solutions.ipynb` hygiene. → D2 and D4.

### Round 2 — [codex] gpt-6.2-sol (2026-12-06), on v4 `751f3c44`
- **Verdict**: REJECT (1 BLOCKER, 3 MUST). Round 1: 14 of 17 closed; [codex] 1, 5 and 6 reopened as findings 4, 2 and 3.
1. `[FIXED]` BLOCKER: `input` is an introduced concept, but Try-its could not read input. → D3 stdin form (non-interactive, `input` concept only); D4 concept-specific forms; §5 reworded.
2. `[FIXED]` MUST: site-ux-001 had no bundle contract for markers and concept rows, and mastery's threshold hid rows. → D6 step 2.1.0 in site-ux-001; D5 projection covers every concept with no threshold.
3. `[FIXED]` MUST: revision identity was undefined for single-check and unconverted items. → D5: the site computes every item's revision from its check projection; a legacy-attempt rule.
4. `[FIXED]` MUST: given-values cases could not also observe state. → D3 `observe:`.

### Round 2 — [opus] Opus 5.5 (2026-12-06), on v4 `751f3c44`
- **Verdict**: REJECT (1 BLOCKER, 4 MUST, 4 NIT).
1. `[FIXED]` BLOCKER: expression cases hashed the student's own sample prints, so correct students scored 0/10. → D3: only the stdout of `setup`/`expr` is hashed; the student's top-level output is shown, not hashed; a §3 test.
2. `[FIXED]` MUST: the Try-it rule was uncheckable and contradicted `input`, `run-program`, `comment`, `error-messages` and the turtle concepts. → D4: a per-Try-it `concept:`, concept-specific forms, and `check-self` for `run-program`/`comment` only.
3. `[FIXED]` MUST: 28 of 203 `###` headings sit mid-cell. → D4: site-ux-001 splits those cells (a declared content change); every `###` then opens a cell.
4. `[FIXED]` MUST: the progress-event schema is closed. → D6: progress-event 1.1.0, Try-its as item attempts, validator updates, a legacy-import test.
5. `[FIXED]` MUST: 22 of 62 introduced concepts are missing from `mastery.json`. → D5: no threshold; every concept shown; unattempted evidence counts 0, with "not started" and "no practice yet" states.
6. `[FIXED]` NIT: given-name wording. → D2: the declared names come first in the leading run, in the starter's order.
7. `[FIXED]` NIT: loop-counter debug exercises. → D1 case 2 lists unit-04 2, 20, 21, 23.
8. `[FIXED]` NIT: canonical key sort, executable lines, the detector on references. → D3 and D2.
9. `[FIXED]` NIT: Try-it starters must run clean; pre-band blocks; the 196 count. → D4 starters (`error-demo` tag); D7 opening section; §1 corrected to 190.

### Round 3 — [codex] gpt-6.2-sol (2026-12-06), on v5 `10c99981`
- **Verdict**: REJECT (2 MUST, 2 NIT). Round 2: 11 of 13 closed.
1. `[FIXED]` MUST: stdin and turtle Try-its conflict with notebook verification (`tools/notebooks.py` interactive rules). → D4: a `no-exec` starter, a `stdin-case` solution exemption verified by the case machinery, the turtle stub convention, and pilots in tryit-001.
2. `[FIXED]` MUST: legacy eligibility is undecidable from a release-wide hash. → D5: revisionless events are history only.
3. `[FIXED]` NIT: the progress-export schema pins event 1.0.0. → D6: export 1.1.0, still importing 1.0.0.
4. `[FIXED]` NIT: the typed projection omitted stdin, `observe:` and files. → D3 lists them.

### Round 3 — [opus] Opus 5.5 (2026-12-06), on v5 `10c99981`
- **Verdict**: REJECT (3 MUST, 7 NIT). Round 2 closed, with new gaps noted.
1. `[FIXED]` MUST: the unit-title strip reads about 20% for a finished unit, because evidence is book-wide (`print` is attributed to 337 items). → D5: the strip is scoped to the unit's own evidence; a §3 test.
2. `[FIXED]` MUST: `print` and `string-literal` precede `variable`, and `naming` has nothing observable. → D4: the complete single-check Try-it list, plus a decidable placement rule.
3. `[FIXED]` MUST: a revision over the client projection changes with its shape. → D5: a canonical, versioned hash of the item's own check data; a stability test.
4. `[FIXED]` NIT: split cells retire their `#2` keys. → D4: mapped in the retired-id file.
5. `[FIXED]` NIT: `turtle_segments()` is not bound, and the recorder is module-level. → D3: binding plus a reset per case.
6. `[FIXED]` NIT: stdin had no mechanism, and the prompt goes to stdout. → D3: one shared `input` override.
7. `[FIXED]` NIT: progress-export schema. → D6 (as [codex] 3).
8. `[FIXED]` NIT: event 1.1.0 adds only `revision`; the legacy clause was uncheckable. → D6 and D5.
9. `[FIXED]` NIT: unit 6 already has three `### Try it yourself` sections. → D4: converted in unit 6's Try-it plan.
10. `[FIXED]` NIT: a student's sample calls can change globals that `expr` reads. → D3: `setup` rebinds them, checked by CI.

### Round 4 — [codex] gpt-6.2-sol (2026-12-06), on v6 `87d26513`
- **Verdict**: APPROVE WITH NITS (3 NIT). All round-3 findings closed; no author decision required.
1. `[FIXED]` NIT: turtle notebook conventions (lesson `no-exec`, solutions use the stub). → D4 names both.
2. `[FIXED]` NIT: stage Try-it completeness across pilots. → D4 staged enforcement.
3. `[FIXED]` NIT: full bars mean mastery, not completion. → D5 wording.

### Round 4 — [opus] Opus 5.5 (2026-12-06), on v6 `87d26513`
- **Verdict**: REJECT (1 MUST, 5 NIT). All round-3 findings closed.
1. `[FIXED]` MUST: the ordered closure makes unit 1's Lesson-1 Try-its impossible (any string is `string-literal`, taught later). → D4: a narrow, named exception; `MANUAL_ONLY` ids skipped; a §3 test.
2. `[FIXED]` NIT: Try-its should count toward their declared concept. → D4: declared plus detected.
3. `[FIXED]` NIT: `lesson-solutions.ipynb` cannot join hygiene "by name". → D4: tryit-001 defines its policy (assert floor, turtle route, `stdin-case` dropped from execution, structure rule).
4. `[FIXED]` NIT: the single-check Try-its contradicted the "10 cases" rules; where kind and id are declared. → D1 and D4.
5. `[FIXED]` NIT: full-bars wording; `answer_format` undefined; absent fields. → D5.
6. `[FIXED]` NIT: placement at the lesson's end; the session split for cases-002 rewrites. → D4 and §4.

### Round 5 — [codex] gpt-6.2-sol (2026-12-06), on v7 `7bc5f6b5`
- **Verdict**: APPROVE WITH NITS (3 NIT). All nine round-4 findings closed; no author decision required.
1. `[FIXED]` NIT: keep the assessment boundary explicit; `MANUAL_ONLY` exempts automation, not closure. → D4 (v7.1).
2. `[FIXED]` NIT: placement before the earlier of the next marker and the band's end. → D4 (v7.1).
3. `[FIXED]` NIT: residual "by name". → D4 (v7.1).

### Round 5 — [opus] Opus 5.5 (2026-12-06), on v7 `7bc5f6b5`
- **Verdict**: APPROVE WITH NITS (3 NIT). All round-4 findings closed; no CRITICAL RULE broken.
1. `[FIXED]` NIT: concepts taught in a lesson opening, before any `###`. → D4: the marker goes on the `## Lesson N` cell (v7.1).
2. `[FIXED]` NIT: placement could cross into the next lesson. → D4 (v7.1, as [codex] 2).
3. `[FIXED]` NIT: does the "omit empty" rule apply recursively? → D5: top-level check fields only (v7.1).

**Consensus (round 5):** [codex] APPROVE WITH NITS and [opus] APPROVE WITH NITS, all nits folded into v7.1. The design is APPROVED.

