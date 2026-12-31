/**
 * The check island on practice pages (plan 104 Phase B). Per item (`section.practice-item`, its
 * contract in the page's data attributes):
 *
 * - code items get the CodeMirror editor (src/scripts/editor.ts), Run, Check and Stop;
 * - typed items (`answer`, `predict`) get an answer box compared by salted hash on the device;
 * - Check fetches the item's check projection (`data-check-href`) and, for fixtures, each case's
 *   files, lazily; the sample case runs first and is the only one whose input and expected output
 *   are shown; hidden cases report pass/fail only; asserts report per assert, never their source;
 * - every Check writes a D11 `exercise` / `checkpoint` / `project` event with `detail.cases`, and
 *   the code or typed answer goes only to the on-device attempt store;
 * - an odd unit exercise or aio Set A item (`data-answer-href`) shows its answer only after a
 *   genuine attempt; a self-check with `data-unlock="checklist"` (a read-only aio item, which has no
 *   Run) unlocks on its checklist alone;
 * - a read-only item's scratch editor (`textarea[data-scratch]`) is kept on this device
 *   (localStorage `py4kids-scratch:<item key>`), never run or sent anywhere;
 * - plan 106: a Check or typed answer dispatches `py4kids:check-start` when it starts and the
 *   terminal `py4kids:check` (with `saved`) from every way it ends (src/lib/dom-events.ts); when its
 *   event could not be written, the result area says so;
 * - plan cases-001 (design 015 D2-D3): an item with test cases (`cases`) runs the student's code
 *   once per case, each in a fresh worker, with that case's Given block (or input lines, or
 *   expression) in place of the locked Given panel; a case passes when its status is ok and its
 *   observation, normalised with the item's format and framed, hashes to the case's hash. One row
 *   per case ("Case 3: score = 72 — ✓"), the verdict as passed/N (N >= 10, its own count) and a percentage. A student's
 *   code that sets a given itself gets D2's message and no event; a stopped Check records the
 *   cases it ran (fewer than all of them: never scored). Run sends the Given panel's text as its prelude.
 * - plan cases-001 D.1: every Check and typed answer records the item's check revision on its
 *   event (the projection's `revision`), so progress derives bests per revision.
 * - plan variants-001 (design 017): a case exercise or Try-it (`[data-variant-next]`) can work its
 *   other cases one at a time. "Try other values" moves 1 -> 2 -> ... -> N -> 1, showing case n's
 *   values in full; on a variant, Run and "Check these values" send Check's own request for case n
 *   (Run shows the reply, unjudged; the check shows the case's row). Variant work is practice
 *   only: it never calls `checkStarted`, `checkEnded`, `addAttempt` or `recordCheck`; a passing
 *   "Check these values" only adds to the on-device feedback line (src/lib/variants.ts). Full
 *   Check from a variant first returns to the example, then runs every case as before.
 * - plan sav-001 (design 018): a short answer with generated variants (`data-variants-href`) has the
 *   same controls in its answer form. A switch replaces the whole statement; the form's one submit
 *   handler sends a variant's answer to `onAnswerVariant`, which is practice only in the same way,
 *   and variant 1's to `onAnswer`.
 * - plan aio-006 (design 019 D3, D5, D9): an aio item with test cases (`program-cases`) is checked by one
 *   `run` with all its input sets (`program-item.ts`), a row per answer; a changed input line is not
 *   scored, a banned tool scores zero. Its variants step over the sets. It is passed only with its
 *   checklist and its required answers too (`data-completion`): the line under the checklist says
 *   what is open, from the function that the pager and the unit status read (`mastery-score.ts`).
 */

import { answerHash } from '../lib/normalise';
import {
  answerUnlocked,
  canCheck,
  casePasses,
  caseRequest,
  caseRowText,
  casesOutcome,
  casesVerdictText,
  NO_ATTEMPT,
  outcomeOf,
  redefinesMessage,
  runSettings,
  verdictText,
  type AttemptHistory,
  type CasesCheck,
  type CheckKind,
  type ClientAnswer,
  type ClientCheck,
  type ClientFormat,
  type ClientTestCase,
  type EventKind,
  type FixturesCheck,
  type Outcome,
} from '../lib/check-model';
import { CHECK_EVENT, CHECK_START_EVENT, CHECKLIST_EVENT, checklistOf, notify, PROGRESS_IMPORTED_EVENT, type CheckEventDetail, type CheckStartDetail } from '../lib/dom-events';
import { itemProgress, scoredItem, scoringOf } from '../lib/mastery-score';
import { completionText, programOutcome, setCount, setValues, givenWords, TICKS_COUNT, type ClientSet, type ProgramCheck, type SetValues } from '../lib/program-check';
import { recordCheck, sharedProgress, type Attempt, type ProgressStore } from '../lib/progress';
import { earlierScratch } from '../lib/replay';
import type { ResultReply, RunCase, RunFile, RunnerClient } from '../lib/runner-client';
import {
  answerVariantsRevision,
  nextCase,
  panelText,
  recordVariantPass,
  runLabel,
  runReplyView,
  valuesLabel,
  variantKey,
  recordSetsTried,
  setsSummary,
  variantPasses,
  variantSummary,
  type AnswerVariant,
  type CaseForm,
  type RunReplyView,
  type VariantsFile,
  type VariantUnit,
} from '../lib/variants';
import { checkSets, practised, runSet, type ProgramRun, type Start } from './program-item';
import { mountEditor, tabInserts, textareaEditor, type CodeEditor } from './editor';
import {
  drawing,
  el,
  fetchJson,
  fetchRunFiles,
  fetchText,
  freshSession,
  isUnavailable,
  MissingFileError,
  restartNote,
  runner,
  runnerBooted,
  runOutput,
  startingPanel,
  textBlock,
  unavailable,
  workingPanel,
} from './run-support';

type Case = { n: number; pass: boolean };

interface ItemContext {
  section: HTMLElement;
  key: string;
  label: string;
  kind: CheckKind;
  checkHref: string;
  answerHref: string | null;
  unlock: 'checklist' | undefined;
  eventKind: EventKind;
  result: HTMLElement;
  editor: CodeEditor | null;
  /** The locked Given panel's text (case 1's values; plan cases-001), sent as Run's prelude. */
  givenBlock: string | null;
  /** The item's check revision on this page (`data-revision`). */
  revision: string | undefined;
  history: AttemptHistory;
  revealed: boolean;
  busy: boolean;
  /** The run the Stop button interrupts. */
  current: { client: RunnerClient; id: string } | null;
  stopped: boolean;
  /** While the page's first Python loads its packages: ends the wait (Stop need not sit it out). */
  stopWaiting: (() => void) | null;
  /** Design 017: the case whose values are in use (1, the worked example, unless a variant is shown). */
  selected: number;
  /** The variant controls (a case exercise or Try-it), else null. */
  variants: VariantControls | null;
  /** A short answer's generated variants (design 018 D5), else null. */
  answerVariants: AnswerVariantControls | null;
}

/** The feedback line and what it counts, the same for both kinds of variant. */
interface FeedbackLine {
  feedback: HTMLElement;
  /** The page's book (`data-book` on `<body>`): the feedback line's store key. */
  book: string | undefined;
  /** The item's case or version count, the worked example included. */
  total: number;
  /** The revision its passes are stored under. */
  revision: string | undefined;
}

/** A short answer's variant controls and what a switch replaces (design 018 D5). */
interface AnswerVariantControls extends FeedbackLine {
  href: string;
  /** The version this page was built with: a file of any other is refused. */
  version: string;
  next: HTMLButtonElement;
  back: HTMLButtonElement;
  /** "Check these values": the form's submit button on a variant. */
  check: HTMLButtonElement;
  /** The item's own Check, the submit button on variant 1. */
  own: HTMLButtonElement;
  values: HTMLElement;
  field: HTMLTextAreaElement;
  statement: HTMLElement;
  /** Variant 1's own nodes, put back as they were. */
  original: Node[];
}

/**
 * A case item's variant controls and what they show (design 017 D2). `total` is `data-cases`, then
 * the projection's; `revision` is `data-revision`, then the projection's (`revisionOf`).
 */
