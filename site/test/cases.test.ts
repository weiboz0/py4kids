/**
 * The multi-case Check (plan cases-001 Phase C, design 015 D2-D3): the client projection of an
 * item with test cases (only its cases' inputs and hashes; never its asserts or sample hash), the
 * case requests, the pass rule (status ok and the framed, normalised observation hashing to the
 * case's hash), the rows, the passed/10 percentage, D2's redefinition message, Stop (fewer than
 * 10 results is not a full run), and the practice view's Given panel and "10 cases" line.
 */
import { describe, expect, it } from 'vitest';
import {
  MIN_CASES,
  CASE_KEYS,
  CASES_CHECK_KEYS,
  caseLabel,
  casePasses,
  caseRequest,
  caseRowText,
  casesOutcome,
  casesVerdictText,
  givenBlock,
  isFullCaseRun,
  printedSummary,
  redefinesMessage,
  type CaseReply,
  type CasesCheck,
  type ClientFormat,
  type ClientTestCase,
} from '../src/lib/check-model';
import { casesProjection, checkProjection, hasCases } from '../src/lib/checks';
import { casesCheckLine, practiceView } from '../src/lib/entry';
import { caseHash, frameObservation, normalise } from '../src/lib/normalise';
import type { Case, Item } from '../src/lib/types';
import { fakeBook } from './helpers/fake-book';

const KEY = 'python-concepts/unit-03-decisions/exercises/e5';
const FORMAT: ClientFormat = { case: 'sensitive', hint: 'one line' };
const SCORES = [95, 85, 72, 10, 90, 80, 70, 89, 79, 0];
const medal = (s: number) => (s >= 90 ? 'Gold' : s >= 80 ? 'Silver' : s >= 70 ? 'Bronze' : 'Keep going');

/** The reference hash of an unobserved case whose program printed `stdout` (as the exporter computes it). */
async function hashOf(n: number, stdout: string, format: ClientFormat = FORMAT, canonical: string | null = null): Promise<string> {
  return caseHash(KEY, n, frameObservation(normalise(stdout, format), canonical !== null, canonical));
}

async function ladderCases(): Promise<Case[]> {
  return Promise.all(SCORES.map(async (score, i) => ({ n: i + 1, given: { score: String(score) }, hash: await hashOf(i + 1, `${medal(score)}\n`) })));
}

function ladderItem(cases: Case[]): Item {
  return {
    key: KEY,
    kind: 'unit',
    number: 5,
    label: 'Exercise 5',
    title: 'Medal Ladder',
    division: [],
    stretch: false,
    concepts: ['if-elif-else'],
    statement_md: 'Print the medal for `score`.',
    starter: 'score = 95\n\n# your ladder here\n',
    files: ['files/unit-03-decisions/medals.txt'],
    check: { kind: 'expected-output', hash: `sha256:${'b'.repeat(64)}`, answer_format: { case: 'sensitive', hint: 'one line' }, turtle: false, confirmed: true },
    answer_visibility: 'none',
    before: [],
    given: { names: ['score'], block: 'score = 95\n', body: '# your ladder here\n' },
    cases,
  };
}

const ok = (stdout: string, extra: Partial<CaseReply> = {}): CaseReply => ({ status: 'ok', stdout, observation: { stdout, observed: false }, ...extra });

// ---------------------------------------------------------------------------------------------

