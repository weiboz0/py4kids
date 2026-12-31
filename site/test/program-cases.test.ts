/**
 * An aio item with test cases on its page (plan aio-006 Phase D; design 019 D3, D5, D9), over real
 * pilot items with their own cases (fixtures/aio-cases, made by fixtures/make_aio_cases.py): the
 * client projection and the request made from it, the words, the practice view, when it is passed, and
 * that an item without `completion` is scored as before.
 */
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { parseRequest } from '../../runner/src/envelope';
import { loadBook } from '../src/lib/bundle';
import { answerProjection, checkProjection, itemRoutes, shipsAnswer } from '../src/lib/checks';
import { practiceView, warmPipeline, withoutPlaceholders } from '../src/lib/entry';
import { projectedItem } from '../src/lib/mastery';
import { caseCount, itemPassed, itemProgress, meetsUnitRule, scoredItem, unitStatus, type MasteryProjection, type ScoreEvent } from '../src/lib/mastery-score';
import { caseHash, frameObservation } from '../src/lib/normalise';
import { statusOf, statusText, stepStatus } from '../src/lib/pager';
import {
  answersOf,
  arrange,
  casesOf,
  caseName,
  causeOf,
  completionText,
  givenWords,
  hasOtherSets,
  observed,
  partPasses,
  PROGRAM_CASE_KEYS,
  PROGRAM_CHECK_KEYS,
  PROGRAM_PART_KEYS,
  PROGRAM_SET_KEYS,
  programCases,
  programOf,
  programOutcome,
  setCount,
  setValues,
  soFar,
  valueText,
  whyNot,
  type CaseResult,
  type ProgramCheck,
} from '../src/lib/program-check';
import { MemoryProgress, recordCheck, recordChecklist } from '../src/lib/progress';
import { buildExport, parseExport } from '../src/lib/progress-io';
import type { Outcome } from '../src/lib/runner-client';
import type { Item } from '../src/lib/types';
import { runLabel, valuesLabel } from '../src/lib/variants';

const book = loadBook(join(import.meta.dirname, 'fixtures', 'aio-cases', 'aio-ml'));
const items = new Map(itemRoutes([book]).map((r) => [r.item.label, r]));
const itemOf = (label: string): Item => items.get(label)!.item;
const checkOf = (label: string): ProgramCheck => {
  const check = checkProjection('aio-ml', itemOf(label));
  if (check.kind !== 'program-cases') throw new Error(label);
  return check;
};
const LABELS = [...items.keys()];
const view = (label: string) => practiceView(book, items.get(label)!.entry).items.find((i) => i.label === label)!;
const outcome = (status: Outcome['status'], text = '', detail = ''): Outcome => ({ index: 0, status, text, detail });

describe('the fixture', () => {
  it('has every kind of pilot item: Sets A, B and C, a function, tests on an answer, and one input set with three cases', () => {
    expect(LABELS).toEqual(['F1-p01', 'F1-p03', 'F1-p13', 'F1-p20', 'C1-p10', 'C4-p16']);
    expect(LABELS.map((l) => itemOf(l).set)).toEqual(['A', 'B', 'C', 'C', 'B', 'C']);
    expect(itemOf('C4-p16').cases).toHaveLength(3);
    expect(itemOf('C4-p16').single_set).toBe(true);
    warmPipeline([book]);
  });
});