interface VariantControls extends FeedbackLine {
  form: CaseForm | 'program';
  /** What a variant is one of: a case, or an aio item's input set. */
  unit: VariantUnit;
  next: HTMLButtonElement;
  back: HTMLButtonElement;
  check: HTMLButtonElement;
  run: HTMLButtonElement;
  /** Run's own label ("Run", "Run on the sample"), restored on case 1. */
  runText: string;
  values: HTMLElement;
  /** The Given panel's `<code>` (a given-values item). */
  given: HTMLElement | null;
  /** An aio item's Given panel, closed over the problem's own values: its box and its words. */
  givenBox: HTMLDetailsElement | null;
  givenWords: HTMLElement | null;
  givenText: string;
  /** The Given code stands open over the example too (a Try-it). */
  givenOpen: boolean;
  /** The Input or Called-with panel and its `<code>` (a stdin or expression item). */
  panel: HTMLElement | null;
  panelCode: HTMLElement | null;
}

const contentHash = document.body.dataset.contentHash ?? '';
const storeReady = sharedProgress();

function warn(error: unknown): void {
  console.warn('py4kids checks:', error);
}

/** Runs a store write; false (after logging) when it failed, so a caller can say so (plan 106). */
async function withStore(action: (store: ProgressStore) => Promise<unknown>): Promise<boolean> {
  try {
    await action(await storeReady);
    return true;
  } catch (error) {
    warn(error);
    return false;
  }
}

const NOT_SAVED = 'Your result could not be saved on this device, so it will not count toward your progress.';

/** The result area's note when a check's event could not be written. */
function notSaved(ctx: ItemContext): void {
  ctx.result.append(el('p', 'not-saved', NOT_SAVED));
}

const REVISION = /^sha256:[0-9a-f]{64}$/;

/**
 * The check revision an attempt records (plan cases-001 D.1): the projection's, else the page's
 * `data-revision` (both computed at build time from the bundle's check data); none when neither
 * is a revision, so the event is history only rather than invalid.
 */
function revisionOf(ctx: ItemContext, check: { revision?: unknown }): string | undefined {
  const candidates = [check.revision, ctx.revision];
  return candidates.find((r): r is string => typeof r === 'string' && REVISION.test(r));
}

function checkStarted(ctx: ItemContext): void {
  notify<CheckStartDetail>(CHECK_START_EVENT, { key: ctx.key });
}

function checkEnded(ctx: ItemContext, end: Omit<CheckEventDetail, 'key'>): void {
  notify<CheckEventDetail>(CHECK_EVENT, { key: ctx.key, ...end });
}

// ---------------------------------------------------------------------------------------------
// Answer gating

function historyOf(attempts: Attempt[], checklistDone: boolean): AttemptHistory {
  return {
    checks: attempts.filter((a) => a.kind === 'check').length,
    answers: attempts.filter((a) => a.kind === 'answer').length,
    runs: attempts.filter((a) => a.kind === 'run').length,
    checklistDone,
  };
}

async function maybeReveal(ctx: ItemContext): Promise<void> {
  if (ctx.revealed || !ctx.answerHref) return;
  if (!answerUnlocked({ gated: true, kind: ctx.kind, unlock: ctx.unlock }, ctx.history)) return;
  ctx.revealed = true;
  const slot = ctx.section.querySelector<HTMLElement>('[data-answer-slot]');
  if (!slot) return;
  try {
    const answer = await fetchJson<ClientAnswer>(ctx.answerHref);
    if (answer.key !== ctx.key) throw new Error(`answer for ${answer.key}, not ${ctx.key}`);
    const heading = el('h3', 'answer-heading', 'Answer');
    const body = el('div', 'answer-body');
    // Built at build time by the site's own Markdown pipeline (no inline style or script).
    body.innerHTML = answer.html;
    for (const drawing of answer.figures) {
      const figure = el('figure', 'turtle');
      // The SVG is built at build time by turtleSvg (escaped attributes, no script).
      figure.innerHTML = drawing.svg;
      figure.append(el('figcaption', 'turtle-caption', drawing.caption));
      body.append(figure);
    }
    slot.replaceChildren(heading, body);
    // Design 018 D5: a reveal that lands on a short answer's variant waits for variant 1.
    slot.hidden = ctx.answerVariants !== null && ctx.selected !== 1;
  } catch (error) {
    ctx.revealed = false;
    warn(error);
  }
}

async function addAttempt(ctx: ItemContext, attempt: Omit<Attempt, 'attempt_id' | 'book' | 'timestamp' | 'item_key'>): Promise<void> {
  if (attempt.kind === 'check') ctx.history.checks++;
  else if (attempt.kind === 'answer') ctx.history.answers++;
  else ctx.history.runs++;
  await withStore((store) => store.addAttempt({ ...attempt, item_key: ctx.key }));
  await maybeReveal(ctx);
}

// ---------------------------------------------------------------------------------------------
// Busy state, Stop

function setBusy(ctx: ItemContext, busy: boolean): void {
  ctx.busy = busy;
  for (const button of ctx.section.querySelectorAll<HTMLButtonElement>(
    '[data-run-item], [data-check-item], [data-variant-next], [data-variant-back], [data-variant-check], form[data-answer-form] button',
  )) {
    button.disabled = busy;
  }
  const stop = ctx.section.querySelector<HTMLButtonElement>('[data-stop]');
  if (stop) {
    stop.hidden = !busy || ctx.kind === 'answer' || ctx.kind === 'predict';
    stop.disabled = false;
  }
  if (busy) ctx.stopped = false;
  else ctx.current = null;
}

function status(ctx: ItemContext, text: string): HTMLElement {
  const p = el('p', 'check-status', text);
  ctx.result.replaceChildren(p);
  return p;
}

async function startRun(
  ctx: ItemContext,
  client: RunnerClient,
  options: Parameters<RunnerClient['run']>[0],
): Promise<ResultReply> {
  const { id, result } = client.run(options);
  ctx.current = { client, id };
  try {
    return await result;
  } finally {
    ctx.current = null;
  }
}

function startingText(): string {
  return runnerBooted() ? 'Checking…' : 'Starting Python (the first run takes a few seconds)…';
}

function verdictLine(outcome: Outcome, passed: number, total: number): HTMLElement {
  const text =
    outcome === 'pass'
      ? total === 1
        ? 'Passed.'
        : `Passed: all ${total} checks.`
      : outcome === 'error'
        ? 'Nothing was checked.'
        : `Not yet: ${passed} of ${total} ${total === 1 ? 'check' : 'checks'} passed.`;
  return el('p', `verdict verdict-${outcome}`, text);
}

/** One verdict per row: "Test 2: failed (assertion failed)". */
function resultList(rows: { name: string; pass: boolean; detail: string }[]): HTMLElement {
  const list = el('ul', 'case-list');
  for (const row of rows) {
    const li = el('li', row.pass ? 'case case-pass' : 'case case-fail');
    li.textContent = `${row.name}: ${verdictText(row.pass, row.detail)}`;
    list.append(li);
  }
  return list;
}

/** A runner verdict's name, for a student. */
const displayName = (name: string) => name.replace(/^assert (\d+)$/, 'Test $1').replace(/^turtle: /, 'Turtle: ');

/** Why a run that did not finish normally produced no gradable output. */
const stoppedDetail = (status: string) => (status === 'timeout' ? 'the program ran out of time' : 'the program stopped with an error');

// ---------------------------------------------------------------------------------------------
// Check kinds

