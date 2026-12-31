/**
 * Question variants (plan variants-001 Part 2, design 017 §3): the pure part of the mechanism in
 * `src/lib/variants.ts` and the view model's `caseForm` and `variants`.
 *
 * - the order 1 -> 2 -> ... -> N -> 1, the labels and the feedback line's denominator N - 1;
 * - each form's panel text: `givenBlock`, the stdin text exactly as the runner serialises it
 *   (`runner/py/case_norm.py` `stdin_text`), and `setup` + `expr`;
 * - `caseForm` and `variants` on real items of the exported bundles (true on a python-concepts
 *   exercise and Try-it and an ACSL exercise; false on an ACSL checkpoint question, a typed
 *   `answer` Try-it, a usaco-bronze `fixtures` exercise and a project item);
 * - `runReplyView` on every kind of reply a variant Run can get;
 * - the on-device store (an in-memory Storage, a throwing Storage, a throwing `localStorage`
 *   getter): only a pass adds, distinct numbers, a revision change discards the entry (A -> B -> A starts empty), a throw changes nothing;
 * - `observedText` and an `observe:` row's exact text (`caseRowText` itself is pinned unchanged
 *   by cases.test.ts);
 * - practice only (D4): no scoring module imports `variants.ts`.
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { loadBook, repoRoot, type LoadedBook } from '../src/lib/bundle';
import { caseRowText, givenBlock, observedText, redefinesMessage, type ClientTestCase } from '../src/lib/check-model';
import { practiceView, tryitPanels, type PracticeItem } from '../src/lib/entry';
import {
  nextCase,
  panelText,
  PRINTED_NOTHING,
  recordVariantPass,
  restartText,
  runLabel,
  runReplyView,
  TRUNCATED_NOTE,
  valuesLabel,
  variantPasses,
  VARIANTS_PREFIX,
  recordSetsTried,
  setsSummary,
  variantSummary,
  type VariantReply,
  type VariantStorage,
} from '../src/lib/variants';

// ---------------------------------------------------------------------------------------------
// The order and the labels

describe('the order and the labels (D2)', () => {
  it('moves 1 -> 2 -> ... -> N, then wraps to 1', () => {
    const seen: number[] = [1];
    for (let i = 0; i < 10; i++) seen.push(nextCase(seen.at(-1)!, 10));
    expect(seen).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 1]);
    expect(nextCase(12, 12)).toBe(1);
    expect(nextCase(11, 12)).toBe(12);
  });

  it('names the values in use and the Run label', () => {
    expect(valuesLabel(1, 10)).toBe('Values: the worked example (case 1)');
    expect(valuesLabel(4, 10)).toBe('Values: case 4 of 10');
    expect(valuesLabel(12, 12)).toBe('Values: case 12 of 12');
    expect(runLabel(1, 'Run')).toBe('Run');
    expect(runLabel(1, 'Run on the sample')).toBe('Run on the sample');
    expect(runLabel(4, 'Run')).toBe('Run on case 4');
    expect(runLabel(4, 'Run on the sample')).toBe('Run on case 4');
  });

  it('counts the feedback line over N - 1 variants (cases 2..N)', () => {
    // An aio item: nothing before "Check these values" was used once.
    const store = new Map<string, string>();
    const s = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) };
    const line = (revision?: string) => setsSummary('aio-ml', 'k', revision, 6, s);
    expect([line('r1'), line()]).toEqual([null, null]);
    recordSetsTried('aio-ml', 'k', 'r1', s);
    expect(line('r1')).toBe('Practised with other values: 0 of 5 sets right');
    recordVariantPass('aio-ml', 'k', 'r1', 3, s);
    recordSetsTried('aio-ml', 'k', 'r1', s); // keeps what passed
    expect(line('r1')).toBe('Practised with other values: 1 of 5 sets right');
    expect(setsSummary('aio-ml', 'k', 'r1', 2, s)).toBe('Practised with other values: 0 of 1 set right');
    expect(line('r2')).toBeNull(); // another revision starts again
    expect(setsSummary('aio-ml', 'k', 'r1', 1, s)).toBeNull();
    const broken = { getItem: () => { throw new Error('no'); }, setItem: () => { throw new Error('no'); } };
    expect(() => recordSetsTried('aio-ml', 'k', 'r1', broken)).not.toThrow();
    expect(setsSummary('aio-ml', 'k', 'r1', 6, broken)).toBeNull();
    expect(variantSummary([], 10)).toBe('passed 0 of 9 variants');
    expect(variantSummary([4], 10)).toBe('passed 1 of 9 variants');
    expect(variantSummary([2, 3, 10], 10)).toBe('passed 3 of 9 variants');
    expect(variantSummary([2], 2)).toBe('passed 1 of 1 variant');
    expect(variantSummary([4, 13], 12)).toBe('passed 1 of 11 variants');
  });
});

// ---------------------------------------------------------------------------------------------
// Panel text

describe('panel text: each case\'s inputs in full', () => {
  it('given-values: the case\'s Given block, as Check sends it', () => {
    const c: ClientTestCase = { n: 4, given: { ink: "'blue'", thickness: '4', side: '60' }, hash: 'h' };
    expect(panelText(c, 'given')).toBe(givenBlock(c.given!));
    expect(panelText(c, 'given')).toBe("ink = 'blue'\nthickness = 4\nside = 60\n");
  });

  it('stdin: the lines exactly as the runner makes them sys.stdin (stdin_text)', () => {
    const stdin = (lines: string[]) => panelText({ n: 2, stdin: lines, hash: 'h' }, 'stdin');
    expect(stdin(['3', '1 2 3'])).toBe('3\n1 2 3\n');
    // No input at all and one empty line differ.
    expect(stdin([])).toBe('');
    expect(stdin([''])).toBe('\n');
    // A trailing blank line and leading spaces are kept; nothing is abridged.
    expect(stdin(['a', ''])).toBe('a\n\n');
    expect(stdin(['  x', 'y  '])).toBe('  x\ny  \n');
    const long = Array.from({ length: 300 }, (_, i) => String(i));
    expect(stdin(long)).toBe(`${long.join('\n')}\n`);
  });

  it('expression: the setup lines, then the expression, each on its own line', () => {
    expect(panelText({ n: 2, expr: 'triple(0)', hash: 'h' }, 'expr')).toBe('triple(0)\n');
    expect(panelText({ n: 3, setup: 'words = ["a", "b"]\nn = 2\n', expr: 'pick(words, n)', hash: 'h' }, 'expr')).toBe(
      'words = ["a", "b"]\nn = 2\npick(words, n)\n',
    );
    expect(panelText({ n: 3, setup: 'x = 1', expr: 'f(x)', hash: 'h' }, 'expr')).toBe('x = 1\nf(x)\n');
  });
});

// ---------------------------------------------------------------------------------------------
// caseForm and variants on real items

const CONTENT = join(repoRoot(), 'site', 'content');
const books = new Map<string, LoadedBook>();
function book(id: string): LoadedBook | null {
  if (!existsSync(join(CONTENT, id))) return null;
  if (!books.has(id)) books.set(id, loadBook(join(CONTENT, id)));
  return books.get(id)!;
}

/** Every practice-page item and Try-it panel of a book, as the pages render them. */
function viewsOf(id: string): PracticeItem[] {
  const b = book(id)!;
  const out: PracticeItem[] = [];
  for (const entry of b.entries) {
    out.push(...practiceView(b, entry.record.id).items);
    out.push(...tryitPanels(b, entry.record.id).map((t) => ({ ...t.item, key: t.key })));
  }
  return out;
}