describe('the client projection', () => {
  it.each(LABELS)('%s: holds the allow-listed keys and no key that names an answer', (label) => {
    const check = checkOf(label);
    const within = (value: object, keys: readonly string[]) => expect(Object.keys(value).filter((k) => !keys.includes(k))).toEqual([]);
    within(check, PROGRAM_CHECK_KEYS);
    check.cases.forEach((c) => within(c, PROGRAM_CASE_KEYS));
    check.parts.forEach((p) => within(p, PROGRAM_PART_KEYS));
    check.sets.forEach((s) => within(s, PROGRAM_SET_KEYS));
    // The keys that no projection may have (the dist test).
    expect(JSON.stringify(check)).not.toMatch(/"(?:answer_md|source|program|check|require|note|survives|combinations)":/);
    expect(check.budget_ms).toBe(20_000);
  });

  it.each(LABELS)('%s: makes a request that the runner accepts, for every set and for one', (label) => {
    const check = checkOf(label);
    for (const sets of [check.sets, check.sets.slice(-1)]) {
      const request = {
        v: 5, type: 'run', id: 'r-1', session: 's', code: '', stdin: '', files: [], check: { kind: 'cases' }, budget_ms: check.budget_ms,
        cases: programCases(check, sets), program: programOf(check, true), packages: check.packages, cwd: check.cwd,
      };
      expect(parseRequest(request)).not.toBeNull();
      expect(request.cases.flatMap((c) => c.parts.map((p) => [c.set, p.index]))).toEqual(casesOf(check, sets).map((c) => [c.set, c.part]));
    }
    expect(casesOf(check, check.sets)).toEqual(check.cases);
  });

  it('sends the bans and the required answers with a Check only', () => {
    const check = checkOf('F1-p03');
    expect(programOf(check, true).forbid![0]!.banned).toContain('for');
    expect(programOf(check, true).presence!.map((p) => p.name)).toEqual(['same_a', 'same_b', 'close_count', 'cheap_fraction']);
    expect(programOf(check, false)).not.toHaveProperty('forbid');
    expect(programOf(check, false)).not.toHaveProperty('presence');
  });

  it('ships a written answer for Set A alone', () => {
    expect(LABELS.filter((l) => shipsAnswer(itemOf(l)))).toEqual(['F1-p01']);
    for (const l of LABELS) expect(answerProjection(itemOf(l)) !== null, l).toBe(l === 'F1-p01');
    expect(LABELS.map((l) => view(l).answerHref !== null)).toEqual([true, false, false, false, false, false]);
  });
});

