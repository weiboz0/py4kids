/**
 * An aio item's program check as the page runs it (plan aio-006 Phase D; design 019 D3, D5, D9): the
 * client projection, the runner request made from it, and what a student reads of the answers.
 * Pure and DOM-free; `checks.ts` builds the projection, `scripts/program-item.ts` renders this.
 *
 * - The program runs once for each input set, and each scored answer (a part) of a set is a case.
 *   Set 1 is the problem's own data. A case passes when the hash of its value's text equals the
 *   case's; the page has no expected value, and never says one.
 * - An answer that is not a value says why in the runner's own words: not set yet, not reached,
 *   a wrong type, an error of its own.
 * - A changed input line is not scored (nothing ran); a tool that the problem bans scores zero.
 */

import { printedSummary, type Outcome as CheckOutcome, type ClientFile } from './check-model';
import { caseHash, frameObservation } from './normalise';
import { wordList } from './words';
import type { ItemProgress } from './mastery-score';
import type { PackageName } from '../../../runner/src/envelope';
import type { Forbid, Outcome, PresenceKind, Program, ProgramCase, ProgramPart } from './runner-client';

/** A name and the Python source of its value. */
interface Bound {
  target: string;
  value: string;
}
/** An input set: new values for inputs (`expected` is the printed one), or arguments for the parts. */
export interface ClientSet {
  set: number;
  replace?: (Bound & { expected: string })[];
  arguments?: Bound[];
  setup?: string;
}
/** `what`: the answer in the statement's words, rendered at build time. */
export type ClientPart = ProgramPart & { what: string };
export interface ClientProgramCase {
  n: number;
  set: number;
  part: number;
  hash: string;
}
/** Exactly these keys (the dist test rejects any other). */
export interface ProgramCheck {
  kind: 'program-cases';
  key: string;
  revision: string;
  given: string;
  placeholders: Bound[];
  sets: ClientSet[];
  parts: ClientPart[];
  cases: ClientProgramCase[];
  forbid?: Forbid[];
  presence?: { name: string; kind: PresenceKind }[];
  budget_ms: number;
  files: ClientFile[];
  packages: PackageName[];
  cwd?: string;
}
export const PROGRAM_CHECK_KEYS = ['kind', 'key', 'revision', 'given', 'placeholders', 'sets', 'parts', 'cases', 'forbid', 'presence', 'budget_ms', 'files', 'packages', 'cwd'] as const;
export const PROGRAM_CASE_KEYS = ['n', 'set', 'part', 'hash'] as const;
export const PROGRAM_PART_KEYS = ['index', 'what', 'observe', 'rounding', 'strict', 'container', 'raises'] as const;
export const PROGRAM_SET_KEYS = ['set', 'replace', 'arguments', 'setup'] as const;

// ---------------------------------------------------------------------------------------------
// The request

/** The cases of the sets that a check runs, in the order the runner answers them. */
export const casesOf = (check: ProgramCheck, sets: readonly ClientSet[]): ClientProgramCase[] =>
  sets.flatMap((one) => check.cases.filter((c) => c.set === one.set));

const bindings = (list: readonly Bound[]) => list.map(({ target, value }) => ({ target, source: value }));

/** The envelope's `cases`: each set with the parts that it scores. */
export function programCases(check: ProgramCheck, sets: readonly ClientSet[]): ProgramCase[] {
  const parts = new Map(check.parts.map(({ what: _what, ...part }) => [part.index, part]));
  return sets.map((one) => ({
    set: one.set,
    parts: check.cases.filter((c) => c.set === one.set).map((c) => parts.get(c.part)!),
    ...(one.replace ? { replace: one.replace.map(({ target, expected, value }) => ({ target, expected, source: value })) } : {}),
    ...(one.arguments ? { arguments: bindings(one.arguments) } : {}),
    ...(one.setup !== undefined ? { setup: one.setup } : {}),
  }));
}

/** The envelope's `program`. A Run is never judged, so it carries neither the bans nor the required answers. */
export function programOf(check: ProgramCheck, judged: boolean): Program {
  return {
    given: check.given,
    placeholders: bindings(check.placeholders),
    ...(judged && check.forbid ? { forbid: check.forbid } : {}),
    ...(judged && check.presence ? { presence: check.presence } : {}),
  };
}

