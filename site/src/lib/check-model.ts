/**
 * The practice checks' shared model (plan 104 Phase B): the shapes of the build-time projections
 * a check island fetches, and the pure rules both sides use (budgets, case order, verdicts,
 * progress-event kinds and the odd-answer gate). Dependency-free, so client islands import it
 * without the build-time Markdown pipeline; `checks.ts` builds the projections from the bundle.
 *
 * What a check needs and nothing more reaches the client, and only when Check is pressed:
 * - `answer`, `predict`, `expected-output`: the salted hash and the answer format (never the
 *   answer); the comparison is `answerHash` on the device.
 * - `asserts`: the shipped asserts, for the runner only (the island posts them to the runner and
 *   never puts them in the DOM).
 * - `fixtures`: each case's input and expected-output file URLs, fetched lazily per case; only the
 *   sample's input and expected output are ever shown.
 * - `cases` (plan cases-001, design 015 D3): an item with test cases projects only their inputs
 *   and hashes, its answer format, budget and files; never its single check's asserts or hash.
 *   Each case runs in a fresh worker; the site normalises the raw observation with the format,
 *   frames it and compares `caseHash` with the case's hash.
 * - `program-cases` (schema 3.5.0; plan aio-006): an aio item's program check, in `program-check.ts`.
 * - `stdin-cases` (schema 3.1.0; plan acsl-cases-001): a converted contest program projects as
 *   `cases` too, its format the `lines` rule and its budget the fixtures budget (`caseBudget`).
 */

import { caseHash, frameObservation, normalise } from './normalise';
import type { PackageName } from '../../../runner/src/envelope';
import type { ProgramCheck } from './program-check';
import type { Segment } from './types';

export type CheckKind = 'fixtures' | 'stdin-cases' | 'answer' | 'asserts' | 'expected-output' | 'predict' | 'self-check' | 'cases';
/**
 * `practice` (an aio unit's practice item), `mocktest` and `try-it` (an in-class Try-it, schema
 * 3.0.0) write `exercise` events (`eventKindOf`): a Try-it is an item attempt under its own key.
 */
export type ItemKind = 'unit' | 'challenge' | 'checkpoint' | 'project' | 'practice' | 'mocktest' | 'try-it';

/** How a typed answer (or a program's stdout) is normalised before hashing. */
export interface ClientFormat {
  case: 'sensitive' | 'insensitive';
  hint: string;
  /** `lines`: a `stdin-cases` item's format (schema 3.1.0), the contest judge's line rule. */
  whitespace?: 'collapse' | 'exact' | 'lines';
  aliases?: Record<string, string>;
}

/** How an aio book's code runs (plan aio-005): sent with every run of it, `packages` even when empty. */
export interface PackageRun {
  packages?: PackageName[];
  /** The folder it runs in, from the book's root; its files are then mounted from there too. */
  cwd?: string;
}

/** A file mounted in the run's working directory: its mount path and its same-origin URL. */
export interface ClientFile {
  path: string;
  url: string;
}

export interface ClientCase {
  n: number;
  sample: boolean;
  /** Same-origin URLs of the case's `.in` and `.out` files. */
  input: string;
  expected: string;
  /** Too slow to run in the browser (the bundle's `over_budget`): listed, never run. */
  skipped: boolean;
}

interface Base {
  /** The item's global key (the hash salt and the progress key). */
  key: string;
  turtle: boolean;
  /** The item's check revision (`revision.ts`, plan cases-001 D.1), recorded on every attempt. */
  revision: string;
}

export interface FixturesCheck extends Base {
  kind: 'fixtures';
  match: 'line' | 'token';
  /** Sample cases first, then the hidden ones, each in bundle order. */
  cases: ClientCase[];
  /** Every case's budget (plan 104 "Budgets"). */
  budget_ms: number;
  files: ClientFile[];
}