describe('the answers', () => {
  const check = { ...checkOf('C4-p16') };
  it('pass by the hash of the value alone, and never when they are not a value', async () => {
    const [first] = check.cases;
    const c = { ...first!, hash: await caseHash(check.key, first!.n, frameObservation('', true, 'number[2] [1, 2.5]')) };
    expect(await partPasses(check, c, outcome('value', 'number[2] [1, 2.5]'))).toBe(true);
    expect(await partPasses(check, c, outcome('value', 'number[2] [1, 2]'))).toBe(false);
    expect(await partPasses(check, c, outcome('value', '!tuple number[2] [1, 2.5]', 'This answer must be a NumPy array.'))).toBe(false);
    expect(await partPasses(check, c, outcome('error', 'number[2] [1, 2.5]'))).toBe(false);
  });

  it('say in words why they did not pass', () => {
    expect(whyNot(outcome('value', 'number[2, 3] [[0, 1, 2], [3, 4, 5]]'))).toBe('not the expected value. Yours: shape (2, 3): [[0, 1, 2], [3, 4, 5]]');
    expect(whyNot(outcome('value', '!int 3', 'This answer must be a decimal number (`float`). Yours is `int`.'))).toBe('This answer must be a decimal number (`float`). Yours is `int`.');
    expect(whyNot(outcome('not-set', '', '`gaps` is not set yet.'))).toBe('`gaps` is not set yet.');
    expect(whyNot(outcome('not-reached', '', 'Your program stopped before this part. ZeroDivisionError: division by zero (line 6)'))).toBe(
      'not reached. Your program stopped before this part. ZeroDivisionError: division by zero (line 6)',
    );
    expect(valueText('number[4] [1, 2, 3, 4]')).toBe('shape (4,): [1, 2, 3, 4]');
    expect(valueText('"hi"')).toBe('"hi"');
    expect(valueText(`number[900] [${'1, '.repeat(900)}`).length).toBeLessThanOrEqual(200);
    expect(observed(outcome('value', '!int 3', 'x'))).toBe('int 3');
  });

  it('never call the result of a test on an answer the student\'s own', () => {
    const part = (label: string, what: string) => checkOf(label).parts.find((p) => p.what === what)!;
    const no = outcome('value', 'False');
    // `mean_before` is right when a test on it holds: the student's 3.2 is not "False".
    const test = part('F1-p20', 'mean_before');
    expect(test.observe).toBe('abs((before - mean_before).sum()) < 1e-6');
    expect(whyNot(no, test)).toBe('not right yet');
    expect([observed(no, test), observed(outcome('value', 'True'), test)]).toEqual(['does not hold', 'holds']);
    for (const observe of ['isinstance(ok, bool) and ok', 'np.allclose(a, b)', 'all(x) == (y)', 'isinstance(x, int)', '(lambda v: v > 0)(x)', 'not f(x)']) expect(whyNot(no, { observe }), observe).toBe('not right yet');
    // An answer that is itself a truth value, or what the student's function returns, is theirs.
    for (const observe of ['symmetry_ok', 'is_fair(rolls, 6)', ' is_fair(f(x), (1, 2)) ']) expect(whyNot(no, { observe }), observe).toBe('not the expected value. Yours: False');
    expect(whyNot(outcome('value', '3.2'), test)).toBe('not the expected value. Yours: 3.2');
    expect(whyNot(outcome('not-set', '', '`x` is not set yet.'), test)).toBe('`x` is not set yet.');
    expect(whyNot(no, part('C4-p16', 'col_stds'))).toBe('not right yet');
  });

  it('are named by their case, and by their set when there are others', () => {
    expect(caseName(check, check.cases[1]!)).toBe('Case 2');
    const many = checkOf('F1-p03');
    expect(caseName(many, many.cases.at(-1)!)).toBe(`Case ${many.cases.length}, set 6`);
  });

  it('pass the Check only all together, with every required answer; a program stopped before those has none', () => {
    const all = [{ pass: true }, { pass: true }];
    const set = outcome('value', 'set');
    expect(programOutcome(all, 2, [], 0)).toBe('pass');
    expect(programOutcome(all, 2, [set, set], 2)).toBe('pass');
    expect(programOutcome(all, 2, [set, outcome('not-set')], 2)).toBe('partial');
    expect(programOutcome(all, 2, [], 2)).toBe('partial');
    expect(programOutcome(all.slice(1), 2, [], 0)).toBe('partial');
    expect(programOutcome([{ pass: false }, { pass: false }], 2, [], 0)).toBe('fail');
    expect(programOutcome([], 2, [], 0)).toBe('error');
  });
});

