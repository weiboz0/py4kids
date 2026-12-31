# Design 018 — Short-answer variants: the same question with generated values

**Status:** APPROVED v21 (2026-12-30). v13.2: Design-gate consensus in round 13: [codex] gpt-6.3-astra APPROVE WITH NITS and [opus] Opus 5.6 APPROVE WITH NITS, with the nits folded into v13.2.
- **v21 (2026-12-30, approved with plan sav-009: [codex] gpt-6.3-astra and [opus] Opus 5.6, both APPROVE WITH NITS)** replaces `program.output` by the language `python` of v19 and v20, and allows an input of several lines (D2, D3.1, D9, D10, §3).
- **v20 (2026-12-30, approved with plan sav-008: [codex] gpt-6.3-astra and [opus] Opus 5.6, both APPROVE WITH NITS)** adds texts, signed numbers, inputs of several names and an array above the program to the two languages of v19 (D2).
- **v19 (2026-12-30, approved with plan sav-007: [codex] gpt-6.3-astra and [opus] Opus 5.6)** adds ACSL pseudocode and Python as languages of a program fence, and the place where a statement shows a program's input (D2, D3.1).
- **v18 (2026-12-30, approved with plan sav-006: [codex] gpt-6.3-astra and [opus] Opus 5.6, both APPROVE WITH NITS)** adds the third language, ACSL LISP, whose fence has its own info string (D2).
- **v17 (2026-12-30, approved with plan sav-005: [codex] gpt-6.3-astra and [opus] Opus 5.6, both APPROVE WITH NITS)** adds the second language, the cases notation of recursive functions; allows `<` inside a declared program fence only; and lets a unit wait for a language with `complete: false` (D2, D9.3).
- **v16 (2026-12-30, approved with plan sav-004: [codex] gpt-6.3-astra and [opus] Opus 5.6, both APPROVE WITH NITS)** carries out the author's choice of 2026-12-29 for programs in other languages (D9.3, option a): a program fence whose literals are slots (D2), and one small interpreter per language. It covers assembly now; each further language is added by its own plan, with its grammar.
- **v15 (2026-12-30, approved with plan sav-003: [codex] gpt-6.3-astra and [opus] Opus 5.6, both APPROVE WITH NITS)** follows two decisions of the author (2026-12-29): a two-input operator of a Boolean expression and an input of a gate may be slot values (D2, §5). The author also chose option (a) of D9.3, a small interpreter per language; its design is a later amendment.
- **v14 (2026-12-22, approved with plan sav-002: [codex] gpt-6.3-astra APPROVE, [opus] Opus 5.6 APPROVE WITH NITS)** amends six rules: a hidden text that crosses a slot edge is no longer counted (D3.6 step 2); slots are legal in a designated command fence (D3.1); `slots` and `fixed` may be declared together (D3.1); a table that holds `\|` is refused until an item needs one (D3.1, §3); the lexicon may add entries per unit (D3.4); the generator author's snapshot also holds a conventions page and a neutral specification (D10).
- v13.1 records the author's decision on the verifier threat model (Round 12, codex 1).
- v13 folds design-gate round 12 ([codex] gpt-6.2-sol REJECT: 1 Must Fix, 3 Should Fix; [opus] APPROVE WITH NITS: 3 Nit).
- v12 folds design-gate round 11 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 2 Should Fix; [opus] APPROVE WITH NITS: 4 Nit).
- v11 folds design-gate round 10 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 1 Should Fix, 1 Nit; [opus] APPROVE WITH NITS: 3 Nit).
- v10 folds design-gate round 9 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 2 Should Fix; [opus] APPROVE WITH NITS: 2 Nit).
- v9 folds design-gate round 8 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 2 Should Fix; [opus] APPROVE WITH NITS: 2 Nit).
- v8 folds design-gate round 7 ([codex] gpt-6.2-sol REJECT: 1 Must Fix, 3 Should Fix; [opus] APPROVE WITH NITS: 3 Nit).
- v7 folds design-gate round 6 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 3 Should Fix; [opus] APPROVE WITH NITS: 4 Nit).
- v6 folds design-gate round 5 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 3 Should Fix; [opus] APPROVE WITH NITS: 2 Should Fix, 4 Nit).
- v5 folds design-gate round 4 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 3 Should Fix; [opus] APPROVE WITH NITS: 1 Must Fix, 1 Should Fix, 3 Nit).
- v4 folds design-gate round 3 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 3 Should Fix; [opus] APPROVE WITH NITS: 4 Should Fix, 4 Nit).
- v3 folds design-gate round 2 ([codex] gpt-6.2-sol REJECT: 2 Must Fix, 2 Should Fix; [opus] REJECT: 2 Must Fix, 3 Should Fix, 2 Nit).
- v2 folds design-gate round 1 ([codex] gpt-6.2-sol REJECT: 3 Must Fix, 3 Should Fix; [opus] REJECT: 2 Must Fix, 6 Should Fix, 1 Nit).

**First book:** `acsl`. The mechanism is generic over `answer` items; a book opts in with a flag (D7).

## 1. Purpose and agreed understanding

Design 017 gave every case exercise and Try-it a "Try other values" button that works its other test cases one at a time.
A short answer (`check: answer`) has no test cases, so 017 could not reach it. ACSL's paper-and-pencil topics are almost all short answers.

The author, 2026-12-15: "fix the unit-02 export nondeterminism and short-answer variants".
Asked how (2026-12-17), the author chose:

- **Source: generators.** Each question gets a small Python generator that makes new values and computes the answer at build time. Answers are correct by construction, and one generator serves every question of its type.
- **Scope: a pilot, then a rollout.** The design, the site mechanism and two units first (Unit 01 number systems, Unit 05 bit strings), then the rest unit by unit, as the case rollout went.

Credit follows design 017 (practice only), which the author accepted when 017 shipped.

What exists today (on `main` at `682ce6a8`):

| ACSL short answers | Count |
|---|---|
| unit exercises (`kind: unit`, `check.kind: answer`) | 256 |
| short-answer Try-its (`kind: try-it`, `check.kind: answer`) | 14 |
| checkpoint questions (`kind: checkpoint`, `check.kind: answer`) | 31 (out of scope, D8) |

- A short answer's statement is markdown in `exercises.ipynb`.
  Its answer is authored in `solutions.ipynb` and proved there by a `verify` cell (`assert str(int("10110", 2)) == "22"`).
- The check payload carries a salted hash of the canonical answer: `answer_hash(item_key, canonical, …)` in `tools/export/normalise.py:66`, `answerHash` in `site/src/lib/normalise.ts:126`. Eligible odd exercises also carry the authored worked answer in `answer_md` (Unit 01 e-040, for one), revealed after an attempt (`tools/export/answers.py:992–994`). The hash-only guarantee in this design is for **generated** answers.
- An item's revision is built from its check data only (`site/src/lib/revision.ts`), so a new top-level item field leaves every revision, and so all saved progress, unchanged.
- Question shapes in the pilot units:
  - one line with values: "What is 10110₂ in base 10?", "Evaluate `NOT 1011010`.", "Evaluate `RSHIFT-3 11010110`.";
  - a value repeated across sentences: the Try-it u01t01 reads "A card says 1C5₁₆. What is 1C5₁₆ in base 10?".
  Every Unit 01 and Unit 05 short answer is a one-line or contiguous question (round 1 tally).
- Later units are different. The round-1 tally of the 66 WDTPD short answers in Units 03, 06, 10 and 14 found:
  - 8 Python programs with an Input block;
  - 14 Python programs with values written into the code and no input;
  - 44 ACSL pseudocode programs, 8 of them with an inline input line.
  Units 02 (recursive definitions in pseudocode), 07 (LISP) and 15 (assembly) need a language of their own to compute answers.
  Those units need a decision this design does not take (D9).

## 2. Decisions

### D1. A variant is the authored statement with other values

- Variant 1 is the item as authored, unchanged.
- Variants 2…K are the **whole statement** re-rendered, with generated values in explicitly bound **slots** (D2).
  Every occurrence of an example value is accounted for, as a slot or as a kept occurrence, so a variant never shows a stale example value by accident.
- The title, the answer format and all text outside the slots stay as authored. A slot's example value that also appears in the title fails the build (D3.1).
- **Text that describes a value must vary with it.** A sentence that states a property of a slot value ("`#1E90FF` is a bright sky blue") must be:
  - bound;
  - guaranteed by an invariant;
  - reworded in the authored statement (a statement edit changes no revision, `site/src/lib/revision.ts`, so it is allowed with a content-gate review);
  - or the item is exempted.
  The content gate checks this in the review listing (D3.5). In the pilot, only Unit 01 e-054 needs it.