export interface AssertsCheck extends Base {
  kind: 'asserts';
  /** One statement per entry, run one at a time by the runner. Never rendered. */
  asserts: string[];
  budget_ms: number;
  files: ClientFile[];
}

export interface OutputCheck extends Base {
  kind: 'expected-output';
  hash: string;
  format: ClientFormat;
  budget_ms: number;
  files: ClientFile[];
}

export interface TypedCheck extends Base {
  kind: 'answer' | 'predict';
  hash: string;
  format: ClientFormat;
}

export interface SelfCheck extends Base, PackageRun {
  kind: 'self-check';
  budget_ms: number;
  files: ClientFile[];
}

/**
 * One test case as the client gets it (design 015 D3): the inputs of its form and its hash, never
 * an expected text. `given` maps each declared name (in the starter's order) to its value as
 * Python literal source.
 */
export interface ClientTestCase {
  n: number;
  given?: Record<string, string>;
  setup?: string;
  expr?: string;
  stdin?: string[];
  /** Files (name -> text) the case's directory starts with, beside the item's files. */
  files?: Record<string, string>;
  observe?: string;
  hash: string;
}

/**
 * An item with test cases (plan cases-001). Exactly these keys: no `turtle`, no asserts, no
 * single-check hash (the dist test rejects any other key). `revision` is the item's own check
 * revision (a hash of the bundle's check data: it reveals no expected text).
 */
export interface CasesCheck {
  kind: 'cases';
  key: string;
  cases: ClientTestCase[];
  /** The item's answer format: how each case's stdout is normalised before hashing. */
  format: ClientFormat;
  budget_ms: number;
  files: ClientFile[];
  /** The item's check revision (`revision.ts`), recorded on every attempt. */
  revision: string;
}

/** The keys a `cases` projection carries, and each projected case's allowed keys. */
export const CASES_CHECK_KEYS = ['kind', 'key', 'cases', 'format', 'budget_ms', 'files', 'revision'] as const;
export const CASE_KEYS = ['n', 'given', 'setup', 'expr', 'stdin', 'files', 'observe', 'hash'] as const;

export type ClientCheck = FixturesCheck | AssertsCheck | OutputCheck | TypedCheck | SelfCheck | CasesCheck | ProgramCheck;

/**
 * What a Run of an item's program needs, from its check file whatever its kind. The file has a fixed
 * address and the page may be a saved one, so the file can be of a later release, of a kind that this
 * page has never heard of: its program still runs.
 */
export function runSettings(check: ClientCheck): { files: ClientFile[]; budget_ms: number } & PackageRun {
  const { files, budget_ms, packages, cwd } = check as Partial<SelfCheck>;
  return {
    files: files ?? [],
    budget_ms: budget_ms ?? DEFAULT_BUDGET_MS,
    // An aio item (plan aio-005): its packages, even when none, and its notebook's folder.
    ...(packages !== undefined ? { packages } : {}),
    ...(cwd !== undefined ? { cwd } : {}),
  };
}

const CHECKED: readonly string[] = ['fixtures', 'asserts', 'expected-output', 'cases', 'program-cases'];
/** Can this page's Check work with the file? Not with one of a later release's kind. */
export const canCheck = (check: ClientCheck): check is FixturesCheck | AssertsCheck | OutputCheck | CasesCheck | ProgramCheck => CHECKED.includes(check.kind);

/** One drawing of an odd answer: its caption (plain text) and the drawing as inline SVG. */
export interface ClientFigure {
  caption: string;
  svg: string;
}

/** An odd unit item's answer, fetched only after a genuine attempt. */
export interface ClientAnswer {
  key: string;
  /** `answer_md` through the site's Markdown pipeline (`{=latex}` dropped). */
  html: string;
  /** Turtle drawings (`answer_figures`): each caption and its inline SVG. */
  figures: ClientFigure[];
}