describe('the results by answer', () => {
  const pass: CaseResult = { state: 'pass', words: '✓' };
  const wrong = (yours: string): CaseResult => ({ state: 'fail', words: `not the expected value. Yours: ${yours}` });
  const check = checkOf('F1-p03');
  const all = (of: (c: { set: number; part: number }) => CaseResult) => new Map(check.cases.map((c) => [c.n, of(c)]));
  const brief = (results: Map<number, CaseResult>, of = check) => arrange(of, of.cases, results).answers.map((a) => `${a.what}: ${a.summary}`);

  it('make a line for each answer, with the sets that are not right first', () => {
    const { answers, causes } = arrange(check, check.cases, all((c) => (c.part === 0 ? pass : c.set === 4 ? wrong('4') : pass)));
    expect(answers.map((a) => [a.what, a.summary, a.state])).toEqual([['gaps', 'right on all 5 sets', 'pass'], ['costs', 'wrong on 1 of 5 sets', 'fail']]);
    expect(answers[1]!.rows.map((r) => r.name)).toEqual(['Case 6, set 4', 'Case 2, set 2', 'Case 4, set 3', 'Case 8, set 5', 'Case 10, set 6']);
    expect(causes).toEqual([]);
    expect(brief(all((c) => (c.part === 0 ? pass : wrong('4'))))).toEqual(['gaps: right on all 5 sets', 'costs: wrong on 5 of 5 sets']);
  });

  it('tell one error once, with every answer that it stopped', () => {
    const error = causeOf(outcome('not-reached', '', 'Your program stopped before this part. IndexError: too far (line 3)'));
    expect(error).toBe('Your program stopped before these answers. IndexError: too far (line 3)');
    const cut: CaseResult = { state: 'fail', words: 'not reached. …', cause: error };
    const long = checkOf('F1-p01');
    const results = new Map(long.cases.map((c) => [c.n, c.part === 0 ? pass : c.part === 1 ? wrong('5') : cut]));
    const { answers, causes } = arrange(long, long.cases, results);
    expect(answers.map((a) => `${a.what}: ${a.summary}`)).toEqual(['hours: right', 'markers: wrong']);
    expect(causes).toHaveLength(1);
    expect(causes[0]!.text).toBe(error);
    expect(causes[0]!.answers).toHaveLength(answersOf(long, long.cases).length - 2);
    // An answer that was reached in some sets keeps its own line, and says the error once in its cases.
    const some = arrange(check, check.cases, all((c) => (c.part === 0 || c.set < 4 ? pass : cut)));
    expect(some.answers[1]!.summary).toBe('right on 2 of 5 sets, not reached on 3');
    expect(some.answers[1]!.rows.map((r) => r.words)).toEqual(['not reached. …', ...Array(2).fill('not reached, for the same reason'), '✓', '✓']);
  });

  it('keep different causes apart: an error on some sets and the time limit on others are both told', () => {
    const error: CaseResult = { state: 'fail', words: 'not reached. IndexError', cause: 'IndexError' };
    const limit: CaseResult = { state: 'stopped', words: 'not run: time limit', cause: 'Not run: time limit' };
    const { answers, causes } = arrange(check, check.cases, all((c) => (c.part === 0 ? error : c.set < 4 ? error : limit)));
    // `gaps` failed for one cause everywhere; `costs` for two, so it keeps its line and its sets.
    expect(causes).toEqual([{ text: 'IndexError', answers: ['gaps'] }]);
    expect(answers.map((a) => `${a.what}: ${a.summary}`)).toEqual(['costs: not reached on 2 of 5 sets, 3 not run']);
    expect(answers[0]!.rows.map((r) => r.words)).toEqual([...Array(2).fill('not reached, for the same reason'), ...Array(3).fill('not run: time limit')]);
  });

  it('say what is not set, and what was not run', () => {
    const unset: CaseResult = { state: 'fail', words: '`gaps` is not set yet.', unset: true };
    expect(brief(all(() => unset))[0]).toBe('gaps: `gaps` is not set yet.');
    const limit: CaseResult = { state: 'stopped', words: 'not run: time limit', cause: 'Not run: time limit' };
    expect(brief(all((c) => (c.set === 2 ? pass : limit)))).toEqual(['gaps: right on 1 of 5 sets, 4 not run', 'costs: right on 1 of 5 sets, 4 not run']);
    expect(arrange(check, check.cases, all(() => limit))).toEqual({ answers: [], causes: [{ text: 'Not run: time limit', answers: ['gaps', 'costs'] }] });
  });

  it('are one answer when the statement calls two parts the same, and count while they come', () => {
    const twice = { ...check, parts: check.parts.map((p) => ({ ...p, what: 'gaps' })) };
    expect(answersOf(twice, twice.cases).map((a) => a.cases.length)).toEqual([10]);
    const mine = answersOf(check, check.cases)[0]!.cases;
    expect(soFar(mine, new Map())).toBe('waiting');
    expect(soFar(mine, new Map([[mine[0]!.n, pass], [mine[1]!.n, wrong('1')]]))).toBe('2 of 5 done, 1 not right');
  });
});