describe('the cases projection (D3: inputs and hashes only)', () => {
  it('projects exactly kind, key, cases, format, budget_ms and files; never the item check', async () => {
    const item = ladderItem(await ladderCases());
    const projection = checkProjection('python-concepts', item) as CasesCheck;
    expect(Object.keys(projection).sort()).toEqual([...CASES_CHECK_KEYS].sort());
    expect(projection.kind).toBe('cases');
    expect(projection.key).toBe(KEY);
    expect(projection.budget_ms).toBe(5000);
    expect(projection.format).toEqual({ case: 'sensitive', hint: 'one line' });
    expect(projection.files).toEqual([{ path: 'medals.txt', url: '/python-concepts/files/unit-03-decisions/medals.txt' }]);
    expect(projection.cases).toHaveLength(MIN_CASES);
    for (const c of projection.cases) for (const key of Object.keys(c)) expect(CASE_KEYS as readonly string[]).toContain(key);
    // The item's own sample hash never reaches the client.
    expect(JSON.stringify(projection)).not.toContain('b'.repeat(64));
    expect(JSON.stringify(projection)).not.toMatch(/"(asserts|source|answer_format|turtle|check|expected)"/);
  });

  it('takes precedence over an asserts check, whose asserts are never projected', () => {
    const item: Item = {
      ...ladderItem([{ n: 1, setup: 'w = 8', expr: 'border(w, 5)', hash: `sha256:${'c'.repeat(64)}` }]),
      check: { kind: 'asserts', source: 'assert border(3, 4) == 14\n', functions: ['border'], turtle: false, confirmed: true },
    };
    delete item.given;
    expect(hasCases(item)).toBe(true);
    const projection = checkProjection('python-concepts', item) as CasesCheck;
    expect(projection.kind).toBe('cases');
    expect(JSON.stringify(projection)).not.toContain('assert');
    expect(projection.format).toEqual({ case: 'sensitive', hint: '' });
    expect(projection.cases).toEqual([{ n: 1, setup: 'w = 8', expr: 'border(w, 5)', hash: `sha256:${'c'.repeat(64)}` }]);
  });

  it('orders each case\'s givens by the declared names and keeps only the form\'s keys', () => {
    const item = ladderItem([
      { n: 1, given: { b: '2', a: "'x'" }, files: { 'in.txt': '1\n' }, observe: 'a', hash: `sha256:${'d'.repeat(64)}` },
    ]);
    item.given = { names: ['a', 'b'], block: "a = 'x'\nb = 2\n", body: '' };
    const projection = casesProjection('python-concepts', item);
    expect(Object.keys(projection.cases[0]!.given!)).toEqual(['a', 'b']);
    expect(projection.cases[0]).toEqual({ n: 1, given: { a: "'x'", b: '2' }, files: { 'in.txt': '1\n' }, observe: 'a', hash: `sha256:${'d'.repeat(64)}` });
  });

  it('leaves an item without cases on its single check', () => {
    const item = ladderItem([]);
    expect(hasCases(item)).toBe(false);
    expect(checkProjection('python-concepts', item).kind).toBe('expected-output');
  });
});

describe('case requests', () => {
  it('builds the Given block, the given names, input lines, the expression and files', () => {
    expect(givenBlock({ score: '72', name: "'Sam'" })).toBe("score = 72\nname = 'Sam'\n");
    expect(caseRequest({ n: 3, given: { score: '72' }, observe: 'score', hash: 'h' })).toEqual({
      n: 3,
      given_names: ['score'],
      given_block: 'score = 72\n',
      observe: 'score',
    });
    expect(caseRequest({ n: 4, setup: 'w = 8', expr: 'border(w, 5)', hash: 'h' })).toEqual({ n: 4, setup: 'w = 8', expr: 'border(w, 5)' });
    expect(caseRequest({ n: 5, stdin: ['Sam', '12'], files: { 'a.txt': 'x' }, hash: 'h' })).toEqual({
      n: 5,
      stdin_lines: ['Sam', '12'],
      files: [{ path: 'a.txt', data: 'x', encoding: 'utf-8' }],
    });
  });

  it('labels a case by its inputs', () => {
    expect(caseLabel({ n: 1, given: { score: '72' }, hash: 'h' })).toBe('score = 72');
    expect(caseLabel({ n: 1, given: { w: '3', h: '4' }, hash: 'h' })).toBe('w = 3, h = 4');
    expect(caseLabel({ n: 1, setup: 'pts = [(1, 2)]\n', expr: 'closest(pts)', hash: 'h' })).toBe('pts = [(1, 2)]; closest(pts)');
    expect(caseLabel({ n: 1, expr: 'border(8, 5)', hash: 'h' })).toBe('border(8, 5)');
    expect(caseLabel({ n: 1, stdin: ['Sam', '12'], hash: 'h' })).toBe('input: Sam / 12');
    expect(caseLabel({ n: 1, stdin: [], hash: 'h' })).toBe('no input');
  });

  it('cuts a long stdin input at 200 characters with its line count (as printedSummary)', () => {
    const lines = ['100', ...Array.from({ length: 100 }, (_, i) => String(i * 1000))];
    const label = caseLabel({ n: 1, stdin: lines, hash: 'h' });
    expect(label.startsWith('input (101 lines): 100 / 0 / 1000 / ')).toBe(true);
    expect(label.endsWith('…')).toBe(true);
    expect(label.length).toBe('input (101 lines): '.length + 200);
    const one = caseLabel({ n: 1, stdin: ['x'.repeat(2207)], hash: 'h' });
    expect(one).toBe(`input (1 line): ${'x'.repeat(199)}…`);
    const exact = 'y'.repeat(200 - 'a / '.length);
    expect(caseLabel({ n: 1, stdin: ['a', exact], hash: 'h' })).toBe(`input: a / ${exact}`);
  });
});