const haveContent = ['python-concepts', 'acsl', 'usaco-bronze', 'python-projects'].every((id) => existsSync(join(CONTENT, id)));

describe.skipIf(!haveContent)('caseForm and variants on real items (D1, D6)', () => {
  const find = (id: string, pred: (p: PracticeItem) => boolean, what: string): PracticeItem => {
    const found = viewsOf(id).find(pred);
    if (!found) throw new Error(`no ${what} in ${id}`);
    return found;
  };

  it('a python-concepts exercise (each form) and Try-it, and an ACSL exercise and Try-it, offer variants', () => {
    const medal = find('python-concepts', (p) => p.key === 'python-concepts/unit-03-decisions/exercises/u03e015', 'Medal Ladder');
    expect(medal).toMatchObject({ caseForm: 'given', variants: true, checkKind: 'cases', eventKind: 'exercise' });
    const call = find('python-concepts', (p) => p.key === 'python-concepts/unit-07-functions/exercises/u07e19a', 'Fix the Call Before Define');
    expect(call).toMatchObject({ caseForm: 'expr', variants: true });
    const turtle = find('python-concepts', (p) => p.key === 'python-concepts/unit-06-turtle-geometry/lesson/u06t02', 'Step Up');
    expect(turtle).toMatchObject({ caseForm: 'given', variants: true, eventKind: 'exercise' });
    const stdinTryit = find('python-concepts', (p) => p.key === 'python-concepts/unit-01-output-and-variables/lesson/u01t01', 'Welcome Reply');
    expect(stdinTryit).toMatchObject({ caseForm: 'stdin', variants: true });
    const acsl = find('acsl', (p) => p.key.includes('/exercises/') && p.cases !== null, 'an ACSL exercise');
    expect(acsl).toMatchObject({ caseForm: 'stdin', variants: true, checkKind: 'cases', sampleRun: true });
    const acslTryit = find('acsl', (p) => p.key === 'acsl/unit-00-acsl-foundations/lesson/u00t01', 'ACSL u00t01');
    expect(acslTryit).toMatchObject({ caseForm: 'stdin', variants: true });
  });

  it('an ACSL checkpoint question, a typed answer Try-it, a usaco-bronze fixtures exercise and a project item do not', () => {
    const checkpoint = find('acsl', (p) => p.key.includes('/checkpoint/') && p.cases !== null, 'an ACSL checkpoint question');
    expect(checkpoint).toMatchObject({ caseForm: 'stdin', variants: false, checkKind: 'cases', eventKind: 'checkpoint' });
    const typed = find('acsl', (p) => p.key.includes('/lesson/') && p.checkKind === 'answer', 'a typed Try-it');
    expect(typed).toMatchObject({ caseForm: null, variants: false });
    const fixtures = find('usaco-bronze', (p) => p.key.includes('/exercises/') && p.checkKind === 'fixtures', 'a fixtures exercise');
    expect(fixtures).toMatchObject({ caseForm: null, variants: false });
    for (const id of ['python-concepts', 'python-projects', 'usaco-bronze']) {
      const project = find(id, (p) => p.eventKind === 'project', `a project item`);
      expect(project.variants, project.key).toBe(false);
    }
  });

  it('every item offering variants is a case exercise or Try-it with an editor, in python-concepts or ACSL only', () => {
    for (const id of ['python-concepts', 'acsl', 'usaco-bronze', 'python-projects']) {
      for (const p of viewsOf(id)) {
        const expected = p.editor && p.checkKind === 'cases' && p.eventKind === 'exercise';
        expect(p.variants, p.key).toBe(expected);
        if (p.variants) expect(['python-concepts', 'acsl'], p.key).toContain(id);
      }
    }
  });
});

