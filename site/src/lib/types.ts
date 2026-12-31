/**
 * Types for the plan-101 site bundle, hand-written to
 * `tools/export/schema/bundle.schema.json` (schema_version 3.5.0; design 012 D3, D11).
 *
 * The schema is the authority: the loader validates every file against it with Ajv, and
 * `site/test/schema-keys.test.ts` proves every key the site's code reads is declared there.
 * When the schema changes, change these types in the same commit.
 */

import type { PackageName } from '../../../runner/src/envelope';

export type Sha256 = `sha256:${string}`;
/** `book/entry/notebook/cell_id`, plus `#<part>` for a part split out of one cell. */
export type Key = string;
export type ConceptId = string;
/** A `ConceptId`, or a qualified `<book>:<id>` naming another book's registry entry (schema 2.1.0). */
export type ConceptRef = string;
export type DivisionId = string;
export type EntryId = string;
export type EntryKind = 'unit' | 'checkpoint' | 'project' | 'mocktest';
/** `files/<entry-id>/<path relative to the entry dir>`. */
export type BundlePath = string;

export interface AnswerFormat {
  case: 'sensitive' | 'insensitive';
  hint: string;
  /** Typed form -> canonical form, applied after whitespace and case (plan 102 Phase 0). */
  aliases?: Record<string, string>;
  /**
   * `collapse` when absent (plan 102 Phase 0). `lines` (schema 3.1.0; plan acsl-cases-001) is the
   * contest judge's line rule (`tools/judge.py` `_output_lines`), a `stdin-cases` check's format.
   */
  whitespace?: 'collapse' | 'exact' | 'lines';
}

/** One pen-down turtle move. Turtle space has y pointing up. */
export interface Segment {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  color: string;
  width: number;
}

/** One turtle drawing of an odd answer (plan 104 C), drawn in place of its TikZ. */
export interface AnswerFigure {
  caption: string;
  segments: Segment[];
}

export type ProseBlockType = 'prose' | 'opener' | 'notice' | 'goals' | 'recap';
export type CodeBlockType =
  | 'code'
  | 'tryit'
  | 'error-demo'
  | 'hang-demo'
  | 'turtle-figure'
  | 'program'
  | 'starter';
/** An answer unit shown collapsed behind its `summary` (aio books). */
export type RevealBlockType = 'answer-reveal';
/**
 * An in-class Try-it in the lesson (schema 3.0.0; design 015 D4): `md` its statement, `code` its
 * starter. Its key is its item's key plus `#panel`; the item (`kind: 'try-it'`) names it in `block`.
 */
export type TryitPanelBlockType = 'tryit-panel';
export type BlockType = ProseBlockType | CodeBlockType | RevealBlockType | TryitPanelBlockType;

export interface Block {
  key: Key;
  type: BlockType;
  /** Markdown; present on prose-like blocks. */
  md?: string;
  /** Python source; present on code-like blocks. */
  code?: string;
  /** The stored text output (stream and text/plain). */
  output?: string;
  /** An aio block: can the site run it? False: read-only code, no Run. */
  runnable?: boolean;
  /** Runnable aio code (schema 3.4.0): the runner's packages it uses, possibly none. */
  packages?: PackageName[];
  /** Read-only aio code (schema 3.4.0): what it imports that no browser Python has. */
  needs?: string[];
  /** Export-time PNG outputs (`files/<entry>/_outputs/<sha256>.png`). */
  images?: BundlePath[];
  /** An answer-reveal block's collapsed label. */
  summary?: string;
  route?: string;
  stdin?: boolean;
  sample_input?: string;
  /** The turtle drawing; present on turtle-figure blocks. */
  figure?: Segment[];
  needs_prelude: boolean;
  prelude: Key[];
  files: BundlePath[];
  concepts: ConceptId[];
  /** The concepts whose teaching this block begins (its cell's `teaches:` marker; schema 2.1.0). */
  teaches?: ConceptId[];
  probe: 'standalone' | 'prelude' | 'mismatch' | null;
  tags: string[];
}

/** An intro, outro or item `before` block. */
export interface SideBlock extends Block {
  type: 'prose' | 'notice' | 'goals' | 'recap' | 'starter';
}

