/**
 * The `stdin-cases` check kind (schema 3.1.0; plan acsl-cases-001 Phase C.4): a converted contest
 * program judged on its ten fixture cases as design 015 hashed cases. Each reader on a
 * `stdin-cases` item: the projection's format (`lines`, never a silent `collapse`) and budget
 * (`caseBudget(cpu_ms)`), the pass rule under the judge's line rule, the revision (the `lines`
 * format enters it; an input line or an expected observation changes it), the mastery map and
 * the concept strip (they move after a passing Check and after a correct short answer), the
 * pager glyph, the 80% done rule, the result rows (input lines and the student's output, never
 * the expected output), the practice view, and the structural `dist/` leak check with its
 * negative tests (a planted `.out`, and an expected field holding a short number).
 */
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterAll, describe, expect, it } from 'vitest';
import { loadBook } from '../src/lib/bundle';
import {
  CASE_KEYS,
  CASES_CHECK_KEYS,
  caseBudget,
  casePasses,
  caseRequest,
  caseRowText,
  casesVerdictText,
  type CaseReply,
  type CasesCheck,
  type ClientFormat,
  type ClientTestCase,
} from '../src/lib/check-model';
import { casesProjection, checkProjection, hasCases, itemAnchors } from '../src/lib/checks';
import { checkLine, practiceView } from '../src/lib/entry';
import { masteryProjection, unitStrip } from '../src/lib/mastery';
import { conceptMastery, itemsProgress, unitEvidence, unitStatus, type ScoreEvent } from '../src/lib/mastery-score';
import { caseHash, frameObservation, normalise } from '../src/lib/normalise';
import { stepStatus, statusText } from '../src/lib/pager';
import { checkData, itemRevision } from '../src/lib/revision';
import type { Case, CheckStdinCases, Item } from '../src/lib/types';
import { fakeBook, item as plainItem } from './helpers/fake-book';
import { stdinCasesItems, stdinCasesLeakFindings } from './helpers/stdin-cases-leak';

const BOOK = 'acsl';
const UNIT = 'unit-00-acsl-foundations';
const KEY = `${BOOK}/${UNIT}/exercises/sum`;
const LINES: ClientFormat = { case: 'sensitive', whitespace: 'lines', hint: 'Print exactly the lines the statement asks for.' };
const INPUTS: string[][] = [['3', '4'], ['0', '0'], ['-1', '1'], ['10', '20'], ['7', ''], ['', '5'], ['100', '1'], ['2', '2'], ['  8', '9'], ['1', '-9']];
const total = (lines: string[]) => lines.reduce((sum, line) => sum + (line.trim() === '' ? 0 : Number(line)), 0);
/** The reference program's stdout: the sum, then "done", as the exporter observes it. */
const reference = (lines: string[]) => `${total(lines)}\ndone\n`;

async function hashOf(n: number, stdout: string, key = KEY): Promise<string> {
  return caseHash(key, n, frameObservation(normalise(stdout, LINES), false, null));
}

async function stdinCases(key = KEY): Promise<Case[]> {
  return Promise.all(INPUTS.map(async (stdin, i) => ({ n: i + 1, stdin, hash: await hashOf(i + 1, reference(stdin), key) })));
}

const stdinCheck = (cpu_ms = 300): CheckStdinCases => ({
  kind: 'stdin-cases',
  match: 'line',
  cpu_ms,
  answer_format: { case: 'sensitive', whitespace: 'lines', hint: LINES.hint },
  turtle: false,
  confirmed: true,
});

function stdinItem(cases: Case[], extra: Partial<Item> = {}): Item {
  return {
    key: KEY,
    kind: 'unit',
    number: 2,
    label: 'Exercise 2',
    title: 'Sum Two Lines',
    division: ['junior'],
    stretch: false,
    concepts: ['input-parse'],
    statement_md: 'Read two lines and print their sum, then `done`.',
    starter: '',
    files: [],
    check: stdinCheck(),
    answer_visibility: 'none',
    before: [],
    cases,
    ...extra,
  };
}

const ok = (stdout: string): CaseReply => ({ status: 'ok', stdout, observation: { stdout, observed: false } });

// ---------------------------------------------------------------------------------------------