describe("a set's values (design 019 D9)", () => {
  it('stand in the Given code where the problem has them there', () => {
    const check = checkOf('F1-p03');
    const { given, more, names, changed } = setValues(check.given, check.sets.find((s) => s.set === 2)!);
    expect([more, names]).toEqual(['', ['a', 'b', 'weights']]);
    expect(given).toContain('a = np.array([1.5, 6.25, 3.0, 8.75])');
    expect(given).not.toContain('a = np.array([2.0, 9.0, 4.0, 7.0])');
    // Nothing else moves.
    expect(given.split('\n')).toHaveLength(check.given.split('\n').length);
    expect(given.split('\n').flatMap((line, i) => (line !== check.given.split('\n')[i] ? [i] : []))).toEqual(changed);
    expect(changed).toHaveLength(3);
    expect(givenWords(names)).toBe('Given code with other values; it runs before yours. Changed, and marked: a, b and weights');
    // A value over two lines marks both, and no other.
    expect(setValues('x = 1\nn = 3\ny = 2\n', { set: 2, replace: [{ target: 'n', expected: '3', value: '[1,\n 2]' }] })).toEqual({ given: 'x = 1\nn = [1,\n 2]\ny = 2\n', names: ['n'], changed: [1, 2], more: '' });
  });

  it('are lines of their own for an input further down, an argument and a setup', () => {
    const check = checkOf('C1-p10');
    const { given, more } = setValues(check.given, check.sets.at(-1)!);
    expect(given).toBe(check.given);
    expect(more).toMatch(/^labels = np\.array\(\[.*\]\)\ncalls = np\.array\(\[.*\]\)\n$/);
    expect(setValues('n = 3\n', { set: 2, replace: [{ target: 'k', expected: '3', value: '5' }], setup: 'm = 1\n' })).toEqual({ given: 'n = 3\n', names: [], changed: [], more: 'k = 5\nm = 1\n' });
    // A name inside another, a pair, and a `$` in the value.
    expect(setValues('nn = 3\nn = 3  # rows\n', { set: 2, replace: [{ target: 'n', expected: '3', value: "'$&'" }] }).given).toBe("nn = 3\nn = '$&'  # rows\n");
    expect(setValues('p, q = 1, 2\n', { set: 2, replace: [{ target: 'p, q', expected: '1, 2', value: '3, 4' }] }).given).toBe('p, q = 3, 4\n');
  });

  it('are offered when there are two sets or more, and are named as sets', () => {
    expect(LABELS.map((l) => [view(l).variants, view(l).variantTotal])).toEqual([[true, 3], [true, 6], [true, 11], [false, 1], [true, 6], [false, 1]]);
    expect(hasOtherSets([{ set: 1 }])).toBe(false);
    expect(setCount([{ set: 2 }, { set: 3 }])).toBe(3);
    // Every step of the control finds its set.
    for (const l of LABELS.filter((l) => view(l).variants)) {
      const { sets } = checkOf(l);
      for (let n = 2; n <= setCount(sets); n++) expect(sets.some((s) => s.set === n), `${l} set ${n}`).toBe(true);
    }
    expect([valuesLabel(1, 6, 'set'), valuesLabel(3, 6, 'set'), runLabel(3, 'Run', 'set')]).toEqual(["Values: the problem's own (set 1)", 'Values: set 3 of 6', 'Run on set 3']);
    expect([valuesLabel(1, 10), valuesLabel(4, 10), runLabel(4, 'Run')]).toEqual(['Values: the worked example (case 1)', 'Values: case 4 of 10', 'Run on case 4']);
  });
});