// ---------------------------------------------------------------------------------------------
// runReplyView

const reply = (extra: Partial<VariantReply> = {}): VariantReply => ({
  status: 'ok',
  stdout: '',
  stderr: '',
  truncated: false,
  segments: [],
  interrupts: 'sab',
  timing: { restart_ms: 0 },
  ...extra,
});

describe('runReplyView: what a variant Run shows, never judged (D3)', () => {
  const expr: ClientTestCase = { n: 2, expr: 'triple(0)', hash: 'h' };

  it('an expression case: the student\'s own output, then the call\'s output and value under the case heading', () => {
    const view = runReplyView(
      reply({ stdout: '12\ncalled\n', student_stdout: '12\n', observation: { stdout: 'called\n', observed: true, canonical: '0' } }),
      expr,
      'expr',
    );
    expect(view).toEqual({
      redefines: null,
      own: [{ label: 'Your code printed', text: '12\n', tone: 'output' }],
      heading: 'Case 2:',
      blocks: [
        { label: 'Output', text: 'called\n', tone: 'output' },
        { label: 'Value', text: 'triple(0) → 0', tone: 'value' },
      ],
      notes: [],
      segments: [],
    });
  });

  it('an expression case whose top-level code failed before the call: everything printed is "Output before the error"', () => {
    const view = runReplyView(reply({ status: 'error', stdout: 'setup said hi\n', stderr: 'NameError: name \'triple\' is not defined\n' }), expr, 'expr');
    expect(view.own).toEqual([]);
    expect(view.heading).toBe('Case 2:');
    expect(view.blocks).toEqual([
      { label: 'Output before the error', text: 'setup said hi\n', tone: 'output' },
      { label: 'Error', text: 'NameError: name \'triple\' is not defined\n', tone: 'error' },
    ]);
    expect(view.notes).toEqual([]);
  });

  it('an expression case whose call printed, then raised: the student\'s part apart from the call\'s', () => {
    const view = runReplyView(
      reply({ status: 'error', stdout: '12\nin the call\n', student_stdout: '12\n', stderr: 'ZeroDivisionError: division by zero\n' }),
      expr,
      'expr',
    );
    expect(view.own).toEqual([{ label: 'Your code printed', text: '12\n', tone: 'output' }]);
    expect(view.blocks).toEqual([
      { label: 'Output', text: 'in the call\n', tone: 'output' },
      { label: 'Error', text: 'ZeroDivisionError: division by zero\n', tone: 'error' },
    ]);
  });

  it('an observe: case: the output and the same "i was …" text a failed row shows', () => {
    const c: ClientTestCase = { n: 2, given: { last: '0' }, observe: 'i', hash: 'h' };
    const view = runReplyView(reply({ stdout: '0\n', observation: { stdout: '0\n', observed: true, canonical: '1' } }), c, 'given');
    expect(view.blocks).toEqual([
      { label: 'Output', text: '0\n', tone: 'output' },
      { label: 'Value', text: 'i was 1', tone: 'value' },
    ]);
    expect(view.notes).toEqual([]);
  });

  it('a turtle case: its drawing only, with no segment list and no "printed nothing" note', () => {
    const c: ClientTestCase = { n: 3, given: { run: '100', rise: '20' }, observe: 'turtle_segments()', hash: 'h' };
    const segments = [{ x1: 0, y1: 0, x2: 100, y2: 0, color: 'black', width: 1 }];
    const view = runReplyView(reply({ segments, observation: { stdout: '', observed: true, canonical: '[...]' } }), c, 'given');
    expect(view.segments).toEqual(segments);
    expect(view.notes).toEqual([]);
    expect(view.blocks).toEqual([]);
  });

  it('a redefines reply: only D2\'s message', () => {
    const c: ClientTestCase = { n: 4, given: { score: '72' }, hash: 'h' };
    const view = runReplyView(reply({ stdout: 'Gold\n', redefines: ['score'] }), c, 'given');
    expect(view).toEqual({ redefines: redefinesMessage(['score']), own: [], heading: 'Case 4:', blocks: [], notes: [], segments: [] });
  });

  it('an error, a timeout, a truncated reply, an empty run and an interrupted run with a restart', () => {
    const c: ClientTestCase = { n: 5, stdin: ['3'], hash: 'h' };
    const error = runReplyView(reply({ status: 'error', stdout: 'a\n', stderr: 'ValueError\n' }), c, 'stdin');
    expect(error.blocks).toEqual([
      { label: 'Output', text: 'a\n', tone: 'output' },
      { label: 'Error', text: 'ValueError\n', tone: 'error' },
    ]);
    const timeout = runReplyView(reply({ status: 'timeout', stderr: 'Your program ran out of time.\n' }), c, 'stdin');
    expect(timeout.blocks).toEqual([{ label: 'Stopped', text: 'Your program ran out of time.\n', tone: 'error' }]);
    expect(timeout.notes).toEqual([]);
    const truncated = runReplyView(reply({ stdout: 'x'.repeat(10), truncated: true }), c, 'stdin');
    expect(truncated.notes).toEqual([TRUNCATED_NOTE]);
    expect(runReplyView(reply(), c, 'stdin').notes).toEqual([PRINTED_NOTHING]);
    const stopped = runReplyView(reply({ status: 'interrupted', stderr: 'KeyboardInterrupt\n', interrupts: 'restart', timing: { restart_ms: 2400 } }), c, 'stdin');
    expect(stopped.heading).toBe('Case 5: stopped');
    expect(stopped.notes).toEqual(['Stopped.', 'Python had to restart to stop your program (about 2 s).']);
    expect(restartText(reply({ interrupts: 'restart', timing: { restart_ms: 100 } }))).toBe('Python had to restart to stop your program (about 1 s).');
    expect(restartText(reply())).toBeNull();
  });
});

