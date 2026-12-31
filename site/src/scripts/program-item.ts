/**
 * An aio item's program check on its page (plan aio-006 Phase D; design 019 D3, D5, D9, D11): one
 * `run` with every input set, a line per answer that counts its cases as the runner answers them, and
 * at the end each answer with its cases. Used by
 * `practice.ts` for Check, "Check these values" and a variant's Run; it writes no progress and
 * knows nothing of the item's state but whether it was stopped.
 *
 * The list is not a live region of its own (up to a hundred short changes);
 * the start, the end and the verdict are announced, as the result area around them is, and the running count is not.
 */

import type { ResultReply, RunFile, RunnerClient } from '../lib/runner-client';
import type { Outcome } from '../lib/runner-client';
import {
  BANNED,
  answersOf,
  arrange,
  causeOf,
  casesOf,
  INPUT_CHANGED,
  observed,
  partPasses,
  PRESENCE_LABEL,
  programCases,
  programOf,
  soFar,
  TIME_LIMIT,
  UNREADABLE,
  whyNot,
  type AnswerRow,
  type AnswerView,
  type CaseResult,
  type ClientProgramCase,
  type ClientSet,
  type ProgramCheck,
} from '../lib/program-check';
import { el, freshSession, restartNote, textBlock } from './run-support';

/** Starts a run that the item's Stop button can end (`practice.ts` `startRun`). */
export type Start = (options: Parameters<RunnerClient['run']>[0]) => Promise<ResultReply>;

export interface ProgramRun {
  /** Every case that was answered; after the time limit, the others too, as not passed. */
  cases: { n: number; pass: boolean }[];
  /** The required answers that are not scored; empty when the program was stopped. */
  presence: Outcome[];
  /**
   * `stopped`: the student ended it, so it is never scored. `not-scored`: an input line was changed
   * and nothing ran. `banned`: nothing ran, and every case counts as not passed. After `time-limit` and
   * `crashed` (Python itself went down) the cases that were not reached count as not passed.
   */
  end: 'finished' | 'time-limit' | 'crashed' | 'stopped' | 'not-scored' | 'banned';
}

/**
 * What "Check these values" on a set of `total` cases counts as in the practice line: nothing when it was
 * stopped, or when nothing was run or scored.
 */
export function practised({ end, cases }: Pick<ProgramRun, 'end' | 'cases'>, total: number): 'right' | 'not right' | null {
  if (end === 'stopped' || end === 'not-scored' || end === 'banned') return null;
  return end === 'finished' && cases.filter((c) => c.pass).length === total ? 'right' : 'not right';
}

