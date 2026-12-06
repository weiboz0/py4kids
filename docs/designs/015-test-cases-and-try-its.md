# Design 015 — Concept-first lesson pages: clear sections and a TOC, ten test cases per exercise, in-class Try-its, a local mastery map

**Status:** DRAFT v4 (2026-12-06).
- v4 folds design-gate round 1 ([codex] gpt-6.2-sol REJECT: 1 BLOCKER, 5 MUST; [opus] REJECT: 2 BLOCKER, 7 MUST, 2 NIT) and the author's new requirement 7.
- v3 folded a pre-gate Codex review (gpt-6-sol, REJECT: 1 BLOCKER, 5 MUST).
- v2 folded the author's answers (§1a).

Next: the 2-way design gate (Codex `gpt-6.2-sol` + independent Opus, per the 2026-12-06 roster), then autopilot.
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
- Lessons teach each concept as a graduated ladder (Minimal → One twist → Realistic, books 1 design 003) in 196 teaching sections.
  There is no practice inside the lesson: the student practices only in `exercises.ipynb`, after the whole unit.


## 2. Decisions

- **D1 — Ten cases, a percentage score.**
  - Every *case-able* exercise carries exactly **10 cases**.
    - Its score is `passed / 10`, shown as a percentage and as one row per case.
    - Case 1 is always the worked sample already in the statement, so the student's first Check shows a known answer.
  - **Case-able:** every exercise except `check-predict` and `check-self`. Those two stay single-check and score 0% or 100%.
    A `check-self` ticked done counts as 100%.
  - **Task-preserving rewrites** (the author's answer, §1a) make an exercise case-able when it is not. The rewrite keeps the exercise's number, title, task and concept closure, and its worked sample becomes case 1. Rewrites are content changes, through the content gate. The cases are:
    1. *No inputs* (a fixed picture or message):
       - the exercise takes given values, for example a picture's sizes, counts or colours;
       - about 11 exercises: unit-01 6, 14, 17, 18; unit-02 18; unit-05 2, 3, 4, 7, 27, 28 (measured at `f5e07114`).
    2. *Debug* ("repair this"): the broken program's values become given values, and the cases test the repaired program.
    3. *Small domain:*
       - when the givens admit fewer than 10 distinct valid cases, the exercise gains another given value so that 10 distinct cases exist;
       - examples: unit-03 Exercise 19, a single bool; *Weekend Label*, 7 day names.
    4. *Zero-argument or global-state functions* (unit-07 exercises 17 and 23): the function gains a parameter, or the case setup varies the state it reads (D3).
    5. *A solution that ignores its given*: the solution is fixed so that it reads the given. Example: unit-04 Exercise 9 hard-codes `12` and never reads `last_score`.
  - Each case-set plan lists its rewrites by number before writing them.
- **D2 — Givens are declared data, separate from the student's code.**
  - **Declared, not inferred.** Each given-values exercise's `cases.yaml` entry names its givens, for example `given: [score]`.
    - The givens are the starter's leading assignments to exactly those names. The starter is split line by line, so a debug starter that does not parse still splits.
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
- **D3 — Cases, how answers are computed, and how a case runs.**
  - **Where cases live:** a per-unit `cases.yaml` beside `exercises.ipynb`. It is keyed by exercise number, and by Try-it id under `try-its:`. Each entry has one of two forms:
    - **given-values:** `given: [names]` and 10 value sets;
    - **expression:** 10 cases, each an optional `setup` (a few lines of reference-authored, visible code) and an `expr` (a Python expression), evaluated after the student's code.
      - This form covers function calls (`rectangle_perimeter(8, 5)`), methods (`Rect(3, 4).area()`), several functions, and state checks after a mutation (`setup: inventory = {...}; add_item(inventory, "pen")`, `expr: inventory`).
      - It also covers module globals (`expr: total`) and object identity as a predicate (`setup: pts = [...]`, `expr: closest_point(pts, (0, 0)) is pts[2]`).
    - An entry may also list `files:` (name and text) that each case starts with, for the unit-12 file exercises.
  - **What is observed and hashed:** the case's normalised stdout, plus, for an expression case, the canonical form of the expression's value. Canonical form means:
    - `repr`;
    - floats rounded to 9 significant digits, recursively;
    - dict and set entries sorted;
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
  - **What the client receives.** Each case ships its given values, or its `setup` and `expr`, and its **hash**. Never an expected text or an assert.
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
    5. **coverage:** the 10 runs together execute every line of the measured region, which is the task region for a given-values entry and the function or method bodies for an expression entry. Lines are traced with `sys.settrace`. A line that is genuinely unreachable from valid inputs may be listed under `unreachable:` with a reason, which the content gate must accept.

    Boundary values for numeric thresholds are a reviewer duty, not a CI rule.
- **D4 — In-class Try-its.**
  - A **Try-it** is a short exercise placed **inside `lesson.ipynb`, right after the section that teaches a concept**, for instant practice the moment the concept is taught.
    - It may duplicate or vary an existing exercise (same task, different conditions or inputs).
    - It is case-able (D1–D3, 10 cases) and small: one to eight lines of student code.
    - It never reads `input()` (§5).
  - **Rule** (the author's answer): every concept in a unit's `introduces:` gets at least one Try-it, after its teaching section. That is 62 in the book.
  - **Teaching markers (the ledger).**
    - Each teaching section's opening markdown cell carries cell metadata `teaches: [concept-id, ...]`.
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
    - A concept that detection cannot see is the reviewer's duty.
    - This ordered check is a tryit-001 deliverable. Today's prereq check (`tools/curriculum.py`) advances per whole entry and cannot see order inside a lesson.
  - **Notebook form:**
    - a markdown cell tagged `try-it` (heading `#### Try it: <title>`, statement, worked sample), then one starter code cell;
    - solutions in a new `lesson-solutions.ipynb`, which joins the solution-notebook execution and hygiene checks by name; the student-facing lesson never holds a solution;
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
    - **mastery** = Σ weight × score / Σ weight, over the attributed cards and items. A concept with nothing attempted shows "not started" rather than 0%.

    `mastery.json` gains each item's concepts and revision, alongside the cards'.
  - **Revisions.**
    - Each item carries `check_revision`, a hash of its check projection. Adding cases changes it.
    - Best scores are stored per revision, and only the current revision counts toward mastery and done.
    - A pass on an earlier single-sample check is kept in history and shown as "passed an earlier version". It is not counted, so it never stands in for the 10-case evidence.
    - Import keeps the same rule.
  - **Concept progress under each unit's title** (author, 2026-12-06: "On web site, we should show progress on each concept under the title section"):
    - each unit's page shows, directly under its title, one row per concept the unit **introduces**: the concept name, a progress bar with its mastery, and a link to its teaching section (the D4 marker's anchor);
    - the concepts it **practises** follow, smaller and also with their mastery;
    - it updates after every Check and card review.
  - **The book page's map:** each concept row links to where it is introduced (unit and section), where it is practised (manifests' `practices:`), and its exercises and Try-its.
  - **Unit status** (the author's answer): **done** when every core (non-stretch) exercise's current-revision best is at least 80%; **in progress** once anything in the unit is attempted; challenges never block done.
  - **All state stays in the browser's existing IndexedDB store** (`progress.ts`):
    - no account, no server, and no request beyond the static, same-origin `mastery.json`;
    - the existing export and import carry scores and revisions.
- **D6 — Schema, in two steps.**
  - **cases-001 → 2.1.0 (additive).** It adds optional item fields: `given`, `cases` (the typed projection of D3) and `check_revision`. This follows the 1.1.0 `cpu_ms` precedent, where new optional fields were a minor version.
  - **tryit-001 → 3.0.0 (breaking).** It adds the `try-it` item kind to the closed `kind` enum, as plan aio-003 treated its enum change (2.0.0).
  - **Each step updates every producer and reader:**
    - the schema, `tools/export/__init__.py`'s schema id and `tools/export/check.py`;
    - the site's bundle loader, which binds the schema id (`site/src/lib/bundle.ts`), its `types.ts` and `checks.ts`;
    - the offline manifests (`site/scripts/offline-manifest.ts`);
    - the runner harness;
    - the aio adapter, which emits no cases or Try-its.
  - **Progress store:** the IndexedDB version bumps, with an upgrade that keeps every record; per-case results and per-revision bests are new stores. A pre-upgrade export still imports.
  - Without `cases.yaml`, every bundle exports byte-identically apart from the version string, checked as in plan aio-003 H.4.
- **D7 — Make each concept and teaching point visibly separate.**
  Author (2026-12-06): "make the topic more obvious in the website page. currently it is hard to separate concept or teaching points."
  - Today a lesson page renders as one flat run of sibling blocks.
    - A section heading is only an `<h3>` inside a prose block.
    - The ladder labels are plain bold text.
    - Only *Notice* gets a panel.
  - The reading view instead groups blocks at build time, by these rules:
    - **Lesson band:**
      - a `## Lesson N` heading, with `:`, `—`, `–` or `-` after the number (python-concepts and python-projects use `:`; usaco-bronze and acsl use `—`), becomes a full-width band;
      - other `##` headings (`Final build`, `Project`) become bands with their own titles;
      - aio books band each `lesson.parts[]` entry (already titled, `site/src/lib/lesson-blocks.ts`).
    - **Section card:**
      - each `###` heading inside a band becomes a bordered card with an accent rule. It holds all of the section's blocks, so where one teaching point ends and the next begins is unmistakable.
      - A band with no `###` heading (for example, usaco-bronze's lessons, which teach under `##`) gets a single card holding the band's blocks.
    - **Concept label and chips:** a card whose opening cell carries a D4 `teaches:` marker shows a "Concept" label and chips with the registry names. Other cards (`You will learn`, `Recap`) are plain.
      - Markers exist only for python-concepts in this design. The other py4kids books get bands and cards without chips.
      - aio parts show their manifest concepts.
    - **Teaching steps:** the ladder labels (**Minimal:**, **One twist:**, **Realistic:**, **Real input:**) become step badges with a vertical connector.
    - **Panels:** Notice, error demo and Try-it get distinct panels with their own label and colour token, in light and dark themes.
  - No content changes, apart from python-concepts' `teaches:` markers.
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
  - identical normalisation in the exporter and the browser (one module);
  - the D3 CI rules: count, distinct, clean runs, givens read, not all identical, coverage with `unreachable:`;
  - the typed case projection and the provenance-scoped leak check, which must pass on *Medal Ladder* and fail on an injected hidden case answer;
  - the `teaches:` marker rule (exactly once, after the opener) and the ordered Try-it closure, including a misplaced Try-it that must fail;
  - schema 2.1.0 and 3.0.0 readers, the IndexedDB upgrade, revision-bound bests and legacy import.
- **Site tests:**
  - a 10-case Check reports `n/10`;
  - `print("Gold")` on *Medal Ladder* scores 10%, and a correct solution 100%;
  - re-assigning `score` is reported, not scored;
  - a Try-it runs inline in the reading view;
  - the concept progress under the unit title and the book map move after a Check, and survive a reload;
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
| **site-ux-001** Concept-first pages | D7 bands, cards, chips, step badges and panels; D8 TOC; the python-concepts `teaches:` markers (62, exactly once) and their reader and CI rule; the unit-title concept progress strip and map links of D5, on today's card-only mastery. **All six site books.** | the D7 structure report for six books; sampled e2e per book; axe and CSP; marker rule; slide audit unchanged |
| **cases-001** Cases mechanism + pilot | D2/D3 tooling, schema **2.1.0** and all its readers, the Given panel, the multi-case Check and percentage, isolation, the redefinition detector, D5's formula with exercise scores, revisions and the done rule; **pilot:** unit 3's `cases.yaml` and its rewrites, plus one unit-05 no-input rewrite to prove that path | §3 tooling and site tests; bundles unchanged without `cases.yaml` |
| **cases-002…** Case sets | the other 12 units' `cases.yaml` and their D1 rewrites (listed per plan), three or four units per plan; case sets and rewrites by an Opus subagent, answers computed automatically | D3 CI rules; content gate |
| **tryit-001** Try-it mechanism + pilot | the `try-it` kind (schema **3.0.0** and all its readers), `lesson-solutions.ipynb` in the execution and hygiene checks, the ordered closure check, the inline editor, the slide and edition rendering; unit 3's Try-its | tooling, site and edition tests; content gate, blind solving |
| **tryit-002…** Try-its | the other 12 units' Try-its (62 in total with unit 3's), three or four units per plan; statements and solutions in separate Opus sessions (AGENTS.md) | content gate, blind solving |

Volume: about 288 case-able exercises after the rewrites, so about 2,880 cases, plus 62 Try-its (620 cases).

## 5. Non-goals

- Server-side tracking, accounts, a teacher dashboard or any class-wide view (the repo is public and student data never leaves the device; a teacher view would need its own design and the author's trust decision).
- Running `input()` programs with typed cases (design 003 keeps `input()` forms as shown text).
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