describe('the practice view', () => {
  it('locks the Given code above an editor with the rest, and lists the bans before any Check', () => {
    const item = view('F1-p03');
    expect(item.givenBlock).toBe(itemOf('F1-p03').program!.given);
    expect(item.starterCode).toBe(itemOf('F1-p03').program!.editor);
    expect(item.bans).toHaveLength(1);
    expect(item.bans[0]).toContain('may not use');
    expect([item.checkKind, item.caseForm, item.completion, item.editor]).toEqual(['cases', 'program', 'cases+checklist', true]);
    expect(item.alsoCheck!.length).toBeGreaterThan(0);
    expect(item.checkLine).toBe('Checked by running your program on 5 sets of values, and comparing 10 answers with the expected ones. What it prints is not checked.');
    expect(view('F1-p01').bans).toEqual([]);
    expect(view('C4-p16').checkLine).toBe('Checked by running your program and comparing 3 answers with the expected ones. What it prints is not checked.');
  });
});

describe("the statement's empty code blocks", () => {
  const block = (code: string) => `\`\`\`python\n${code}\n\`\`\`\n`;
  it('are left out when the editor has their line, and only then', () => {
    const md = `**Task A.** Set x.\n\n${block('# YOUR CODE HERE')}\n**Task B.** Set y.\n\n${block('# YOUR CODE HERE (part b)')}`;
    expect(withoutPlaceholders(md, '# YOUR CODE HERE\n\n# YOUR CODE HERE (part b)\n')).toBe('**Task A.** Set x.\n\n**Task B.** Set y.\n\n');
    expect(withoutPlaceholders(md, 'x = 1\n')).toBe(md);
    const code = block('x = 1\n# YOUR CODE HERE');
    expect(withoutPlaceholders(code, '# YOUR CODE HERE\n')).toBe(code);
  });

  it('are not on an item page with an editor, whose given code stays', () => {
    expect(itemOf('F1-p03').statement_md).toContain('YOUR CODE HERE');
    expect(view('F1-p03').statement).not.toContain('YOUR CODE HERE');
    expect(view('F1-p03').statement).toContain('gaps_loop');
    expect(view('F1-p03').starterCode).toContain('YOUR CODE HERE');
  });

  it('leave the checklist to say what each tick means', () => {
    const lines = itemOf('F1-p03').also_check!;
    expect(lines[0]).toBe('`same_a` is right');
    expect(itemOf('C1-p10').also_check![0]).toBe('precision_recall_f1 obtains its counts by calling confusion_counts');
  });
});

// ---------------------------------------------------------------------------------------------

const REV = `sha256:${'a'.repeat(64)}`;
const OLD = `sha256:${'b'.repeat(64)}`;
const run = (passed: number, total: number) => Array.from({ length: total }, (_, i) => ({ pass: i < passed }));
const checked = (passed: number, total = 10, result = passed === total ? 'pass' : 'partial', revision = REV): ScoreEvent => ({ kind: 'exercise', result, revision, detail: { cases: run(passed, total) } });
const ticks = (list: boolean[], revision = REV): ScoreEvent => ({ kind: 'self-check', result: list.every(Boolean) ? 'done' : 'partial', revision, detail: { checklist: list } });
const ITEM = { revision: REV, scoring: 'cases' as const, cases: 10, completion: 'cases+checklist' as const, checklist: 2 };