describe('the stdin-cases projection', () => {
  it('projects as cases: exactly the cases keys, the lines format and the fixtures budget', async () => {
    const item = stdinItem(await stdinCases());
    expect(hasCases(item)).toBe(true);
    const projection = checkProjection(BOOK, item) as CasesCheck;
    expect(Object.keys(projection).sort()).toEqual([...CASES_CHECK_KEYS].sort());
    expect(projection.kind).toBe('cases');
    expect(projection.format).toEqual(LINES);
    expect(projection.format.whitespace).toBe('lines'); // never a silent collapse
    expect(projection.budget_ms).toBe(caseBudget(300));
    expect(projection.budget_ms).toBe(3000);
    for (const c of projection.cases) {
      for (const k of Object.keys(c)) expect(CASE_KEYS as readonly string[]).toContain(k);
      expect(c.stdin).toBeDefined();
    }
  });

  it('takes its budget from cpu_ms: max(1 s, 10x), capped at 10 s', async () => {
    const cases = await stdinCases();
    expect(casesProjection(BOOK, stdinItem(cases, { check: stdinCheck(100) })).budget_ms).toBe(1000);
    expect(casesProjection(BOOK, stdinItem(cases, { check: stdinCheck(700) })).budget_ms).toBe(7000);
    expect(casesProjection(BOOK, stdinItem(cases, { check: stdinCheck(2000) })).budget_ms).toBe(10_000);
  });

  it('sends each case its input lines as stdin_lines', async () => {
    const projection = checkProjection(BOOK, stdinItem(await stdinCases())) as CasesCheck;
    expect(caseRequest(projection.cases[4]!)).toEqual({ n: 5, stdin_lines: ['7', ''] });
  });
});

describe('the pass rule under the lines format (the judge\'s line rule)', () => {
  it('passes the reference output and what the judge ignores: trailing spaces and blank lines', async () => {
    const projection = checkProjection(BOOK, stdinItem(await stdinCases())) as CasesCheck;
    const c = projection.cases[0]!;
    expect(await casePasses(KEY, projection.format, c, ok('7\ndone\n'))).toBe(true);
    expect(await casePasses(KEY, projection.format, c, ok('7   \ndone\t\n\n\n'))).toBe(true);
    expect(await casePasses(KEY, projection.format, c, ok('7\r\ndone\r\n'))).toBe(true);
  });

  it('fails what the judge fails: a leading blank line, joined lines, leading spaces, a changed character', async () => {
    const projection = checkProjection(BOOK, stdinItem(await stdinCases())) as CasesCheck;
    const c = projection.cases[0]!;
    for (const wrong of ['\n7\ndone\n', '7 done\n', '  7\ndone\n', '7\nDone\n', '7\n\ndone\n']) {
      expect(await casePasses(KEY, projection.format, c, ok(wrong)), JSON.stringify(wrong)).toBe(false);
    }
  });
});

describe('the revision of a stdin-cases item', () => {
  it('hashes the cases and the lines format (which enters the revision), never a check hash', async () => {
    const item = stdinItem(await stdinCases());
    const data = checkData(item);
    expect(data.kind).toBe('cases');
    expect(data.answer_format).toEqual(LINES);
    expect(data).not.toHaveProperty('hash');
    const collapse: Item = { ...item, check: { ...stdinCheck(), answer_format: { ...stdinCheck().answer_format, whitespace: 'collapse' as 'lines' } } };
    expect(itemRevision(collapse)).not.toBe(itemRevision(item));
  });

  it('changes with an input line or an expected observation, and not with the timing', async () => {
    const cases = await stdinCases();
    const item = stdinItem(cases);
    const input = stdinItem(cases.map((c, i) => (i === 2 ? { ...c, stdin: ['-1', '2'] } : c)));
    expect(itemRevision(input)).not.toBe(itemRevision(item));
    const output = stdinItem(cases.map((c, i) => (i === 2 ? { ...c, hash: `sha256:${'f'.repeat(64)}` } : c)));
    expect(itemRevision(output)).not.toBe(itemRevision(item));
    // A whitespace-only change of the reference output gives the same hash, so the same revision.
    const same = await Promise.all(INPUTS.map(async (stdin, i) => ({ n: i + 1, stdin, hash: await hashOf(i + 1, reference(stdin).replace('\n', '  \n') + '\n\n') })));
    expect(itemRevision(stdinItem(same))).toBe(itemRevision(item));
    // cpu_ms is a budget, not check data.
    expect(itemRevision(stdinItem(cases, { check: stdinCheck(900) }))).toBe(itemRevision(item));
  });
});