export interface FixtureCase {
  n: number;
  in_file: string;
  /** Never rendered unless `sample` (plan 103: hidden answers stay hidden). */
  out_file: string;
  sample: boolean;
}

interface CheckBase {
  turtle: boolean;
  confirmed: boolean;
}

export interface CheckFixtures extends CheckBase {
  kind: 'fixtures';
  cases: FixtureCase[];
  match: 'line' | 'token';
  over_budget: number[];
  /** The reference solver's max CPython ms (rounded up to 100); budget max(1 s, 10x), cap 10 s. */
  cpu_ms: number;
}

/** The `stdin-cases` format: exactly this (schema 3.1.0). */
export interface LinesFormat {
  case: 'sensitive';
  whitespace: 'lines';
  hint: string;
}

/**
 * A converted contest program (schema 3.1.0; plan acsl-cases-001): judged on its fixture (at least ten)
 * cases as design 015 hashed cases. The cases are the item's top-level `cases` (stdin form); no
 * expected output or fixture file ships, so the check holds only the comparison and the budget.
 */
export interface CheckStdinCases extends CheckBase {
  kind: 'stdin-cases';
  match: 'line';
  /** The reference solver's max CPython ms (rounded up to 100); budget max(1 s, 10x), cap 10 s. */
  cpu_ms: number;
  answer_format: LinesFormat;
}

/** `hash` is never shown (plan 103). */
export interface CheckAnswer extends CheckBase {
  kind: 'answer';
  hash: Sha256;
  answer_format: AnswerFormat;
}

/** `source` is never printed (plan 103; design 012 D5). */
export interface CheckAsserts extends CheckBase {
  kind: 'asserts';
  source: string;
  functions: string[];
}

export interface CheckExpectedOutput extends CheckBase {
  kind: 'expected-output';
  hash: Sha256;
  answer_format: AnswerFormat;
}

export interface CheckPredict extends CheckBase {
  kind: 'predict';
  hash: Sha256;
  answer_format: AnswerFormat;
  program: string;
}

export interface CheckSelf extends CheckBase {
  kind: 'self-check';
  requirements: string[];
  /** `checklist`: the answer unlocks on the checklist alone, with no run (aio items). */
  unlock?: 'checklist';
}

/** An aio item scored by its program cases (schema 3.5.0; plan aio-006): `Item.cases` and `Item.program`. */
export interface CheckProgramCases {
  kind: 'program-cases';
  turtle: false;
  confirmed: boolean;
}

export type Check =
  | CheckFixtures
  | CheckStdinCases
  | CheckAnswer
  | CheckAsserts
  | CheckExpectedOutput
  | CheckPredict
  | CheckSelf
  | CheckProgramCases;

/** `try-it`: an in-class Try-it of a unit's lesson (schema 3.0.0), after the unit's exercises. */
export type ItemKind = 'unit' | 'challenge' | 'checkpoint' | 'project' | 'practice' | 'mocktest' | 'try-it';
export type PracticeSet = 'A' | 'B' | 'C';
export type Difficulty = 'intro' | 'core' | 'advanced';

/**
 * An item's declared givens (design 015 D2; schema 2.2.0): the starter's leading assignments,
 * shown as a locked Given panel above an editor that holds only `body`.
 */
export interface Given {
  /** The declared given names, in the starter's order. */
  names: string[];
  /** The starter's given lines (case 1's values), ending with a newline. */
  block: string;
  /** The starter below the given lines: what the editor holds. */
  body: string;
}

/**
 * One of an item's test cases, at least 10 (design 015 D3; schema 2.2.0; 3.2.0, plan acsl-cases-002). It carries the inputs of its
 * form and the hash of the reference observation, never an expected text. Exactly one form:
 * `given` (given-values), `setup?` + `expr` (expression; `setup` may be absent), or `stdin`.
 */