describe('the pass rule', () => {
  it('passes a case whose normalised, framed stdout hashes to the case hash', async () => {
    const cases = await ladderCases();
    for (const c of cases) {
      const score = Number(c.given!.score);
      expect(await casePasses(KEY, FORMAT, c, ok(`${medal(score)}\n`))).toBe(true);
      // Trailing spaces and blank lines are normalised away, as the exporter's normaliser does.
      expect(await casePasses(KEY, FORMAT, c, ok(`  ${medal(score)}   \n\n`))).toBe(true);
    }
  });

  it('scores print("Gold") as 1 or 2 cases in 10, never a full run', async () => {
    const cases = await ladderCases();
    let passed = 0;
    for (const c of cases) passed += Number(await casePasses(KEY, FORMAT, c, ok('Gold\n')));
    expect(passed).toBe(SCORES.filter((s) => s >= 90).length);
    expect(casesVerdictText(passed, MIN_CASES)).toBe('2/10 cases passed (20%).');
  });

  it('fails a case that errored, timed out, or carries no observation, whatever its stdout', async () => {
    const [c] = await ladderCases();
    expect(await casePasses(KEY, FORMAT, c!, { ...ok('Gold\n'), status: 'error' })).toBe(false);
    expect(await casePasses(KEY, FORMAT, c!, { ...ok('Gold\n'), status: 'timeout' })).toBe(false);
    expect(await casePasses(KEY, FORMAT, c!, { status: 'ok', stdout: 'Gold\n' })).toBe(false);
    expect(await casePasses(KEY, FORMAT, c!, { status: 'ok', stdout: '', observation: { stdout: 'Gold\n', observed: true } })).toBe(false);
  });

  it('applies the format to stdout only, never to the canonical value', async () => {
    const insensitive: ClientFormat = { case: 'insensitive', hint: '' };
    const c: ClientTestCase = { n: 2, expr: 'f()', hash: await hashOf(2, 'hello', insensitive, "'ABC'") };
    expect(await casePasses(KEY, insensitive, c, { status: 'ok', stdout: '', observation: { stdout: 'HELLO\n', observed: true, canonical: "'ABC'" } })).toBe(true);
    expect(await casePasses(KEY, insensitive, c, { status: 'ok', stdout: '', observation: { stdout: 'hello', observed: true, canonical: "'abc'" } })).toBe(false);
    // An observed None differs from no observation.
    const none: ClientTestCase = { n: 3, observe: 'x', hash: await hashOf(3, '', FORMAT, 'None') };
    expect(await casePasses(KEY, FORMAT, none, { status: 'ok', stdout: '', observation: { stdout: '', observed: true, canonical: 'None' } })).toBe(true);
    expect(await casePasses(KEY, FORMAT, none, ok(''))).toBe(false);
  });

  it('salts by item key and case number', async () => {
    const c: ClientTestCase = { n: 1, given: { score: '95' }, hash: await hashOf(1, 'Gold\n') };
    expect(await casePasses(`${KEY}x`, FORMAT, c, ok('Gold\n'))).toBe(false);
    expect(await casePasses(KEY, FORMAT, { ...c, n: 2 }, ok('Gold\n'))).toBe(false);
  });
});

