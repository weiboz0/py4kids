/**
 * An aio item's program check on its page (plan aio-006 Phase D; design 019 D3, D5, D9, D11): one
 * `run` with every input set, one row per case, filled in as the runner answers each part. Used by
 * `practice.ts` for Check, "Check these values" and a variant's Run; it writes no progress and
 * knows nothing of the item's state but whether it was stopped.
 *
 * The list of rows is not a live region of its own while it fills (up to a hundred short changes);
 * the line above it and the verdict are announced, as the result area around it is.
 */

import type { ResultReply, RunFile, RunnerClient } from '../lib/runner-client';
import type { Outcome } from '../lib/runner-client';
import {
  BANNED,
  caseName,
  casesOf,
  INPUT_CHANGED,
  observed,
  partPasses,
  PRESENCE_LABEL,
  programCases,
  programOf,
  TIME_LIMIT,
  whyNot,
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

/** Text with its `code` in code elements. */
export function withCode(text: string): Node[] {
  return text.split(/`([^`]*)`/).map((piece, i) => (i % 2 === 1 ? el('code', undefined, piece) : document.createTextNode(piece)));
}

function problemList(reply: ResultReply): HTMLElement {
  const list = el('ul', 'case-list');
  for (const problem of reply.problems ?? []) {
    const li = el('li', 'case case-fail');
    li.append(...withCode(problem.message));
    list.append(li);
  }
  return list;
}

/** The row's words before its verdict: "Case 3, set 2: <the answer, as the statement calls it>". */
function rowHead(check: ProgramCheck, c: ClientProgramCase): Node[] {
  const what = el('span');
  // Rendered at build time by the site's own Markdown pipeline (no inline style or script).
  what.innerHTML = check.parts.find((part) => part.index === c.part)!.what;
  return [document.createTextNode(`${caseName(check, c)}: `), what];
}

interface Output {
  set: number;
  stdout: string;
  stderr: string;
}

/** What the program printed and the error it stopped with, from the first set that has one. */
function outputBlocks(outputs: readonly Output[], label: string, named: boolean): HTMLElement[] {
  const out: HTMLElement[] = [];
  const of = (set: number) => (named ? ` (set ${set})` : '');
  const printed = outputs.find((o) => o.stdout !== '');
  if (printed) out.push(textBlock(`${label}${of(printed.set)}`, printed.stdout, 'io-output'));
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
  const list = el('ol', 'case-list program-cases');
  list.setAttribute('aria-live', 'off');
  const verdicts = new Map<number, HTMLElement>();
  for (const c of cases) {
    const li = el('li', 'case case-waiting');
    li.dataset.case = String(c.n);
    const verdict = el('span', 'case-verdict', 'waiting');
    li.append(...rowHead(check, c), document.createTextNode(' — '), verdict);
    verdicts.set(c.n, verdict);
    list.append(li);
  }
  region.replaceChildren(progress, list);
  const say = (c: ClientProgramCase, state: 'pass' | 'fail' | 'stopped', words: string) => {
    const verdict = verdicts.get(c.n)!;
    verdict.parentElement!.className = `case case-${state}`;
    verdict.replaceChildren(...withCode(words));
  };

  const results = new Map<number, boolean>();
  const outputs: Output[] = [];
  const judging: Promise<void>[] = [];
  // One error stops many answers: it is told once, and then only that they were not reached.
  const told = new Set<string>();
  const reply = await start({
    ...request(check, sets, code, files, true),
    onPart: ({ index, outcome }) => {
      const c = cases.find((x) => x.set === sets[index]?.set && x.part === outcome.index);
      if (!c) return;
      const again = outcome.status === 'not-reached' && told.has(outcome.detail);
      if (outcome.status === 'not-reached') told.add(outcome.detail);
      const why = again ? 'not reached, for the same reason' : whyNot(outcome);
      judging.push(
        partPasses(check, c, outcome).then((pass) => {
          results.set(c.n, pass);
          say(c, pass ? 'pass' : 'fail', pass ? '✓' : `✗ — ${why}`);
          progress.textContent = `Checking… ${results.size} of ${cases.length} cases done.`;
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
    region.replaceChildren(el('p', `verdict verdict-${banned ? 'fail' : 'error'}`, banned ? BANNED : INPUT_CHANGED), problemList(reply));
    return banned ? { cases: cases.map((c) => ({ n: c.n, pass: false })), presence: [], end: 'banned' } : { cases: [], presence: [], end: 'not-scored' };
  }

  const end = reply.status === 'interrupted' || isStopped() ? 'stopped' : reply.status === 'timeout' ? 'time-limit' : hasCrashed(reply) ? 'crashed' : 'finished';
  const waiting = cases.filter((c) => !results.has(c.n));
  for (const c of waiting) {
    say(c, 'stopped', end === 'time-limit' ? TIME_LIMIT : end === 'crashed' ? 'not run: Python stopped' : 'not run (stopped)');
    if (end !== 'stopped') results.set(c.n, false);
  }
  const seconds = Math.round(check.budget_ms / 1000);
  progress.textContent =
    end === 'stopped'
      ? `${waiting.length === 0 ? 'Stopped at the end' : `${waiting.length} not run (stopped)`}. A stopped Check does not count toward your score.`
      : end === 'time-limit'
        ? `Your program ran for ${seconds} seconds on one set of values and was stopped there. Look for a loop that never ends.`
        : end === 'crashed'
          ? CRASHED
          : `All ${cases.length} cases ran.`;
  const extras: HTMLElement[] = [];
  const presence = reply.presence ?? [];
  if (presence.length > 0) {
    const also = el('ul', 'case-list');
    presence.forEach((p, i) => {
      const li = el('li', `case case-${p.status === 'value' ? 'pass' : 'fail'}`);
      li.append(el('code', undefined, check.presence![i]!.name), ` — ${p.status === 'value' ? '✓' : '✗ — '}`);
      if (p.status !== 'value') li.append(...withCode(whyNot(p)));
      also.append(li);
    });
    extras.push(el('p', 'case-group', PRESENCE_LABEL), also);
  }
  extras.push(...outputBlocks(outputs, 'Your own output', check.sets.length > 1));
  if (reply.status === 'timeout' && reply.stderr !== '') extras.push(textBlock('Stopped', reply.stderr, 'io-error'));
  const note = restartNote(reply);
  if (note) extras.push(el('p', 'run-note', note));
  region.append(...extras);
  // Stopped after its last case, it has as many results as a finished Check: none are given, so that
  // a stopped Check is never scored.
  const given = end === 'stopped' && waiting.length === 0 ? [] : cases.filter((c) => results.has(c.n));
  return { cases: given.map((c) => ({ n: c.n, pass: results.get(c.n)! })), presence, end };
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
  if ((reply.problems ?? []).length > 0) return region.replaceChildren(el('p', 'verdict verdict-error', INPUT_CHANGED), problemList(reply));
  const stopped = reply.status === 'interrupted';
  const parts: HTMLElement[] = [el('p', 'variant-case-heading', `Set ${one.set}:${stopped ? ' stopped' : ''}`)];
  // An unfinished set has no output of its own: the reply holds what it printed.
  const shown = outputs.length > 0 ? outputs : [{ set: one.set, stdout: reply.stdout, stderr: stopped ? '' : reply.stderr }];
  parts.push(...outputBlocks(shown, 'Output', false));
  if (answers.length > 0) {
    const list = el('ul', 'case-list');
    for (const { part, outcome } of answers) {
      const li = el('li', 'case');
      const what = el('span');
      what.innerHTML = check.parts.find((p) => p.index === part)!.what;
      li.append(what, ': ', ...withCode(observed(outcome)));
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