async function checkFixtures(ctx: ItemContext, check: FixturesCheck, client: RunnerClient, code: string): Promise<Case[]> {
  const files = await fetchRunFiles(check.files);
  const progress = el('p', 'check-status', '');
  const list = el('ol', 'case-list');
  const rows = new Map<number, HTMLElement>();
  let hiddenIndex = 0;
  const names = new Map<number, string>();
  for (const c of check.cases) {
    const name = c.sample ? `Sample case ${c.n}` : `Hidden case ${++hiddenIndex}`;
    names.set(c.n, name);
    const li = el('li', 'case case-waiting', `${name}: ${c.skipped ? 'skipped' : 'waiting'}`);
    if (c.skipped) {
      li.className = 'case case-skipped';
      li.textContent = `${name}: skipped (too slow to check in the browser; it is not counted)`;
    }
    li.dataset.case = String(c.n);
    rows.set(c.n, li);
    list.append(li);
  }
  ctx.result.replaceChildren(progress, list);
  const cases: Case[] = [];
  let index = 0;
  const runnable = check.cases.filter((c) => !c.skipped).length;
  for (const c of check.cases) {
    if (c.skipped) continue;
    const li = rows.get(c.n)!;
    const name = names.get(c.n)!;
    if (ctx.stopped) {
      li.className = 'case case-stopped';
      li.textContent = `${name}: not run (stopped)`;
      continue;
    }
    index++;
    progress.textContent = `Running case ${index} of ${runnable}${runnerBooted() ? '' : ' (starting Python)'}…`;
    li.className = 'case case-running';
    li.textContent = `${name}: running…`;
    const [input, expected] = await Promise.all([fetchText(c.input), fetchText(c.expected)]);
    const result = await startRun(ctx, client, {
      session: freshSession(),
      code,
      stdin: input,
      files,
      check: { kind: 'fixture', expected, match: check.match, turtle: check.turtle },
      budget_ms: check.budget_ms,
    });
    if (result.status === 'interrupted') {
      ctx.stopped = true;
      li.className = 'case case-stopped';
      li.textContent = `${name}: stopped`;
      continue;
    }
    const pass = result.results.length > 0 && result.results.every((r) => r.pass);
    const failed = result.results.find((r) => !r.pass);
    li.className = pass ? 'case case-pass' : 'case case-fail';
    li.textContent = `${name}: ${verdictText(pass, failed?.detail ?? '')}`;
    cases.push({ n: c.n, pass });
    if (c.sample) {
      // The sample's input and expected output are public (the statement shows them too).
      const reveal = el('div', 'sample-reveal');
      reveal.append(textBlock('Sample input', input, 'io-input'), textBlock('Expected output', expected, 'io-expected'));
      reveal.append(textBlock('Your output', result.stdout === '' ? '(nothing)' : result.stdout, 'io-output'));
      if (result.stderr !== '') reveal.append(textBlock('Error', result.stderr, 'io-error'));
      const svg = drawing(result.segments, `Your drawing for ${ctx.label}`);
      if (svg) reveal.append(svg);
      li.append(reveal);
    }
    const note = restartNote(result);
    if (note) li.append(el('span', 'run-note', ` ${note}`));
  }
  const skipped = check.cases.length - runnable;
  const stoppedCount = runnable - cases.length;
  const parts = [`${cases.filter((c) => c.pass).length} of ${cases.length} cases passed`];
  if (skipped > 0) parts.push(`${skipped} skipped`);
  if (stoppedCount > 0) parts.push(`${stoppedCount} not run (stopped)`);
  progress.textContent = `${parts.join(', ')}.`;
  ctx.result.prepend(verdictLine(outcomeOf(cases), cases.filter((c) => c.pass).length, cases.length));
  return cases;
}

/** What one case's run needs besides the case and the files: the runner, the code and the budget. */
interface CaseJob {
  client: RunnerClient;
  code: string;
  budget_ms: number;
}

/**
 * One case's run: its reply, or how it was cancelled: before dispatch (Stop while preparing: no
 * Python ran) or interrupted while running (with the runner's reply). Each caller says it its way.
 */
type CaseRun =
  | { kind: 'reply'; reply: ResultReply }
  | { kind: 'cancelled' }
  | { kind: 'interrupted'; reply: ResultReply };

/**
 * Runs one test case (design 015 D3), as Check, a variant Run and "Check these values" all do:
 * Check's own `kind: 'case'` request, in a fresh session, with the item's files (prepared once per
 * action by the caller). Cancellation is checked immediately before dispatch.
 */
async function runOneCase(ctx: ItemContext, c: ClientTestCase, files: RunFile[], job: CaseJob): Promise<CaseRun> {
  if (ctx.stopped) return { kind: 'cancelled' };
  // Each case is its own request in a fresh worker (isolation, design 015 D3).
  const reply = await startRun(ctx, job.client, {
    session: freshSession(),
    code: job.code,
    files,
    check: { kind: 'case' },
    case: caseRequest(c),
    budget_ms: job.budget_ms,
  });
  return reply.status === 'interrupted' ? { kind: 'interrupted', reply } : { kind: 'reply', reply };
}

/** What a multi-case Check produced: the case results, or the givens the code sets itself. */
interface CasesOutcome {
  cases: Case[];
  /** D2: the student's code sets these givens itself; nothing was scored. */
  redefined: string[] | null;
}

async function checkCases(ctx: ItemContext, check: CasesCheck, client: RunnerClient, code: string): Promise<CasesOutcome> {
  const files = await fetchRunFiles(check.files);
  const progress = el('p', 'check-status', '');
  const list = el('ol', 'case-list');
  const rows = new Map<number, HTMLElement>();
  for (const c of check.cases) {
    const li = el('li', 'case case-waiting', `Case ${c.n}: waiting`);
    li.dataset.case = String(c.n);
    rows.set(c.n, li);
    list.append(li);
  }
  ctx.result.replaceChildren(progress, list);
  const cases: Case[] = [];
  const extras: HTMLElement[] = [];
  let ownOutput: string | null = null;
  let drawn = false;
  let index = 0;
  for (const c of check.cases) {
    const li = rows.get(c.n)!;
    if (ctx.stopped) {
      li.className = 'case case-stopped';
      li.textContent = `Case ${c.n}: not run (stopped)`;
      continue;
    }
    index++;
    progress.textContent = `Running case ${index} of ${check.cases.length}${runnerBooted() ? '' : ' (starting Python)'}…`;
    li.className = 'case case-running';
    li.textContent = `Case ${c.n}: running…`;
    const run = await runOneCase(ctx, c, files, { client, code, budget_ms: check.budget_ms });
    // Unreachable today (ctx.stopped is checked synchronously just above, and nothing awaits in
    // between); kept because runOneCase's contract can return it.
    if (run.kind === 'cancelled') {
      li.className = 'case case-stopped';
      li.textContent = `Case ${c.n}: not run (stopped)`;
      continue;
    }
    const result = run.reply;
    if (result.redefines !== undefined && result.redefines.length > 0) {
      // D2: every case would see the student's own value, so nothing is scored.
      ctx.result.replaceChildren(el('p', 'verdict verdict-error', redefinesMessage(result.redefines)));
      return { cases: [], redefined: result.redefines };
    }
    if (run.kind === 'interrupted') {
      ctx.stopped = true;
      li.className = 'case case-stopped';
      li.textContent = `Case ${c.n}: stopped`;
      continue;
    }
    // An error or a timeout fails this case only; the next case still runs.
    const pass = await casePasses(check.key, check.format, c, result);
    li.className = pass ? 'case case-pass' : 'case case-fail';
    li.textContent = caseRowText(c, pass, result);
    if (!pass && result.status !== 'ok' && result.stderr !== '') {
      const details = el('details', 'case-error');
      details.append(el('summary', undefined, result.status === 'timeout' ? 'What happened' : 'Show the error'));
      details.append(textBlock(result.status === 'timeout' ? 'Stopped' : 'Error', result.stderr, 'io-error'));
      li.append(details);
    }
    const note = restartNote(result);
    if (note) li.append(el('span', 'run-note', ` ${note}`));
    if (ownOutput === null && result.student_stdout !== undefined && result.student_stdout !== '') ownOutput = result.student_stdout;
    if (!drawn) {
      const svg = drawing(result.segments, `Your drawing for ${ctx.label}, case ${c.n}`);
      if (svg) {
        extras.push(svg);
        drawn = true;
      }
    }
    cases.push({ n: c.n, pass });
  }
  const passed = cases.filter((x) => x.pass).length;
  const notRun = check.cases.length - cases.length;
  progress.textContent =
    notRun > 0
      ? `${notRun} not run (stopped). A stopped Check does not count toward your score.`
      : `All ${check.cases.length} cases ran.`;
  // An expression case's own top-level output (sample calls, a required print): shown, never hashed.
  if (ownOutput !== null) extras.unshift(textBlock('Your own output', ownOutput, 'io-output'));
  ctx.result.append(...extras);
  ctx.result.prepend(el('p', `verdict verdict-${casesOutcome(cases, check.cases.length)}`, casesVerdictText(passed, check.cases.length)));
  return { cases, redefined: null };
}