export interface Case {
  /** 1..N (N >= 10); case 1 is the statement's worked sample. */
  n: number;
  /**
   * given-values: each declared name's value as Python literal source text (its `repr`, e.g.
   * `"95"`, `"'Gold'"`, `"(1, 2)"`). The case's Given block is `${name} = ${text}\n` for each
   * name of `Item.given.names`, in that order.
   */
  given?: Record<string, string>;
  /** expression: reference-authored code run after the student's code, before `expr`. */
  setup?: string;
  /** expression: the Python expression whose canonical value is observed. */
  expr?: string;
  /**
   * stdin: the case's input lines. The program's `sys.stdin` holds them as one stream (each
   * ended by `\n`), read by `input()` (no prompt echoed), `sys.stdin.read*` and `open(0)` alike.
   */
  stdin?: string[];
  /** Files (name -> text) the case's working directory starts with, beside the item's files. */
  files?: Record<string, string>;
  /** given-values or stdin: an expression evaluated after the program, observed with stdout. */
  observe?: string;
  /** An aio item's program case (schema 3.5.0): its input set, and its part's `index`. */
  set?: number;
  part?: number;
  /** `case_hash(key, n, framed observation)`: `sha256:` + 64 hex digits. */
  hash: string;
}

/** One scored answer of a program item (schema 3.5.0; design 019 D3): what is observed, and how. */
export interface ProgramPart {
  index: number;
  /** The answer in the statement's own words (Markdown). */
  what: string;
  observe: string;
  rounding?: { decimals: number } | { digits: number };
  strict?: string;
  container?: 'array';
  raises?: string;
}
/** One input set; 1 is the printed data. */
export interface ProgramSet {
  set: number;
  replace?: { target: string; expected: string; source: string }[];
  arguments?: { target: string; source: string }[];
  setup?: string;
}
/** What an aio item's cases run (schema 3.5.0; plan aio-006). */
export interface ItemProgram {
  /** The locked Given code, and the starter's editor below it. */
  given: string;
  editor: string;
  /** What the starter holds where the answers go. */
  placeholders: { target: string; source: string }[];
  sets: ProgramSet[];
  parts: ProgramPart[];
  forbid?: { banned: string[]; scope: 'editor' | { functions: string[] }; allow?: string[] }[];
  /** `forbid` in words, shown beside the editor (Markdown). */
  bans?: string[];
  /** Required answers that are ticked, not scored. */
  presence?: { name: string; kind: 'array' | 'values' | 'number' | 'bool' | 'text' | 'list' | 'tuple' | 'dict' }[];
}

/**
 * A short answer's generated variant (design 018 D4; schema 3.3.0): the statement with other values
 * and its answer's hash, `answer_hash("<item key>#v<n>", answer)`. Never the answer itself.
 */
export interface VariantRow {
  /** 2..K (K = 4..10); variant 1 is the authored statement. */
  n: number;
  statement_md: string;
  hash: string;
}

export interface Item {
  key: Key;
  kind: ItemKind;
  number: number | null;
  label: string;
  title: string;
  division: DivisionId[];
  stretch: boolean;
  concepts: ConceptId[];
  statement_md: string;
  starter: string;
  files: BundlePath[];
  check: Check;
  /** Requirements the automatic check cannot see, shown as a self-check list (plan 102). */
  also_check?: string[];
  answer_visibility: 'after-attempt' | 'none';
  /** Present only when `answer_visibility` is `after-attempt`. Part B never renders it. */
  answer_md?: string;
  /** The answer's turtle drawings; odd turtle answers only (plan 104 C). */
  answer_figures?: AnswerFigure[];
  before: SideBlock[];
  /** An aio practice item's set, manifest type and difficulty (required on `practice`). */
  set?: PracticeSet;
  type?: string;
  difficulty?: Difficulty;
  /** A mock-test problem's points (required on `mocktest`) and day. */
  points?: number;
  day?: number;
  /** False: the site shows no Run. */
  runnable?: boolean;
  /** A runnable aio item (schema 3.4.0): its packages, and the folder it runs in, from the book's root. */
  packages?: PackageName[];
  cwd?: string;
  /** A read-only aio item with code (schema 3.4.0): what its statement imports that no browser Python has. */
  needs?: string[];
  /** The declared givens (schema 2.2.0; only on a given-values item with cases). */
  given?: Given;
  /** The item's test cases, at least 10 (schema 2.2.0; 3.2.0); when present they are the item's check. */
  cases?: Case[];
  /** An aio item's program cases (schema 3.5.0; plan aio-006): what `cases` run. */
  program?: ItemProgram;
  /** Its data cannot vary: one input set, and as many cases as parts, however few. */
  single_set?: true;
  /** Passed only with its cases, its presence checks and every `also_check` line. */
  completion?: 'cases+checklist';
  /** A Try-it's lesson panel block (schema 3.0.0): its key plus `#panel`; only on `try-it`. */
  block?: Key;
  /** A short answer's variants, 3 to 9 (schema 3.3.0); only on an `answer` `unit` or `try-it` item. */
  variants?: VariantRow[];
}