describe('the practice view of a stdin-cases item', () => {
  it('is a cases editor item that runs on the sample, says line by line, and shows the hint', async () => {
    const item = stdinItem(await stdinCases());
    const book = fakeBook(BOOK, [{ id: 'input-parse', name: 'Parsing input', category: 'io' }], [{ id: UNIT, items: [item] }]);
    const view = practiceView(book, UNIT).items[0]!;
    expect(view.checkKind).toBe('cases');
    expect(view.editor).toBe(true);
    expect(view.sampleRun).toBe(true);
    expect(view.checkLine).toContain('line by line');
    expect(view.checkLine).toContain('10 test inputs');
    expect(view.formatHint).toBe(LINES.hint);
    expect(view.givenBlock).toBeNull();
    expect(checkLine(item.check)).toContain('line by line');
  });
});

describe('result rows (design 015 D3: inputs and the student\'s output, never the expected output)', () => {
  it('shows a failed case\'s input lines and what the program printed', async () => {
    const projection = checkProjection(BOOK, stdinItem(await stdinCases())) as CasesCheck;
    const c: ClientTestCase = projection.cases[3]!;
    const row = caseRowText(c, false, ok('31\ndone\n'));
    expect(row).toBe('Case 4: input: 10 / 20 — ✗ — your code printed: 31 / done');
    expect(row).not.toContain('30');
    expect(caseRowText(c, true, ok('30\ndone\n'))).toBe('Case 4: input: 10 / 20 — ✓');
    expect(casesVerdictText(7, 10)).toBe('7/10 cases passed (70%).');
  });
});

// ---------------------------------------------------------------------------------------------
// Scores: the map, the strip, the pager glyph and the 80% done rule on a stdin-cases unit.

const run = (passes: number, total = 10) => Array.from({ length: total }, (_, i) => ({ n: i + 1, pass: i < passes }));
const ev = (result: string, revision: string, cases?: { n: number; pass: boolean }[]): ScoreEvent => ({
  kind: 'exercise',
  result,
  revision,
  ...(cases ? { detail: { cases } } : {}),
});

async function scoredBook() {
  const program = stdinItem(await stdinCases());
  const stretch = stdinItem(await stdinCases(`${BOOK}/${UNIT}/exercises/hard`), {
    key: `${BOOK}/${UNIT}/exercises/hard`,
    number: 9,
    label: 'Exercise 9',
    stretch: true,
  });
  const short: Item = {
    ...plainItem(`${BOOK}/${UNIT}/exercises/short`, ['base-conversion']),
    number: 3,
    label: 'Exercise 3',
    check: { kind: 'answer', hash: `sha256:${'c'.repeat(64)}`, answer_format: { case: 'sensitive', hint: 'a number' }, turtle: false, confirmed: true },
  };
  const book = fakeBook(
    BOOK,
    ['input-parse', 'base-conversion'].map((id) => ({ id, name: id, category: 'techniques' })),
    [{ id: UNIT, items: [program, short, stretch], concepts: { introduces: ['base-conversion'], practices: ['input-parse'] } }],
  );
  return { book, program, short, stretch };
}

describe('scoring a stdin-cases item', () => {
  it('scores it as a cases item (passes/10), core unless a challenge', async () => {
    const { book, program, stretch } = await scoredBook();
    const projection = masteryProjection(book);
    expect(projection.items[program.key]).toEqual({ concepts: ['input-parse'], revision: itemRevision(program), scoring: 'cases', cases: 10, core: true });
    expect(projection.items[stretch.key]!.core).toBe(false);
  });

  it('applies the 80% rule: 7/10 blocks done, 8/10 is enough, a wrong short answer blocks, a stretch never does', async () => {
    const { book, program, short } = await scoredBook();
    const projection = masteryProjection(book);
    const at = (passes: number) => ({ ...ev('partial', itemRevision(program), run(passes)), item_key: program.key });
    const answer = (result: 'pass' | 'fail') => ({ ...ev(result, itemRevision(short)), item_key: short.key });
    const status = (events: (ScoreEvent & { item_key: string })[]) => unitStatus(projection, UNIT, new Map(), itemsProgress(projection, events));
    expect(status([at(7), answer('pass')])).toBe('in-progress');
    expect(status([at(8), answer('pass')])).toBe('done');
    expect(status([at(10), answer('fail')])).toBe('in-progress');
    // The stretch item (unattempted) never blocks.
    expect(status([at(8), answer('pass')])).toBe('done');
  });

  it('moves the concept strip and the mastery map after a passing Check and after a correct short answer', async () => {
    const { book, program, short } = await scoredBook();
    const projection = masteryProjection(book);
    const rows = new Map(unitStrip(book, UNIT).map((r) => [r.id, r]));
    expect(rows.get('input-parse')!.items).toContain(program.key);
    expect(rows.get('base-conversion')!.items).toContain(short.key);
    const none = itemsProgress(projection, []);
    expect(unitEvidence(projection, UNIT, new Map(), none).get('input-parse')).toEqual({ state: 'not-started' });
    const after = itemsProgress(projection, [
      { ...ev('pass', itemRevision(program), run(10)), item_key: program.key },
      { ...ev('pass', itemRevision(short)), item_key: short.key },
    ]);
    const strip = unitEvidence(projection, UNIT, new Map(), after);
    expect(strip.get('input-parse')).toMatchObject({ state: 'percent' });
    expect(strip.get('base-conversion')).toMatchObject({ state: 'percent' });
    const map = conceptMastery(projection, new Map(), after);
    expect(map.get('input-parse')).toBeGreaterThan(0);
    expect(map.get('base-conversion')).toBeGreaterThan(0);
  });

  it('shows the pager glyph as the percentage of cases passed, 10/10 as passed', async () => {
    const { book, program } = await scoredBook();
    const scored = masteryProjection(book).items[program.key]!;
    const glyph = (passes: number) => stepStatus([ev(passes === 10 ? 'pass' : 'partial', scored.revision, run(passes))], scored);
    expect(glyph(7)).toEqual({ state: 'percent', pct: 70 });
    expect(statusText(glyph(7))).toEqual({ glyph: '70%', text: '70% of the test cases passed' });
    expect(glyph(10)).toEqual({ state: 'passed', pct: 100 });
  });
});

