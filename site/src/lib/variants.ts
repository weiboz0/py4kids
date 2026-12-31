/**
 * Question variants (design 017; plan variants-001): a case item's other test cases, worked one
 * at a time as its question; and (design 018; plan sav-001) the shapes and the salt of a short
 * answer's generated ones, which use the same order, labels and feedback line. Pure and DOM-free, so vitest tests it and both the practice page and
 * a reading-view Try-it share it; `scripts/practice.ts` renders what it returns. It never imports
 * `scripts/*`, and no scoring code (progress, progress-io, mastery-score, pager, the TOC) imports
 * it: a variant is practice only (D4).
 *
 * - The order (D2): case 1 (the worked example), then 2, 3, …, N, then back to 1.
 * - The panels (D2): case n's inputs in full, as the runner receives them; never its expected
 *   output, which the client does not have (design 015 D3).
 * - A variant Run (D3) sends Check's own `kind: 'case'` request for case n and shows the reply,
 *   never judged (`runReplyView`).
 * - The feedback line (D4): the case numbers whose "Check these values" passed, per item and
 *   revision, in `localStorage` under `py4kids-variants:<book>` (never exported or scored). A
 *   short answer's revision is `answerVariantsRevision`.
 */

import { givenBlock, observedText, redefinesMessage, type CaseReply, type ClientTestCase, type Segment } from './check-model';
import type { NormaliseOptions } from './normalise';

/** Which panel a case item's values go in (`PracticeItem.caseForm`). */
export type CaseForm = 'given' | 'stdin' | 'expr';

/** The case after `n` of `total`: n + 1, or 1 (the worked example) after the last. */
export const nextCase = (n: number, total: number): number => (n >= total ? 1 : n + 1);

/** What a variant is one of: a test case, or an aio item's input set (design 019 D9). */
export type VariantUnit = 'case' | 'set';

/** The values label: "Values: case 4 of 10", or "Values: the worked example (case 1)". */
export function valuesLabel(n: number, total: number, unit: VariantUnit = 'case'): string {
  if (unit === 'set') return n === 1 ? "Values: the problem's own (set 1)" : `Values: set ${n} of ${total}`;
  return n === 1 ? 'Values: the worked example (case 1)' : `Values: case ${n} of ${total}`;
}

/** Run's label: the item's own on case 1 ("Run", "Run on the sample"), else "Run on case 4". */
export const runLabel = (n: number, original: string, unit: VariantUnit = 'case'): string => (n === 1 ? original : `Run on ${unit} ${n}`);

/** Text as lines, each ended by `\n` (one final `\n` of the text dropping no line). */
function lines(text: string): string[] {
  const out = text.split('\n');
  if (out[out.length - 1] === '') out.pop();
  return out;
}

/**
 * A case's panel text, in full (never the abridged row label):
 * - `given`: its Given block (`givenBlock`), as Check sends it;
 * - `stdin`: its input lines exactly as the runner makes them `sys.stdin`
 *   (`runner/py/case_norm.py` `stdin_text`: one `\n` after each line, nothing for no lines), so no
 *   input and one empty line differ;
 * - `expr`: its `setup` lines, then its `expr`, each on its own line.
 */
export function panelText(c: ClientTestCase, form: CaseForm): string {
  switch (form) {
    case 'given':
      return givenBlock(c.given ?? {});
    case 'stdin': {
      const input = c.stdin ?? [];
      return input.length === 0 ? '' : `${input.join('\n')}\n`;
    }
    case 'expr':
      return [...lines(c.setup ?? ''), c.expr ?? ''].map((line) => `${line}\n`).join('');
  }
}

// ---------------------------------------------------------------------------------------------
// A short answer's variants (design 018 D4; built by `answer-variants.ts`)

/** How a variant's typed answer is graded: the item's check format without its hint. */
export type VariantFormat = NormaliseOptions;

/** One generated question: its rendered statement and its answer's salted hash. */
export interface AnswerVariant {
  /** 2..K; variant 1 is the authored question, on the page. */
  n: number;
  statement_html: string;
  hash: string;
}

/** A short answer's variants file, exactly as it is delivered. */
export interface VariantsFile {
  /** SHA-256 (hex) of the canonical JSON of the rest; the page's `data-variant-version`. */
  version: string;
  answer_format: VariantFormat;
  variants: AnswerVariant[];
}

/** The key variant `n`'s answer is hashed under (`answerHash`). */
export const variantKey = (key: string, n: number): string => `${key}#v${n}`;

/**
 * The feedback line's revision for a short answer (design 018 D6): the item's joined to its
 * variants' version, so a changed authored answer or a changed list of variants starts it again.
 */
export const answerVariantsRevision = (revision: string | undefined, version: string): string | undefined =>
  revision === undefined ? undefined : `${revision}|${version}`;