describe('when an item with a checklist is passed (design 019 D5)', () => {
  const passed = (...events: ScoreEvent[]) => itemPassed(itemProgress(events, ITEM));
  const done = (...events: ScoreEvent[]) => meetsUnitRule(itemProgress(events, ITEM));

  it('needs all its cases and every tick; unticking one undoes it', () => {
    expect(passed(checked(10))).toBe(false);
    expect(passed(ticks([true, true]))).toBe(false);
    expect(passed(checked(10), ticks([true, false]))).toBe(false);
    expect(passed(checked(10), ticks([true, true]))).toBe(true);
    expect(passed(ticks([true, true]), checked(10))).toBe(true);
    expect(passed(checked(10), ticks([true, true]), ticks([true, false]))).toBe(false);
    // A worse Check later takes nothing away, as for every item.
    expect(passed(checked(10), ticks([true, true]), checked(3))).toBe(true);
  });

  it('needs the required answers that are not scored: all cases right without them is not passed', () => {
    const progress = itemProgress([checked(10, 10, 'partial'), ticks([true, true])], ITEM);
    expect([progress.best, itemPassed(progress), progress.open]).toEqual([1, false, { checklist: false, answers: true, complete: 0 }]);
    expect(completionText(progress, 2)).toBe('To pass: set the answers that are needed but not scored.');
  });

  it("does not meet the unit's 80% while a required answer is blank", () => {
    const blank = [checked(10, 10, 'partial'), ticks([true, true])];
    expect(done(...blank)).toBe(false);
    expect(done(...blank, checked(10))).toBe(true);
    // A Check records its required answers beside its cases: with some cases wrong its result is `partial` either way.
    const found = (event: ScoreEvent, answers: boolean[]): ScoreEvent => ({ ...event, detail: { ...event.detail, checklist: answers } });
    expect(done(found(checked(9), [true, false]), ticks([true, true]))).toBe(false);
    expect(done(found(checked(8), [true, true]), ticks([true, true]))).toBe(true);
    expect(done(found(checked(9), [true, false]), found(checked(8), [true, true]), ticks([true, true]))).toBe(true);
    expect(done(found(checked(9), [true, false]), found(checked(7), [true, true]), ticks([true, true]))).toBe(false);
    // The same for "passed": one Check has it all.
    expect(passed(found(checked(10, 10, 'partial'), [false]), found(checked(9), [true]), ticks([true, true]))).toBe(false);
    expect(completionText(itemProgress([found(checked(9), [false]), ticks([true, true])], ITEM), 2)).toBe(
      'To pass: get every case right (your best so far is 90%) and set the answers that are needed but not scored.');
  });

  it("meets the unit's 80% with the checklist too", () => {
    expect(done(checked(8))).toBe(false);
    expect(done(checked(8), ticks([true, true]))).toBe(true);
    expect(done(checked(7), ticks([true, true]))).toBe(false);
    expect(done(checked(8), ticks([true, true]), ticks([false, true]))).toBe(false);
  });

  it('counts only the current revision: a changed item asks for its cases and its ticks again', () => {
    const old = [checked(10, 10, 'pass', OLD), ticks([true, true], OLD)];
    expect(passed(...old)).toBe(false);
    expect(passed(...old, checked(10))).toBe(false);
    expect(passed(...old, ticks([true, true]))).toBe(false);
    expect(passed(...old, checked(10), ticks([true, true]))).toBe(true);
    expect(stepStatus(old, ITEM).state).toBe('earlier');
    // It was not passed then either, without its ticks.
    expect(stepStatus(old.slice(0, 1), ITEM).state).toBe('tried');
    // A list of another length is another list.
    expect(passed(checked(10), ticks([true]))).toBe(false);
  });

  it('has the same answer in the jump list, in words, and in the unit status', () => {
    expect(stepStatus([checked(10), ticks([true, true])], ITEM).state).toBe('passed');
    const open = stepStatus([checked(10)], ITEM);
    expect(open).toEqual({ state: 'percent', pct: 100 });
    expect(statusText(open)!.text).toBe('100% of the test cases passed, but not finished');
    expect(statusText(statusOf(itemProgress([checked(7)], ITEM)))!.text).toBe('70% of the test cases passed');
    const projection = { items: { k: { ...ITEM, concepts: [], core: true } }, entry_items: { u: ['k'] }, units: { u: {} } } as unknown as MasteryProjection;
    const status = (...events: ScoreEvent[]) => unitStatus(projection, 'u', new Map(), new Map([['k', itemProgress(events, ITEM)]]));
    expect(status(checked(10))).toBe('in-progress');
    expect(status(checked(10), ticks([true, true]))).toBe('done');
    expect(status(checked(10), ticks([true, true]), ticks([true, false]))).toBe('in-progress');
  });

  it('says what is still open', () => {
    const say = (...events: ScoreEvent[]) => completionText(itemProgress(events, ITEM), 2);
    expect(say()).toBe('To pass: get every case right and tick all 2 lines above.');
    expect(say(checked(7), ticks([true, true]))).toBe('To pass: get every case right (your best so far is 70%).');
    expect(say(checked(10))).toBe('To pass: tick all 2 lines above.');
    expect(say(checked(10), ticks([true, true]))).toBe('Passed.');
  });

  it('is what the page and mastery.json say of the item: one rule from both', () => {
    for (const label of LABELS) {
      const { item } = items.get(label)!;
      const page = view(label);
      const fromPage = scoredItem({ revision: page.revision, scoring: page.checkKind, cases: String(page.cases), ...(page.singleSet ? { singleSet: '' } : {}), completion: page.completion!, checklist: String((page.alsoCheck ?? []).length) });
      const { concepts: _concepts, core: _core, ...projected } = projectedItem(item);
      expect(fromPage).toEqual(projected);
    }
  });
});