/** Is this answer the expected one? */
export const partPasses = async (check: ProgramCheck, c: ClientProgramCase, outcome: Outcome): Promise<boolean> =>
  outcome.status === 'value' && (await caseHash(check.key, c.n, frameObservation('', true, outcome.text))) === c.hash;

/**
 * A Check's result: passed needs every case, and each of the `needed` required answers that are not
 * scored (a program stopped before they were looked at has none).
 */
export function programOutcome(cases: readonly { pass: boolean }[], total: number, presence: readonly Outcome[], needed: number): CheckOutcome {
  const passed = cases.filter((c) => c.pass).length;
  if (cases.length === 0) return 'error';
  if (passed === 0) return 'fail';
  return passed === total && cases.length === total && presence.filter((p) => p.status === 'value').length === needed ? 'pass' : 'partial';
}

// ---------------------------------------------------------------------------------------------
// Words

/** "Case 3", or "Case 3, set 2" when the item has other sets. The answer's own words follow. */
export const caseName = (check: ProgramCheck, c: ClientProgramCase): string => (check.sets.length > 1 ? `Case ${c.n}, set ${c.set}` : `Case ${c.n}`);

/** A value's text as a student reads it: "shape (2, 3): [[0, 1, 2], …". */
export function valueText(text: string): string {
  const array = /^(?:number|bool|text|complex)\[([\d, ]*)\] /.exec(text);
  const shape = array?.[1] ?? '';
  return printedSummary(array ? `shape (${shape.includes(',') ? shape : `${shape},`}): ${text.slice(array[0].length)}` : text);
}

/** Builtins that ask something of an answer: their result is no answer of the student's. */
const ASKING = new Set(['isinstance', 'issubclass', 'callable', 'hasattr', 'all', 'any', 'bool']);