// ---------------------------------------------------------------------------------------------
// A variant Run's reply

/** The part of a runner result a variant Run shows (a `ResultReply`, structurally). */
export interface VariantReply extends CaseReply {
  stderr: string;
  truncated: boolean;
  segments: Segment[];
  /** An expression case: what the student's own top-level code printed. */
  student_stdout?: string;
  interrupts: 'sab' | 'restart';
  timing: { restart_ms: number };
}

/** One labelled block of text: program output, an error, or an observed value. */
export interface ReplyBlock {
  label: string;
  text: string;
  tone: 'output' | 'error' | 'value';
}

/** What a variant Run shows, as plain data (`scripts/practice.ts` builds the DOM). */
export interface RunReplyView {
  /** D2's message when the student's code sets a given itself: then nothing else is shown. */
  redefines: string | null;
  /** Above the case heading: the student's own top-level output (an expression item). */
  own: ReplyBlock[];
  /** "Case 4:", or "Case 4: stopped" for an interrupted run. */
  heading: string;
  /** Under the heading: the case's output, its value, the error. */
  blocks: ReplyBlock[];
  notes: string[];
  /** The case's drawing (a turtle item). */
  segments: Segment[];
}

export const PRINTED_NOTHING = 'Your program ran and printed nothing.';
export const TRUNCATED_NOTE = 'The output was long, so only the start is shown.';

/** The "Python restarted" note (as `scripts/run-support.ts` `restartNote`). */
export function restartText(reply: Pick<VariantReply, 'interrupts' | 'timing'>): string | null {
  if (reply.interrupts !== 'restart') return null;
  const seconds = Math.max(1, Math.round(reply.timing.restart_ms / 1000));
  return `Python had to restart to stop your program (about ${seconds} s).`;
}

/**
 * A variant Run's reply for case `c` (design 017 D3), never judged:
 * - a `redefines` reply: only D2's message (nothing ran);
 * - an expression case: the student's top-level output under "Your code printed", then, under the
 *   case heading, what the call printed and `expr → value`. With no observation, either the
 *   student's code failed before the call (no `student_stdout`: everything printed so far is
 *   "Output before the error") or the call printed and then raised (the student's part under
 *   "Your code printed", the rest under the heading), each with the error;
 * - any other case: the program's output, and an `observe:` item's "i was 4";
 * - as `runOutput` does: the error or the timeout, "Stopped" for an interrupted run, the
 *   truncation note, the restart note and the drawing.
 */
export function runReplyView(reply: VariantReply, c: ClientTestCase, form: CaseForm): RunReplyView {
  const view: RunReplyView = { redefines: null, own: [], heading: `Case ${c.n}:`, blocks: [], notes: [], segments: [] };
  if (reply.redefines !== undefined && reply.redefines.length > 0) return { ...view, redefines: redefinesMessage(reply.redefines) };
  if (reply.status === 'interrupted') view.heading = `Case ${c.n}: stopped`;
  const output = (label: string, text: string) => {
    if (text !== '') view.blocks.push({ label, text, tone: 'output' });
  };
  const obs = reply.observation;
  if (form === 'expr') {
    const own = reply.student_stdout;
    if (own !== undefined && own !== '') view.own.push({ label: 'Your code printed', text: own, tone: 'output' });
    if (obs !== undefined) {
      output('Output', obs.stdout);
      view.blocks.push({ label: 'Value', text: `${c.expr ?? ''} → ${obs.canonical ?? '(nothing)'}`, tone: 'value' });
    } else if (own === undefined) {
      output('Output before the error', reply.stdout);
    } else {
      output('Output', reply.stdout.startsWith(own) ? reply.stdout.slice(own.length) : reply.stdout);
    }
  } else {
    output('Output', reply.stdout);
    // A turtle item shows its drawing (below), not the list of segments as text.
    if (obs?.observed && c.observe !== 'turtle_segments()') view.blocks.push({ label: 'Value', text: observedText(c, obs), tone: 'value' });
  }
  if (reply.stderr !== '') view.blocks.push({ label: reply.status === 'timeout' ? 'Stopped' : 'Error', text: reply.stderr, tone: 'error' });
  if (view.own.length === 0 && view.blocks.length === 0 && reply.status === 'ok' && reply.segments.length === 0) view.notes.push(PRINTED_NOTHING);
  if (reply.status === 'interrupted') view.notes.push('Stopped.');
  if (reply.truncated) view.notes.push(TRUNCATED_NOTE);
  const restart = restartText(reply);
  if (restart !== null) view.notes.push(restart);
  view.segments = reply.segments;
  return view;
}

// ---------------------------------------------------------------------------------------------
// The feedback line's store (D4)

export const VARIANTS_PREFIX = 'py4kids-variants:';

/** The part of `Storage` the store uses (a test passes its own). */
export type VariantStorage = Pick<Storage, 'getItem' | 'setItem'>;