/** One lesson block's run data (`/<book>/<entry>/run.json`). */
export interface RunBlock extends PackageRun {
  code: string;
  /** Block keys to replay first, silently, when the session is new. */
  prelude: string[];
  stdin: boolean;
  sample_input: string;
  files: ClientFile[];
  /** An aio part's own session (its notebook's kernel); absent: the lesson's. */
  session?: string;
}

export interface LessonRun {
  /** The runner session: the entry id. */
  session: string;
  budget_ms: number;
  /** An aio lesson: every package its blocks use, so that one worker serves them all. */
  packages?: PackageName[];
  blocks: Record<string, RunBlock>;
}

export type { Segment };

// ---------------------------------------------------------------------------------------------
// Budgets (plan 104 "Budgets")

/** A run that is not a fixture case. */
export const DEFAULT_BUDGET_MS = 5000;
/** A run with scientific packages (plan aio-005 Phase E): fits and plots take longer. */
export const PACKAGES_BUDGET_MS = 20_000;
export const CASE_MIN_MS = 1000;
export const CASE_MAX_MS = 10_000;

/**
 * A fixture case's budget: max(1 s, 10x the reference solver's CPython time), capped at 10 s.
 * Also a `stdin-cases` case's (schema 3.1.0). Schema 3.1.0 (since 1.1.0) requires `cpu_ms`; the 5 s default only guards a malformed or missing value.
 */
export function caseBudget(cpuMs: number | undefined): number {
  if (cpuMs === undefined || !Number.isFinite(cpuMs) || cpuMs < 0) return DEFAULT_BUDGET_MS;
  return Math.min(CASE_MAX_MS, Math.max(CASE_MIN_MS, Math.round(cpuMs * 10)));
}

// ---------------------------------------------------------------------------------------------
// Verdicts and events

export type EventKind = 'exercise' | 'checkpoint' | 'project';
export type Outcome = 'pass' | 'fail' | 'partial' | 'error';

/**
 * The D11 event kind of an item's check. Every kind but a checkpoint or project item writes
 * `exercise` (aio `practice` and `mocktest` items included), so the progress schemas are unchanged.
 */
export function eventKindOf(kind: ItemKind): EventKind {
  return kind === 'checkpoint' ? 'checkpoint' : kind === 'project' ? 'project' : 'exercise';
}

/** An item's result from its cases: all pass, none pass, or some (no case run: an error). */
export function outcomeOf(cases: { pass: boolean }[]): Outcome {
  if (cases.length === 0) return 'error';
  const passed = cases.filter((c) => c.pass).length;
  return passed === cases.length ? 'pass' : passed === 0 ? 'fail' : 'partial';
}

/** Sample cases first (bundle order kept within each group). */
export function orderCases<T extends { sample: boolean }>(cases: T[]): T[] {
  return [...cases.filter((c) => c.sample), ...cases.filter((c) => !c.sample)];
}

/** A runner verdict detail in words a student reads. */
export function verdictText(pass: boolean, detail: string): string {
  if (pass) return 'passed';
  if (detail === '' || detail === 'wrong output') return 'wrong output';
  return detail;
}

// ---------------------------------------------------------------------------------------------
// The odd-answer gate (plan 104 "Hidden answers stay hidden")

export interface AttemptHistory {
  /** Completed Check runs (any verdict, a failed one included). */
  checks: number;
  /** Submitted typed answers. */
  answers: number;
  /** Runs of the student's code from the item's editor. */
  runs: number;
  /** Every box of a self-check item's checklist ticked. */
  checklistDone: boolean;
}

export const NO_ATTEMPT: AttemptHistory = { checks: 0, answers: 0, runs: 0, checklistDone: false };

/**
 * Whether an item's answer may be shown. Only an item that ships an answer (an odd unit
 * exercise or an aio Set A practice item, `answer_visibility: after-attempt`) can unlock, and only
 * after a genuine attempt: a Check run or a submitted answer; for a self-check item, a Run plus the
 * checklist marked done, or the checklist alone when the item's `unlock` is `checklist` (a
 * read-only aio item, which has no Run).
 */
