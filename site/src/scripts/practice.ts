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
 */

import { answerHash } from '../lib/normalise';
import {
  answerUnlocked,
  casePasses,
  caseRequest,
  caseRowText,
  casesOutcome,
  casesVerdictText,
  DEFAULT_BUDGET_MS,
  NO_ATTEMPT,
  outcomeOf,
  redefinesMessage,
  verdictText,
  type AttemptHistory,
  type CasesCheck,
  type CheckKind,
  type ClientAnswer,
  type ClientCheck,
  type ClientFormat,
  type EventKind,
  type FixturesCheck,
  type Outcome,
} from '../lib/check-model';
import { CHECK_EVENT, CHECK_START_EVENT, checklistOf, notify, type CheckEventDetail, type CheckStartDetail } from '../lib/dom-events';
import { recordCheck, sharedProgress, type Attempt, type ProgressStore } from '../lib/progress';
import type { ResultReply, RunCase, RunnerClient } from '../lib/runner-client';
import { mountEditor, tabInserts, textareaEditor, type CodeEditor } from './editor';
import {
  drawing,
  el,
  fetchJson,
  fetchRunFiles,
  fetchText,
  freshSession,
  isUnavailable,
  restartNote,
  runner,
  runnerBooted,
  runOutput,
  textBlock,
  unavailable,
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
    slot.hidden = false;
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
  for (const button of ctx.section.querySelectorAll<HTMLButtonElement>('[data-run-item], [data-check-item], form[data-answer-form] button')) {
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
    // Each case is its own request in a fresh worker (isolation, design 015 D3).
    const result = await startRun(ctx, client, {
      session: freshSession(),
      code,
      files,
      check: { kind: 'case' },
      case: caseRequest(c),
      budget_ms: check.budget_ms,
    });
    if (result.redefines !== undefined && result.redefines.length > 0) {
      // D2: every case would see the student's own value, so nothing is scored.
      ctx.result.replaceChildren(el('p', 'verdict verdict-error', redefinesMessage(result.redefines)));
      return { cases: [], redefined: result.redefines };
    }
    if (result.status === 'interrupted') {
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

async function onCheck(ctx: ItemContext): Promise<void> {
  if (ctx.busy || !ctx.editor) return;
  setBusy(ctx, true);
  checkStarted(ctx);
  let end: Omit<CheckEventDetail, 'key'> = { result: 'error', saved: true };
  const started = performance.now();
  const code = ctx.editor.getValue();
  status(ctx, startingText());
  try {
    const [check, client] = await Promise.all([fetchJson<ClientCheck>(ctx.checkHref), runner()]);
    if (check.key !== ctx.key) throw new Error(`check for ${check.key}, not ${ctx.key}`);
    status(ctx, 'Checking…');
    let cases: Case[];
    if (check.kind === 'cases') {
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
    const outcome = check.kind === 'cases' ? casesOutcome(cases, check.cases.length) : outcomeOf(cases);
    // Plan cases-001 D.1: the event records the item's check revision (from the projection it was
    // checked against), so bests are derived per revision; the multi-case and single Checks both.
    const saved = await withStore((store) =>
      recordCheck(store, {
        item_key: ctx.key,
        kind: ctx.eventKind,
        result: outcome,
        cases,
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
  setBusy(ctx, true);
  const code = ctx.editor.getValue();
  status(ctx, runnerBooted() ? 'Running…' : 'Starting Python (the first run takes a few seconds)…');
  try {
    const [check, client] = await Promise.all([fetchJson<ClientCheck>(ctx.checkHref), runner()]);
    status(ctx, 'Running…');
    const files = 'files' in check ? await fetchRunFiles(check.files) : [];
    // A judged program reads the sample input.
    const sample = check.kind === 'fixtures' ? check.cases.find((c) => c.sample) : undefined;
    const stdin = sample ? await fetchText(sample.input) : '';
    const result = await startRun(ctx, client, {
      session: freshSession(),
      code,
      stdin,
      files,
      check: { kind: 'output', turtle: false },
      budget_ms: 'budget_ms' in check ? check.budget_ms : DEFAULT_BUDGET_MS,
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
    setBusy(ctx, false);
  }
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
    if ((check.kind !== 'answer' && check.kind !== 'predict') || check.key !== ctx.key) throw new Error(`not a typed check: ${ctx.key}`);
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
  }

  const scratch = section.querySelector<HTMLTextAreaElement>('textarea[data-scratch]');
  if (scratch) keepScratch(scratch, key);

  const form = section.querySelector<HTMLFormElement>('form[data-answer-form]');
  const answer = form?.querySelector<HTMLTextAreaElement>('textarea[data-answer]');
  if (form && answer) {
    if (answer.dataset.exact !== undefined) tabInserts(answer, '\t');
    const last = [...attempts].reverse().find((a) => a.answer !== undefined);
    if (last?.answer !== undefined) answer.value = last.answer;
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      void onAnswer(ctx, answer);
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
  await maybeReveal(ctx);
}

// ---------------------------------------------------------------------------------------------
// The scratch editor (read-only items)

const SCRATCH_PREFIX = 'py4kids-scratch:';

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