interface StoredItem {
  revision: string;
  passed: number[];
}

/** The given storage, else `localStorage`, resolved by the caller inside its `try`. */
const storageOf = (store?: VariantStorage): VariantStorage => store ?? globalThis.localStorage;

/** A variant case number: an integer >= 2. */
const isVariant = (n: unknown): n is number => typeof n === 'number' && Number.isInteger(n) && n >= 2;

/** The book's stored map, `{}` when absent or not an object. */
function readBook(storage: VariantStorage, book: string): Record<string, unknown> {
  const raw = storage.getItem(VARIANTS_PREFIX + book);
  if (raw === null) return {};
  const parsed: unknown = JSON.parse(raw);
  return typeof parsed === 'object' && parsed !== null && !Array.isArray(parsed) ? (parsed as Record<string, unknown>) : {};
}

/** An item's passed cases at `revision`: distinct and sorted; none when it was stored at another revision. */
function passedOf(entry: unknown, revision: string): number[] {
  if (typeof entry !== 'object' || entry === null) return [];
  const item = entry as Partial<StoredItem>;
  if (item.revision !== revision || !Array.isArray(item.passed)) return [];
  return [...new Set(item.passed.filter(isVariant))].sort((a, b) => a - b);
}

/**
 * Discards (D4) an item's entry stored at another revision, so a later return to that revision
 * starts empty rather than resurrecting its old passes. The caller handles a storage failure.
 */
function discardStale(storage: VariantStorage, book: string, map: Record<string, unknown>, key: string, revision: string): void {
  const entry = map[key];
  if (entry === undefined) return;
  if (typeof entry === 'object' && entry !== null && (entry as Partial<StoredItem>).revision === revision) return;
  const rest = { ...map };
  delete rest[key];
  storage.setItem(VARIANTS_PREFIX + book, JSON.stringify(rest));
}

/**
 * The cases whose "Check these values" passed for an item at its revision. Null (no access at
 * all) without a revision: the line is then hidden. Any storage failure reads as none.
 */
export function variantPasses(book: string, key: string, revision: string | undefined, store?: VariantStorage): number[] | null {
  if (revision === undefined) return null;
  try {
    const storage = storageOf(store);
    const map = readBook(storage, book);
    discardStale(storage, book, map, key, revision);
    return passedOf(map[key], revision);
  } catch {
    return [];
  }
}

/**
 * Records a passing "Check these values" of case `n` (only a completed pass is ever recorded):
 * the item's cases afterwards. An entry stored at another revision is discarded. Null without a
 * revision (nothing is read or written); a storage failure returns what was read before it.
 */
export function recordVariantPass(book: string, key: string, revision: string | undefined, n: number, store?: VariantStorage): number[] | null {
  if (revision === undefined) return null;
  let before: number[] = [];
  try {
    const storage = storageOf(store);
    const map = readBook(storage, book);
    before = passedOf(map[key], revision);
    if (!isVariant(n)) return before;
    const passed = [...new Set([...before, n])].sort((a, b) => a - b);
    const entry: StoredItem = { revision, passed };
    storage.setItem(VARIANTS_PREFIX + book, JSON.stringify({ ...map, [key]: entry }));
    return passed;
  } catch {
    return before;
  }
}

/**
 * An aio item's line (plan aio-006): nothing until "Check these values" was used once, which
 * `recordSetsTried` keeps as an entry without passes. The words tell it from the scored cases above it.
 */
export function recordSetsTried(book: string, key: string, revision: string | undefined, store?: VariantStorage): void {
  if (revision === undefined) return;
  try {
    const storage = storageOf(store);
    const map = readBook(storage, book);
    const entry: StoredItem = { revision, passed: passedOf(map[key], revision) };
    storage.setItem(VARIANTS_PREFIX + book, JSON.stringify({ ...map, [key]: entry }));
  } catch {
    // The line stays as it was.
  }
}

export function setsSummary(book: string, key: string, revision: string | undefined, total: number, store?: VariantStorage): string | null {
  const passed = variantPasses(book, key, revision, store);
  if (passed === null || total < 2) return null;
  try {
    // `variantPasses` has just dropped an entry of another revision.
    if (readBook(storageOf(store), book)[key] === undefined) return null;
  } catch {
    return null;
  }
  return `Practised with other values: ${passed.filter((n) => n <= total).length} of ${total - 1} ${total === 2 ? 'set' : 'sets'} right`;
}

/** The feedback line over an item's `total` cases: "passed 3 of 9 variants" (cases 2..N). */
export function variantSummary(passed: number[], total: number): string {
  const variants = Math.max(0, total - 1);
  const count = passed.filter((n) => n <= total).length;
  return `passed ${count} of ${variants} ${variants === 1 ? 'variant' : 'variants'}`;
}