export function answerUnlocked(item: { gated: boolean; kind: CheckKind; unlock?: 'checklist' }, history: AttemptHistory): boolean {
  if (!item.gated) return false;
  if (item.kind === 'self-check') return history.checklistDone && (item.unlock === 'checklist' || history.runs > 0);
  return history.checks > 0 || history.answers > 0;
}

// ---------------------------------------------------------------------------------------------
// Test cases (plan cases-001; design 015 D2-D3)

/**
 * The fewest cases a case item has: ten is a minimum, not an exact count (plan acsl-cases-002).
 * A Check event with fewer case results than its item's count was stopped and never scores.
 */
export const MIN_CASES = 10;

/** A Check's case results are a full run (not stopped): all `total` of its item's cases (only these are scored). */
export const isFullCaseRun = (cases: { n: number }[], total: number): boolean => cases.length === total && total >= MIN_CASES;

/**
 * A multi-case Check's outcome over all `total` cases: `pass` only when every case ran and passed,
 * so a stopped Check (fewer results) is at best `partial`; `error` when no case ran.
 */
export function casesOutcome(cases: { pass: boolean }[], total: number): Outcome {
  if (cases.length === 0) return 'error';
  const passed = cases.filter((c) => c.pass).length;
  return passed === total && cases.length === total ? 'pass' : passed === 0 ? 'fail' : 'partial';
}

/** A case's Given block: `name = value` per declared given, in the starter's order. */
export function givenBlock(given: Record<string, string>): string {
  return Object.entries(given)
    .map(([name, value]) => `${name} = ${value}\n`)
    .join('');
}

/** The envelope's `case` for one test case: its prelude and what is observed. */
export interface CaseRequest {
  n: number;
  given_names?: string[];
  given_block?: string;
  stdin_lines?: string[];
  setup?: string;
  expr?: string;
  observe?: string;
  files?: { path: string; data: string; encoding: 'utf-8' }[];
}

export function caseRequest(c: ClientTestCase): CaseRequest {
  const out: CaseRequest = { n: c.n };
  if (c.given !== undefined) {
    out.given_names = Object.keys(c.given);
    out.given_block = givenBlock(c.given);
  }
  if (c.stdin !== undefined) out.stdin_lines = [...c.stdin];
  if (c.setup !== undefined) out.setup = c.setup;
  if (c.expr !== undefined) out.expr = c.expr;
  if (c.observe !== undefined) out.observe = c.observe;
  if (c.files !== undefined) out.files = Object.entries(c.files).map(([path, data]) => ({ path, data, encoding: 'utf-8' }));
  return out;
}

/** How many characters of a stdin case's input lines a row shows (as `printedSummary`'s output). */
export const INPUT_LABEL_MAX = 200;

/**
 * A stdin case's input lines for a row: "input: Sam / 12", joined with " / " like
 * `printedSummary`. A long input is cut at `INPUT_LABEL_MAX` characters with "…" and names its
 * line count: "input (101 lines): 100 / 1 / 2 / …".
 */
export function inputLabel(lines: string[], max = INPUT_LABEL_MAX): string {
  if (lines.length === 0) return 'no input';
  const joined = lines.join(' / ');
  if (joined.length <= max) return `input: ${joined}`;
  const count = lines.length === 1 ? '1 line' : `${lines.length} lines`;
  return `input (${count}): ${joined.slice(0, max - 1)}…`;
}

/** What a row shows of a case's inputs: "score = 72", "border(8, 5)", "input: Sam / 12". */
export function caseLabel(c: ClientTestCase): string {
  if (c.given !== undefined) return Object.entries(c.given).map(([name, value]) => `${name} = ${value}`).join(', ');
  if (c.expr !== undefined) {
    const setup = (c.setup ?? '').split('\n').map((l) => l.trim()).filter((l) => l !== '');
    return [...setup, c.expr].join('; ');
  }
  if (c.stdin !== undefined) return inputLabel(c.stdin);
  return `case ${c.n}`;
}