async function checkProgram(ctx: ItemContext, check: ClientCheck, client: RunnerClient, code: string): Promise<Case[]> {
  if (check.kind !== 'asserts' && check.kind !== 'expected-output') return [];
  const files = await fetchRunFiles(check.files);
  const result = await startRun(ctx, client, {
    session: freshSession(),
    code,
    files,
    check:
      check.kind === 'asserts'
        ? { kind: 'asserts', asserts: check.asserts, turtle: check.turtle }
        : { kind: 'output', turtle: check.turtle },
    budget_ms: check.budget_ms,
  });
  if (result.status === 'interrupted') {
    ctx.result.replaceChildren(el('p', 'verdict verdict-error', 'Stopped before the check finished.'));
    return [];
  }
  const rows: { name: string; pass: boolean; detail: string }[] = [];
  if (check.kind === 'expected-output') {
    const typed = await answerHash(check.key, result.stdout, check.format);
    const pass = result.status === 'ok' && typed === check.hash;
    rows.push({ name: 'Output', pass, detail: result.status === 'ok' ? 'does not match the expected output' : stoppedDetail(result.status) });
  }
  for (const r of result.results) rows.push({ name: displayName(r.name), pass: r.pass, detail: r.detail });
  // [sol] plan 104 content review: a program that stops with an error never passes, even when
  // the asserts (still run, for feedback) pass on what it defined before the error.
  if (check.kind === 'asserts' && result.status !== 'ok') {
    const ran = result.results.some((r) => r.name.startsWith('assert '));
    const detail = result.status === 'timeout'
      ? `it ran out of time${ran ? '' : ' before the tests could run'}`
      : ran ? 'it stopped with an error (see the error below); fix it so the whole program runs' : 'it stopped with an error before the tests could run';
    rows.unshift({ name: 'Your code', pass: false, detail });
  }
  const cases = rows.map((row, i) => ({ n: i + 1, pass: row.pass }));
  const passed = cases.filter((c) => c.pass).length;
  const parts: HTMLElement[] = [verdictLine(outcomeOf(cases), passed, cases.length), resultList(rows)];
  parts.push(...runOutput(result, { drawingLabel: `Your drawing for ${ctx.label}` }));
  ctx.result.replaceChildren(...parts);
  return cases;
}

/** The item's check file is of a later release than this page, and of a kind it does not know. */
const NEWER_CHECK = "This problem has been updated. To check it, accept the site's update, or close every tab of this site and open it again.";

/**
 * The item's check and a booted Python. On a page with packages the first one takes ten seconds and
 * more: what is loading is shown, and Stop ends the wait (null) while Python goes on loading.
 */
async function ready(ctx: ItemContext): Promise<[ClientCheck, RunnerClient] | null> {
  const loaded = startingPanel(ctx.result);
  const starting = Promise.all([fetchJson<ClientCheck>(ctx.checkHref), runner()]);
  if (!loaded) return starting;
  try {
    const started = await Promise.race([starting, new Promise<null>((resolve) => (ctx.stopWaiting = () => resolve(null)))]);
    if (started === null) {
      starting.catch(warn);
      status(ctx, 'Stopped. Python is still loading in the background, so the next Run starts sooner.');
    }
    return started;
  } finally {
    loaded();
    ctx.stopWaiting = null;
  }
}

/** Runs an aio item's `sets`, or null when it was stopped before Python was asked. */
async function checkProgramSets(ctx: ItemContext, check: ProgramCheck, sets: readonly ClientSet[], client: RunnerClient, code: string): Promise<ProgramRun | null> {
  const files = await fetchRunFiles(check.files);
  if (ctx.stopped) return null;
  const start: Start = (options) => startRun(ctx, client, options);
  return checkSets(ctx.result, check, sets, code, files, start, () => ctx.stopped);
}

/** An aio item's full Check: its cases, and its result with the required answers that are not scored. */
async function checkItemProgram(ctx: ItemContext, check: ProgramCheck, client: RunnerClient, code: string): Promise<{ cases: Case[]; outcome: Outcome; scored: boolean; answers: boolean[] }> {
  const run = await checkProgramSets(ctx, check, check.sets, client, code);
  if (run === null) {
    status(ctx, 'Stopped.');
    return { cases: [], outcome: 'error', scored: false, answers: [] };
  }
  if (run.end === 'not-scored') return { cases: [], outcome: 'error', scored: false, answers: [] };
  const total = check.cases.length;
  const outcome = programOutcome(run.cases, total, run.presence, (check.presence ?? []).length);
  if (run.cases.length > 0) {
    const passed = run.cases.filter((c) => c.pass).length;
    const open = passed === total && outcome !== 'pass' ? ' An answer that is needed but not scored is missing.' : '';
    const score = el('p', `verdict verdict-${outcome}`, casesVerdictText(passed, total) + open);
    ctx.result.prepend(score);
    if (ctx.section.querySelector('[data-also-check]')) score.after(el('p', 'ticks-count', TICKS_COUNT));
  }
  // A program that ended before they were looked at has none of them.
  const answers = (check.presence ?? []).map((_, i) => run.presence[i]?.status === 'value');
  return { cases: run.cases, outcome, scored: true, answers };
}

/** Under the checklist: what the item still needs to be passed (only a `data-completion` item has the line). */
async function showCompletion(ctx: ItemContext): Promise<void> {
  const line = ctx.section.querySelector<HTMLElement>('[data-completion-status]');
  if (!line) return;
  try {
    const item = scoredItem({ ...ctx.section.dataset, scoring: scoringOf(ctx.kind) });
    const progress = itemProgress(await (await storeReady).events(ctx.key), item);
    const text = completionText(progress, item.checklist ?? 0);
    // The line under a Check's score is about ticks that are still open.
    const ticks = ctx.result.querySelector<HTMLElement>('.ticks-count');
    if (ticks) ticks.hidden = progress.open?.checklist === false;
    if (line.textContent !== text) line.textContent = text;
  } catch (error) {
    warn(error);
  }
}

async function onCheck(ctx: ItemContext): Promise<void> {
  if (ctx.busy || !ctx.editor) return;
  // Design 017 D2: a full Check from a variant first returns to the example, then runs as before.
  if (ctx.selected !== 1) selectCase(ctx, 1, null);
  setBusy(ctx, true);
  checkStarted(ctx);
  let end: Omit<CheckEventDetail, 'key'> = { result: 'error', saved: true };
  const started = performance.now();
  const code = ctx.editor.getValue();
  status(ctx, startingText());
  try {
    const got = await ready(ctx);
    if (got === null) {
      end = { result: 'stopped', saved: true };
      return;
    }
    const [check, client] = got;
    if (check.key !== ctx.key) throw new Error(`check for ${check.key}, not ${ctx.key}`);
    if (!canCheck(check)) return void status(ctx, NEWER_CHECK);
    status(ctx, 'Checking…');
    let cases: Case[];
    let programmed: Outcome | null = null;
    let answers: boolean[] = [];
    if (check.kind === 'program-cases') {
      const ran = await checkItemProgram(ctx, check, client, code);
      if (!ran.scored) {
        // A changed input line, or a Stop before anything ran: no event, no attempt.
        end = { result: ctx.stopped ? 'stopped' : 'error', saved: true };
        return;
      }
      cases = ran.cases;
      programmed = ran.outcome;
      answers = ran.answers;
    } else if (check.kind === 'cases') {
      const ran = await checkCases(ctx, check, client, code);
      if (ran.redefined !== null) {
        // D2: reported, not scored: no event, no attempt.
        end = { result: 'error', saved: true };
        return;
      }
      cases = ran.cases;
    } else {
      cases = check.kind === 'fixtures' ? await checkFixtures(ctx, check, client, code) : await checkProgram(ctx, check, client, code);
    }
    if (cases.length === 0 && ctx.stopped) {
      end = { result: 'stopped', saved: true };
      return;
    }
    // A multi-case Check's outcome is over all its cases: a stopped one (fewer results than its
    // cases, check-model.ts) is recorded with the cases it ran, and progress never scores it.
    const outcome = programmed !== null ? programmed : check.kind === 'cases' ? casesOutcome(cases, check.cases.length) : outcomeOf(cases);
    // Plan cases-001 D.1: the event records the item's check revision (from the projection it was
    // checked against), so bests are derived per revision; the multi-case and single Checks both.
    const saved = await withStore((store) =>
      recordCheck(store, {
        item_key: ctx.key,
        kind: ctx.eventKind,
        result: outcome,
        cases,
        answers,
        duration_ms: performance.now() - started,
        content_hash: contentHash,
        revision: revisionOf(ctx, check),
      }),
    );
    if (!saved) notSaved(ctx);
    end = { result: ctx.stopped ? 'stopped' : outcome, saved };
    await addAttempt(ctx, { kind: 'check', code, result: outcome });
  } catch (error) {
    if (isUnavailable(error)) unavailable(ctx.result, error);
    else {
      warn(error);
      status(ctx, 'Something went wrong while checking. Try again, or reload the page.');
    }
  } finally {
    setBusy(ctx, false);
    checkEnded(ctx, end);
    void showCompletion(ctx);
    // The pressed button was disabled while busy: keyboard focus goes back to it.
    if (ctx.section.dataset.completion !== undefined) refocus(ctx.section.querySelector<HTMLButtonElement>('[data-check-item]')!);
  }
}

/**
 * Run's case-1 prelude (plan cases-001): the locked Given panel's text, or a stdin item's first
 * case's input lines. Run semantics are kept (the output check, in a fresh worker).
 */