/** Does `observe` give the answer itself: a name, or one call of a function of the student's? */
function isAnswer(observe: string): boolean {
  const text = observe.trim();
  if (/^[A-Za-z_]\w*$/.test(text)) return true;
  const name = /^([A-Za-z_]\w*)\(/.exec(text)?.[1];
  if (name === undefined || ASKING.has(name)) return false;
  // The bracket that opens after the name closes at the very end.
  let depth = 0;
  for (const [at, ch] of [...text].entries()) {
    if ('([{'.includes(ch)) depth++;
    else if (')]}'.includes(ch) && --depth === 0) return at === [...text].length - 1;
  }
  return false;
}

/** Is this value the result of a test on an answer (`abs(gap) < 1e-6`)? It is then not the student's own. */
const isTest = (outcome: Outcome, part: { observe: string } | undefined): boolean =>
  part !== undefined && (outcome.text === 'True' || outcome.text === 'False') && !isAnswer(part.observe);

/** Why a case of `part` did not pass, in words; code is in backquotes. */
export function whyNot(outcome: Outcome, part?: { observe: string }): string {
  const detail = printedSummary(outcome.detail, 400);
  switch (outcome.status) {
    case 'value':
      if (outcome.detail === '' && isTest(outcome, part)) return 'not right yet';
      return outcome.detail !== '' ? detail : `not the expected value. Yours: ${valueText(outcome.text)}`;
    case 'not-set':
      return outcome.detail !== '' ? detail : 'not set yet';
    case 'not-reached':
      return `not reached. ${detail}`;
    case 'error':
      return detail;
  }
}

/** What a variant Run says of a part, never judged. */
export function observed(outcome: Outcome, part?: { observe: string }): string {
  if (outcome.status !== 'value') return whyNot(outcome);
  if (isTest(outcome, part)) return outcome.text === 'True' ? 'holds' : 'does not hold';
  return valueText(outcome.text.replace(/^!/, ''));
}

export const BANNED = 'Nothing was run: this problem does not allow something that your code uses.';
export const INPUT_CHANGED = 'Nothing was scored: Check needs the values that came with the problem as they were.';
export const UNREADABLE = 'Nothing was run or scored: Check cannot read a part of your code.';
export const TICKS_COUNT = 'Passing also needs the ticks under “Also check yourself”.';
export const PRESENCE_LABEL = 'Also needed, but not scored:';
export const TIME_LIMIT = 'not run: time limit';

/** The line under the checklist: what passing the item still needs (`mastery-score.ts` decides it). */
export function completionText(progress: ItemProgress, lines: number): string {
  const { best, attempted, open } = progress;
  const tick = lines === 1 ? 'tick the line above' : `tick all ${lines} lines above`;
  if (best >= 1 && !open?.checklist && !open?.answers) return 'Passed.';
  const needs: string[] = [];
  if (best < 1) needs.push(attempted ? `get every case right (your best so far is ${Math.round(best * 100)}%)` : 'get every case right');
  if (open?.answers) needs.push('set the answers that are needed but not scored');
  if (open?.checklist) needs.push(tick);
  return `To pass: ${wordList(needs)}.`;
}

// ---------------------------------------------------------------------------------------------
// The results, by answer

/** What came of one case: `unset` and `cause` say why it has no value of its own to show. */
export interface CaseResult {
  state: 'pass' | 'fail' | 'stopped';
  words: string;
  unset?: boolean;
  /** Something that stopped this case and others alike: an error of the program, the time limit, Stop. */
  cause?: string;
}
export interface AnswerRow extends CaseResult {
  n: number;
  name: string;
}
export interface AnswerView {
  /** The answer in the statement's words (HTML), and how it did in all its sets. */
  what: string;
  summary: string;
  state: CaseResult['state'];
  /** Its cases; those that did not pass come first. */
  rows: AnswerRow[];
}

/** The cases by answer: two parts that the statement calls the same (its own data and others) are one. */
export function answersOf(check: ProgramCheck, cases: readonly ClientProgramCase[]): { what: string; cases: ClientProgramCase[] }[] {
  const what = new Map(check.parts.map((part) => [part.index, part.what]));
  const groups = new Map<string, ClientProgramCase[]>();
  for (const c of cases) groups.set(what.get(c.part)!, [...(groups.get(what.get(c.part)!) ?? []), c]);
  return [...groups].map(([name, list]) => ({ what: name, cases: list }));
}

/** An answer's line while the program still runs. */
export function soFar(cases: readonly ClientProgramCase[], results: ReadonlyMap<number, CaseResult>): string {
  const done = cases.filter((c) => results.has(c.n));
  const wrong = done.filter((c) => results.get(c.n)!.state === 'fail').length;
  return done.length === 0 ? 'waiting' : `${done.length} of ${cases.length} done${wrong > 0 ? `, ${wrong} not right` : ''}`;
}

function summaryOf(rows: readonly AnswerRow[]): string {
  const total = rows.length;
  const first = rows[0]!;
  if (rows.every((r) => r.unset && r.words === first.words)) return first.words;
  const right = rows.filter((r) => r.state === 'pass').length;
  if (total === 1) return right === 1 ? 'right' : 'wrong';
  if (right === total) return `right on all ${total} sets`;
  const unreached = rows.filter((r) => r.state === 'fail' && r.cause !== undefined).length;
  const stopped = rows.filter((r) => r.state === 'stopped').length;
  const wrong = total - right - unreached - stopped;
  const parts = wrong > 0 ? [`wrong on ${wrong} of ${total} sets`] : right > 0 ? [`right on ${right} of ${total} sets`] : [];
  if (unreached > 0) parts.push(`not reached on ${unreached}${parts.length === 0 ? ` of ${total} sets` : ''}`);
  if (stopped > 0) parts.push(`${stopped} not run`);
  return parts.join(', ');
}

/** The one cause that stopped all of these cases; none when any was reached, or when they had several. */
const onlyCause = (rows: readonly AnswerRow[]): string | undefined => (rows.every((r) => r.cause === rows[0]!.cause) ? rows[0]!.cause : undefined);

/**
 * The results as the page groups them: a line per answer, and the answers that one cause stopped
 * everywhere, under that cause. A cause is told in full once.
 */
export function arrange(check: ProgramCheck, cases: readonly ClientProgramCase[], results: ReadonlyMap<number, CaseResult>): { answers: AnswerView[]; causes: { text: string; answers: string[] }[] } {
  const answers: AnswerView[] = [];
  const causes = new Map<string, string[]>();
  const groups = answersOf(check, cases).map((group) => ({ ...group, rows: group.cases.map((c): AnswerRow => ({ ...results.get(c.n)!, n: c.n, name: caseName(check, c) })) }));
  for (const { what, rows } of groups) {
    const cause = onlyCause(rows);
    if (cause !== undefined) causes.set(cause, [...(causes.get(cause) ?? []), what]);
  }
  const told = new Set(causes.keys());
  for (const { what, rows } of groups) {
    if (onlyCause(rows) !== undefined) continue;
    const summary = summaryOf(rows);
    const state = rows.some((r) => r.state === 'fail') ? 'fail' : rows.some((r) => r.state === 'stopped') ? 'stopped' : 'pass';
    const ordered = [...rows.filter((r) => r.state === 'fail'), ...rows.filter((r) => r.state !== 'fail')].map((r) => {
      if (r.cause === undefined || r.state !== 'fail') return r;
      if (told.has(r.cause)) return { ...r, words: 'not reached, for the same reason' };
      told.add(r.cause);
      return r;
    });
    answers.push({ what, summary, state, rows: ordered });
  }
  return { answers, causes: [...causes].map(([text, names]) => ({ text, answers: names })) };
}

/** What is said of all the answers that one error stopped. */
export const causeOf = (outcome: Outcome): string => printedSummary(outcome.detail, 400).replace('before this part', 'before these answers');

// ---------------------------------------------------------------------------------------------
// A set's values (design 019 D9)

/** The Given panel's words over other values than the problem's own. */
export const givenWords = (names: readonly string[]): string => `Given code with other values; it runs before yours. Changed, and marked: ${wordList(names)}`;

/** Stepping over sets needs two of them. The label counts the problem's own data as set 1. */
export const hasOtherSets = (sets: readonly { set: number }[]): boolean => sets.length > 1;
export const setCount = (sets: readonly { set: number }[]): number => Math.max(1, ...sets.map((s) => s.set));

const escapeRegExp = (text: string) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** A set's values as the page shows them. */
export interface SetValues {
  /** The Given code with the set's values, the inputs it changes and the lines (from 0) that differ. */
  given: string;
  names: string[];
  changed: number[];
  /** The other values, a line each. */
  more: string;
}
// Private-use characters around a value put in the Given code, until its lines are known.
const [OPEN, CLOSE] = ['\ue000', '\ue001'];

/**
 * What the page shows of a set: the Given code with the set's values in their place, and, as lines of
 * their own, the values that are not in the Given code (an input further down in the editor, or a
 * function's arguments). The runner does its own replacing, by syntax tree; this is for reading.
 */
export function setValues(given: string, one: ClientSet): SetValues {
  const more: string[] = [];
  const names: string[] = [];
  let shown = given;
  for (const { target, expected, value } of one.replace ?? []) {
    const pattern = target.split(',').map((name) => escapeRegExp(name.trim())).join('\\s*,\\s*');
    const line = new RegExp(`^(${pattern}\\s*(?::[^=\\n]+)?=\\s*)${escapeRegExp(expected)}`, 'm');
    if (line.test(shown)) {
      shown = shown.replace(line, (_all, head: string) => `${head}${OPEN}${value}${CLOSE}`);
      names.push(target);
    } else more.push(`${target} = ${value}`);
  }
  for (const { target, value } of one.arguments ?? []) more.push(`${target} = ${value}`);
  if (one.setup !== undefined) more.push(one.setup.trimEnd());
  const changed: number[] = [];
  let inside = false;
  const lines = shown.split('\n').map((line, i) => {
    if (inside || line.includes(OPEN)) changed.push(i);
    inside = line.lastIndexOf(OPEN) > line.lastIndexOf(CLOSE) || (inside && !line.includes(CLOSE));
    return line.replaceAll(OPEN, '').replaceAll(CLOSE, '');
  });
  return { given: lines.join('\n'), names, changed, more: more.map((line) => `${line}\n`).join('') };
}