export interface PredictCard {
  key: Key;
  kind: 'predict';
  block: Key;
  mode: 'typed' | 'flip';
  prelude: Key[];
}

export interface ConceptCard {
  key: string;
  kind: 'concept';
  concept: ConceptId;
  term: string;
  definition_md: string;
  mode: 'choice' | 'flip';
  /** 1–3 terms for `choice`, none for `flip`. */
  distractors: string[];
}

export type Card = PredictCard | ConceptCard;

export interface EntryRecord {
  id: EntryId;
  kind: EntryKind;
  title: string;
  number: number | null;
  /** `entries/<entry-id>.json`, relative to the bundle directory. */
  file: string;
}

export interface Concept {
  id: ConceptId;
  name: string;
  category: string;
}

export interface GlossaryTerm {
  term: string;
  definition_md: string;
  concept: ConceptId;
  units: number[];
  /** The entries teaching the term (aio books, whose `units` is empty). */
  entries?: EntryId[];
}

export type PdfEdition = 'student-print' | 'student' | 'answer-key' | 'teacher';

export interface BookFile {
  schema_version: '3.5.0';
  book: {
    id: string;
    title: string;
    subtitle: string;
    flags: { acsl: boolean; judge: boolean };
    /** Absent means py4kids. */
    content_model?: 'py4kids' | 'aio';
  };
  release: { tag: string; content_hash: Sha256 };
  /** In syllabus order. */
  entries: EntryRecord[];
  concepts: Concept[];
  glossary: GlossaryTerm[];
  reference_md: string;
  settings: { lesson_heading: string; acsl_divisions?: DivisionId[] };
  /** Release PDF links by edition; null when unreleased. */
  pdfs: Record<PdfEdition, string> | null;
  /** An aio book's notation page (back-matter/notation.md). */
  notation_md?: string;
}

/** One titled part of an aio lesson (the overview, then each session notebook). */
export interface LessonPartData {
  title: string;
  blocks: Block[];
  /** A part with runnable code (schema 3.4.0): the folder it runs in, and its own runner session. */
  cwd?: string;
  session?: string;
}

/** A py4kids lesson is one list of blocks; an aio lesson is titled parts. Read it with `lessonParts`. */
export type Lesson = { blocks: Block[] } | { parts: LessonPartData[] };

export interface MocktestDay {
  day: number;
  duration_minutes: number;
}

export interface MocktestInfo {
  total_points: number;
  instructions: string[];
  /** One row for a one-day test. */
  days: MocktestDay[];
}

/**
 * An entry manifest's concept lists (schema 2.1.0): a unit's introduces and practices, a checkpoint's
 * or project's practices (introduces empty), an aio unit's concepts_taught / concepts_used. A foreign
 * id is qualified (`python-projects:accumulator`, `aio-ml:numpy-arrays`).
 */
export interface EntryConcepts {
  introduces: ConceptRef[];
  practices: ConceptRef[];
}

export interface EntryFile {
  schema_version: '3.5.0';
  entry: { id: EntryId; kind: EntryKind; title: string; concepts?: EntryConcepts };
  lesson: Lesson | null;
  intro: SideBlock[];
  items: Item[];
  outro: SideBlock[];
  cards: Card[];
  files: BundlePath[];
  /** Every package the entry's runnable code uses (aio; schema 3.4.0); absent: none. */
  packages?: PackageName[];
  /** A unit's review notebook (aio books). */
  review?: { title: string; blocks: Block[] };
  /** A mock test's front matter (aio books; required on a `mocktest` entry). */
  mocktest?: MocktestInfo;
}