function runPrelude(ctx: ItemContext, check: ClientCheck): { case?: RunCase } {
  if (ctx.givenBlock !== null) return { case: { given_block: ctx.givenBlock } };
  const first = check.kind === 'cases' ? check.cases[0] : undefined;
  if (first?.stdin !== undefined) return { case: { stdin_lines: [...first.stdin] } };
  return {};
}

async function onRun(ctx: ItemContext): Promise<void> {
  if (ctx.busy || !ctx.editor) return;
  if (ctx.selected !== 1) return onVariantRun(ctx, ctx.selected);
  setBusy(ctx, true);
  const code = ctx.editor.getValue();
  let working = () => {};
  status(ctx, runnerBooted() ? 'Running…' : 'Starting Python (the first run takes a few seconds)…');
  try {
    const started = await ready(ctx);
    if (started === null) return;
    const [check, client] = started;
    working = workingPanel(ctx.result, 'Running…');
    const settings = runSettings(check);
    const files = await fetchRunFiles(settings.files);
    // A judged program reads the sample input.
    const sample = check.kind === 'fixtures' ? check.cases.find((c) => c.sample) : undefined;
    const stdin = sample ? await fetchText(sample.input) : '';
    // Stop, pressed while the files were on their way.
    if (ctx.stopped) return void status(ctx, 'Stopped.');
    const result = await startRun(ctx, client, {
      session: freshSession(),
      code,
      stdin,
      check: { kind: 'output', turtle: false },
      ...settings,
      files,
      ...runPrelude(ctx, check),
    });
    const parts = runOutput(result, { drawingLabel: `Your drawing for ${ctx.label}` });
    // A fixtures item's sample, or a stdin-cases item's case 1 (its sample; `data-sample-run`).
    const ranSample = sample !== undefined || (check.kind === 'cases' && ctx.section.dataset.sampleRun !== undefined && check.cases[0]?.stdin !== undefined);
    if (ranSample) parts.unshift(el('p', 'run-note', 'Ran on the sample input.'));
    ctx.result.replaceChildren(...parts);
    await addAttempt(ctx, { kind: 'run', code, result: result.status === 'ok' ? 'done' : 'error' });
  } catch (error) {
    if (isUnavailable(error)) unavailable(ctx.result, error);
    else {
      warn(error);
      status(ctx, 'Something went wrong while running. Try again, or reload the page.');
    }
  } finally {
    working();
    setBusy(ctx, false);
  }
}

// ---------------------------------------------------------------------------------------------
// Variants (plan variants-001, design 017): practice only, so nothing here calls `checkStarted`,
// `checkEnded`, `addAttempt` or `recordCheck`.

/** The item's check (fetched once per page); the feedback line takes its revision and count. */
async function loadVariants(ctx: ItemContext): Promise<CasesCheck | ProgramCheck> {
  const check = await fetchJson<ClientCheck>(ctx.checkHref);
  if (check.key !== ctx.key || (check.kind !== 'cases' && check.kind !== 'program-cases')) throw new Error(`no cases for ${ctx.key}`);
  const v = ctx.variants;
  if (v) {
    v.total = check.kind === 'program-cases' ? setCount(check.sets) : check.cases.length;
    v.revision = revisionOf(ctx, check);
    showFeedback(ctx);
  }
  return check;
}

async function loadCases(ctx: ItemContext): Promise<CasesCheck> {
  const check = await loadVariants(ctx);
  if (check.kind !== 'cases') throw new Error(`no cases for ${ctx.key}`);
  return check;
}

function setOf(check: ProgramCheck, n: number): ClientSet {
  const one = check.sets.find((s) => s.set === n);
  if (!one) throw new Error(`no set ${n} for ${check.key}`);
  return one;
}

function caseOf(check: CasesCheck, n: number): ClientTestCase {
  const c = check.cases.find((x) => x.n === n);
  if (!c) throw new Error(`no case ${n} for ${check.key}`);
  return c;
}

/**
 * The feedback line, "passed 3 of 9 variants", from this device's store; hidden without a
 * revision, and while fewer than 2 cases are known (no variants to count, e.g. `data-cases` missing).
 * An aio item has its own words, and none before "Check these values" was used.
 */
function showFeedback(ctx: ItemContext, v: FeedbackLine | null = ctx.variants): void {
  if (!v) return;
  const passed = v.book === undefined || v.total < 2 ? null : variantPasses(v.book, ctx.key, v.revision);
  let text = passed === null ? null : variantSummary(passed, v.total);
  if (v === ctx.variants && ctx.variants.form === 'program') text = v.book === undefined ? null : setsSummary(v.book, ctx.key, v.revision, v.total);
  v.feedback.hidden = text === null;
  v.feedback.textContent = text ?? '';
}

/**
 * Shows case `n`'s values (the one renderer for "Try other values", "Back to the example", the
 * wrap from N to 1 and full Check). Case 1 restores the server-rendered Given block and Run label
 * exactly and hides the variant panel and actions; case n >= 2 (from `check`) shows its values in
 * full; so does an aio item's input set (plan aio-006), in the Given code where they stand there and
 * else in the panel below it. Every switch clears the result region; the editor is never touched.
 */
function selectCase(ctx: ItemContext, n: number, check: CasesCheck | ProgramCheck | null): void {
  const v = ctx.variants;
  if (!v || (n !== 1 && check === null)) return;
  const shown = n === 1 || check === null ? null : variantTexts(check, n, v.form);
  ctx.selected = n;
  ctx.result.replaceChildren();
  v.values.textContent = valuesLabel(n, v.total, v.unit);
  v.run.textContent = runLabel(n, v.runText, v.unit);
  v.check.hidden = shown === null;
  v.back.hidden = shown === null;
  if (v.given) v.given.replaceChildren(...(shown?.values ? markedLines(shown.values) : [shown?.given ?? ctx.givenBlock ?? '']));
  if (v.givenBox && v.givenWords) {
    const names = shown?.values?.names ?? [];
    v.givenBox.open = names.length > 0 || v.givenOpen;
    v.givenWords.textContent = names.length > 0 ? givenWords(names) : v.givenText;
  }
  if (v.panel && v.panelCode) {
    v.panel.hidden = !shown?.panel;
    v.panelCode.textContent = shown?.panel ?? '';
  }
}

/** The Given code of a set, with its changed lines marked. */
function markedLines({ given, changed }: SetValues): (Node | string)[] {
  return given.split('\n').flatMap((line, i, all) => {
    const end = i < all.length - 1 ? '\n' : '';
    return changed.includes(i) ? [el('mark', undefined, line), end] : [line + end];
  });
}

/** Variant `n`'s two panels: the Given block's text, and the other panel's (null: not shown). */
function variantTexts(check: CasesCheck | ProgramCheck, n: number, form: CaseForm | 'program'): { given: string | null; panel: string | null; values?: SetValues } {
  if (check.kind === 'program-cases') {
    const values = setValues(check.given, setOf(check, n));
    return { given: values.given, panel: values.more === '' ? null : values.more, values };
  }
  const c = caseOf(check, n);
  if (form === 'program') throw new Error(`no input sets for ${check.key}`);
  return form === 'given' ? { given: panelText(c, 'given'), panel: null } : { given: null, panel: panelText(c, form) };
}

/** "Try other values": the next case (fetching the projection the first time; Stop keeps the current one). */
async function onNextValues(ctx: ItemContext): Promise<void> {
  if (ctx.busy || !ctx.variants) return;
  setBusy(ctx, true);
  try {
    const check = await loadVariants(ctx);
    if (ctx.stopped) return;
    selectCase(ctx, nextCase(ctx.selected, ctx.variants.total), check);
  } catch (error) {
    warn(error);
    status(ctx, 'Something went wrong while loading the other values. Try again, or reload the page.');
  } finally {
    setBusy(ctx, false);
    refocus(ctx.variants.next);
  }
}

/**
 * After a variant action: focus goes back to the pressed button when it fell to the body (the
 * button was disabled while busy) and the button is still shown; otherwise focus is left alone.
 */
function refocus(button: HTMLButtonElement): void {
  const active = document.activeElement;
  if ((active === null || active === document.body) && !button.hidden && button.getClientRects().length > 0) button.focus();
}

/** "Back to the example": case 1 again (its button hides, so focus goes to "Try other values"). */
function onBackToExample(ctx: ItemContext): void {
  if (ctx.busy || !ctx.variants) return;
  selectCase(ctx, 1, null);
  ctx.variants.next.focus();
}