// ---------------------------------------------------------------------------------------------
// The store

/** An in-memory `Storage`. */
function memory(): VariantStorage & { data: Map<string, string> } {
  const data = new Map<string, string>();
  return { data, getItem: (k) => data.get(k) ?? null, setItem: (k, v) => void data.set(k, String(v)) };
}

const REV = `sha256:${'a'.repeat(64)}`;
const REV2 = `sha256:${'b'.repeat(64)}`;
const KEY = 'python-concepts/unit-03-decisions/exercises/u03e015';

describe('the feedback line\'s store (D4)', () => {
  afterEach(() => {
    delete (globalThis as { localStorage?: unknown }).localStorage;
  });

  it('keeps distinct, sorted case numbers per item and revision under py4kids-variants:<book>', () => {
    const s = memory();
    expect(variantPasses('python-concepts', KEY, REV, s)).toEqual([]);
    expect(recordVariantPass('python-concepts', KEY, REV, 4, s)).toEqual([4]);
    expect(recordVariantPass('python-concepts', KEY, REV, 2, s)).toEqual([2, 4]);
    expect(recordVariantPass('python-concepts', KEY, REV, 4, s)).toEqual([2, 4]);
    expect(variantPasses('python-concepts', KEY, REV, s)).toEqual([2, 4]);
    expect([...s.data.keys()]).toEqual([`${VARIANTS_PREFIX}python-concepts`]);
    expect(JSON.parse(s.data.get(`${VARIANTS_PREFIX}python-concepts`)!)).toEqual({ [KEY]: { revision: REV, passed: [2, 4] } });
    // Another book, another key; another item, its own entry.
    recordVariantPass('acsl', 'acsl/x', REV, 3, s);
    expect(variantPasses('acsl', 'acsl/x', REV, s)).toEqual([3]);
    expect(variantPasses('python-concepts', 'acsl/x', REV, s)).toEqual([]);
  });

  it('adds only a variant case (n >= 2); the caller records only a completed pass', () => {
    const s = memory();
    expect(recordVariantPass('python-concepts', KEY, REV, 1, s)).toEqual([]);
    expect(recordVariantPass('python-concepts', KEY, REV, 0, s)).toEqual([]);
    expect(recordVariantPass('python-concepts', KEY, REV, 2.5, s)).toEqual([]);
    expect(s.data.size).toBe(0);
    // Stored junk is ignored on read.
    s.setItem(`${VARIANTS_PREFIX}python-concepts`, JSON.stringify({ [KEY]: { revision: REV, passed: [3, 'x', 1, 3, -1] } }));
    expect(variantPasses('python-concepts', KEY, REV, s)).toEqual([3]);
  });

  it('a revision change resets the item', () => {
    const s = memory();
    recordVariantPass('python-concepts', KEY, REV, 4, s);
    recordVariantPass('python-concepts', KEY, REV, 5, s);
    expect(variantPasses('python-concepts', KEY, REV2, s)).toEqual([]);
    expect(recordVariantPass('python-concepts', KEY, REV2, 3, s)).toEqual([3]);
    expect(JSON.parse(s.data.get(`${VARIANTS_PREFIX}python-concepts`)!)).toEqual({ [KEY]: { revision: REV2, passed: [3] } });
    // Reading under the old revision again discards REV2's entry in turn.
    expect(variantPasses('python-concepts', KEY, REV, s)).toEqual([]);
    expect(JSON.parse(s.data.get(`${VARIANTS_PREFIX}python-concepts`)!)).toEqual({});
  });

  it('A -> B -> A with no pass on B: reading under B discards A\'s entry, so A starts empty', () => {
    const s = memory();
    recordVariantPass('python-concepts', KEY, REV, 4, s);
    recordVariantPass('python-concepts', 'other/item', REV, 2, s);
    expect(variantPasses('python-concepts', KEY, REV2, s)).toEqual([]);
    // Only this item's stale entry is gone; another item's stays.
    expect(JSON.parse(s.data.get(`${VARIANTS_PREFIX}python-concepts`)!)).toEqual({ 'other/item': { revision: REV, passed: [2] } });
    expect(variantPasses('python-concepts', KEY, REV, s)).toEqual([]);
    // A write failing while discarding still reads as none.
    recordVariantPass('python-concepts', KEY, REV, 4, s);
    const full: VariantStorage = { getItem: s.getItem, setItem: () => { throw new Error('quota'); } };
    expect(variantPasses('python-concepts', KEY, REV2, full)).toEqual([]);
  });

  it('without a revision: nothing is read or written, and the line is hidden (null)', () => {
    const touched: string[] = [];
    const s: VariantStorage = {
      getItem: (k) => (touched.push(`get ${k}`), null),
      setItem: (k) => void touched.push(`set ${k}`),
    };
    expect(variantPasses('python-concepts', KEY, undefined, s)).toBeNull();
    expect(recordVariantPass('python-concepts', KEY, undefined, 4, s)).toBeNull();
    expect(touched).toEqual([]);
  });

  it('a throwing Storage leaves the result unchanged', () => {
    const throwing: VariantStorage = {
      getItem: () => {
        throw new Error('denied');
      },
      setItem: () => {
        throw new Error('denied');
      },
    };
    expect(variantPasses('python-concepts', KEY, REV, throwing)).toEqual([]);
    expect(recordVariantPass('python-concepts', KEY, REV, 4, throwing)).toEqual([]);
    // A write that throws (quota) returns what was read before it.
    const s = memory();
    recordVariantPass('python-concepts', KEY, REV, 2, s);
    const full: VariantStorage = { getItem: s.getItem, setItem: () => { throw new Error('quota'); } };
    expect(recordVariantPass('python-concepts', KEY, REV, 4, full)).toEqual([2]);
    expect(variantPasses('python-concepts', KEY, REV, s)).toEqual([2]);
    // Corrupt JSON reads as none.
    s.setItem(`${VARIANTS_PREFIX}python-concepts`, '{not json');
    expect(variantPasses('python-concepts', KEY, REV, s)).toEqual([]);
  });

  it('uses localStorage when no Storage is given, and a throwing localStorage getter is caught', () => {
    const s = memory();
    Object.defineProperty(globalThis, 'localStorage', { value: s, configurable: true, writable: true });
    expect(recordVariantPass('python-concepts', KEY, REV, 6)).toEqual([6]);
    expect(variantPasses('python-concepts', KEY, REV)).toEqual([6]);
    expect(s.data.has(`${VARIANTS_PREFIX}python-concepts`)).toBe(true);
    delete (globalThis as { localStorage?: unknown }).localStorage;
    Object.defineProperty(globalThis, 'localStorage', {
      get() {
        throw new Error('SecurityError: storage is disabled');
      },
      configurable: true,
    });
    expect(variantPasses('python-concepts', KEY, REV)).toEqual([]);
    expect(recordVariantPass('python-concepts', KEY, REV, 7)).toEqual([]);
  });
});

