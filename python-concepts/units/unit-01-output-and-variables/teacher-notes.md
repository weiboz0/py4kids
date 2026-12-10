# Teacher Notes — Unit 01: Output & Variables

## Goals

Students leave able to run a program, print output (one value, several values with commas, and with
`sep=`/`end=`), write comments, use string literals including the escapes `\n`, `\t`, `\"` and
triple-quoted strings, store values in well-named variables, read a value from the keyboard with
`input()`, join text with `+` and with f-strings, and read a Python error message when something breaks.
Success looks like: every student changes three saved values and watches the whole "fact card" reprint
itself correctly, can point to where each value is stored, and can turn a fixed-value program into a
"real program" that reads its values with `input()`.

This is the first unit of the concept-first edition, so it is also where students learn the shape of a
*Python, Concept by Concept* exercise: read the **Specification**, look at the **worked sample** (given values → expected
output), make your cell produce that exact output, and then read the **Real version** line — the same
program written to read its input, the way a contest problem does.

## Pacing

Budget: three lessons of 60–90 minutes. Ten concepts land here — the year's joint-heaviest introduction
load — so each is taught as a short **worked-example ladder** (minimal → one twist → realistic, with a
*Notice* line per rung). Every code cell adds **one** new idea. The lesson-count is advisory.
Each concept closes with a boxed **Try-it** (2–5 minutes each, about 35 in all; ten in this unit).
Five are quick single checks: Lunch Menu (`print`) and Pet Day Notice (string literals) check the exact
output; Countdown in Order (running a program), Science Fair Sign (comments) and Rename the Vague
Variables (naming) end in a short self-check list. The others run 10 cases.
Students type the answer in the boxed cell and press Check on the site;
the score counts toward that concept but never gates progress, so let a stuck student move on and
revisit it. The older interactive cells, headed **Try it yourself**, are separate: real programs
students run at home or with you live.

- **Lesson 1 — Make Output Appear (run-program, print, comment, string-literal).**
  Open on the fact-card thread. `print(...)`; then the new **Printing several things** ladder:
  `print("Name:", "Maya")` (a comma adds a space) → `sep=" / "` → `end=""` (one cell, two prints on one
  line). Comments; quotes; the new **Special characters** ladder: `\n`, `\t`, `\"`, then a triple-quoted
  three-line picture. No input yet (Lesson 1 is exempt from the real-input rule).
  Try-its (~12 min): Countdown in Order, Lunch Menu, Science Fair Sign, Pet Day Notice.
- **Lesson 2 — Save Values (variable, naming, input).**
  Assign values (the **Pet Card** Try-it); choose clear names (**Rename the Vague Variables**); then
  `input()` — the three "Try it yourself" cells are real programs
  students run at home or with you live (e.g. `name = input("Name: ")`, then `print("Hello,", name)` —
  the comma form, because `+` comes in Lesson 3).
  Close the `input()` section with the **Welcome Reply** Try-it (~5 min): students read a name and print
  a fixed welcome line, then the name. On the site its Check runs 10 typed replies; in the notebook the
  cell is not run, so students try it as a program, the same way as the "Try it yourself" cells.
- **Lesson 3 — Assemble the Card (string-concat, f-string, error-messages).**
  `+` (the **Username Maker** Try-it), then f-strings (**Library Reminder**); the "real card" Try it
  yourself cell reads two values and prints one f-string line. Then the deliberate broken/fixed
  traceback cells and **Repair the Snack Sign** (fix an unclosed `print(`), and the **Final build**.

60-MINUTE CUT (any lesson): teach rungs 1–2 of each ladder live and leave the last rung to self-serve;
the *Notice* lines make that possible. In Lesson 1, `sep=`/`end=` and the triple-quoted picture are the
natural self-serve rungs. Try-its go to homework first: Lesson 1's four, then Pet Card and
Library Reminder; keep Repair the Snack Sign in class, next to the traceback cells.

## Exercises — core vs. More Practice vs. challenge

20 exercises, partitioned so a single lesson still fits 60–90 minutes:
- **Core (Exercises 1–7 and 12–14)** — the in-class path: output, comments, string literals,
  concatenation, f-strings, a traceback repair (Ex 6), writing your own named variables (Ex 7), plus
  the new **Comma Print** (12, `Club: Origami` / `Room: B12`), **Room Sign** (13, `West Wing, Room 204`
  with `+`) and **Escape Poem** (14, one string with `\n` and `\t`). Exercises 12–14 require a purpose
  comment.
- **Extra practice (Exercises 8–11)** — the original extra set (8 now carries a Real version).
- **More Practice (Exercises 15–18)** — homework / fast finishers: **Predict the Output** (15:
  `A B`, `x-y-z`, `Go!Now`), **Swap Two Values** (16: pear/plum with a temporary variable), **Fix the
  NameError** (17: `Favorite` vs `favorite`, prints `mango`), **Triple-Quote Cat** (18: `=^.^=` /
  `(   )` / ` | |`, then the caption line `<name> says hi`, e.g. `Whiskers says hi`).
- **Challenges (Exercises 19–20)** — optional: reassignment (Two Member Badges) and a two-bug error hunt.

**Real versions.** Every exercise that takes input ends with a **Real version** line; its solution shows
**The real program** — it reads each value with a bare `input()` (one per line), does the same work and
prints the same lines, with a **Sample input** and **Expected output**. Run one or two of these live: type
the sample input and watch the expected output appear. Repair/predict exercises (6, 15, 17, 20) and
fixed-art exercises (14, 18) say **No real version** instead. Graded solution cells never call `input()`
(the course checks every notebook by running it automatically); the real programs are for typing in and
running by hand.

Every exercise uses the **pre-function form** — given fixed values, produce an exact output — because
functions are not taught until Unit 07.

## Common mistakes

- Forgetting the quotes around a string literal (`NameError`) — a planned traceback-reading moment.
- Adding a space in the wrong place (or forgetting one) inside a `+` chain; conversely, adding an extra
  space with the comma form — `print("Name:", name)` already inserts one.
- `end=""` surprises: the next `print` continues on the same line. A bare `print()` ends the line.
- Escapes: `\n` is ONE character (a line break), not two; a single backslash must start a real escape.
- Triple-quoted strings: text placed on the line after the opening `"""` starts with a newline — the
  worked samples start the picture right after the quotes.
- Vague variable names (`a`, `thing`); expecting `#` comments to appear in the output; overwriting a
  saved value by accident.
- Mismatched capitals/spaces vs. the expected output — read the worked sample character by character.

## Discussion prompts

- Why store the name in a variable instead of typing it straight into the `print`?
- When is `print(a, b)` handier than `+`? When is an f-string clearer than both?
- The Real version reads its values with `input()`. What changes in the program, and what stays the same?
- A traceback looks scary — what are the two most useful pieces of information in it?

## Differentiation

- Strugglers: give the fact-card code with the values blanked out and have them fill in and run it;
  Core 12–14 are short and confidence-building.
- Fast finishers: More Practice 15–18, then the Challenges, then type in two of the real programs and run
  them with their own input.
- Middle tier: rewrite one `+`-joined line as an f-string and as a comma `print`, and confirm identical
  output.

## More Practice ideas (for extra homework)

- **Output & formatting:** a three-line business card using `sep="|"`; a receipt whose total line uses
  `end=""` to stay on the same line as a label.
- **ASCII art:** a rocket or house drawn with one triple-quoted string (no backslashes).
- **Debug & predict:** give three `print` lines with mixed commas/`sep`/`end` and have students predict
  the exact output before running.
- **Input validation (preview):** read a name twice and print both — then discuss what happens if the
  user just presses Enter.