- K is 10 (the case rule's "ten a minimum", design 015).
  An item whose value space is smaller declares `count:`, at least 4.
  Variants are distinct from each other and from variant 1, by values and by rendered statement.

### D2. Where variants are authored: `variants.yaml` and book generators

Each opted-in unit has `units/<unit>/variants.yaml`:

```yaml
complete: true            # every unit short answer and short-answer Try-it is listed below
items:
  e-040:                  # the item's id: an exercise's heading cell id, or a Try-it's id (u01t01); never its number
    generator: base.to_decimal
    params: {base: 2, digits: 5, leading: 1}
    bind:                 # each slot: the literal, its value name, which occurrences vary, the value's syntax
      - {text: "10110", as: n, at: [1], pattern: '[01]{5}'}
    example: {n: "10110"}
    invariants: [no_leading_zero]          # domain: a binary numeral as Unit 01 writes them
    answer_pattern: '^[1-9][0-9]*$|^0$'
  u01t01:
    generator: base.to_decimal
    params: {base: 16, digits: 3, leading: 1}
    bind: [{text: "1C5", as: n, at: [1, 2], pattern: '[0-9A-F]{3}'}]
    example: {n: "1C5"}
    invariants: [no_leading_zero]
    answer_pattern: '^[1-9][0-9]*$'
  e-012:                  # LCIRC-11 1011001: "11" occurs twice, once as the amount and once inside the operand
    generator: bits.circulate
    params: {direction: left, length: 7}
    bind:
      - {text: "11", as: k, at: [1], pattern: '[0-9]{1,2}'}       # the amount; the operator LCIRC never varies
      - {text: "1011001", as: x, at: [1], pattern: '[01]{7}'}     # the second "11" lies inside this slot
    example: {k: "11", x: "1011001"}
    invariants: [rotation_exceeds_length, same_length]   # teaching point; domain: a 7-bit operand
    answer_pattern: '^[01]{7}$'
  e-0xx:
    exempt: "asks which statement is true; no values to vary"
```

- **`bind`** declares the **slots**: explicit source spans of `statement_md`.
  - A slot is the `at`-th non-overlapping, left-to-right occurrence of `text` in `statement_md` (1-based). One binding may name several occurrences that vary together (u01t01's two `1C5`s).
  - **Every** occurrence of a bound `text` is accounted for, in one of three ways:
    - it is in `at`;
    - it lies inside another binding's slot (the second `11` of `LCIRC-11 1011001`), and that slot accounts for it;
    - it is in the binding's `keep: [i, …]`, a kept occurrence with a comment saying why.
    An unaccounted occurrence is a FAIL. So `1` inside an operand, `0` in a program's loop condition or `1` in a matrix rule is never replaced by accident.
  - Slots never overlap. Substitution replaces all slot spans in **one pass** on the original text, so one value can never change another.
  - `pattern` is a full-match regular expression for the slot's value: the example's and every generated one.
    It must be narrow: bounded repetition only, and no `.`, whitespace class or other unbounded class, because slot contents are not leak-counted beyond D3.6's rules.
  - **Operators never vary.** No slot value (example or generated) contains a token of the book's operator lexicon (D3.4). An operator and its amount are bound separately (`LCIRC` stays, `11` varies), so operators can be neither changed nor reordered.
  - **(v15) Operator slots,** the one exception, decided by the author on 2026-12-29. A binding may declare `operators: [...]` in place of `pattern`: at least two of `*`, `+`, `⊕` and `⊙`, the example's among them. No other sign or word can be listed.
    - The slot covers one whole two-input operator of a Boolean expression, and its value is one of the listed operators. NOT signs and brackets never vary, so every variant is well formed.
    - Every listed operator must be taught before the item, with its place in the precedence order. The content gate checks each list against the lesson.
    - The statement's code span must parse as a Boolean expression (letters, `~`, brackets and those four operators) before and after substitution.
    - The lexicon rules of D3.1 and D3.4 (no slot over an entry, no entry in a slot's value, the same sequence of entries) skip these slots only. Outside them they hold as before.
  - **(v15) Wiring,** decided by the author on the same day. An entry may declare `netlist_fence: true`: the statement holds one `text` fence, and it is a netlist in the lesson's notation. This is a second legal place for slots in a fence (D3.1), and an entry declares at most one kind of fence.
    - Slots are gate **inputs** only. The `INPUTS` line, the signal names on the left, the gate names and the number of inputs of each gate never vary.
    - The builder parses the substituted netlist: each input is a circuit input or an earlier signal, the last line gives `out`, and every other signal is used later. Which circuit inputs are used equals the authored circuit's.
  - **(v16) Program fences.** An entry may declare `program_fence: <language>`: the statement holds one fence with that language's info string, and it is a program in that language. It is a further legal place for slots in a fence (D3.1); an entry declares at most one kind of fence.
    - `tools/variants/programs.py` holds each language's line grammar. A program with a line outside it FAILs, and a language without a grammar cannot be declared.
    - A slot is one whole literal, its sign included. Labels, opcodes, operand names, the `=` of immediate data, the order of the lines and the spacing never vary. For assembly the literals are the number of a `DC` line and the number after `=`. (v17) For `recursion`, the cases notation of Unit 02, they are the whole numbers in the rows, a minus sign between two operands being an operator; its `if`, `and`, `or`, `mod`, `abs`, `floor`, comparisons, signs, function names, variables and brackets never vary.
    - (v17) A statement whose entry declares a program fence may hold `<` inside that fence, where a comparison needs it. The text of a fence is never read as HTML, by the parser or the site.
    - (v18) The info string is `text` for `assembly` and `recursion`, and `lisp` for `lisp`; each language has exactly one. The literals are the whole numbers, their minus sign included, and the atoms of quoted data that no statement gives a value; function names, variables, parameters, quotes and brackets never vary.
    - (v19) `wdtpd` is ACSL pseudocode with the info string `text`, and `python` is Python with `python`. Their literals are the whole numbers in decimal digits, at most four in a program and five in an input. A minus sign is never part of a slot, so a sign or a direction never changes.
    - (v19) **The input.** A statement with one of these two may show the program's input once, after the program, and slots may stand there too. For `wdtpd` it is the paragraph `**Input.**` with one code span `name = number`, where `name` is the program's `INPUT` name. For `python` it is the paragraph `**Input**` followed at once by one `text` fence that holds one line of whole numbers with single spaces between them. A program that reads input must have its form, and one that reads none must have neither, except the sentence `**Input.** None: the program reads no input.` in exactly these words. Every slot is one whole numeral of the program or the input, and how many numbers the input has never changes. Any other second fence is refused.
    - (v20) The two languages of v19 also have:
      - **Numerals.** A program may hold numerals of five digits (`count + 10000`); a slot in a program stays at four.
      - **Text literals.** A program may hold a text in double quotes: letters, `@`, `+` and single spaces between words, or nothing. A **slot** is one whole word, 1 to 15 capital letters, of a text that is the whole right side of an assignment to a name outside every block. A text of several words has one literal per word. Every other text is fixed: one that is compared, joined, replaced or put in (`"AN"`, `"a"`, `"@"`, `"+"`), one inside a block (a grade), and `""`. Quotes and spaces never vary, and a word that is a lexicon keyword (`AND`) stays.
      - **Signed literals.** Where a number is the whole right side of an assignment, or a number of a pseudocode input, the literal is the numeral **with** its minus sign (`a = -17`, `y = -9`), and a slot covers all of it. `-0` is refused. Everywhere else (`STEP -3`, a subtraction, a comparison) a minus sign stays outside, as in v19. No program of sav-007 has a signed right side, so none of its slots changes.
      - **The input,** once and after the program, as in v19, with these additions:
        - `wdtpd`: one code span for each name of the `INPUT` line, in its order, separated by a comma and a space: `` `x = -4`, `y = -9` ``. A capital name takes a text of one word, `[A-Z]{1,15}`, as in `` `S = "PROGRAMMING"` ``, and a small name a number. In a Try-it the paragraph starts with `**Input:**`.
        - `python`: the one line may be one word, `[A-Z]{1,15}` or `[A-Z][a-z]{1,14}`, for a program with `input()` alone. The word keeps its form.
      - **The array above the program** (56c02bd7). One paragraph before the fence may end with an array in code spans and a full stop, `` `A(1) = 4`, `A(2) = 9`, … ``: one array, positions 1, 2, 3 …, whole numbers, and an array that the program uses and has no filling line for (it may assign to single boxes). Slots are the numbers after the `=`. The program is then checked as if the array stood on its first line. With it, and only with it, the input paragraph is `**Input.** None: the array is given above.`, in exactly these words.
      - The number, order and kind of the inputs and of the array's boxes never change. Every slot is one whole literal of the program, its input or that array, before and after substitution.
    - (v21) **An input of several lines.** For `python`, the `text` fence after `**Input**` may hold several lines, each one whole number. The program decides the form, one per program:
      - `int(input())` k times, all outside every block: exactly k lines;
      - `int(input())` with one of them in a `while` body: one line or more, and the run decides whether they fit;
      - `input().split()`, or `line = input()` with `line.split()`: one line of whole numbers with single spaces;
      - `input()` alone as a text: one word, as in v20.
      A program that mixes two of these, or reads twice in the last two forms, is refused. How many numbers and lines there are never changes, and every slot is one whole numeral, as before.
    - (v17) A `<` anywhere else, and any `<` in a statement without the declaration, is refused as before.
    - After substitution the program is parsed again. With every literal taken out, it must equal the authored program with every literal taken out.
    - The generator gets the program as a template in `params`, and `check_params` compares it with the statement in full, as the netlist families do.
    - An **interpreter** in `acsl/variants/` computes the answer. It implements exactly the constructs that the unit's lessons define.
      - A construct outside them is a defect: it raises, and the item FAILs.
      - A fault that depends on the values (a division by zero, input that runs out, a name without a value, a number beyond the allowed size, the step limit) is a property of the draw. A named invariant, `runs_cleanly`, is false for it, and so is every other rule about the run, so the draw is redrawn.
      - A case the lessons leave open counts as one or the other, never as a guess.
    - The interpreter must agree with **every authored item in its language, exempt ones included** (D9.3 a). An exempt item's program is run in the tests against what its question states. (v19) This covers the units that are registered; each further unit joins with its own plan.
    - It is independent of the interpreters that already check the solutions (D10): its author never sees them, and the tests' second method is neither of them.
  - **(v15) Same question, other order.** A family may define `key(values, params) -> str`, which the confined child computes with the answer. A draw whose key equals the authored question's or an earlier version's is a duplicate and is redrawn. The Boolean and circuit families use it, so swapping the operands of a two-input operator or gate never counts as a new version.
  - Variant 1's substitution with `example` reproduces `statement_md` exactly (D3.1).
- **`generator`** names a function family in the book's generator package `acsl/variants/` (e.g. `acsl/variants/base.py`):
  - `sample(rng, params) -> values`, within `params`' bounds (digit counts, lengths, ranges). **Its keys are exactly the item's binding names** (`as`), no more and no fewer, so every input to the answer is visible in the prompt. Anything else the answer depends on is a fixed `param`, the same for every variant;
  - `check_params(example, params, statement_md)`: the family declares which `params` the statement shows in its fixed text, and checks each against it (base 2 requires the fixed `₂`; a length must equal the example operand's). It runs before any hashing, so a param that silently changes the question (an unbound base) FAILs;
  - `answer(values, params) -> str`, the answer in the authored answer's form (D3.4), or `None` when the values have no unique answer (a tie, two minimal forms, a non-terminating fraction). A `None` draw is rejected and retried (D3.3).
  - Generators draw only through a repo-owned sampler, `tools/variants/draw.py`. It provides `below(n)` (rejection sampling on `getrandbits`), `pick(seq)` and `bits(k)`, all built on `getrandbits` of a `random.Random` seeded with an integer.
    Golden vectors pin its first outputs for fixed seeds, so a Python change that altered them fails a test rather than silently redrawing every variant. The export runs under the repo's pinned Python (`.python-version`).
  - named **invariants**, predicates over values that state the item's teaching point (`different_lengths`, `shift_drops_ones`, `rotation_exceeds_length`) and its **domain**, as the preceding lesson teaches it (`no_leading_zero`, `nonnegative_result`, `no_borrow_beyond_taught`, `same_length`).
- **`invariants`**:
  - Every registered item names at least one domain invariant.
  - They must hold for `example` too, which proves they describe the authored question. They are asserted on every variant.
  - The content gate checks them against the lesson that precedes the item: an octal subtraction item rules out a negative result, for example.
- **`answer_pattern`** is a regular expression every answer must match, the example's included. It makes the answer's form checkable on every row.
  It is **required on every registered item**: the default normalisation already collapses whitespace (`tools/export/normalise.py`), so every format erases some distinction. It must pin the authored form (`^[0-9A-F]+$` for uppercase hex), so a generator that writes lowercase on a generated row FAILs even though the hashes agree.
- **`exempt`** with a reason is for a question with nothing to vary. The content gate judges each exemption.
- **`complete: true`** requires every unit short answer and short-answer Try-it of the unit to be listed (registered or exempt). CI enforces it once set.
- **Programs** (Unit 00's Python programs with an Input block). **(v21) Replaced:** `program.output` below was never built. Unit 00 uses `program_fence: python`, whose input rules are those of v19 to v21.
  - The family `program.output` runs the item's own Python block, unchanged, on the variant's input.
  - Its slots are in the Input block only: the visible content of the one fence marked as the item's input (in the **exported** `statement_md`, which is what slots bind to: a standalone paragraph exactly `**Input**`, immediately followed by one `text` fence. The exporter turns the notebook's `### Input` heading into that paragraph, `tools/publish.py:793–842`. Unit 00 has five such items: Exercises 1, 3, 6, 9 and 12. Exercise 6's input is multiline, ending in a terminating `0`. The fence content occupies source lines `map[0]+1` to `map[1]-1`. No match, or more than one, FAILs). The fence's delimiters and info string, and the program's own fence, stay fixed. Binding a literal inside program text is option (b) of D9.3, not part of this design yet.
  - Its stdin is the Input block's text, with a final newline.
  - It runs as a separate subprocess under `sandbox_env()` in a fresh empty working directory, with a timeout, never the answer-model runner (which reads `/dev/null`). It must exit 0.
  - It runs **twice**, with `PYTHONHASHSEED` 0 and 1. The two stdouts must agree exactly, so an order-dependent program is caught.
  - Its answer is the **canonical text** of that stdout: trailing whitespace removed from each line, and trailing empty lines dropped (the probe's `clean_output` rule). Unit 00's quotient program prints `3 2 7` and a newline; its canonical text is `3 2 7`, which must equal the authored canonical exactly (D3.2).

### D3. Build-time generation and checks

The export generates each registered item's variants and checks them. Any failure is a site-check FAIL.

1. **Reproduction:**
   - Substituting `example` reproduces `statement_md` byte for byte.
   - Every occurrence of each bound `text` is accounted for (in `at`, inside another slot, or in `keep`, D2); slots do not overlap; each slot's example value matches its `pattern`.
   - **Operator spans are protected:** no slot span overlaps a lexicon entry's span in `statement_md`.
     - (v14) `lexicon.yaml` may add entries for one unit under `units:`, used together with the book's list, because a sign can be an operator in one unit and part of a numeral in another (`-` in Units 04 and 05).
     - Lexicon keywords (`NOT`, `OR`, `LCIRC`) are matched as whole `WORD` tokens, so `OR` is not found inside `XOR`.
     - Lexicon symbols and base subscripts (`⊕`, `&`, `~`, `₂`, `₈`, `₁₆`) are matched by character span, because `WORD` joins a subscript to its digits (`10110₂` is one token).
     - So a slot over the `O` of `OR` FAILs, and a slot that covers `10110₂` and could yield `10110₈` FAILs: bind `10110` and leave `₂` fixed.
   - **Slots are visible text only.** On the unmodified parse of `statement_md` (`markdown-it-py`, below), every slot span must lie wholly inside one of these:
     - one inline `text` token;
     - one `code_inline` token's content;
     - (v21) the content of a program's Input fence, under the rules of D2 (v19 to v21);
     - (v14) the content of the item's designated **command fence**: the entry declares `command_fence: true`, the statement holds exactly one fence, its info string is `text`, and every line matches `PUSH\(([A-Z]|\d{1,2})( [-+*] ([A-Z]|\d{1,2}))?\)` or `[A-Z] = POP\(\)` in full, before and after substitution. Any other line FAILs, so program text can never be bound this way. A slot is a whole numeral, or the single letter of a `PUSH(X)` whose letter no line assigns. Operators, assigned names and references to them stay fixed;
     - (v15, v16) the content of the item's designated **netlist fence** or **program fence**, and (v19) the input that belongs to a program, under the rules of D2;
     - (v14) one table cell's `text` or `code_inline` token.
     That rules out a link destination, an image source, any other fence's content or info string, an attribute and raw HTML. A slot that falls inside a backslash escape or an entity also FAILs, since the token's content differs from the source there.
     **Offsets.** Block tokens carry only line ranges, and inline tokens carry no map, so the parser is instrumented. The source is never rewritten.
     - **At block level**, each inline token's source is recorded as a **segment list** (one segment per source line), where the block rule extracts it. The block rules strip list and blockquote indents and `> ` markers on continuation lines, and trim table cells and unescape their `\|`. So one span per token would misplace slots.
       A table row's cells are separate inline tokens that all carry the row's one-line map, with no column (v14 wording): in Unit 12 e-026's row `0 | 1 | 0 | 1`, both `1` cells start at local offset zero. So the ported table rule records each cell's segments, and paragraphs, headings and list items record theirs the same way.
       The block segments are composed with the inline segments below.
     - **At inline level**, each token keeps a list of **segments**, each pairing a source span with its content span. They are captured at `push` and `pushPending`, and carried through `fragments_join`, the core `text_join`, `stripComments` and the ported `{=latex}` slice.
     - A slot is mapped through those segments. A slot that falls in a non-identity segment (an escape, an entity, a merged delimiter) FAILs.
   - **Only slot text changes.** After substitution, each variant must parse to the same token sequence as variant 1, with the same types, tags, attributes, nesting and list and table shape. Only the content of the slot-bearing tokens may differ. Its rendered HTML must equal variant 1's HTML with only those text runs replaced.
     So a slot value that brings in `|` and splits a matrix cell, turns `1.` into a list marker, or changes a link's `href` FAILs.
     The ordered sequence of lexicon entries is therefore the example's too.
   - No slot's example value occurs in `title`, as a whole `WORD`-token sequence (`tools/export/answer_model.py:215`), case-folded under `case: insensitive`.
   - **A variant never shows an answer the grader would accept.** For each variant `n ≥ 2`, the check runs on the **rendered, learner-visible text**:
     - **One renderer decides.** The visible text comes from `markdown-it-py`, pinned in `pyproject.toml`: the Python port of the site's `markdown-it` (`site/src/lib/markdown.ts`), with the same options. The site's custom rules have Python ports that the implementing plan writes, each with a parity fixture: the Pandoc `dollarMath` rule (`site/src/lib/markdown.ts:175–212`), fenced divs with visible labels (`CONTAINER_LABELS`, `:217`), raw `{=latex}` fences and spans that are dropped (`:295`), `html: false` escaping (`:321`), the image rule that shows alt text as a visible span (`:332`), and `stripComments`, which drops `<!-- … -->` marks (`:341`). It is available wherever the export runs, so the export, `variants-check` and the audit compute the same visible text and make the same retry decisions. A site build test asserts that each variant's site HTML has the same visible text (math compared by its TeX source). A divergence fails the build; it never changes a selection.
     - The texts are the variant's rendered statement (its visible text, so `3 **2** 7` reads `3 2 7`), the title and the answer format's hint. Unit 05 e-006's hint shows the example `00110`, which is a valid answer of `10011 ⊕ 10101`; e-006's own authored answer is `01101`.
     - **Grader-equivalent matching.** The grader normalises the whole submitted string (`tools/export/answers.py:434–445`, `site/src/lib/normalise.ts`), so the guard does too:
       - every contiguous span of the visible text whose ends are `WORD`-token boundaries, or, for `exact` and `lines` whitespace modes (which keep leading whitespace and strip trailing whitespace on each line, `tools/export/normalise.py:43–58`), **any position inside a whitespace run** too. So from a visible preformatted `   42`, the spans `  42` and ` 42` are tried as well as `   42` and `42`, and under `lines` a span may start on any newline of a longer run. Each span, of any length, is normalised **on its own**. The graders apply aliases throughout a submission, and keys may be multi-token (`p q` → `x`), so no length bound is safe. Statements are short, so the quadratic number of spans is cheap. Each span is normalised with the item's grading normalisation (`answer_format`: case, whitespace, aliases such as Unit 04's `^` for `↑`);
       - a span whose normalised form equals the normalised answer is a match.
       Overlapping alias keys (`x` → `42`, `is x` → `0`) therefore cannot hide a match, because "x" is tried as its own span. A multi-token answer (`3 2 7`, `7/16`, `0011, 1011`) and a match across a slot edge are found the same way.
     - **Provenance from the unmodified parse.** Each visible character's provenance, slot or fixed, comes from the recorded token offsets of the unmodified parse plus the slot spans. No marker is ever inserted into the source, so the parse is never perturbed.
     - **No slot lies inside math.** A slot whose span falls inside a `$…$` math span FAILs. Math appears only in Unit 08 (outside the pilot), and that unit's plan must define math's visible text before it registers items there.
     - Base subscripts are split from their digits before tokenising (the lexicon's character-span rule), so an answer equal to a subscripted value's digits (`77` in `77₁₆`) is seen.
   - Such a draw is retried. Exceptions, each with `answer_in_prompt: allowed` and a reason, reviewed at the gate:
     - `slots`: the whole match lies inside one slot;
     - `fixed`: the whole match lies in the statement's fixed text, for an item whose fixed text names small counts or values ("is 1 when", "length 3" in Unit 12 e-026), so the answer space is not skewed.
       (v14) `slots` and `fixed` may be declared together, each with its reason, for an item whose small answers appear in both places (e-026: a matrix cell, and "is 1 when"). A match must then lie wholly in one of the two. `choices` stands alone.
     - `choices`: the answer is one of a fixed set of choices that the prompt or hint names, such as `YES` / `NO` in Unit 12's two traversability questions ("Answer `YES` or `NO`."). The item declares the **option-list spans** (`choice_spans`, by `text` and `at`, like bindings, in the statement and the hint). Their `at` is resolved against the unmodified statement, and they are carried through the same provenance map as fixed text. The guard ignores the choice tokens only inside those spans. The same token anywhere else (an `Expected: YES`) is still a match. The gate checks that the variants still vary (D3.4's half-differ rule) and that the choices are the authored ones.
     Apart from `choices`, the title and hint never have an exception. Variant 1 is as authored and is not subject to this rule (e-032's authored answer is its own operand).
2. **Agreement on every authored point:**
   - `answer(example)` hashes to the item's authored answer hash, for **every** item a generator family serves.
     A family serving many items is therefore checked at many authored points, not one.
   - The authored answers come from `solutions.ipynb` (exercises) and `lesson-solutions.ipynb` (Try-its), where `verify` cells prove them, so this ties each generator to separately verified answers.
3. **Determinism:**
   - Variant `n`'s values come from the sampler (D2) over `random.Random(seed)`, where `seed = int.from_bytes(sha256(f"py4kids/variant/1\n{item_key}\n{generator}\n{n}\n{attempt}".encode()).digest()[:8], "big")`. The generator's name is in the seed, so moving an item to another family redraws its values.
   - `attempt` starts at 0 and increases while a draw is a duplicate, violates an invariant, has no unique answer (`None`), or would show its own answer (D3.1). These are properties of the values drawn.
   - **Malformed output never retries.** An answer that fails `answer_pattern`, or a slot value that fails its `pattern`, is a generator defect. The build FAILs at once, so a valid next draw cannot mask it.
   - After 1000 attempts the build FAILs.
   - Generators iterate nothing unordered.
   - Variant files are written with sorted keys.
4. **Validity:**
   - K distinct rendered statements;
   - the invariants hold on every variant;
   - every answer is non-empty and matches `answer_pattern`. It also has the **authored answer's form**: the example's answer from `answer` must equal the authored canonical text (in `solutions.ipynb` or `lesson-solutions.ipynb`) exactly, not only after normalisation. So the uppercase hex of `5E` or `C3702D` stays uppercase. Normalisation is used only for hashing;
   - at least half the variants' answers differ from variant 1's;
   - **operator lexicon:** `acsl/variants/lexicon.yaml` lists the book's operator and keyword tokens (`NOT AND OR XOR ⊕ & ~ LSHIFT RSHIFT LCIRC RCIRC`, base subscripts, …). No slot value contains a lexicon entry (keywords as `WORD` tokens; symbols and subscripts by character), so each variant statement's lexicon entries are the example's, in the same places. So a variant asks nothing the authored item did not, and taught-before-assessed carries over from the authored item.
5. **Review listing:**
   - `py4kids-tools --book acsl variants-check --list --prompts` writes every variant's statement, without answers, to an untracked file. `--answers` writes the answers separately, so a blind solver reads prompts only.
   - The content gate reads every emitted prompt for concept closure and teaching point (D9).
     - A Try-it's variants are checked against the teaching available at its marker (design 015 D4), not the end of the unit.
   - **Boundary fixtures:** each generator family declares `boundaries(params)`: deterministic values at its edges (the longest operand, the largest amount, a carry into a new digit).
     - Per item, a fixture that fails the item's invariants, or whose `answer` is `None`, is dropped. An item left with none FAILs.
     - The remaining fixtures are listed for the blind solve, beside the drawn variants. Their "agreement" is the reviewers' blind-solve agreement.
     - They do not ship, so D3.1's own-answer rule and distinctness do not apply to them.
6. **Hygiene:**
   - `is_hidden_solution_file` also matches any path with a `variants` directory part under a book and any `variants.yaml`, so neither ships (`tools/publish.py:168`).
   - The generator sources join the answer-model hidden code corpus, and generated answers join its canonical-text corpus.
   - **The leak audit works in two steps:**
     1. **Equality.** The audit reconstructs each variant statement itself, from the authored `statement_md`, the item's `bind` spans and the variant's slot values **regenerated from its seed** (D3.3), never values parsed back out of the bundle. It requires the bundle's variant `statement_md` to equal that reconstruction exactly. A site build test requires every variant's `statement_html` to equal the site's rendering of the reconstructed statement. A leaked answer appended to a statement fails here.
     2. **Counting.** Once step 1 proves a variant statement equals its reconstruction, the audit counts nothing in it (v14).
        - Its unchanged text is a copy of the authored statement, which the baseline already holds, so it adds nothing. Nine copies of "5-bit" never count against e-056's authored answer `5`, and nine copies of "base 10" never count against a `10`.
        - A hidden text inside a slot value is allowed in that slot only, subject to D3.1's own-answer rule.
        - **A straddle is not counted (v14).** A hidden text that crosses a slot edge adds nothing either. Step 1 has proven that the statement is the authored text plus values regenerated from the seed and the reviewed `params`. So the match is a coincidence and tells nothing about another item. Unit 04 shows the need: in `9 - 5 - 2` the fixed minus and a drawn `5` read as another item's `-5`, and nearly every build would fail. (Up to v13 such a match counted unless the authored statement had the same span.)
        - Every other field and string keeps today's rule (shipped count ≤ baseline count).
        - **Generated answers are counted as the grader would accept them.** Each one is matched in rendered visible text with D3.1's grader-equivalent span matcher, provenance included, under the grading normalisation of the item it answers. It is compared against an authored baseline matched the same way. So `A B ^` planted in another item's hint, for a generated `A B ↑` with Unit 04's alias, fails, as does an answer split by Markdown (`A **B** ↑`).
   - **Named in the audit:** variant statements are a new `TIES` entry ("variant statements"), held by step 1's equality, routed by pointer in `tie_of` (`answer_model.py:249`) and listed in `REPEATS`. A tie makes the statement uncounted, so:
     - (v14) no synthetic string is added for its slot values or slot edges;
     - check 6 (`_prose_findings` `:1124`) excludes tied variant statements from its shipped text.
     Checks 1, 2 and 6 (`:731`, `:656`, `:1124`) therefore count nothing in a variant statement, as step 2 says; the equality step holds it.
   - **Inventory:** the audit derives the expected set from authoring: every registered, non-exempt item in every `variants.yaml`. Each must have:
     - bundle rows for exactly `n = 2…K`;
     - its page's `data-variant-version`;
     - a delivered file at that versioned URL, listed in the book's offline manifest.
     A missing item, row or file FAILs.
   - **Exact agreement:** the authored inventory, the pages' `data-variant-version` references, the delivered files under `practice/variants/` and those files' offline-manifest entries are four equal sets. An extra file (a stale version, an unregistered item) or a page pointing to a version other than its delivered file FAILs.
   - **Hashes are re-derived:** check 4 (`answer_model.py:807`) extends to every variant row. Each `hash` must equal `answer_hash(f"{item_key}#v{n}", answer, format)`, recomputed from the regenerated answer, so a swapped or wrong hash fails.
   - A variant's (generated) answer exists in the site only as a hash, salted with the item key and the variant number: `answer_hash(f"{item_key}#v{n}", …)`. Variants never carry an `answer_md`.
   - The boundary is the site artifact. The repository is public, and the salts are public, as for every existing answer.

### D4. The bundle and the site's data

- The item gets a new top-level `variants` field, not inside `check`, so revisions and saved progress do not change (`site/src/lib/revision.ts`).
  It holds:
  - per variant `n ≥ 2`: `n`, `statement_md` (the substituted statement) and `hash`.
- The site writes the variant list to a lazily fetched file per item, `/<book>/<entry>/practice/variants/<item>.<version8>.json`, with a strict schema:
  - envelope `{version, answer_format, variants}` and nothing else;
  - each row `{n, statement_html, hash}` and nothing else, ordered by `n`;
  - `answer_format` is the grading format, which the page uses for these checks: the item's check format keys `case`, `whitespace` and `aliases` exactly as the bundle has them (`hint` is display text and is not carried);
  - `version` is a hash over everything the browser uses: the rendered HTML, the hashes and the format. A renderer change or a format change therefore gives a new file name.
- **The delivered file is audited** by a site build test against the independently validated projection:
  - its ordered `(n, hash)` rows equal the bundle's, whose hashes check 4 re-derived;
  - its `answer_format` equals the item's check format exactly, aliases included;
  - its `version` is recomputed from that projection and the rendered HTML.
  A serializer that swapped two hashes or dropped Unit 04's `^` alias fails the build.
- The page carries the version (`data-variant-version`) and fetches exactly that file, so a page and a variants file of different builds are never paired.
  - If the file is missing (a 404, as after a deploy that replaced it) or its `version` differs, the page keeps variant 1 and shows "Reload the page to try other values". It records nothing.
  - A downloaded book's service worker serves the page and its variants files from one confirmed cache (`site/src/sw.ts`), and the offline manifest walks `dist`, so offline use stays consistent.
- `statement_html` is rendered at build time by the same pipeline and options as the item's own statement.
  - A build test asserts that variant 1 rendered that way equals the page's statement.
  - It also asserts that every variant's HTML equals the rendering of its reconstructed statement (D3.6).
- The page swaps the whole statement element. No sub-block region exists, so inline code, fenced blocks, tables and lists render in their own context.

### D5. On the page

The controls and labels are design 017's:
- **"Try other values"** cycles 1→2…K→1 and swaps the statement. A polite live region announces "Values: case n of K".
- **"Back to the example"** appears on variant n ≥ 2.
- **"Check these values"** compares the typed answer with that variant's hash, using the item's own `answer_format` normalisation and `answerHash` with the variant salt. It shows ✓ or "Not yet", and nothing else.
- **Answer form:**
  - On variant 1 the answer form behaves exactly as today: its input element, its keys and its submit path are unchanged.
  - The variant controls sit in the typed answer form's block: today 017's controls exist only in the code work block (`site/src/components/PracticeItem.astro:103–108`), and a typed item has none.
  - On a variant, the item's own Check button is hidden, and "Check these values" is the form's submit button. The answer box is a textarea, so its keys are unchanged.
  - One submit handler (`site/src/scripts/practice.ts`, the answer form's) dispatches on the selection: a variant goes to the variant check, variant 1 to today's `onAnswer`. So a variant answer can never reach the code that writes progress.
  - **Every other progress-writing control is inert on a variant.** The item's "also check" self-check boxes (Unit 00's "Work it out by hand first"), which today record a `self-check` event (`site/src/scripts/progress-page.ts:109–124`), are hidden while a variant is shown. The document-level change handler also ignores them while their item is on a variant. They return on variant 1.
  - From the first press of "Try other values" until the variants file has loaded, switching and submission are locked, as 017 does during its first fetch.
  - Every successful switch clears the answer box and the previous verdict, so a ✓ never carries to another question.
  - A failed fetch keeps the current version, and shows the error in the result region.
  - The switch controls are disabled while a check is pending, so a result always belongs to the version it was typed for.
  - On a variant, the odd-exercise answer slot is hidden, whether it was unlocked before or a reveal lands late. It is restored on the return to variant 1.
  - No solution, worked answer or answer reveal appears for a variant.
- Items: unit exercises on the practice page, and short-answer Try-its in the reading view's Try-it panel, where they live. The practice page filters Try-its out (`site/src/lib/entry.ts`), as it does for 017's Try-it variants, and this design does not change that.
- The controls are absent from checkpoints and from items with no registered variants.

### D6. Practice only

As design 017 D4:
- A variant check records no attempt and emits no progress event, no `py4kids:check-start` and no `py4kids:check`.
- It never changes a best score, "tried", "done", the TOC, the strip or the map.
- On-device feedback uses 017's store and shape, `py4kids-variants:<book>` → `{item_key: {revision, passed: [n]}}`.
  For a short answer, `revision` holds the item's revision joined to its variants `version`, so a changed authored answer or a changed variant list discards the entry.
- The page shows 017's line, "passed k of N − 1 variants".
- Variant 1's Check behaves exactly as today.

### D7. Opt-in and coverage

- `books.yaml` gets a feature flag, `answer_variants`. The `acsl` book sets it. A `variants.yaml` in a book without the flag is a FAIL.
- A per-book `variants-check` (in `scripts/ci-local.sh`, beside `cases-check`) runs D3 on every registered item and enforces `complete: true` coverage.
- Completeness is per unit, so the rollout can proceed unit by unit (D9).

### D8. Scope

- **In:** ACSL unit short answers and short-answer Try-its.
- **Out:**
  - Checkpoints, which stay strict practice tests (as 017).
  - Single-check program items.
  - Predict items, quiz cards, and other books until they opt in.

### D9. Rollout

1. **sav-001:** the mechanism (D2–D7: export, schema step, site, CI check, tests), and ACSL **Unit 01** (number systems, 19 items) and **Unit 05** (bit strings, 18 items) with `complete: true`.
2. **Further plans, generator families only:** the units whose answers a formula or algorithm computes:
   - 04 (prefix/infix/postfix);
   - 08 (Boolean algebra, with uniqueness guards on simplification);
   - 09 (data structures);
   - 11 (FSAs and regular expressions);
   - 12 (graphs);
   - 13 (digital electronics);
   - 00, whose Python programs with Input blocks use `program_fence: python` (v21; `program.output` was the first plan).
   They come in groups of three or four, each to `complete: true`.
3. **Programs in other languages** need an author decision before planning, recorded as an amendment to this design. These are Units 02 (recursive pseudocode), 03, 06, 10 and 14 (WDTPD: mostly ACSL pseudocode, some Python with written-in values), 07 (LISP) and 15 (assembly). The options are:
   - (a) a book interpreter per language, verified by agreement on every authored item in that language;
   - (b) binding the literals inside Python programs' text (the 14 WDTPD Python programs with written-in values), and exempting the pseudocode;
   - (c) exempting those items, and stating the coverage honestly.
   (v15) The author chose (a) on 2026-12-29. (v16) `program_fence` (D2) is that amendment. A unit has no `variants.yaml` until its language has a grammar and an interpreter. (v17) A unit with programs in two languages may ship the items of the first with `complete: false`, and a comment that names each item that waits. Its last plan sets `complete: true`.

Every plan's content gate includes a **blind solve**:
- Each reviewer gets the prompts-only listing (D3.5), with the drawn variants and every boundary fixture.
- Each reviewer solves at least two drawn variants per item, plus every boundary fixture, from the prompts alone.
- They record their answers in the plan before the answers listing is opened, then compare.
- Reviewers may add boundary inputs of their own. The plan runs those through the generator and records the outcomes.

### D10. Who writes what (AGENTS.md "Agent dispatch")

- **Generators:** they compute answers, like solutions.
  - Each unit's generators are written by a fresh Opus subagent given a **snapshot**: the statements (from `exercises.ipynb` and the Try-it statement cells) and the answer formats, copied out to a scratch directory. It works from the snapshot, not the repository.
  - (v14) The snapshot also holds a page of ACSL conventions that the statements rely on without stating, and a neutral specification of each invariant's name and rule. Neither states an authored answer, a chosen weight or a reachable-answer list.
  - It never sees `solutions.ipynb`, `lesson-solutions.ipynb`, `assets/verify/**` (Unit 05's `bsf_eval.py`), any solution asset, an `answer_md` or the bundle's answers.
  - **Generators are independent of the verifiers, in both directions.** A CI check enforces it:
    - Generator modules (`acsl/variants/**`) may import only the standard library, the sampler `tools/variants/draw.py` and each other.
    - They may hold no string literal or path pointing into `acsl/units/` or any `assets/verify/`.
    - **They run confined.** The export runs each generator family in a subprocess. Its working directory is a temporary copy holding only the generator package, the sampler and the item's declared inputs (`variants.yaml`'s entry and the example). The repository is not on `sys.path`. An audit hook (`sys.addaudithook`) checks every path-bearing event (`open`, `os.listdir`, `os.scandir`, `glob.glob`, `import` and the like) against that copy and the standard library. It FAILs these events outright: `subprocess.Popen`, `os.system`, `os.exec`, `os.posix_spawn`, `os.spawn`, `os.fork`, `os.forkpty` and `ctypes.dlopen`. The built-in `exec` and `compile` events fire on every import and are allowed. A dynamically assembled path to a verifier therefore fails at run time, not only by inspection. The hook catches **accidental reuse by a cooperative author** (the threat here); it is not a security sandbox.
    - No solution notebook, verification asset or other answer-computing code imports `acsl/variants` or anything a generator imports beyond the standard library and the hashing and normalisation infrastructure.
    - **The reverse direction at run time:** a filesystem view, not a hook. CI's notebook execution for an `answer_variants` book runs from a temporary copy of the working tree that omits `acsl/variants/**` and every `variants.yaml`. Generated variant data and the review listings are gitignored, so they are never in the copy.
      - The tree is built from the **working tree**: tracked and new unignored files with their current contents (`git ls-files -z --cached --others --exclude-standard`, skipping paths deleted on disk), minus `acsl/variants/**` and `variants.yaml`. So a local CI run checks the candidate files, not `HEAD`.
      - The kernels nbclient starts, and every subprocess a `verify` cell launches (`acsl/units/unit-10-wdtpd-arrays/solutions.ipynb`'s helpers), run inside that tree. A relative or repo-anchored path finds nothing.
      - A static scan FAILs any verification source or solution notebook that names an absolute path (`/` or `~` followed by a path component, so the division operator `"/"` in Unit 04's and 07's verifiers passes), or a `..` path that, resolved from the file's own directory, climbs out of the repository.
      - **Threat model:** like the generator-side hook, this guards against accidental reuse by cooperative authors, the authors of both sides being this project's own sessions. It is not a sandbox against a hostile verifier.
        The author accepted this model on 2026-12-22, and declined an OS-level filesystem sandbox around notebook execution.
    So no answer computation is shared, and authored-point agreement never repeats one computation.
    (v21) Unit 00's generator is an interpreter like the others, and falls under this check.
  - The plan records each dispatch.
  - The agreement check (D3.2) then ties every generator to every separately verified answer it serves.
- **`variants.yaml`** (bindings, params, invariants, exemptions): the active session or an Opus subagent. The content gate reviews them.
- **Tooling** (export, check, site): an Opus subagent, reviewed by the active session.

## 3. Verification (for the plans implementing this design)

- **pytest**, each check with a failing fixture:
  - an occurrence in neither `at`, `keep` nor another slot (FAIL); a slot value that appears in the title as a token (FAIL);
  - an `answer_in_prompt: allowed` item, and a variant whose answer appears in the hint (Unit 05 e-006's hint example `00110`), the title or non-slot text (retried);
  - a multi-token answer (`3 2 7`, a fraction, a list) and an aliased spelling (`^` for `↑`) in a hint (retried); `3 **2** 7` in a rendered statement, and a match spanning a slot edge (retried);
  - `answer_in_prompt: allowed` with `slots` and with `fixed` (Unit 12 e-026's "is 1 when");
  - a binding that covers `10110₂` (FAIL), and `OR` not matched inside `XOR`;
  - a generator that writes lowercase hex on a generated row only (FAIL by `answer_pattern`), and a case-insensitive item without `answer_pattern` (FAIL);
  - a too-broad slot `pattern` (FAIL);
  - boundary fixtures that fail an item's invariants are dropped, and an item left with none FAILs;
  - a slot over part of an operator (FAIL), and a slot value that adds a `|` to a matrix row (FAIL);
  - boundary fixtures agree and are valid; the prompts-only listing has no answers;
  - a slot value containing a lexicon token (FAIL); `LCIRC-11 1011001` bound as amount and operand;
  - a domain invariant that rules out a negative octal difference;
  - the sampler's golden vectors;
  - (v21) Unit 00's quotient item, through the interpreter: `3 2 7` equals the authored answer;
  - a generator that disagrees with any authored answer it serves;
  - an invariant that fails on the example;
  - a draw with no unique answer (it is retried);
  - an exhausted retry (FAIL);
  - an answer that fails `answer_pattern`, or is not canonical;
  - slots: `LCIRC-11 1011001` (the amount's `11` also inside the operand); the u01t01 Try-it's two `1C5`s; a Unit 12 adjacency matrix whose `1` also appears in the rule text (`keep`); a weighted edge set; a Python fence with its exported `**Input**` paragraph and `text` fence; an unaccounted occurrence (FAIL); overlapping slots (FAIL);
  - the authored-form check on an uppercase hex answer under `case: insensitive`;
  - a variant whose own answer appears in its statement (retried);
  - duplicate variants;
  - a shipped generator file or `variants.yaml`;
  - (v21) input that runs out and input that is left over, both redrawn (`program.output` and its subprocess tests are replaced).
- **More pytest:**
  - Determinism: two ACSL exports in fresh processes, with different `PYTHONHASHSEED`, are byte-identical (`site/content/acsl/`).
    A rejected draw (`3 **2** 7` in the rendered statement) consumes the same attempt in the export and in the audit.
    Other books are not part of this gate. The py4kids books are byte-stable since export-001 (the probe fix, which lands first). aio's lesson exports re-time runs and are excluded.
  - `complete: true` coverage, the hidden-source predicate, and the flag gate.
- **Bundles:**
  - Every existing item's revision, and every check projection, is byte-identical to the merge base's build.
  - Only `variants` fields and the new variants files are added, except reviewed statement rewordings (D1). The plan lists each one, such as Unit 01 e-054. A rewording changes only `statement_md`, and its check projection and revision stay identical.
  - The schema version and the derived release `content_hash` change, as any schema step does.
- **Versioning:** a renderer-only change and a format-only change each change the variants file name.
- **vitest:**
  - the store, with a revision or variants-version change resetting the entry;
  - the salted hash agrees with Python's `answer_hash` on shared vectors;
  - the view helpers.
- **Playwright:**
  - Controls present on a registered pilot exercise and on a short-answer Try-it in the reading view. Absent on a checkpoint, an unregistered item and an exempt item.
  - Ticking an "also check" box is impossible while a variant is shown, and a forced change event records nothing. The box returns on variant 1.
  - The offline download of a book includes the versioned variants files, and a variant works offline.
  - The whole-statement swap (the u01t01 Try-it shows no stale `1C5`), the live region, Back and the wrap.
  - A correct and an incorrect variant answer, by click and by keyboard submission.
  - Submission during a delayed first fetch does nothing and records nothing.
  - Variant 1's Check unchanged.
  - A ✓ and the typed answer cleared on the next switch. A failed variants fetch keeps the current version.
  - A missing variants file (a 404) and a version mismatch each show the reload note and record nothing.
  - Switches disabled while a check is pending.
  - An odd item already unlocked, and a reveal that lands late, both stay hidden on a variant and return on variant 1.
  - **The answer-fetch boundary** (as design 017 D5): on a fresh odd exercise with a real `answerHref`, switching to variants and submitting a failing and then a passing variant answer makes **zero** answer requests and unlocks nothing. The authored Check afterwards still unlocks the answer as today.
  - Unchanged attempt and event stores, unchanged progress export, and no check events after variant checks.
  - Feedback survives a reload and resets on a new version.
  - axe in light and dark.
- **Leak:**
  - The poisoned-bundle leak test also plants a generator file and a `variants.yaml` and asserts neither ships.
  - A seeded fixture item whose generator answers are unique sentinels asserts no sentinel appears anywhere in `site/dist`.
  - The answer-model leak audit runs over the generated answers (D3.6).
  - A poisoned-statement test appends a generated answer to an otherwise valid variant statement; the audit must FAIL.
  - A variant operand that equals another item's authored answer (Unit 05: an operand `01101`, e-006's authored answer) passes inside its slot. The same token copied into another item's hint fails.
  - e-056's authored answer `5` against nine variant copies of "5-bit" passes; a `10` answer against nine copies of "base 10" passes.
  - A canonical that straddles a slot edge is not counted (v14). The same text appended to the variant statement fails the equality step.
  - A wrong or swapped variant hash fails check 4. A missing registered item, a missing row and a missing delivered file each fail the inventory. An extra stale file and a page pointing to the wrong version fail exact agreement.
  - A generated answer planted in another item's hint, as an accepted alias (`A B ^`) and split by Markdown, fails the count.
  - A malformed generated answer FAILs at once, even when the next draw is valid.
  - A generator importing a verification asset FAILs.
  - The Markdown ports' parity fixtures (image alt text and comments included), and a slot inside math (FAIL).
  - A slot inside a link destination (`[Graph](…/17)`) FAILs; a value that turns a slot into a list marker (`1.`) or changes a code span's edge spaces FAILs the token-sequence check.
  - Overlapping alias keys (`x` → `42`, `is x` → `0`) in an item's own prompt and in another item's hint are matched (retried or counted).
  - A shared answer helper imported by both a generator and a verifier FAILs the independence check, as does a generator reading a file under `acsl/units/`, including through a path assembled at run time (the confined run FAILs).
  - Repeated multi-token aliases (`p q` → `x`; `p q p q p q p q` accepted for `x x x x`) are matched, in the prompt guard and in the cross-item audit.
  - Unit 00's real quotient item: its Input fence slot (`17 5`) goes through substitution, rendering and stdin; the program fence is unchanged.
  - Unit 12 e-026's row `0 | 1 | 0 | 1`: binding only the second `1` changes only that cell; the first stays fixed; leak provenance attributes it to that cell.
  - Unit 12's two traversability questions with `answer_in_prompt: allowed` as `choices` and their option-list spans: they draw valid variants (before Unit 12 may set `complete: true`), and the same token outside those spans is still matched.
  - All five Unit 00 Input items (Exercises 1, 3, 6, 9 and 12) are found by the exported `**Input**` selector, and their stdin is fed exactly (Exercise 6: line boundaries and the terminating `0` kept). This is required before Unit 00 may set `complete: true`. An ambiguous statement FAILs.
  - Whitespace-mode answers under `exact`: an answer `  42` inside a visible `   42` (two of three spaces) is matched, in the prompt guard and in the cross-item audit. Under `lines`, a span starting on one newline of a longer run is matched.
  - A two-line list item and a blockquote continuation place slots exactly. A table that holds `\|` FAILs as unsupported (v14; no item has one).
  - An unmatched `*` beside a slot is placed exactly.
  - A verifier that reads generator sources or generated data by a relative path, directly or through a subprocess helper, finds nothing in the tree and FAILs. One that names an absolute or escaping path FAILs the static scan.
  - The tree carries an uncommitted edit to a solution notebook (the candidate, not `HEAD`). A generator that calls `os.system` or `os.scandir` outside its copy FAILs.
  - A slot next to a backslash escape is placed exactly; a slot inside an escape or entity FAILs.
  - A family whose `sample` returns a key that is not bound, or that varies an unbound base, FAILs before hashing. A delivered file with swapped hashes, or with Unit 04's alias removed, fails the site build test.
  - Every variant's `statement_html` equals the rendering of its reconstructed statement (site build test).
  - Each variants file matches the strict envelope and row schemas (D4).
- **Blind solve** in each content gate (D9).

## 4. Rollout

As D9: sav-001 (mechanism + Units 01 and 05), then the generator-family units in groups, then an amendment for the units with programs in other languages.
The site is redeployed after each merge (standing OK).

## 5. Non-goals

- Variants for checkpoints, case items (design 017 covers those), or other books in this rollout.
- Mastery credit for variants.
- Changing a question's structure or answer format in a variant. Only slot values change. (v15) An operator of a Boolean expression and an input of a gate can be slot values (D2); an operator anywhere else cannot, nor can a gate's name.
- Showing worked solutions for variants.
- Unlimited or random-on-load variants: the set is fixed per commit, so the content gate can review it.

## Design Review

### Round 1 (456d2c8d)

- [codex] gpt-6.2-sol: **REJECT** (3 Must Fix, 3 Should Fix). Hash framing agrees across Python and TypeScript; the top-level field leaves revisions and mastery intact. Folded in v2:
  1. `[FIXED]` A sub-statement region leaves repeated values stale (u01t01 repeats `1C5₁₆`) and breaks Markdown context → `bind` counts every occurrence; the whole statement is re-rendered and swapped (D1, D2, D4). Fixtures for the repeated value, an Input block, an edge set and a table go into §3 through the plans' pytest.
  2. `[FIXED]` WDTPD does not fit one Python path → `program.output` specifies stdin feeding, a separate subprocess, exit and timeout checks, and bound literals. Pseudocode, written-in-value programs, LISP and assembly are deferred to an author decision (D9.3).
  3. `[FIXED]` Taught-before-assessed and valid answer domains → per-item invariants (held by the example), `answer_pattern`, unique answers, vocabulary subset, a review listing of every prompt (D2, D3.4, D3.5).
  4. `[FIXED]` Answer-form state → D5 specifies Enter, the hidden Check, cleared input, disabled switches while pending, and the answer slot (pre-unlocked and late reveal). §3 tests each.
  5. `[FIXED]` Leak verification → the generated-answer corpus with provenance allowances, generator sources in the hidden code corpus, and the boundary stated (D3.6, §3).
  6. `[FIXED]` Determinism and independence → seed encoding, bounded retries, sorted output, fresh-process cross-hash-seed test; export-001 lands first; generator authors see no solutions; reviewers pick boundary cases and record their answers first (D3.3, D9, D10).
- [opus] Opus 5.5: **REJECT** (2 Must Fix, 6 Should Fix, 1 Nit). The counts, hash and revision claims hold; every pilot item is contiguous. Folded in v2:
  1. `[FIXED]` WDTPD (58 of 66 cannot vary under v1) → an author decision with options (a) interpreter, (b) Python literals, (c) exempt (D9.3); stdin feeding specified.
  2. `[FIXED]` Example values outside the region → `count` binds every occurrence, and a value in the title is a FAIL (D3.1).
  3. `[FIXED]` Region shape → the whole statement is swapped; variant 1's rendering is asserted equal to the page's (D4).
  4. `[FIXED]` Teaching point and uniqueness → invariants, uniqueness (`answer` returns `None`), vocabulary subset, `params` bounds (D2, D3.4).
  5. `[FIXED]` Single-point independence → agreement on every authored item a family serves; authors never see `answer_md`; dispatch recorded (D3.2, D10).
  6. `[FIXED]` Determinism → seed encoding, retry rule, cross-hash-seed test; the unit-02 fix is export-001 (D3.3, §3).
  7. `[FIXED]` Hygiene → the exact predicate change and the corpora (D3.6).
  8. `[FIXED]` Consistency with 017 → 017's store shape with `revision` joined to `digest`; 017's labels; reading-view Try-its included and tested (D5, D6, §3).
  9. `[FIXED]` Overclaim and missing units → D9 lists every unit by path; Units 00 and 02 are placed.

### Round 2 (14410062)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 2 Should Fix). Codex r1 2, Opus r1 1, 3, 5 and 9 closed; whole-statement rendering, D10 and the deferrals accepted. Folded in v3:
  1. `[FIXED]` Replacing every occurrence changes fixed text (the Unit 12 matrix rule, Unit 00's loop `0`) → slots are explicit occurrences (`at`), every other occurrence is a declared `keep`, substitution is one pass, and each slot has a `pattern`. Fixtures for the matrix, the repeated Try-it value, a weighted edge set and a Python fence with its Input block (D2, D3.1, §3).
  2. `[FIXED]` A leak allowance derived from the shipped prompt could authorize itself → the audit reconstructs each statement from authored Markdown and validated slots, requires equality, and scopes allowances to slot, item, variant and field. Poisoned-statement test (D3.6, §3).
  3. `[FIXED]` Verdict carry-over and a stable URL under deploy skew → a switch clears the verdict; a failed fetch keeps the version; the file name carries the digest and the page verifies it (D4, D5, §3).
  4. `[FIXED]` Program determinism did not exercise the child → two child runs with `PYTHONHASHSEED` 0 and 1 in a fresh directory must agree; an order-dependent fixture (D2, §3).
- [opus] Opus 5.5: **REJECT** (2 Must Fix, 3 Should Fix, 2 Nit). The hash, revision, store, label and count claims checked; every pilot item is contiguous; D5, D6, D9 and D10 accepted. Folded in v3:
  1. `[FIXED]` Substring counting cannot express `LCIRC-11 1011001`, and the stale rule rejected good draws → explicit occurrence slots with `keep`, one-pass substitution, and no global stale scan. Every occurrence is accounted for by the author instead. `LCIRC-11` fixture (D2, D3.1, §3).
  2. `[FIXED]` "Unchanged by normalisation" fails every uppercase hex answer → the form check compares the example's answer with the authored canonical exactly; normalisation is for hashing only (D3.4, §3).
  3. `[FIXED]` Prose describing a value ("a bright sky blue") goes false → D1's rule (bind, invariant or exempt), reviewed in the listing.
  4. `[FIXED]` The vocabulary rule was uncheckable → a book operator lexicon, multiset equality, and slot patterns that cannot match a lexicon token (D2, D3.4).
  5. `[FIXED]` The leak baseline lacked generated prompts (`22₈` holding e-040's `22`) → rendered variants join the baseline; a variant's own answer may not appear in its prompt (D3.1, D3.6, §3).
  6. `[FIXED]` D2 and D9 disagreed on written-in Python values → `program.output` binds the Input block only; written-in values are option (b) of D9.3.
  7. `[FIXED]` Draws could drift with generator internals → the generator's name is in the seed; draws use only `randrange`, `choice` and `getrandbits`.

### Round 3 (6a735bf4)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 3 Should Fix). The r1 and r2 folds close their cited issues. Whole-statement replacement fits every shape checked. Folded in v4:
  1. `[FIXED]` A variant's answer can show in the format hint (e-006's `00110`) → a variant's answer may not occur as a token in the title, hint, non-slot text or (unless allowed) a slot; such draws are retried; e-006 fixture (D3.1, §3).
  2. `[FIXED]` Generated prompts as a shared baseline → no global baseline; an occurrence is allowed only inside a reconstructed slot span of the same variant and artifact; a slot-versus-hint fixture (D3.6, §3).
  3. `[FIXED]` Operator counts do not establish closure → operators never sit in slots (amount bound apart from `LCIRC`); every item names a domain invariant checked against the preceding lesson; octal-subtraction fixture (D2, §3).
  4. `[FIXED]` Version what the browser uses → the file carries the grading format, and its name and `version` hash the rendered HTML, the hashes and the format; renderer-only and format-only tests (D4, §3).
  5. `[FIXED]` Reproducibility and exact output → a repo-owned sampler over `getrandbits` with golden vectors, the pinned Python; `program.output`'s canonical text rule, tested on Unit 00's `3 2 7` (D2, §3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (4 Should Fix, 4 Nit). All 37 pilot items can be expressed; no `keep` is needed; only e-054 needs a D1 decision; e-060's base stays fixed. Folded in v4:
  1. `[FIXED]` Nested occurrences and the lexicon rule → an occurrence inside another slot is accounted for by it; the lexicon check runs on slot values; e-012's example rebound (D2, D3.4).
  2. `[FIXED]` Answer-in-prompt matching → whole `WORD` tokens, case-folded when insensitive, for n ≥ 2 only; the title check uses the same tokens (D3.1).
  3. `[FIXED]` A stale page gets a 404, not a mismatch → a 404 also shows the reload note; Playwright test (D4, §3).
  4. `[FIXED]` The audit never sees HTML → a site build test compares every variant's HTML with the rendering of its reconstruction (D3.6, D4, §3).
  5. `[FIXED]` Two allowance models → one model, equality then slot-scoped counting; the vacuous `22₈` fixture replaced by a Unit 05 operand (D3.6, §3).
  6. `[FIXED]` v2 fixtures in §3 → replaced.
  7. `[FIXED]` Try-it canonicals → `lesson-solutions.ipynb` named (D3.2, D3.4).
  8. `[FIXED]` Rewording allowed explicitly (D1).

### Round 4 (60f49058)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 3 Should Fix). Most r1–r3 folds close; the shapes all fit whole-statement swapping. Folded in v5:
  1. `[FIXED]` Fixed text repeated in variants ("in base 10") counts against real answers → once equality holds, a variant statement is counted only through its slot values; its fixed text is the authored copy already in the baseline. Legal-repeat and planted-hint fixtures (D3.6, §3).
  2. `[FIXED]` The guard missed what the grader accepts → texts and answer pass through the grading normalisation, aliases included, and whole token sequences are matched; multi-token and alias fixtures (D3.1, §3).
  3. `[FIXED]` Structure and vocabulary after substitution → protected operator spans, the ordered lexicon sequence, and the HTML element skeleton are checked; partial-operator and matrix-delimiter fixtures; D3.1 reconciled with nested slots (D3.1, §3).
  4. `[FIXED]` Blind boundary verification → deterministic `boundaries(params)` per family, a prompts-only listing, answers opened only after recording; Try-its checked at their marker (D3.5, D9).
  5. `[FIXED]` One payload, verified end to end → strict envelope and row schemas; every variant hash re-derived in check 4; a swapped-hash fixture; e-006's attribution corrected (D3.6, D4, §3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (1 Must Fix, 1 Should Fix, 3 Nit). Every round-3 fold lands; no pilot item becomes impossible (hint and fixed-text collisions remove rare draws only). Folded in v5:
  1. `[FIXED]` Slot-only allowance would fail authored answers (`5` against copies of "5-bit") → as codex 1, with the slot-edge rule and the e-056 fixture.
  2. `[FIXED]` Variant hashes unaudited → check 4 extended to every variant row (as codex 5).
  3. `[FIXED]` Multi-token answers → "whole `WORD`-token sequence" (D3.1).
  4. `[FIXED]` The YAML example lacked domain invariants → every example item names one; `no_leading_zero` filed under domain.
  5. `[FIXED]` `digest`/`version` drift → the bundle `digest` dropped; `version` everywhere.

### Round 5 (346e2f28)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 3 Should Fix). All r1–r4 folds close. Folded in v6:
  1. `[FIXED]` Accepted answers in rendered text (`3 **2** 7`, matches across slot edges) → the guard runs on rendered visible text with slot provenance; exceptions only for whole matches inside an allowed slot or fixed text (D3.1, §3).
  2. `[FIXED]` The delivered payload was unaudited → a site build test ties the file's ordered rows, format (aliases included) and version to the validated projection; swapped-hash and dropped-alias mutations (D4, §3).
  3. `[FIXED]` Attached base subscripts → symbols and subscripts matched by character span; a binding covering `10110₂` FAILs (D3.1, §3).
  4. `[FIXED]` Authored form on generated rows → `answer_pattern` is required when normalisation erases a distinction, and pins it; a lowercase-row fixture (D2, §3).
  5. `[FIXED]` Typed-form dispatch and fetch serialization → variant 1 unchanged; variant submission routed before the progress handler; switching and submission locked during the first fetch; delayed-fetch test (D5, §3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (2 Should Fix, 4 Nit). Every round-4 fold closes; all 37 pilot items stay feasible; plausible answers never push check 2 over baseline. Folded in v6:
  1. `[FIXED]` Fixed text like "is 1 when" made small answers undrawable (Unit 12 e-026) → `answer_in_prompt: allowed` with `fixed`, reviewed at the gate; title and hint stay strict (D3.1).
  2. `[FIXED]` The audit's checks were unnamed → a `TIES` entry for variant statements, routed in `tie_of`, listed in `REPEATS`; checks 1, 2 and 6 named (D3.6).
  3. `[FIXED]` `WORD` joins subscripts → keywords by token, symbols and subscripts by character (as codex 3).
  4. `[FIXED]` Boundary fixtures versus item invariants → dropped per item when invalid, FAIL if none left; D3.1 and distinctness do not apply; agreement is the blind solve's (D3.5).
  5. `[FIXED]` Reconstruction uses regenerated values; slot patterns must be narrow (D2, D3.6).
  6. `[FIXED]` The envelope's format keys are named: `case`, `whitespace`, `aliases`; no `hint` (D4).

### Round 6 (54445be0)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 3 Should Fix). The r1–r5 folds are reflected; whole-statement rendering, hash framing and D10 confirmed. Folded in v7:
  1. `[FIXED]` The "also check" self-check box could record progress during a variant → hidden while a variant is shown, ignored by the document-level handler, tested (D5, §3).
  2. `[FIXED]` The rendered-text guard had no deterministic path → `markdown-it-py`, pinned, decides visible text in the export, `variants-check` and the audit alike. A site build test asserts the site's HTML agrees, and a divergence fails the build. Same-attempt test (D3.1, §3).
  3. `[FIXED]` Try-its in both views overstated 017 → reading view only; the practice page keeps filtering Try-its (D5, §3).
  4. `[FIXED]` No expected inventory → derived from authoring: rows `2…K`, page version, delivered file, offline manifest; missing-item, row and file mutations (D3.6, §3).
  5. `[FIXED]` Determinism scope → byte-identical ACSL exports across hash seeds; aio excluded, py4kids stable since export-001 (§3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (4 Nit). Every round-5 fold closes; all 37 pilot items feasible; complete enough for a plan. Folded in v7:
  1. `[FIXED]` `answer_pattern` is in effect always required → required on every registered item; YAML examples carry it (D2).
  2. `[FIXED]` The guard tokenised subscripts with digits → split before tokenising (D3.1).
  3. `[FIXED]` Audit wiring → synthetic counted strings for slots and straddles; check 6 excludes tied statements (D3.6).
  4. `[FIXED]` Control placement and submission → controls in the typed form's block; "Check these values" is the submit button; one handler dispatches on the selection (D5).

### Round 7 (4a3c1753)

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 3 Should Fix). Rounds 1–6 close; the prompt review at the teaching marker and the hidden-source rule confirmed. Folded in v8:
  1. `[FIXED]` The audit missed grader-accepted spellings elsewhere → generated answers are matched in rendered text under their item's grading normalisation, against a normalised baseline; alias and Markdown-split fixtures (D3.6, §3).
  2. `[FIXED]` Unexpected artifacts → inventory, page references, delivered files and offline-manifest entries must be equal sets; stale-file and wrong-version fixtures (D3.6, §3).
  3. `[FIXED]` A shared path between generator and verifier → generator authors work from a statements-and-formats snapshot with verification assets excluded; a CI check forbids such imports; reviewers may add boundary inputs (D9, D10, §3).
  4. `[FIXED]` Conflicting outcomes → malformed output FAILs at once, never retried; reviewed statement rewordings are allowed in the bundle diff, with projections and revisions identical (D3.3, §3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (3 Nit). Every round-6 fold holds against the code; the design settles every decision a plan needs. Folded in v8:
  1. `[FIXED]` The custom Markdown rules to port are named, each with a parity fixture (D3.1).
  2. `[FIXED]` Math → no slot inside math; Unit 08's plan defines math's visible text first (D3.1).
  3. `[FIXED]` Provenance through rendering → private-use sentinels, stripped, never shipped; a fixture (D3.1). *(Superseded in v9 by Round 8 #3: no markers; provenance from the unmodified parse.)*

### Round 8 (f8102c77)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 2 Should Fix). Exact inventory and immediate failure close; the counts, shapes, revision projection and D5 routing are confirmed. Folded in v9:
  1. `[FIXED]` A slot in a link destination ships the answer in an attribute → slots lie inside one visible text or code token of the unmodified parse; each variant's token sequence and HTML equal variant 1's except slot text; poisoned-link fixture (D3.1, §3).
  2. `[FIXED]` Prose normalised as a whole hides alias matches → every token-aligned span is normalised on its own, as the grader normalises a submission; the same matcher serves the audit baseline; overlapping-alias fixtures (D3.1, D3.6, §3).
  3. `[FIXED]` Sentinels perturb the parse (a `1.` list, code-span trimming) → no markers; provenance from the unmodified parse's token map; list-marker and code-span fixtures (D3.1, §3).
  4. `[FIXED]` One-way import check → two-way: generators import only the stdlib, the sampler and each other, with no path into units or verify assets; answer-computing code imports nothing from generators; shared-helper mutation (D10, §3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (2 Nit). All round-7 folds close against the code; the design settles every decision a plan needs. Folded in v9:
  1. `[FIXED]` The image alt-text rule and `stripComments` → named ports with parity fixtures (D3.1).
  2. `[FIXED]` Non-import paths to a verifier → string literals and paths into units or verify assets FAIL; `program.output` exempt by design, outside the pilot (D10).

### Round 9 (a2b1e0d1)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 2 Should Fix). The earlier folds close except the items below; pilot counts, whole-statement shapes, revisions, submit routing and the hidden-source point confirmed. Folded in v10:
  1. `[FIXED]` A span cap misses repeated multi-token aliases → every token-aligned span, any length; repeated-alias fixtures for guard and audit (D3.1, §3).
  2. `[FIXED]` The visible-slot rule excluded Unit 00's Input fence → the designated Input fence's content is a slot location; its delimiters, info string and the program fence stay fixed; the real quotient item is tested end to end (D2, D3.1, §3).
  3. `[FIXED]` Dynamically assembled paths evade a static check → generators run confined in a temporary copy, with an audit hook failing any outside file, listing, process or import event; fixture (D10, §3).
  4. `[FIXED]` A hidden parameter could vary unseen → `sample`'s keys equal the binding names exactly; fixed params are checked against the statement before hashing (`check_params`); unbound-base fixture (D2, §3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (2 Nit). All round-8 folds hold; with the site's own `markdown-it`, every slot in all 37 pilot items lies inside one `text` or `code_inline` token, and token-sequence equality is achievable. Folded in v10:
  1. `[FIXED]` Inline tokens carry no map → offsets recorded by wrapping the inline rules (`state.pos`); slots inside an escape or entity FAIL; escape fixture (D3.1, §3).
  2. `[FIXED]` Round 7's sentinel line marked as superseded.

### Round 10 (35efa657)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 1 Should Fix, 1 Nit). The round-9 folds close except as below; revisions, mastery and submit routing confirmed. Folded in v11:
  1. `[FIXED]` Unit 12's YES/NO questions could never draw → an `answer_in_prompt: allowed` kind `choices` for authored answer-choice wording, gate-reviewed, exercised on both items before Unit 12's `complete: true` (D3.1, §3).
  2. `[FIXED]` Matrix cells have no map (both `1`s at local offset 0) → spans recorded at block level by the ported table rule and carried as per-token segments through inline merging, comment stripping and the latex slice; e-026 fixture (D3.1, §3).
  3. `[FIXED]` Reverse direction at run time → notebook execution runs with an audit hook denying generator sources and generated data; the generator hook is described as catching cooperative accidental reuse, with its full event list (D10, §3).
  4. `[FIXED]` The hash-only claim is qualified: `answer_md` on odd exercises; the guarantee is for generated answers (§1, D3.6).
- [opus] Opus 5.5: **APPROVE WITH NITS** (3 Nit). All round-9 folds close. Folded in v11:
  1. `[FIXED]` Incomplete audit events → every path-bearing event checked; process, exec, spawn and ctypes events FAIL; not a security sandbox (D10).
  2. `[FIXED]` Offsets through `pushPending`, `fragments_join`, `text_join` and the latex slice → per-token segment lists; non-identity segments FAIL; unmatched-`*` fixture (D3.1, §3).
  3. `[FIXED]` The Input label → the first fence after an unindented heading exactly `Input`; content lines `map[0]+1`…`map[1]-1` (D2).

### Round 11 (0f0c171f)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 2 Should Fix). The other folds close, including table-cell offsets, forward isolation and the qualified hash claim. Folded in v12:
  1. `[FIXED]` The Input selector missed the exported shape → slots bind to exported Markdown, so the selector is a standalone `**Input**` paragraph followed by one `text` fence; ambiguity FAILs; both real Unit 00 items tested (D2, §3).
  2. `[FIXED]` A hook stops at the kernel boundary → the reverse direction is a filesystem view: notebook execution runs from a `git archive` tree without generators, and generated data is gitignored, so kernels and their subprocesses cannot reach either (D10, §3).
  3. `[FIXED]` `choices` exempted the tokens everywhere → scoped to declared option-list spans; the same token elsewhere is matched (D3.1, §3).
  4. `[FIXED]` Leading whitespace under `exact`/`lines` → spans also end at whitespace-run boundaries in those modes; fixtures (D3.1, §3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (4 Nit). The round-10 folds close; the table rule can be swapped and cell offsets are known. Folded in v12:
  1. `[FIXED]` Continuation lines, blockquote markers and `\|` cells → per-line block segments composed with inline segments; fixtures (D3.1, §3).
  2. `[FIXED]` The kernel runs apart from the CI driver → superseded by the archived-tree view (codex 2).
  3. `[FIXED]` Ambiguous "exec" → exact event names, `os.fork` and `os.forkpty` added; built-in `exec`/`compile` allowed (D10).
  4. `[FIXED]` Input wording aligned with the exported shape (codex 1).

### Round 12 (d5bbd08c)

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 3 Should Fix). The other folds close at the design level. Folded in v13:
  1. `[WONTFIX]` (author decision, 2026-12-22) An archived tree does not stop an absolute path into the live checkout; codex asks for a filesystem namespace around kernels and their descendants. v13 adds a working-tree build, a static scan for absolute and escaping paths, and an explicit cooperative-author threat model. A namespace sandbox is a tooling and threat-model decision, so it was put to the author, who accepted the cooperative-author model and declined the sandbox.
  2. `[FIXED]` Whitespace spans starting inside a run (`  42` within `   42`) → any position inside a whitespace run under `exact`/`lines`; fixtures for guard and audit (D3.1, §3).
  3. `[FIXED]` Unit 00 has five Input items, not two → all five covered, Exercise 6's multiline stdin included, before `complete: true` (D2, §3).
  4. `[FIXED]` The answer-fetch boundary on a locked odd exercise → design 017's zero-request assertion carried forward, with the authored Check still unlocking (§3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (3 Nit). The round-11 folds close; the archived tree is implementable with `execute_notebooks`' existing `root`; no verify cell needs gitignored data. Folded in v13:
  1. `[FIXED]` `git archive HEAD` would check stale notebooks → the tree is built from the working tree (D10, §3).
  2. `[FIXED]` "However a path is built" overclaimed → qualified to relative and repo-anchored paths, plus the static scan; threat model stated (D10).
  3. `[FIXED]` `choice_spans` offsets under substitution → resolved on the unmodified statement and carried by the provenance map (D3.1).

### Round 13 (00beed5a) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS** (2 Nit). Round 12 closes; the author's threat-model decision is accepted, and the working-tree copy with the path scan is adequate against accidental reuse. Folded in v13.2:
  1. `[FIXED]` D10 still said `git archive` → a working-tree copy, enumerated by `git ls-files -z`.
  2. `[FIXED]` `exact` and `lines` strip trailing whitespace per line → the description corrected; the span enumeration is unchanged (D3.1).
- [opus] Opus 5.6: **APPROVE WITH NITS** (3 Nit). All round-12 folds close against the code; the selector matches exactly the five Unit 00 items. Folded in v13.2:
  1. `[FIXED]` The same `git archive` contradiction → as codex 1.
  2. `[FIXED]` Plain `git ls-files` omits new files and lists deleted ones → `--cached --others --exclude-standard`, skipping missing paths (D10).
  3. `[FIXED]` The path scan must not flag the operator literal `"/"` → a path component is required; `..` resolves from the file's own directory (D10).

**Design gate closed:** [codex] APPROVE WITH NITS, [opus] APPROVE WITH NITS; no `[OPEN]` items.