/** Text with its `code` in code elements. */
export function withCode(text: string): Node[] {
  return text.split(/`([^`]*)`/).map((piece, i) => (i % 2 === 1 ? el('code', undefined, piece) : document.createTextNode(piece)));
}

const whyNotRun = (problems: readonly { kind: string }[]): string => (problems.every((p) => p.kind === 'unreadable') ? UNREADABLE : INPUT_CHANGED);

function problemList(reply: ResultReply): HTMLElement {
  const list = el('ul', 'case-list');
  for (const problem of reply.problems ?? []) {
    const li = el('li', 'case case-fail');
    li.append(...withCode(problem.message));
    list.append(li);
  }
  return list;
}

/** An answer in the statement's words. */
function words(what: string): HTMLElement {
  const span = el('span');
  // Rendered at build time by the site's own Markdown pipeline (no inline style or script).
  span.innerHTML = what;
  return span;
}

function rowList(rows: readonly AnswerRow[]): HTMLElement {
  const list = el('ul', 'case-list');
  for (const row of rows) {
    const li = el('li', `case case-${row.state}`);
    li.dataset.case = String(row.n);
    li.append(`${row.name} — `, ...withCode(row.state === 'fail' ? `✗ — ${row.words}` : row.words));
    list.append(li);
  }
  return list;
}

/**
 * The results by answer. An answer with several sets opens to its cases; one that is not right in some
 * stands open at the first such set, with the others a click away.
 */
function answerItem(view: AnswerView): HTMLElement {
  const li = el('li', `case answer case-${view.state}`);
  const head: (Node | string)[] = [`${view.state === 'pass' ? '✓' : view.state === 'fail' ? '✗' : '–'} `, words(view.what), ': ', ...withCode(view.summary)];
  const [first, ...others] = view.rows as [AnswerRow, ...AnswerRow[]];
  if (others.length === 0) {
    li.dataset.case = String(first.n);
    if (first.state === 'fail' && !first.unset) head.push(' — ', ...withCode(first.words));
    li.append(...head);
    return li;
  }
  const box = el('details', 'answer-sets');
  const summary = el('summary');
  summary.append(...head);
  box.append(summary);
  if (view.state === 'fail' && !first.unset) {
    box.open = true;
    const rest = el('details', 'answer-sets');
    rest.append(el('summary', undefined, others.length === 1 ? 'The other set' : `The other ${others.length} sets`), rowList(others));
    box.append(rowList([first]), rest);
  } else box.append(rowList(view.rows));
  li.append(box);
  return li;
}

function answerList(check: ProgramCheck, cases: readonly ClientProgramCase[], results: ReadonlyMap<number, CaseResult>): HTMLElement {
  const { answers, causes } = arrange(check, cases, results);
  const box = el('div', 'program-cases');
  box.setAttribute('aria-live', 'off'); // the score above it is announced
  if (answers.length > 0) {
    const list = el('ul', 'case-list answers');
    list.append(...answers.map(answerItem));
    box.append(list);
  }
  for (const { text, answers: stopped } of causes) {
    const why = el('p', 'case-group');
    why.append(...withCode(text));
    const list = el('ul', 'case-list');
    for (const what of stopped) {
      const li = el('li', 'case case-stopped');
      li.append(words(what));
      list.append(li);
    }
    box.append(why, list);
  }
  return box;
}

interface Output {
  set: number;
  stdout: string;
  stderr: string;
}

/** What the program printed and the error it stopped with, from the first set that has one. */
function outputBlocks(outputs: readonly Output[], label: (set: number) => string, named: boolean): HTMLElement[] {
  const out: HTMLElement[] = [];
  const of = (set: number) => (named ? ` (set ${set})` : '');
  const printed = outputs.find((o) => o.stdout !== '');
  if (printed) out.push(textBlock(label(printed.set), printed.stdout, 'io-output'));
  const failed = outputs.find((o) => o.stderr !== '');
  if (failed) {
    const details = el('details', 'case-error');
    details.append(el('summary', undefined, `Show the error or warning${of(failed.set)}`), textBlock('Python said', failed.stderr, 'io-error'));
    out.push(details);
  }
  return out;
}

const request = (check: ProgramCheck, sets: readonly ClientSet[], code: string, files: RunFile[], judged: boolean) => ({
  session: freshSession(),
  code,
  files,
  check: { kind: 'cases' as const },
  cases: programCases(check, sets),
  program: programOf(check, judged),
  budget_ms: check.budget_ms,
  packages: check.packages,
  ...(check.cwd !== undefined ? { cwd: check.cwd } : {}),
});

/** The worker's own note (runner/src/main.ts) when a program took Python down, as by using all its memory. */
const hasCrashed = (reply: ResultReply): boolean => reply.status === 'error' && /Python stopped unexpectedly/.test(reply.stderr);
const CRASHED = 'Python stopped while it ran your program. It may have used too much memory.';

/** An authored case that the runner refuses is a fault of the page, not of the student's code. */
function refuse(reply: ResultReply): void {
  if (reply.status === 'error' && !hasCrashed(reply)) throw new Error(`the check could not run: ${reply.stderr.trim()}`);
}

/** Checks `code` on `sets`, showing each case as it is known. `isStopped` is read again before the end is decided. */
export async function checkSets(
  region: HTMLElement,
  check: ProgramCheck,
  sets: readonly ClientSet[],
  code: string,
  files: RunFile[],
  start: Start,
  isStopped: () => boolean,
): Promise<ProgramRun> {
  const cases = casesOf(check, sets);
  const progress = el('p', 'check-status', 'Checking…');
  // To see, not to hear: the region is told of the start and the end, and not of every case.
  const running = el('p', 'check-status');
  running.setAttribute('aria-live', 'off');
  // While it runs, a line per answer; when it ends, the answers with their cases (`answerList`).
  const list = el('ul', 'case-list program-cases');
  list.setAttribute('aria-live', 'off');
  const results = new Map<number, CaseResult>();
  const lines = answersOf(check, cases).map((group) => {
    const count = el('span', undefined, soFar(group.cases, results));
    const li = el('li', 'case case-waiting');
    li.append(words(group.what), ': ', count);
    list.append(li);
    return { ...group, count };
  });
  region.replaceChildren(progress, running, list);

  const partOf = (index: number) => check.parts.find((p) => p.index === index);
  const outputs: Output[] = [];
  const judging: Promise<void>[] = [];
  const reply = await start({
    ...request(check, sets, code, files, true),
    onPart: ({ index, outcome }) => {
      const c = cases.find((x) => x.set === sets[index]?.set && x.part === outcome.index);
      if (!c) return;
      judging.push(
        partPasses(check, c, outcome).then((pass) => {
          results.set(c.n, {
            state: pass ? 'pass' : 'fail',
            words: pass ? '✓' : whyNot(outcome, partOf(c.part)),
            ...(outcome.status === 'not-set' ? { unset: true } : {}),
            ...(outcome.status === 'not-reached' ? { cause: causeOf(outcome) } : {}),
          });
          const line = lines.find((l) => l.cases.includes(c))!;
          line.count.textContent = soFar(line.cases, results);
          running.textContent = `${results.size} of ${cases.length} cases done.`;
        }),
      );
    },
    onCase: ({ index, stdout, stderr }) => {
      outputs.push({ set: sets[index]!.set, stdout, stderr });
    },
  });
  await Promise.all(judging);
  refuse(reply);

  const problems = reply.problems ?? [];
  if (problems.length > 0) {
    const banned = problems.every((p) => p.kind === 'forbidden');
    region.replaceChildren(el('p', `verdict verdict-${banned ? 'fail' : 'error'}`, banned ? BANNED : whyNotRun(problems)), problemList(reply));
    return banned ? { cases: cases.map((c) => ({ n: c.n, pass: false })), presence: [], end: 'banned' } : { cases: [], presence: [], end: 'not-scored' };
  }

  const end = reply.status === 'interrupted' || isStopped() ? 'stopped' : reply.status === 'timeout' ? 'time-limit' : hasCrashed(reply) ? 'crashed' : 'finished';
  const waiting = cases.filter((c) => !results.has(c.n));
  const why = end === 'time-limit' ? TIME_LIMIT : end === 'crashed' ? 'not run: Python stopped' : 'not run (stopped)';
  // A copy: the cases that were not run have no result of their own, only words.
  const shown = new Map(results);
  for (const c of waiting) shown.set(c.n, { state: 'stopped', words: why, cause: `${why[0]!.toUpperCase()}${why.slice(1)}` });
  list.replaceWith(answerList(check, cases, shown));
  const seconds = Math.round(check.budget_ms / 1000);
  running.remove();
  progress.textContent =
    end === 'stopped'
      ? `${waiting.length === 0 ? 'Stopped at the end' : `${waiting.length} not run (stopped)`}. A stopped Check does not count toward your score.`
      : end === 'time-limit'
        ? `Your program ran for ${seconds} seconds on one set of values and was stopped there. Look for a loop that never ends.`
        : end === 'crashed'
          ? CRASHED
          : `All ${cases.length} cases ran.`;
  // Not after an error: some answers were not reached, and their cause stands below.
  if (end === 'finished' && [...results.values()].some((r) => r.cause !== undefined)) progress.remove();
  const extras: HTMLElement[] = [];
  // After a full Check the page shows the problem's own values, set 1; "Check these values" shows its set.
  const onPage = sets === check.sets ? 1 : sets[0]!.set;
  const ownOutput = (set: number) =>
    set !== onPage ? `Your own output with other values (set ${set})` : `Your own output${check.sets.length > 1 ? ` (set ${set})` : ''}`;
  const presence = reply.presence ?? [];
  if (presence.length > 0) {
    const also = el('ul', 'case-list marked');
    presence.forEach((p, i) => {
      const li = el('li', `case case-${p.status === 'value' ? 'pass' : 'fail'}`);
      li.dataset.presence = '';
      const { name } = check.presence![i]!;
      const why = p.status === 'value' ? '' : whyNot(p);
      li.append(why === '' ? '✓ ' : '✗ ');
      if (!why.startsWith(`\`${name}\``)) li.append(el('code', undefined, name), why === '' ? '' : ': ');
      li.append(...withCode(why));
      also.append(li);
    });
    extras.push(el('p', 'case-group', PRESENCE_LABEL), also);
  }
  extras.push(...outputBlocks(outputs, ownOutput, check.sets.length > 1));
  if (reply.status === 'timeout' && reply.stderr !== '') extras.push(textBlock('Stopped', reply.stderr, 'io-error'));
  const note = restartNote(reply);
  if (note) extras.push(el('p', 'run-note', note));
  region.append(...extras);
  // Stopped after its last case, it has as many results as a finished Check: none are given, so that
  // a stopped Check is never scored.
  const given = end === 'stopped' && waiting.length === 0 ? [] : cases.filter((c) => end !== 'stopped' || results.has(c.n));
  return { cases: given.map((c) => ({ n: c.n, pass: results.get(c.n)?.state === 'pass' })), presence, end };
}