// ---------------------------------------------------------------------------------------------
// The structural dist/ leak check (on a fake built site).

describe('the structural leak check on dist/', () => {
  const dirs: string[] = [];
  afterAll(() => {
    for (const dir of dirs) rmSync(dir, { recursive: true, force: true });
  });

  async function fakeDist() {
    const item = stdinItem(await stdinCases());
    const book = fakeBook(BOOK, [{ id: 'input-parse', name: 'Parsing input', category: 'io' }], [{ id: UNIT, items: [item] }]);
    const dist = mkdtempSync(join(tmpdir(), 'stdin-cases-dist-'));
    dirs.push(dist);
    const anchor = itemAnchors([item])[0]!;
    const checkDir = join(dist, BOOK, UNIT, 'practice', 'check');
    mkdirSync(checkDir, { recursive: true });
    const projection = checkProjection(BOOK, item) as CasesCheck;
    const path = join(checkDir, `${anchor}.json`);
    writeFileSync(path, JSON.stringify(projection));
    return { book, dist, path, projection };
  }

  it('passes a clean build', async () => {
    const { book, dist } = await fakeDist();
    expect(stdinCasesItems([book]).length).toBe(1);
    expect(stdinCasesLeakFindings(dist, [book])).toEqual([]);
  });

  it('fails a planted fixture .out (or .in) of a converted item', async () => {
    const { book, dist } = await fakeDist();
    const fixtures = join(dist, BOOK, 'files', UNIT, 'fixtures', 'ex2');
    mkdirSync(fixtures, { recursive: true });
    writeFileSync(join(fixtures, '4.out'), '30\ndone\n');
    writeFileSync(join(fixtures, '4.in'), '10\n20\n');
    const found = stdinCasesLeakFindings(dist, [book]);
    expect(found.some((f) => f.includes('4.out'))).toBe(true);
    expect(found.some((f) => f.includes('4.in'))).toBe(true);
  });

  it('fails an expected field holding a short number, in the projection or in a case', async () => {
    const { book, dist, path, projection } = await fakeDist();
    writeFileSync(path, JSON.stringify({ ...projection, expected: '7' }));
    expect(stdinCasesLeakFindings(dist, [book])).toEqual([`${KEY}: projection field expected`]);
    writeFileSync(path, JSON.stringify({ ...projection, cases: projection.cases.map((c, i) => (i === 1 ? { ...c, expected_output: '0' } : c)) }));
    expect(stdinCasesLeakFindings(dist, [book])).toEqual([`${KEY}: case 2 field expected_output`]);
  });

  it('raises no false alarm on a short number in the statement or an input', async () => {
    const { book, dist } = await fakeDist();
    // Case 1's expected output (7) and its inputs (3, 4) are public; a structural check never reads text.
    expect(stdinCasesLeakFindings(dist, [book])).toEqual([]);
  });
});

// The demo fixture bundle has no stdin-cases item: the structural check is a no-op there.
describe('the demo bundle', () => {
  it('has no stdin-cases item', () => {
    const book = loadBook(join(import.meta.dirname, 'fixtures', 'bundles', 'demo'));
    expect(stdinCasesItems([book])).toEqual([]);
  });
});
