# Design 015 — Concept-first lesson pages: clear sections and a TOC, ten test cases per exercise, in-class Try-its, a local mastery map

**Status:** DRAFT v3 (2026-12-06).
- v3 folds a pre-gate Codex review (gpt-6-sol, REJECT: 1 BLOCKER, 5 MUST; recorded below).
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
  - by starter: 115 open with a *given-values* block (for example `score = 95`); none reads `input()` (design 003: `input()` forms are shown, not run).
- An `expected-output` check hashes the reference solution's output for the **one** given sample.
  So `print("Gold")` passes *Medal Ladder* (unit 3, Exercise 5), and so can a wrong threshold order.
- The site already has an on-device **mastery map** (`site/src/lib/mastery.ts`) driven only by quiz-card Leitner boxes.
  Exercise results are stored on the device (the progress store, `site/src/lib/progress.ts`) but never reach the map.
  Nothing leaves the browser except a student-initiated progress export.
- Lessons teach each concept as a graduated ladder (Minimal → One twist → Realistic, books 1 design 003) in 196 teaching sections.
  There is no practice inside the lesson: the student practices only in `exercises.ipynb`, after the whole unit.

## 2. Decisions

- **D1 — Ten cases, a percentage score.**
  Every *case-able* exercise carries exactly **10 cases**; its score is `passed / 10`, shown as a percentage and as one row per case.
  - **Case-able:**
    - an exercise whose starter opens with a given-values block (D2);
    - an exercise checked by asserts on a function the student defines (each case is one call).
  - **Not case-able:** only `check-predict` and `check-self`. They keep a single check and score 0% or 100%.
  - **Rewritten to be case-able (author's answer, §1a):**
    - every other exercise without inputs (a fixed picture or message, or a debug program) is rewritten to take a given block, keeping its task and its taught-before-assessed closure;
    - a picture exercise takes its sizes, counts or colours as given values;
    - a debug exercise takes the values its broken program uses.

    A rewritten exercise keeps its number and title. Its statement's worked sample becomes case 1. The rewrites are content changes, through the gates.
  - Case 1 is always the worked sample already printed in the statement, so the student's first run shows a known answer.
- **D2 — The given-values block is data, separate from the student's code.**
  - A starter's *given block* is its leading run of simple assignments of literals (`name = <int|float|str|bool|list|dict literal>`), ending at the first other line.
    `tools/` parses it with `ast`; a starter whose leading lines are not of that form has no given block.
  - The notebook does not change shape: the starter cell keeps `score = 95` on top, so the notebook still runs for a student working offline.
  - On the **site**:
    - the given block renders as a locked **Given** panel above the editor, which holds only the code below the block;
    - Run uses the sample's values;
    - **Check** runs the student's code once per case, with that case's values in the Given panel's place.

    The student's code is never edited or pattern-replaced, which is the "easy way to replace the initial block".
  - A student who re-assigns a given name in their own code (e.g. writes `score = 95` again) defeats every case. Check detects this, an assignment in the student's code to a given name before any read of it, and says so instead of scoring.
- **D3 — Where cases live, and who computes answers.**
  - Cases are authored in a per-unit `cases.yaml` beside `exercises.ipynb`, keyed by exercise number.
    - A given-values exercise lists 10 value sets.
    - A function exercise lists 10 argument tuples.
  - **No expected output is ever written by hand.** The export runs the reference solution once per case (the existing `tools/export/answers.py` machinery: fixed seed, run twice for stability, timeout).
  - **How a solution is run per case** (the solution cell is not run verbatim):
    - **Given-values exercise.** The solution code cell is split, with `ast`, into three parts:
      - its *given block*, under the D2 rule;
      - its *task region*;
      - its *trailing sample asserts*: the run of top-level `assert` statements that ends the cell (for example *Medal Ladder*'s `assert line_1 == "Gold"`).

      Per case, the export runs the case's assignments followed by the task region, and hashes stdout.
      The sample asserts run only for case 1, where they still guard the printed sample.
      CI requires the solution's given names to equal the starter's, and the trailing asserts to be the only asserts after the task region.
    - **Function exercise.** From the solution cell, the export executes only the top-level `import`, `def` and `class` statements and constant assignments; the sample asserts and sample prints are dropped.
      It then evaluates each case's call. Its value is canonicalised:
      - `repr` of the value;
      - floats rounded to 9 significant digits, recursively inside lists, tuples and dicts;
      - dict keys sorted.

      The canonical text is hashed. The case also records whether the call printed anything, so a function that prints instead of returning fails clearly.
    - A regression test runs *Medal Ladder* on four cases, one per medal, and *Garden Border* on three calls, and checks every expected text.
  - **The client never receives a hidden expected value.**
    - Every case ships its given values (or call) and a **hash**: of stdout for an output exercise, of the canonical return value for a function exercise.
    - No assert source is shipped for cases. The existing `asserts` projection (`site/src/lib/checks.ts`) is used only for exercises that stay single-check.
    - The runner's harness applies the same canonicalisation to the student's value, hashes it and compares.
    - A build test scans every generated client artifact (the check JSON, pages and bundles) for each case's expected text and fails on any hit, except case 1, whose answer the statement already prints.
    - As with today's `expected-output` hashes (design 012), a hash stops casual reading, not a determined brute force of a short answer. That is accepted for practice items that carry no marks.
  - **What a result row shows (author's answer):** the case's given values or call, pass/fail, and what the student's code printed or returned. The expected output of cases 2–10 is never shown. Case 1's is already in the statement.
    A failed asserts case shows the call and the student's value, never the expected value.
  - Rules checked by CI (`tools/`):
    - exactly 10 cases per case-able exercise, distinct, and the solution runs clean on all of them;
    - **coverage:**
      - the 10 runs together execute every line of the measured region: the task region for a given-values exercise, the function bodies for a function exercise;
      - lines are traced with `sys.settrace`, restricted to the region; sample asserts and dropped statements are outside it;
      - an uncovered line fails CI, which names it. If a line is genuinely unreachable from valid inputs, `cases.yaml` may list it under `unreachable:` with a one-line reason, and the content gate must accept the reason;
      - so a case set cannot be ten copies of one path.
    - for numeric thresholds in the statement, at least one case on each boundary (author/review judgment; a reviewer duty, not a CI rule).
- **D4 — In-class Try-its.**
  - A **Try-it** is a short exercise placed **inside `lesson.ipynb`, immediately after the teaching ladder of a concept**, for instant practice the moment the concept is taught.
    - It may duplicate or vary an existing exercise (same task, different conditions or inputs).
    - It is case-able by default (D1, 10 cases), small (one to eight lines of student code), and uses only what has been taught up to that cell.
    - **New ordered check (a tryit-001 deliverable).** Today's prereq check advances per whole entry (`tools/curriculum.py`), so it cannot see order inside a lesson. tryit-001 adds a cell-level ledger:
      - a concept in the unit's `introduces:` counts as taught at the first lesson code cell whose detected concepts include it (the existing concept detection that fills lesson blocks' `concepts`);
      - a Try-it's reference solution may use only the unit's `requires:`, earlier units' concepts, and concepts taught at or before the Try-it's cell;
      - a Try-it placed before its concept is taught fails, as does a concept in `introduces:` with no Try-it after its teaching cell.

      The rewritten exercises (D1) are checked by the existing whole-unit prereq and coverage checks, which apply because exercises follow the whole lesson.
  - **Rule (author's answer):** every concept in a unit's `introduces:` has at least one Try-it, right after the section that teaches it (about 62 in the book). A section may carry more.
  - **Notebook form:**
    - a markdown cell tagged `try-it` (heading `#### Try it: <title>`), the statement and its worked sample, then one starter code cell;
    - solutions live in a new `lesson-solutions.ipynb` (never in the student-facing lesson: content conventions);
    - its cases live in `cases.yaml` under a `try-its:` key;
    - `teacher-notes.md` pacing gains the Try-it minutes.
  - **Site form:**
    - an inline editor with Run and Check in the lesson's reading view;
    - the result rows and the percentage appear in place;
    - the slide view shows a Try-it as one slide with its statement (the class does it together; the editor stays in the reading view).
  - **Editions (author's answer):** the Student Edition prints a Try-it as a boxed exercise where it sits in the lesson, and the Teacher Edition adds its solution, as exercises are printed today. Cases are site-only.
  - Try-its are practice, not assessment: they never gate progress and are excluded from checkpoints.
- **D5 — The mastery map counts exercises, on the device only.**
  - A concept's mastery combines:
    - its quiz cards (as today);
    - the **best score** the student has reached on each exercise and Try-it tagged with that concept, so 7/10 counts 0.7.
  - The weighting stays design 012 D8's 1/k split across an item's concepts.
  - Each concept row links to where it is **introduced** (unit and lesson section), where it is **practised** (units from manifests' `practices:`), and its exercises and Try-its. This answers the author's "where is X taught".
  - Each unit shows done / in progress / not started, from the same scores (author's answer):
    - **done** when every core (non-stretch) exercise has a best score of at least 80%;
    - **in progress** once any exercise or Try-it of the unit is attempted;
    - challenges never block done.
  - **All state stays in the browser's existing store** (IndexedDB, `progress.ts`).
    - No account, no server, and no network request beyond the static, same-origin `mastery.json`.
    - The existing export/import buttons carry the scores like other progress.
- **D6 — Schema: a major version (3.0.0).**
  The item `kind` is a closed enum, so adding `try-it` is a breaking change, as plan aio-003 treated its enum change (schema 2.0.0).
  - **New fields:**
    - an item may carry `given` (the parsed given block) and `cases` (exactly 10 entries, each with values or a call, and a hash; never an expected text);
    - a new item kind `try-it`, attached to a lesson block by its key.
  - **Readers updated in the same plan:**
    - the schema and `tools/export/check.py`;
    - the site's bundle loader and types (`site/src/lib/bundle.ts`, `types.ts`) and check projections (`checks.ts`);
    - the offline download manifests (`site/scripts/offline-manifest.ts`);
    - the runner harness (`runner/py/harness.py`);
    - the aio adapter, which emits no cases.
  - **Progress migration:** the IndexedDB store (`progress.ts`) bumps its version with an upgrade that keeps every existing record. Per-case results and best scores are new stores or fields. A pre-3.0 progress export still imports.
  - Without `cases.yaml`, every bundle exports byte-identically apart from the version string, checked as in plan aio-003 H.4.
- **D7 — Make each concept and teaching point visibly separate.**
  Author (2026-12-06): "make the topic more obvious in the website page. currently it is hard to separate concept or teaching points."
  - Today a lesson page renders as one flat run of sibling blocks.
    - A section heading is only an `<h3>` inside a prose block, and nothing groups the blocks that belong to it.
    - The ladder labels (**Minimal:**, **One twist:**, **Realistic:**, **Real input:**) are plain bold text.
    - Only *Notice* gets a panel.
  - The reading view instead groups blocks, at build time, into nested sections. The heading rules are per content model:
    - **py4kids books** (python-concepts, python-projects, usaco-bronze, acsl):
      - **Lesson:** a `## Lesson N: …` heading becomes a full-width band. Other `##` headings (`Final build`, `Project`) become bands with their own title.
      - **Concept section:** a `###` heading becomes a bordered card with an accent rule and the heading.
        - The card carries a "Concept" label and chips only when the section first teaches one of the unit's `introduces:` concepts, by the D4 ledger. The chips show the registry `name`s.
        - Other sections (`You will learn`, `Recap`, `Two possible paths` when it teaches nothing new, and so on) are plain cards, labelled by their heading.
        - The card holds all of the section's blocks, so where one teaching point ends and the next begins is unmistakable.
    - **aio books:** each `lesson.parts[]` entry (already titled, `site/src/lib/lesson-blocks.ts`) becomes a band, and its `##`/`###` headings become cards under it. Concept chips come from the part's manifest concepts.
    - **Teaching step** (each ladder label): a small step badge (Minimal → One twist → Realistic → Real input) with a vertical connector, showing the ladder's progression inside the card.
    - **Notice**, **error demo** and **Try-it** (D4): distinct panels inside the card, each with its own label and colour token, in light and dark themes.
  - The grouping uses the existing headings and labels only, so no content changes.
  - A lesson whose structure does not parse renders flat, as today, and the build writes a structure report listing every site book's lessons as parsed or flat, with the reason.
  - site-ux-001 must show the report for **all six site books**, with every flat lesson either fixed in the parser or accepted with its reason in the plan's report.
  - The slide view is unchanged apart from showing the concept chip on a section's first slide.
- **D8 — A vertical table of contents.**
  Author (2026-12-06): "also provide toc at the right or left vertically for navigation."
  - On wide screens (≥ 1100 px), a lesson page gets a sticky vertical TOC on the **left** (author's answer), beside the reading column, on every site book. Each entry is an in-page anchor link.
    - It lists the lessons, the concept sections under each, and the Try-its, which carry their best score once attempted (D5).
    - It highlights the section in view (scroll spy, an `IntersectionObserver`; no scroll-position polling).
    - Lessons collapse to their concept sections.
  - On narrow screens, the TOC is a "Contents" button that opens the same list as a disclosure at the top of the page. No horizontal scroll at phone width (the site's 16 px gutter rule).
  - The practice page gets the same TOC over its exercises, with each exercise's best percentage.
  - Accessibility:
    - a `<nav aria-label="On this page">`;
    - the current entry marked `aria-current="location"`;
    - keyboard reachable;
    - axe clean in both themes.
  - Like everything else on the site, it ships no inline script or style (the CSP).

## 3. Verification (for the plans implementing this design)

- **Tooling tests:**
  - per-case solution runs (D3): the *Medal Ladder* four-medal regression, the *Garden Border* calls, and the trailing-assert and given-name rules;
  - the client-artifact leak scan (D3);
  - the ordered Try-it ledger (D4), including a misplaced Try-it that must fail;
  - schema 3.0.0 readers and the progress-store upgrade (D6);
  - given-block parsing on every starter in the book: the 115 found today are found, and no false block is reported;
  - the case rules of D3: count, distinctness, clean solution runs, solution line coverage;
  - hashing per case;
  - the redefinition detector;
  - Try-it prereq closure at the cell.
- **Site tests:**
  - Check on a given-values exercise runs 10 cases and reports `n/10`;
  - `print("Gold")` on *Medal Ladder* scores 10% (case 1 only);
  - a correct solution scores 100%;
  - re-assigning `score` is reported, not scored;
  - a Try-it runs inline in the reading view;
  - the mastery map moves after a Check and survives a reload;
  - no request leaves the origin (the existing no-network e2e);
  - axe on the new UI;
  - the D7 structure report for every site book (all six), with a sampled e2e page per book showing bands, cards and, where present, step badges, and the CSP and axe checks on each;
  - the TOC lists every section, its anchors resolve, scroll spy marks the section in view, and the phone-width layout has no horizontal scroll (D8).
- **Content gates:** every new case set and every Try-it goes through the 3-way content-review gate. Reviewers solve Try-its blind and judge the boundary coverage of case sets (D3).
- `ci-local.sh` green, `pre-merge-guard --pr`, post-execution reports, as always.

## 4. Rollout

| Plan | Scope | Verification |
|---|---|---|
| **site-ux-001** Concept-first pages | D7 sections, cards, step badges and panels; D8 TOC with scroll spy (lesson and practice pages, all py4kids books, since it needs no content change) | site and e2e tests of D7/D8; axe; slide audit unchanged |
| **cases-001** Mechanism | D2/D3 tooling, schema minor bump, the site's Given panel, the multi-case Check and percentage, the redefinition detector, D5's map, links and done rule; **one pilot unit** (unit 3, Decisions) gets its `cases.yaml` and its no-input rewrites | the §3 tooling and site tests; py4kids bundles unchanged without `cases.yaml` |
| **cases-002…** Case sets | `cases.yaml` for the remaining 12 units, a few units per plan, **including the rewrites of their no-input exercises** (D1) (content: Opus subagent; case-answer computation is automatic) | D3 CI rules; content gate; rewritten exercises' solutions run clean |
| **tryit-001** Try-it mechanism + pilot | D4 tooling (tag, `lesson-solutions.ipynb`, cell-level prereq), site inline editor, editions; Try-its for unit 3 | tooling, site and edition tests; content gate |
| **tryit-002…** Try-its | the remaining 12 units, a few per plan (statements and solutions in separate Opus sessions, per AGENTS.md) | content gate, blind solving |
| later | the same for `python-projects` | — |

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