/**
 * A variant run or check that was stopped: "Case 4: stopped" (a check's as its row), with the
 * restart note when stopping it cost one.
 */
function caseStopped(ctx: ItemContext, n: number, options: { row: boolean; reply?: ResultReply }): void {
  const text = `${ctx.variants?.unit === 'set' ? 'Set' : 'Case'} ${n}: stopped`;
  const line = options.row ? el('li', 'case case-stopped', text) : el('p', 'variant-case-heading', text);
  if (options.row) line.dataset.case = String(n);
  const note = options.reply ? restartNote(options.reply) : null;
  if (note) line.append(el('span', 'run-note', ` ${note}`));
  if (!options.row) return ctx.result.replaceChildren(line);
  const list = el('ol', 'case-list');
  list.append(line);
  ctx.result.replaceChildren(list);
}

/** A variant Run's reply as DOM: the student's own output, the case heading, its blocks and notes. */
function replyParts(ctx: ItemContext, view: RunReplyView, n: number): HTMLElement[] {
  if (view.redefines !== null) return [el('p', 'verdict verdict-error', view.redefines)];
  const block = (b: RunReplyView['blocks'][number]) => textBlock(b.label, b.text, `io-${b.tone}`);
  const parts: HTMLElement[] = view.own.map(block);
  parts.push(el('p', 'variant-case-heading', view.heading), ...view.blocks.map(block));
  for (const note of view.notes) parts.push(el('p', 'run-note', note));
  const svg = drawing(view.segments, `Your drawing for ${ctx.label}, case ${n}`);
  if (svg) parts.push(svg);
  return parts;
}

/** Run on a variant (design 017 D3): Check's request for case n, its reply shown and never judged. */
async function onVariantRun(ctx: ItemContext, n: number): Promise<void> {
  const v = ctx.variants;
  if (!v || !ctx.editor) return;
  setBusy(ctx, true);
  const code = ctx.editor.getValue();
  status(ctx, runnerBooted() ? 'Running…' : 'Starting Python (the first run takes a few seconds)…');
  try {
    if (v.form === 'program') return await runVariantSet(ctx, n, code);
    const [check, client] = await Promise.all([loadCases(ctx), runner()]);
    const c = caseOf(check, n);
    status(ctx, 'Running…');
    const files = await fetchRunFiles(check.files);
    const run = await runOneCase(ctx, c, files, { client, code, budget_ms: check.budget_ms });
    if (run.kind === 'cancelled') return caseStopped(ctx, n, { row: false });
    // An interrupted run is shown too: "Case 4: stopped", with its error and restart note.
    ctx.result.replaceChildren(...replyParts(ctx, runReplyView(run.reply, c, v.form), n));
  } catch (error) {
    if (isUnavailable(error)) unavailable(ctx.result, error);
    else {
      warn(error);
      status(ctx, 'Something went wrong while running. Try again, or reload the page.');
    }
  } finally {
    setBusy(ctx, false);
    refocus(v.run);
  }
}

/** An aio item's input set and a booted Python; null when it was stopped (which the page then says). */
async function readySet(ctx: ItemContext, n: number): Promise<{ check: ProgramCheck; client: RunnerClient; one: ClientSet } | null> {
  const got = await ready(ctx);
  if (got === null) return null;
  const check = await loadVariants(ctx);
  if (check.kind !== 'program-cases') throw new Error(`no input sets for ${ctx.key}`);
  return { check, client: got[1], one: setOf(check, n) };
}

/** Run on another input set (design 019 D9): what it prints and each answer's value, never judged. */
async function runVariantSet(ctx: ItemContext, n: number, code: string): Promise<void> {
  const got = await readySet(ctx, n);
  if (got === null) return;
  const files = await fetchRunFiles(got.check.files);
  if (ctx.stopped) return caseStopped(ctx, n, { row: false });
  const working = workingPanel(ctx.result, 'Running…');
  try {
    await runSet(ctx.result, got.check, got.one, code, files, (options) => startRun(ctx, got.client, options));
  } finally {
    working();
  }
}

/** "Check these values" on an input set: every answer of it, graded as Check grades them. What it counts as in the practice line. */
async function checkVariantSet(ctx: ItemContext, n: number, code: string): Promise<ReturnType<typeof practised>> {
  const got = await readySet(ctx, n);
  if (got === null) return null;
  const run = await checkProgramSets(ctx, got.check, [got.one], got.client, code);
  if (run === null) {
    caseStopped(ctx, n, { row: false });
    return null;
  }
  const total = got.check.cases.filter((c) => c.set === n).length;
  const passed = run.cases.filter((c) => c.pass).length;
  const counts = practised(run, total);
  if (counts !== null) {
    ctx.result.prepend(el('p', `verdict verdict-${passed === total ? 'pass' : 'fail'}`, `Set ${n}: ${casesVerdictText(passed, total)}`));
    ctx.result.append(el('p', 'run-note', 'This is practice: it does not count toward your score.'));
  }
  return ctx.stopped ? null : counts;
}

/**
 * "Check these values" (design 017 D3-D4): Check's request for case n, judged as Check judges it,
 * shown as its row. Only a completed, passing, unstopped check is stored (cancellation is checked
 * after the reply, after the hash comparison and before storing); the item stays busy until then.
 */
async function onVariantCheck(ctx: ItemContext): Promise<void> {
  const v = ctx.variants;
  const n = ctx.selected;
  if (ctx.busy || !v || !ctx.editor || n === 1) return;
  setBusy(ctx, true);
  const code = ctx.editor.getValue();
  status(ctx, startingText());
  try {
    if (v.form === 'program') {
      const counts = await checkVariantSet(ctx, n, code);
      if (v.book !== undefined && counts !== null) {
        if (counts === 'right') recordVariantPass(v.book, ctx.key, v.revision, n);
        else recordSetsTried(v.book, ctx.key, v.revision);
        showFeedback(ctx);
      }
      return;
    }
    const [check, client] = await Promise.all([loadCases(ctx), runner()]);
    const c = caseOf(check, n);
    status(ctx, 'Checking…');
    const files = await fetchRunFiles(check.files);
    const run = await runOneCase(ctx, c, files, { client, code, budget_ms: check.budget_ms });
    if (run.kind !== 'reply') return caseStopped(ctx, n, { row: true, reply: run.kind === 'interrupted' ? run.reply : undefined });
    const result = run.reply;
    if (result.redefines !== undefined && result.redefines.length > 0) {
      ctx.result.replaceChildren(el('p', 'verdict verdict-error', redefinesMessage(result.redefines)));
      return;
    }
    if (ctx.stopped) return caseStopped(ctx, n, { row: true, reply: result });
    const pass = await casePasses(check.key, check.format, c, result);
    if (ctx.stopped) return caseStopped(ctx, n, { row: true, reply: result });
    const list = el('ol', 'case-list');
    const li = el('li', pass ? 'case case-pass' : 'case case-fail', caseRowText(c, pass, result));
    li.dataset.case = String(n);
    if (!pass && result.status !== 'ok' && result.stderr !== '') {
      const details = el('details', 'case-error');
      details.append(el('summary', undefined, result.status === 'timeout' ? 'What happened' : 'Show the error'));
      details.append(textBlock(result.status === 'timeout' ? 'Stopped' : 'Error', result.stderr, 'io-error'));
      li.append(details);
    }
    const note = restartNote(result);
    if (note) li.append(el('span', 'run-note', ` ${note}`));
    list.append(li);
    const parts: HTMLElement[] = [list];
    // "Your own output" (not Run's "Your code printed"): this deliberately mirrors full Check's row rendering.
    if (result.student_stdout !== undefined && result.student_stdout !== '') parts.push(textBlock('Your own output', result.student_stdout, 'io-output'));
    const svg = drawing(result.segments, `Your drawing for ${ctx.label}, case ${n}`);
    if (svg) parts.push(svg);
    ctx.result.replaceChildren(...parts);
    if (pass && !ctx.stopped && v.book !== undefined) {
      recordVariantPass(v.book, ctx.key, v.revision, n);
      showFeedback(ctx);
    }
  } catch (error) {
    if (isUnavailable(error)) unavailable(ctx.result, error);
    else {
      warn(error);
      status(ctx, 'Something went wrong while checking. Try again, or reload the page.');
    }
  } finally {
    setBusy(ctx, false);
    refocus(v.check);
  }
}