/** Runs `code` on one set and shows what it printed and each answer's value, never judged. */
export async function runSet(region: HTMLElement, check: ProgramCheck, one: ClientSet, code: string, files: RunFile[], start: Start): Promise<void> {
  const outputs: Output[] = [];
  const answers: { part: number; outcome: Outcome }[] = [];
  const reply = await start({
    ...request(check, [one], code, files, false),
    onPart: ({ outcome }) => answers.push({ part: outcome.index, outcome }),
    onCase: ({ stdout, stderr }) => outputs.push({ set: one.set, stdout, stderr }),
  });
  refuse(reply);
  if ((reply.problems ?? []).length > 0) return region.replaceChildren(el('p', 'verdict verdict-error', whyNotRun(reply.problems!)), problemList(reply));
  const stopped = reply.status === 'interrupted';
  const parts: HTMLElement[] = [el('p', 'variant-case-heading', `Set ${one.set}:${stopped ? ' stopped' : ''}`)];
  // An unfinished set has no output of its own: the reply holds what it printed.
  const shown = outputs.length > 0 ? outputs : [{ set: one.set, stdout: reply.stdout, stderr: stopped ? '' : reply.stderr }];
  parts.push(...outputBlocks(shown, () => 'Output', false));
  if (answers.length > 0) {
    const list = el('ul', 'case-list');
    for (const { part, outcome } of answers) {
      const li = el('li', 'case');
      const one = check.parts.find((p) => p.index === part)!;
      li.append(words(one.what), ': ', ...withCode(observed(outcome, one)));
      list.append(li);
    }
    parts.push(el('p', 'case-group', 'Your answers on these values:'), list);
  }
  if (reply.status === 'timeout') parts.push(el('p', 'run-note', `Your program ran for ${Math.round(check.budget_ms / 1000)} seconds and was stopped.`));
  if (hasCrashed(reply)) parts.push(el('p', 'run-note', CRASHED));
  const note = restartNote(reply);
  if (note) parts.push(el('p', 'run-note', note));
  region.replaceChildren(...parts);
}