describe('rows, the verdict and the messages', () => {
  const given: ClientTestCase = { n: 3, given: { score: '72' }, hash: 'h' };
  it('writes one row per case, with what the code printed (never the expected result)', () => {
    expect(caseRowText(given, true, ok('Bronze\n'))).toBe('Case 3: score = 72 — ✓');
    expect(caseRowText(given, false, ok('Gold\n'))).toBe('Case 3: score = 72 — ✗ — your code printed: Gold');
    expect(caseRowText(given, false, ok(''))).toBe('Case 3: score = 72 — ✗ — your code printed: (nothing)');
    expect(caseRowText(given, false, ok('a\nb\n'))).toBe('Case 3: score = 72 — ✗ — your code printed: a / b');
    expect(caseRowText(given, false, { status: 'error', stdout: '' })).toBe('Case 3: score = 72 — ✗ — your code stopped with an error');
    expect(caseRowText(given, false, { status: 'timeout', stdout: '' })).toBe('Case 3: score = 72 — ✗ — your code ran out of time');
  });

  it('says "returned" for an expression case', () => {
    const expr: ClientTestCase = { n: 4, expr: 'border(8, 5)', hash: 'h' };
    const reply: CaseReply = { status: 'ok', stdout: '14\n', observation: { stdout: '', observed: true, canonical: '13' } };
    expect(caseRowText(expr, false, reply)).toBe('Case 4: border(8, 5) — ✗ — returned: 13');
    expect(caseRowText(expr, true, reply)).toBe('Case 4: border(8, 5) — ✓');
  });

  it('shows the verdict as passed/10 and a percentage', () => {
    expect(casesVerdictText(7, 10)).toBe('7/10 cases passed (70%).');
    expect(casesVerdictText(10, 10)).toBe('10/10 cases passed (100%).');
    expect(casesVerdictText(1, 10)).toBe('1/10 cases passed (10%).');
    expect(casesVerdictText(0, 10)).toBe('0/10 cases passed (0%).');
    expect(casesVerdictText(0, 0)).toBe('Nothing was checked.');
  });

  it('reports a redefined given with D2\'s message', () => {
    expect(redefinesMessage(['score'])).toBe('Your code sets `score` itself; remove that line so each case can supply it.');
    expect(redefinesMessage(['a', 'b'])).toBe('Your code sets `a` and `b` itself; remove those lines so each case can supply them.');
  });

  it('treats a stopped Check (fewer results than its item\'s cases) as not a full run', () => {
    const all = Array.from({ length: 10 }, (_, i) => ({ n: i + 1, pass: true }));
    expect(isFullCaseRun(all, 10)).toBe(true);
    expect(isFullCaseRun(all.slice(0, 4), 10)).toBe(false);
    expect(isFullCaseRun([], 10)).toBe(false);
    // Ten is a minimum (plan acsl-cases-002): an 11-case item's full run has 11 results.
    const eleven = Array.from({ length: 11 }, (_, i) => ({ n: i + 1, pass: true }));
    expect(isFullCaseRun(eleven, 11)).toBe(true);
    expect(isFullCaseRun(all, 11)).toBe(false);
    expect(casesVerdictText(10, 11)).toBe('10/11 cases passed (91%).');
    // Its outcome is never a pass, even when every case it ran passed.
    expect(casesOutcome(all.slice(0, 4), 10)).toBe('partial');
    expect(casesOutcome(all, 10)).toBe('pass');
    expect(casesOutcome([], 10)).toBe('error');
    expect(casesOutcome([{ pass: false }, { pass: true }], 10)).toBe('partial');
    expect(casesOutcome([{ pass: false }], 10)).toBe('fail');
  });

  it('summarises long output on one line', () => {
    expect(printedSummary('x'.repeat(300))).toHaveLength(200);
    expect(printedSummary('\n\n')).toBe('(nothing)');
  });
});

describe('the practice view: the Given panel and "10 cases"', () => {
  it('locks the Given block above an editor that holds only the body, and says 10 cases', async () => {
    const item = ladderItem(await ladderCases());
    const book = fakeBook('python-concepts', [], [{ id: 'unit-03-decisions', items: [item] }]);
    const view = practiceView(book, 'unit-03-decisions');
    const p = view.items[0]!;
    expect(p.checkKind).toBe('cases');
    expect(p.editor).toBe(true);
    expect(p.givenBlock).toBe('score = 95\n');
    expect(p.starterCode).toBe('# your ladder here\n');
    expect(p.checkLine).toContain('10 cases');
    expect(p.checkLine).toContain('<code>score</code>');
  });

  it('says 10 cases for the expression and stdin forms, and leaves an item without cases alone', async () => {
    const expr = { ...ladderItem([]), cases: Array.from({ length: 10 }, (_, i) => ({ n: i + 1, expr: `f(${i})`, hash: 'h' })) };
    delete (expr as Partial<Item>).given;
    expect(casesCheckLine(expr)).toMatch(/10 cases/);
    const stdin = { ...expr, cases: Array.from({ length: 10 }, (_, i) => ({ n: i + 1, stdin: [String(i)], hash: 'h' })) };
    expect(casesCheckLine(stdin)).toMatch(/10 cases/);
    const plain = ladderItem([]);
    const book = fakeBook('python-concepts', [], [{ id: 'unit-03-decisions', items: [plain] }]);
    const p = practiceView(book, 'unit-03-decisions').items[0]!;
    expect(p.checkKind).toBe('expected-output');
    expect(p.givenBlock).toBeNull();
    expect(p.starterCode).toBe(plain.starter);
  });
});
