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

/** Why a case did not pass, in words; code is in backquotes. */
export function whyNot(outcome: Outcome): string {
  const detail = printedSummary(outcome.detail, 400);
  switch (outcome.status) {
    case 'value':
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
export const observed = (outcome: Outcome): string => (outcome.status === 'value' ? valueText(outcome.text.replace(/^!/, '')) : whyNot(outcome));

export const BANNED = 'Nothing was run: this problem does not allow something that your code uses.';
export const INPUT_CHANGED = 'Nothing was run or scored: Check needs the lines that came with the problem as they were.';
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
// A set's values (design 019 D9)

/** Stepping over sets needs two of them. The label counts the problem's own data as set 1. */
export const hasOtherSets = (sets: readonly { set: number }[]): boolean => sets.length > 1;
export const setCount = (sets: readonly { set: number }[]): number => Math.max(1, ...sets.map((s) => s.set));

const escapeRegExp = (text: string) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/**
 * What the page shows of a set: the Given code with the set's values in their place, and, as lines of
 * their own, the values that are not in the Given code (an input further down in the editor, or a
 * function's arguments). The runner does its own replacing, by syntax tree; this is for reading.
 */
export function setValues(given: string, one: ClientSet): { given: string; more: string } {
  const more: string[] = [];
  let shown = given;
  for (const { target, expected, value } of one.replace ?? []) {
    const names = target.split(',').map((name) => escapeRegExp(name.trim())).join('\\s*,\\s*');
    const line = new RegExp(`^(${names}\\s*(?::[^=\\n]+)?=\\s*)${escapeRegExp(expected)}`, 'm');
    if (line.test(shown)) shown = shown.replace(line, (_all, head: string) => head + value);
    else more.push(`${target} = ${value}`);
  }
  for (const { target, value } of one.arguments ?? []) more.push(`${target} = ${value}`);
  if (one.setup !== undefined) more.push(one.setup.trimEnd());
  return { given: shown, more: more.map((line) => `${line}\n`).join('') };
}