/** The item's variant controls, when it has them (a case exercise or Try-it with an editor). */
function variantControls(ctx: ItemContext): VariantControls | null {
  const q = <T extends HTMLElement>(selector: string) => ctx.section.querySelector<T>(selector);
  const next = q<HTMLButtonElement>('[data-variant-next]');
  const back = q<HTMLButtonElement>('[data-variant-back]');
  const check = q<HTMLButtonElement>('[data-variant-check]');
  const run = q<HTMLButtonElement>('[data-run-item]');
  const values = q<HTMLElement>('[data-variant-values]');
  const feedback = q<HTMLElement>('[data-variant-feedback]');
  if (!next || !back || !check || !run || !values || !feedback) return null;
  const form = values.dataset.caseForm;
  if (form !== 'given' && form !== 'stdin' && form !== 'expr' && form !== 'program') return null;
  const panel = q<HTMLElement>('[data-variant-panel]');
  const total = Number(form === 'program' ? values.dataset.total : ctx.section.dataset.cases);
  return {
    form,
    unit: form === 'program' ? 'set' : 'case',
    next,
    back,
    check,
    run,
    runText: run.textContent ?? '',
    values,
    feedback,
    given: q<HTMLElement>('[data-given-block] code'),
    givenBox: q<HTMLDetailsElement>('details[data-given]'),
    givenWords: q<HTMLElement>('[data-given-words]'),
    givenText: q<HTMLElement>('[data-given-words]')?.textContent ?? '',
    givenOpen: q<HTMLDetailsElement>('details[data-given]')?.open ?? false,
    panel,
    panelCode: panel?.querySelector<HTMLElement>('[data-variant-text] code') ?? null,
    book: document.body.dataset.book,
    total: Number.isInteger(total) && total > 0 ? total : 0,
    revision: revisionOf(ctx, {}),
  };
}

// ---------------------------------------------------------------------------------------------
// A short answer's variants (plan sav-001, design 018 D5-D6): practice only, as above.

const RELOAD_NOTE = 'Reload the page to try other values.';

/** The variants file is of another build than the page. */
class StaleVariantsError extends Error {}

/** Only a new page can help: its variants file is gone, or is another version. */
const needsReload = (error: unknown): boolean => error instanceof MissingFileError || error instanceof StaleVariantsError;

/** The item's variants file (fetched once per page); rejects when it is not this page's version. */
async function loadAnswerVariants(v: AnswerVariantControls): Promise<VariantsFile> {
  const file = await fetchJson<VariantsFile>(v.href);
  if (file.version !== v.version) throw new StaleVariantsError(`${v.href}: version ${file.version}, not ${v.version}`);
  return file;
}

/**
 * Shows variant `row`, or the authored question when it is null: the whole statement, the label and
 * the submit button. Every switch clears the answer box and the verdict, so neither carries over to
 * another question. On a variant the answer slot and the "also check" list are hidden.
 */
function selectAnswerVariant(ctx: ItemContext, v: AnswerVariantControls, row: AnswerVariant | null): void {
  const n = row?.n ?? 1;
  ctx.selected = n;
  ctx.section.toggleAttribute('data-on-variant', row !== null);
  // Built at build time by the statement's own Markdown pipeline (no inline style or script).
  if (row) v.statement.innerHTML = row.statement_html;
  else v.statement.replaceChildren(...v.original);
  v.field.value = '';
  ctx.result.replaceChildren();
  v.values.textContent = valuesLabel(n, v.total);
  v.own.hidden = row !== null;
  v.check.hidden = row === null;
  v.back.hidden = row === null;
  const slot = ctx.section.querySelector<HTMLElement>('[data-answer-slot]');
  if (slot) slot.hidden = row !== null || slot.childElementCount === 0;
  const also = ctx.section.querySelector<HTMLElement>('[data-also-check]');
  if (also) also.hidden = row !== null;
}

/** "Try other values": the next version. The item stays busy, so locked, until the file is here. */
async function onNextAnswerValues(ctx: ItemContext, v: AnswerVariantControls): Promise<void> {
  if (ctx.busy) return;
  setBusy(ctx, true);
  try {
    const { variants } = await loadAnswerVariants(v);
    const n = nextCase(ctx.selected, v.total);
    const row = variants.find((r) => r.n === n) ?? null;
    if (n !== 1 && row === null) throw new Error(`no variant ${n} for ${ctx.key}`);
    selectAnswerVariant(ctx, v, row);
  } catch (error) {
    warn(error);
    status(ctx, needsReload(error) ? RELOAD_NOTE : 'Something went wrong while loading the other values. Try again, or reload the page.');
  } finally {
    setBusy(ctx, false);
    refocus(v.next);
  }
}

/** "Back to the example" for a short answer (its button hides, so focus goes to "Try other values"). */
function onBackToAnswerExample(ctx: ItemContext, v: AnswerVariantControls): void {
  if (ctx.busy) return;
  selectAnswerVariant(ctx, v, null);
  v.next.focus();
}

/**
 * "Check these values" for a short answer: the typed answer against variant n's salted hash, with
 * the item's own format. It shows a tick or "Not yet", and only the feedback line remembers a pass.
 */
async function onAnswerVariant(ctx: ItemContext, v: AnswerVariantControls): Promise<void> {
  const n = ctx.selected;
  if (ctx.busy || n === 1) return;
  const typed = v.field.value;
  if (typed.trim() === '') {
    status(ctx, 'Type your answer first.');
    return;
  }
  setBusy(ctx, true);
  try {
    const { variants, answer_format } = await loadAnswerVariants(v);
    const row = variants.find((r) => r.n === n);
    if (!row) throw new Error(`no variant ${n} for ${ctx.key}`);
    const pass = (await answerHash(variantKey(ctx.key, n), typed, answer_format)) === row.hash;
    ctx.result.replaceChildren(el('p', `verdict verdict-${pass ? 'pass' : 'fail'}`, pass ? '✓' : 'Not yet'));
    if (pass && v.book !== undefined) {
      recordVariantPass(v.book, ctx.key, v.revision, n);
      showFeedback(ctx, v);
    }
  } catch (error) {
    warn(error);
    status(ctx, 'Something went wrong while checking. Try again, or reload the page.');
  } finally {
    setBusy(ctx, false);
    refocus(v.check);
  }
}

/** A short answer's variant controls, when its page has them. */
function answerVariantControls(ctx: ItemContext, field: HTMLTextAreaElement): AnswerVariantControls | null {
  const { variantsHref: href, variantVersion: version, variantTotal } = ctx.section.dataset;
  const total = Number(variantTotal);
  const q = <T extends HTMLElement>(selector: string) => ctx.section.querySelector<T>(selector);
  const next = q<HTMLButtonElement>('[data-variant-next]');
  const back = q<HTMLButtonElement>('[data-variant-back]');
  const check = q<HTMLButtonElement>('[data-variant-check]');
  const own = q<HTMLButtonElement>('[data-answer-check]');
  const values = q<HTMLElement>('[data-variant-values]');
  const feedback = q<HTMLElement>('[data-variant-feedback]');
  const statement = q<HTMLElement>('.statement');
  if (!href || !version || !Number.isInteger(total) || !next || !back || !check || !own || !values || !feedback || !statement) return null;
  return {
    href,
    version,
    next,
    back,
    check,
    own,
    values,
    feedback,
    field,
    statement,
    original: [...statement.childNodes],
    book: document.body.dataset.book,
    total,
    revision: answerVariantsRevision(revisionOf(ctx, {}), version),
  };
}

async function onAnswer(ctx: ItemContext, field: HTMLTextAreaElement): Promise<void> {
  if (ctx.busy) return;
  const typed = field.value;
  if (typed.trim() === '') {
    status(ctx, 'Type your answer first.');
    return;
  }
  setBusy(ctx, true);
  checkStarted(ctx);
  let end: Omit<CheckEventDetail, 'key'> = { result: 'error', saved: true };
  try {
    const check = await fetchJson<ClientCheck>(ctx.checkHref);
    if (check.key !== ctx.key) throw new Error(`check for ${check.key}, not ${ctx.key}`);
    if (check.kind !== 'answer' && check.kind !== 'predict') return void status(ctx, NEWER_CHECK);
    const pass = (await answerHash(check.key, typed, check.format as ClientFormat)) === check.hash;
    ctx.result.replaceChildren(
      el('p', `verdict verdict-${pass ? 'pass' : 'fail'}`, pass ? 'Correct.' : 'Not yet: that is not the expected answer.'),
    );
    const outcome = pass ? 'pass' : 'fail';
    const saved = await withStore((store) =>
      recordCheck(store, {
        item_key: ctx.key,
        kind: ctx.eventKind,
        result: outcome,
        cases: [{ n: 1, pass }],
        duration_ms: 0,
        content_hash: contentHash,
        revision: revisionOf(ctx, check),
      }),
    );
    if (!saved) notSaved(ctx);
    end = { result: outcome, saved };
    await addAttempt(ctx, { kind: 'answer', answer: typed, result: outcome });
  } catch (error) {
    warn(error);
    status(ctx, 'Something went wrong while checking. Try again, or reload the page.');
  } finally {
    setBusy(ctx, false);
    checkEnded(ctx, end);
  }
}