// ---------------------------------------------------------------------------------------------
// observedText

describe('observedText (extracted from caseRowText; its rows unchanged)', () => {
  it('words an observed value, and an observe: row ends with exactly that text', () => {
    const c: ClientTestCase = { n: 2, given: { last: '0' }, observe: 'i', hash: 'h' };
    expect(observedText(c, { canonical: '0' })).toBe('i was 0');
    expect(observedText({ n: 2, hash: 'h' }, {})).toBe('the value was (nothing)');
    const row = caseRowText(c, false, { status: 'ok', stdout: '', observation: { stdout: '', observed: true, canonical: '0' } });
    expect(row).toBe('Case 2: last = 0 — ✗ — your code printed: (nothing); i was 0');
    const printed = caseRowText({ ...c, n: 4, given: { last: '2' } }, false, {
      status: 'ok',
      stdout: '0\n1\n',
      observation: { stdout: '0\n1\n', observed: true, canonical: '2' },
    });
    expect(printed).toBe('Case 4: last = 2 — ✗ — your code printed: 0 / 1; i was 2');
  });
});

// ---------------------------------------------------------------------------------------------
// Practice only

describe('practice only (D4): no scoring module imports variants.ts', () => {
  const SRC = join(repoRoot(), 'site', 'src');
  for (const file of ['lib/progress.ts', 'lib/progress-io.ts', 'lib/mastery-score.ts', 'lib/pager.ts', 'scripts/toc.ts']) {
    it(file, () => {
      const text = readFileSync(join(SRC, file), 'utf-8');
      expect(text).not.toMatch(/(?:from|import)\s*\(?\s*['"][^'"]*\/variants(?:\.ts|\.js)?['"]/);
      expect(text).not.toContain(VARIANTS_PREFIX);
    });
  }
});