describe('an item with fewer than ten cases (single_set)', () => {
  it('is scored over its own three cases, up to passed', async () => {
    const page = view('C4-p16');
    const item = projectedItem(itemOf('C4-p16'));
    expect([page.cases, page.singleSet, item.cases]).toEqual([3, true, 3]);
    const lines = page.alsoCheck!.length;
    const store = new MemoryProgress();
    const key = page.key;
    const event = { item_key: key, kind: 'exercise' as const, duration_ms: 1, content_hash: REV, revision: item.revision };
    await recordCheck(store, { ...event, result: 'partial', cases: [{ n: 1, pass: true }, { n: 2, pass: true }, { n: 3, pass: false }] }, new Date(1000));
    expect(stepStatus(await store.events(key), item)).toEqual({ state: 'percent', pct: 67 });
    await recordCheck(store, { ...event, result: 'pass', cases: [{ n: 1, pass: true }, { n: 2, pass: true }, { n: 3, pass: true }] }, new Date(2000));
    await recordChecklist(store, key, Array(lines).fill(true), REV, new Date(3000), item.revision);
    expect(stepStatus(await store.events(key), item).state).toBe('passed');
    const blank = await recordCheck(new MemoryProgress(), { ...event, result: 'partial', cases: [{ n: 1, pass: true }], answers: [true, false] });
    expect(blank.detail).toEqual({ cases: [{ n: 1, pass: true }], checklist: [true, false] });
    // An exported and imported log says the same: the rule reads events alone.
    const again = parseExport(JSON.stringify(buildExport(await store.records())));
    expect(stepStatus(again.events, item).state).toBe('passed');
  });

  it('leaves the floor of ten for every other item', () => {
    expect([caseCount('2'), caseCount('2', true), caseCount('0', true), caseCount('12')]).toEqual([undefined, 2, undefined, 12]);
    expect(scoredItem({ revision: REV, scoring: 'cases', cases: '2' }).cases).toBeUndefined();
  });
});

describe('an item without `completion` (python-concepts, ACSL)', () => {
  it('passes on its cases alone, its also_check list ticked or not', () => {
    const plain = { revision: REV, scoring: 'cases' as const, cases: 10 };
    for (const events of [[checked(10)], [checked(10), ticks([true, false])], [checked(10), ticks([true, true]), ticks([false, false])]]) {
      expect(stepStatus(events, plain)).toEqual({ state: 'passed', pct: 100 });
      expect(meetsUnitRule(itemProgress(events, plain))).toBe(true);
      expect(itemProgress(events, plain)).not.toHaveProperty('open');
    }
    const demo = { ...itemOf('F1-p01'), completion: undefined, program: undefined };
    expect(demo.also_check).toBeDefined();
    expect(projectedItem(demo)).not.toHaveProperty('completion');
    expect(projectedItem(demo)).not.toHaveProperty('checklist');
  });
});