/** The raw part of a runner result a case is judged on (version 3). */
export interface CaseReply {
  status: 'ok' | 'error' | 'timeout' | 'interrupted';
  stdout: string;
  observation?: { stdout: string; observed: boolean; canonical?: string };
  redefines?: string[];
}

/**
 * Does a case pass? Its status is ok and `caseHash(key, n, frame(normalise(stdout), observed,
 * canonical))` equals the case's hash (the format's casefold and aliases touch stdout only).
 */
export async function casePasses(key: string, format: ClientFormat, c: ClientTestCase, reply: CaseReply): Promise<boolean> {
  const obs = reply.observation;
  if (reply.status !== 'ok' || obs === undefined) return false;
  let framed: string;
  try {
    framed = frameObservation(normalise(obs.stdout, format), obs.observed, obs.observed ? (obs.canonical ?? null) : null);
  } catch {
    return false;
  }
  return (await caseHash(key, c.n, framed)) === c.hash;
}

/** One line of what a program printed, for a row ("(nothing)" when empty). */
export function printedSummary(text: string, max = 200): string {
  const lines = text.replace(/\r\n?/g, '\n').split('\n').map((l) => l.trimEnd());
  while (lines.length > 0 && lines[lines.length - 1] === '') lines.pop();
  if (lines.length === 0) return '(nothing)';
  const joined = lines.join(' / ');
  return joined.length <= max ? joined : `${joined.slice(0, max - 1)}…`;
}

/**
 * An observed value in words (an `observe:` case): "i was 4", or "the value was (nothing)" when
 * the case names no expression. Shown by a failed row and by a variant Run (design 017 D3).
 */
export function observedText(c: ClientTestCase, observation: { canonical?: string }): string {
  return `${c.observe ?? 'the value'} was ${observation.canonical ?? '(nothing)'}`;
}

/**
 * A case's row: "Case 3: score = 72 — ✓", or "Case 3: score = 72 — ✗ — your code printed: Gold"
 * ("returned: …" for an expression case). The expected result is never shown.
 */
export function caseRowText(c: ClientTestCase, pass: boolean, reply: CaseReply): string {
  const head = `Case ${c.n}: ${caseLabel(c)}`;
  if (pass) return `${head} — ✓`;
  if (reply.status === 'timeout') return `${head} — ✗ — your code ran out of time`;
  if (reply.status === 'interrupted') return `${head} — not run (stopped)`;
  if (reply.status !== 'ok' || reply.observation === undefined) return `${head} — ✗ — your code stopped with an error`;
  const obs = reply.observation;
  if (c.expr !== undefined) {
    const printed = obs.stdout.trim() === '' ? '' : ` (and printed: ${printedSummary(obs.stdout)})`;
    return `${head} — ✗ — returned: ${obs.canonical ?? '(nothing)'}${printed}`;
  }
  const printed = `${head} — ✗ — your code printed: ${printedSummary(obs.stdout)}`;
  return obs.observed ? `${printed}; ${observedText(c, obs)}` : printed;
}

/** The verdict of a multi-case Check over its item's cases: "7/10 cases passed (70%)." */
export function casesVerdictText(passed: number, total: number): string {
  if (total === 0) return 'Nothing was checked.';
  const percent = Math.round((100 * passed) / total);
  return `${passed}/${total} cases passed (${percent}%).`;
}

/** D2: the message for a student's code that sets a given itself (no score is recorded). */
export function redefinesMessage(names: string[]): string {
  const list = names.map((n) => `\`${n}\``);
  const what = list.length === 1 ? list[0]! : `${list.slice(0, -1).join(', ')} and ${list[list.length - 1]!}`;
  const that = names.length === 1 ? 'that line' : 'those lines';
  return `Your code sets ${what} itself; remove ${that} so each case can supply ${names.length === 1 ? 'it' : 'them'}.`;
}