function onStop(ctx: ItemContext): void {
  ctx.stopped = true;
  const stop = ctx.section.querySelector<HTMLButtonElement>('[data-stop]');
  if (stop) stop.disabled = true;
  ctx.stopWaiting?.();
  if (ctx.current) ctx.current.client.interrupt(ctx.current.id);
}

// ---------------------------------------------------------------------------------------------
// Wiring

const nearObserver =
  'IntersectionObserver' in window
    ? new IntersectionObserver(
        (entries) => {
          for (const entry of entries) {
            if (!entry.isIntersecting) continue;
            nearObserver!.unobserve(entry.target);
            nearCallbacks.get(entry.target)?.();
            nearCallbacks.delete(entry.target);
          }
        },
        { rootMargin: '400px 0px' },
      )
    : null;
const nearCallbacks = new Map<Element, () => void>();

/** Run `action` once `target` comes within 400px of the viewport (or on focus, or at once). */
function whenNear(target: HTMLElement, action: () => void): void {
  let done = false;
  const once = () => {
    if (done) return;
    done = true;
    nearObserver?.unobserve(target);
    nearCallbacks.delete(target);
    action();
  };
  target.addEventListener('focus', once, { once: true });
  if (!nearObserver) return once();
  nearCallbacks.set(target, once);
  nearObserver.observe(target);
}

async function setup(section: HTMLElement, store: ProgressStore): Promise<void> {
  const key = section.dataset.itemKey!;
  const ctx: ItemContext = {
    section,
    key,
    label: section.querySelector('h2')?.textContent?.trim() ?? key,
    kind: section.dataset.checkKind as CheckKind,
    checkHref: section.dataset.checkHref!,
    answerHref: section.dataset.answerHref ?? null,
    unlock: section.dataset.unlock === 'checklist' ? 'checklist' : undefined,
    eventKind: (section.dataset.eventKind ?? 'exercise') as EventKind,
    result: section.querySelector<HTMLElement>('[data-result]')!,
    editor: null,
    givenBlock: section.querySelector<HTMLElement>('[data-given-block]')?.textContent ?? null,
    revision: section.dataset.revision,
    history: { ...NO_ATTEMPT },
    revealed: false,
    busy: false,
    current: null,
    stopped: false,
    stopWaiting: null,
    selected: 1,
    variants: null,
    answerVariants: null,
  };
  let attempts: Attempt[] = [];
  try {
    attempts = await store.attempts(key);
  } catch (error) {
    warn(error);
  }
  const lastChecklist = ctx.kind === 'self-check' ? (await store.latestEvent(key, 'self-check'))?.detail.checklist : undefined;
  ctx.history = historyOf(attempts, Boolean(lastChecklist && lastChecklist.length > 0 && lastChecklist.every(Boolean)));

  const code = section.querySelector<HTMLTextAreaElement>('textarea[data-code]');
  if (code) {
    const last = [...attempts].reverse().find((a) => a.code !== undefined);
    if (last?.code !== undefined) code.value = last.code;
    // Plain textarea first (usable at once), then CodeMirror once the editor is near the screen.
    ctx.editor = textareaEditor(code);
    const label = `Your code for ${ctx.label}`;
    whenNear(code, () =>
      void mountEditor(code, label).then((editor) => {
        if (editor.kind === 'codemirror') {
          // Keep what was typed in the plain field meanwhile.
          const hadFocus = document.activeElement === code;
          ctx.editor = editor;
          code.closest('[data-work]')?.setAttribute('data-editor-ready', '');
          if (hadFocus) editor.focus();
        }
      }),
    );
    section.querySelector('[data-run-item]')?.addEventListener('click', () => void onRun(ctx));
    section.querySelector('[data-check-item]')?.addEventListener('click', () => void onCheck(ctx));
    section.querySelector('[data-stop]')?.addEventListener('click', () => onStop(ctx));
    ctx.variants = variantControls(ctx);
    if (ctx.variants) {
      // The feedback line from the page alone (no fetch); the projection reconciles it when it loads.
      showFeedback(ctx);
      ctx.variants.next.addEventListener('click', () => void onNextValues(ctx));
      ctx.variants.back.addEventListener('click', () => onBackToExample(ctx));
      ctx.variants.check.addEventListener('click', () => void onVariantCheck(ctx));
    }
  }

  if (code) showEarlierScratch(code, key, attempts.flatMap((a) => a.code ?? []));

  const scratch = section.querySelector<HTMLTextAreaElement>('textarea[data-scratch]');
  if (scratch) keepScratch(scratch, key);

  const form = section.querySelector<HTMLFormElement>('form[data-answer-form]');
  const answer = form?.querySelector<HTMLTextAreaElement>('textarea[data-answer]');
  if (form && answer) {
    if (answer.dataset.exact !== undefined) tabInserts(answer, '\t');
    const last = [...attempts].reverse().find((a) => a.answer !== undefined);
    if (last?.answer !== undefined) answer.value = last.answer;
    const v = answerVariantControls(ctx, answer);
    ctx.answerVariants = v;
    if (v) {
      showFeedback(ctx, v);
      v.next.addEventListener('click', () => void onNextAnswerValues(ctx, v));
      v.back.addEventListener('click', () => onBackToAnswerExample(ctx, v));
    }
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      // A variant's answer never reaches `onAnswer`, the only one that writes progress.
      if (v && ctx.selected !== 1) void onAnswerVariant(ctx, v);
      else void onAnswer(ctx, answer);
    });
  }

  if (ctx.kind === 'self-check') {
    section.addEventListener('change', (event) => {
      if (!(event.target instanceof HTMLInputElement) || event.target.type !== 'checkbox') return;
      const list = checklistOf(section, key);
      ctx.history.checklistDone = list.length > 0 && list.every(Boolean);
      void maybeReveal(ctx);
    });
  }
  if (section.dataset.completion !== undefined) {
    document.addEventListener(CHECKLIST_EVENT, (event) => {
      if ((event as CustomEvent<{ key: string }>).detail?.key === key) void showCompletion(ctx);
    });
    document.addEventListener(PROGRESS_IMPORTED_EVENT, () => void showCompletion(ctx));
    await showCompletion(ctx);
  }
  await maybeReveal(ctx);
}

// ---------------------------------------------------------------------------------------------
// The scratch editor (read-only items)

const SCRATCH_PREFIX = 'py4kids-scratch:';

/** An exercise that could not run here before, and now can: what was written in its scratch space, below the editor. */
function showEarlierScratch(code: HTMLTextAreaElement, key: string, attempts: string[]): void {
  let saved: string | null = null;
  try {
    saved = localStorage.getItem(SCRATCH_PREFIX + key);
  } catch (error) {
    warn(error);
  }
  const text = earlierScratch(saved, code.defaultValue, attempts);
  if (text === null) return;
  const block = textBlock('Your earlier scratch work', text);
  block.dataset.earlierScratch = '';
  const remove = el('button', 'button', 'Delete this scratch work');
  remove.type = 'button';
  remove.addEventListener('click', () => {
    try {
      localStorage.removeItem(SCRATCH_PREFIX + key);
    } catch (error) {
      warn(error);
    }
    block.remove();
  });
  block.append(remove);
  code.closest('[data-work]')?.append(block);
}

/** Restore a scratch editor's last text and keep every change, on this device only. */
function keepScratch(field: HTMLTextAreaElement, key: string): void {
  textareaEditor(field);
  try {
    const saved = localStorage.getItem(SCRATCH_PREFIX + key);
    if (saved !== null) field.value = saved;
  } catch (error) {
    warn(error);
  }
  field.addEventListener('input', () => {
    try {
      localStorage.setItem(SCRATCH_PREFIX + key, field.value);
    } catch (error) {
      warn(error);
    }
  });
}

async function main(): Promise<void> {
  const sections = [...document.querySelectorAll<HTMLElement>('section.practice-item[data-check-href]')];
  if (sections.length === 0) return;
  const store = await storeReady;
  await Promise.all(sections.map((section) => setup(section, store).catch(warn)));
  document.body.dataset.checksReady = '';
}

main().catch(warn);
