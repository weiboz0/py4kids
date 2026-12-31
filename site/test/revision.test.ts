/**
 * Check revisions (design 015 D5 "Revisions"; plan cases-001 Phase D.1, D.7): the canonical JSON,
 * golden values computed independently (Python's `json.dumps(sort_keys=True)` + `hashlib`, in
 * test/fixtures/revisions/golden.json), stability across the 2.1.0 -> 2.2.0 rebuild (including an
 * authored `answer_format` with `whitespace` and `aliases`, and key order changes), the change a
 * test-case conversion makes, and the revision in every projection that carries it.
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadBook, loadBooks, repoRoot } from '../src/lib/bundle';
import { CASES_CHECK_KEYS } from '../src/lib/check-model';
import { checkProjection, itemRoutes } from '../src/lib/checks';
import { practiceView } from '../src/lib/entry';
import { masteryProjection } from '../src/lib/mastery';
import { canonicalJson, checkData, itemRevision } from '../src/lib/revision';
import type { Item } from '../src/lib/types';

const DIR = join(import.meta.dirname, 'fixtures', 'revisions');
const read = <T>(name: string) => JSON.parse(readFileSync(join(DIR, name), 'utf-8')) as T;
const v210 = read<{ schema_version: string; items: Item[] }>('items-2.1.0.json');
const v220 = read<{ schema_version: string; items: Item[] }>('items-2.2.0.json');
const v300 = read<{ schema_version: string; items: Item[] }>('items-3.0.0.json');
const v310 = read<{ schema_version: string; items: Item[] }>('items-3.1.0.json');
const v320 = read<{ schema_version: string; items: Item[] }>('items-3.2.0.json');
const golden = read<Record<'2.1.0' | '2.2.0' | '3.0.0' | '3.1.0' | '3.2.0', Record<string, string>>>('golden.json');
const MEDAL = 'python-concepts/unit-03-decisions/exercises/medal';

describe('canonical JSON', () => {
  it('sorts keys at every depth, keeps array order, and has no insignificant whitespace', () => {
    expect(canonicalJson({ b: 1, a: [{ d: 'x', c: null }, 2], e: 'é\n' })).toBe('{"a":[{"c":null,"d":"x"},2],"b":1,"e":"é\\n"}');
  });

  it('omits only absent or empty top-level check fields; values inside a field are kept', () => {
    const item = v210.items.find((i) => i.check.kind === 'self-check')!;
    expect(checkData(item)).toEqual({ kind: 'self-check' }); // no files, no format
    const withEmpty: Item = {
      ...v220.items.find((i) => i.key === MEDAL)!,
      cases: v220.items.find((i) => i.key === MEDAL)!.cases!.map((c) => ({ ...c, stdin: [''] })),
    };
    const data = checkData(withEmpty);
    expect((data.cases as { stdin: string[] }[])[0]!.stdin).toEqual(['']);
  });
});

describe('revision stability across the 2.1.0 -> 2.2.0 rebuild', () => {
  it('matches the independently computed golden revisions', () => {
    for (const [version, file] of [['2.1.0', v210], ['2.2.0', v220]] as const) {
      expect(file.schema_version).toBe(version);
      for (const item of file.items) expect(itemRevision(item), `${version} ${item.key}`).toBe(golden[version][item.key]);
    }
  });

  it('keeps every unchanged item byte-identical, including an authored answer_format', () => {
    const before = new Map(v210.items.map((i) => [i.key, itemRevision(i)]));
    for (const item of v220.items) {
      if (item.key === MEDAL) continue;
      expect(itemRevision(item), item.key).toBe(before.get(item.key));
    }
    const authored = v220.items.find((i) => i.key.endsWith('/e1'))!;
    expect(authored.check.kind === 'expected-output' && authored.check.answer_format).toEqual({
      aliases: { 'Gold!': 'Gold' },
      whitespace: 'exact',
      hint: 'two lines',
      case: 'sensitive',
    });
    // A default filled in would change it: the authored fields are hashed exactly as written.
    const filled: Item = {
      ...v210.items.find((i) => i.key.endsWith('/e2'))!,
    };
    if (filled.check.kind !== 'expected-output') throw new Error('fixture');
    const withDefault: Item = { ...filled, check: { ...filled.check, answer_format: { ...filled.check.answer_format, whitespace: 'collapse' } } };
    expect(itemRevision(withDefault)).not.toBe(itemRevision(filled));
  });

  it('changes when test cases are added (a pass before cases is an earlier version)', () => {
    const old = v210.items.find((i) => i.key === MEDAL)!;
    const cased = v220.items.find((i) => i.key === MEDAL)!;
    expect(itemRevision(cased)).not.toBe(itemRevision(old));
    expect(checkData(cased).kind).toBe('cases');
    // Any case input or hash changes it.
    const edited: Item = { ...cased, cases: cased.cases!.map((c, i) => (i === 3 ? { ...c, given: { score: '41' } } : c)) };
    expect(itemRevision(edited)).not.toBe(itemRevision(cased));
  });

  it('is sha256: + 64 hex digits', () => {
    for (const item of v220.items) expect(itemRevision(item)).toMatch(/^sha256:[0-9a-f]{64}$/);
  });
});

describe('revision stability across the 2.2.0 -> 3.0.0 step (plan tryit-001 B.7)', () => {
  it('keeps every existing item byte-identical; a Try-it item gets its own revision', () => {
    expect(v300.schema_version).toBe('3.0.0');
    for (const item of v300.items) {
      if (item.kind === 'try-it') continue;
      expect(itemRevision(item), item.key).toBe(golden['2.2.0'][item.key]);
      expect(golden['3.0.0'][item.key]).toBe(golden['2.2.0'][item.key]);
    }
    expect(Object.keys(golden['3.0.0']).sort()).toEqual(Object.keys(golden['2.2.0']).sort());
    const tryit = v300.items.find((i) => i.kind === 'try-it')!;
    expect(tryit.block).toBe(`${tryit.key}#panel`);
    // `block` is not check data: the revision is the same without it.
    expect(itemRevision(tryit)).toBe(itemRevision({ ...tryit, block: undefined }));
  });
});

describe('revision stability across the 3.0.0 -> 3.1.0 rebuild (plan acsl-cases-001; first written as 2.2.0 -> 2.3.0)', () => {
  const SUM = 'acsl/unit-00-acsl-foundations/exercises/sum';
  const FIX = 'acsl/unit-04-prefix-infix-postfix/exercises/ex3';

  it('matches the independently computed golden revisions, stdin-cases and fixtures items included', () => {
    expect(v310.schema_version).toBe('3.1.0');
    for (const item of v310.items) expect(itemRevision(item), item.key).toBe(golden['3.1.0'][item.key]);
  });

  it('keeps every 3.0.0 item byte-identical: the schema step changes no revision', () => {
    const before = new Map(v300.items.map((i) => [i.key, itemRevision(i)]));
    for (const item of v310.items) if (before.has(item.key)) expect(itemRevision(item), item.key).toBe(before.get(item.key));
  });

  it('puts a stdin-cases item\'s cases and lines format in its check data, and no hash or timing', () => {
    const sum = v310.items.find((i) => i.key === SUM)!;
    const data = checkData(sum);
    expect(Object.keys(data).sort()).toEqual(['answer_format', 'cases', 'kind']);
    expect(data.kind).toBe('cases');
    expect(data.answer_format).toEqual({ case: 'sensitive', whitespace: 'lines', hint: 'Print exactly the lines the statement asks for.' });
    // An unconverted fixtures item keeps its paths-and-match revision data.
    expect(Object.keys(checkData(v310.items.find((i) => i.key === FIX)!)).sort()).toEqual(['cases', 'kind', 'match']);
  });

  it('changes with a changed input line or expected observation; a changed timing changes nothing', () => {
    const sum = v310.items.find((i) => i.key === SUM)!;
    const line: Item = { ...sum, cases: sum.cases!.map((c, i) => (i === 0 ? { ...c, stdin: ['0', '1'] } : c)) };
    expect(itemRevision(line)).not.toBe(itemRevision(sum));
    const observed: Item = { ...sum, cases: sum.cases!.map((c, i) => (i === 9 ? { ...c, hash: `sha256:${'0'.repeat(64)}` } : c)) };
    expect(itemRevision(observed)).not.toBe(itemRevision(sum));
    if (sum.check.kind !== 'stdin-cases') throw new Error('fixture');
    const timed: Item = { ...sum, check: { ...sum.check, cpu_ms: 1200 } };
    expect(itemRevision(timed)).toBe(itemRevision(sum));
  });
});

describe('the revision in the projections', () => {
  const book = loadBook(join(import.meta.dirname, 'fixtures', 'bundles', 'demo'));

  it('is in every check projection, the practice page and mastery.json, and they agree', () => {
    const mastery = masteryProjection(book);
    for (const route of itemRoutes([book])) {
      const revision = itemRevision(route.item);
      expect(checkProjection(book.id, route.item).revision).toBe(revision);
      expect(mastery.items[route.item.key]!.revision).toBe(revision);
    }
    for (const entry of book.entries) {
      if (entry.data.items.length === 0) continue;
      for (const item of practiceView(book, entry.record.id).items) {
        expect(item.revision).toBe(itemRevision(entry.data.items.find((i) => i.key === item.key)!));
      }
    }
  });

  it('is one of the cases projection’s keys', () => {
    expect(CASES_CHECK_KEYS).toContain('revision');
    const cased = v220.items.find((i) => i.key === MEDAL)!;
    const projection = checkProjection('python-concepts', cased);
    expect(Object.keys(projection).sort()).toEqual([...CASES_CHECK_KEYS].sort());
    expect(projection.revision).toBe(golden['2.2.0'][MEDAL]);
  });
});

const CONTENT = join(repoRoot(), 'site', 'content');
describe.skipIf(!existsSync(CONTENT))('real bundles', () => {
  it('gives every item a well-formed revision, the same in its projection and mastery.json', () => {
    for (const book of loadBooks({ contentDir: CONTENT })) {
      const mastery = masteryProjection(book);
      for (const route of itemRoutes([book])) {
        const revision = itemRevision(route.item);
        expect(revision).toMatch(/^sha256:[0-9a-f]{64}$/);
        expect(mastery.items[route.item.key]!.revision, route.item.key).toBe(revision);
      }
    }
  });
});

describe('revision stability across the 3.1.0 -> 3.2.0 rebuild (plan acsl-cases-002: ten cases a minimum)', () => {
  const ELEVEN = 'acsl/unit-07-lisp/exercises/ex4';

  it('matches the independently computed golden revisions, an 11-case item included', () => {
    expect(v320.schema_version).toBe('3.2.0');
    for (const item of v320.items) expect(itemRevision(item), item.key).toBe(golden['3.2.0'][item.key]);
    expect(v320.items.find((i) => i.key === ELEVEN)!.cases).toHaveLength(11);
  });

  it('keeps every 3.1.0 item byte-identical: the schema step changes no revision', () => {
    const before = new Map(v310.items.map((i) => [i.key, itemRevision(i)]));
    for (const item of v320.items) if (before.has(item.key)) expect(itemRevision(item), item.key).toBe(before.get(item.key));
    expect(v320.items.filter((i) => before.has(i.key))).toHaveLength(v310.items.length);
  });

  it('puts every case of an item in its check data: an eleventh case changes the revision', () => {
    const eleven = v320.items.find((i) => i.key === ELEVEN)!;
    expect(itemRevision(eleven)).not.toBe(itemRevision({ ...eleven, cases: eleven.cases!.slice(0, 10) }));
  });
});

describe('an aio item with program cases (schema 3.5.0; plan aio-006; design 019 D12)', () => {
  const part = { index: 0, what: 'gaps', observe: 'gaps', rounding: { decimals: 4 }, strict: 'float', container: 'array' as const };
  const item = {
    key: 'aio-ml/01-F1-demo/p03/c1',
    kind: 'practice',
    files: [],
    check: { kind: 'program-cases', turtle: false, confirmed: false },
    cases: [{ n: 1, set: 1, part: 0, hash: `sha256:${'1'.repeat(64)}` }],
    single_set: true,
    completion: 'cases+checklist',
    also_check: ['a sentence'],
    program: {
      given: 'a = 1\n',
      editor: 'gaps = ...\n',
      placeholders: [{ target: 'gaps', source: '...' }],
      sets: [{ set: 1 }, { set: 2, replace: [{ target: 'a', expected: '1', source: '2' }] }],
      parts: [part],
      forbid: [{ banned: ['for'], scope: 'editor' }],
      bans: ['Your code may not use a `for` loop.'],
      presence: [{ name: 'preds', kind: 'array' }],
    },
  } as unknown as Item;
  const program = item.program!;
  const withProgram = (change: object): Item => ({ ...item, program: { ...program, ...change } });

  it('covers every grading field, the presence checks and the checklist', () => {
    const changed: Record<string, Item> = {
      'a hash': { ...item, cases: [{ ...item.cases![0]!, hash: `sha256:${'2'.repeat(64)}` }] },
      'the checklist': { ...item, also_check: ['another sentence'] },
      'no checklist': { ...item, also_check: undefined },
      'the given code': withProgram({ given: 'a = 2\n' }),
      placeholders: withProgram({ placeholders: [] }),
      sets: withProgram({ sets: [{ set: 1 }] }),
      setup: withProgram({ sets: [program.sets[0], { set: 2, arguments: [{ target: 'v', source: '1' }], setup: 'w = v' }] }),
      forbid: withProgram({ forbid: [{ banned: ['for', 'while'], scope: 'editor' }] }),
      'no forbid': withProgram({ forbid: undefined }),
      presence: withProgram({ presence: [{ name: 'preds', kind: 'list' }] }),
      ...Object.fromEntries(
        [{ observe: 'gaps + 0' }, { rounding: { digits: 4 } }, { rounding: undefined }, { strict: 'float64' }, { container: undefined }, { raises: 'ValueError' }].map((change) => [
          JSON.stringify(change),
          withProgram({ parts: [{ ...part, ...change }] }),
        ]),
      ),
    };
    const seen = new Map([[itemRevision(item), 'the item itself']]);
    for (const [name, other] of Object.entries(changed)) {
      expect(seen.get(itemRevision(other)), name).toBeUndefined();
      seen.set(itemRevision(other), name);
    }
  });

  it('leaves out what is only shown', () => {
    for (const change of [{ editor: 'gaps = ...  # here\n' }, { bans: ['No loops.'] }, { parts: [{ ...part, what: 'the gaps' }] }]) {
      expect(itemRevision(withProgram(change)), JSON.stringify(change)).toBe(itemRevision(item));
    }
  });

  it('adds nothing to an item without a program', () => {
    const medal = v320.items.find((i) => i.cases !== undefined)!;
    expect(Object.keys(checkData({ ...medal, also_check: ['x'] })).sort()).toEqual(Object.keys(checkData(medal)).sort());
    expect(itemRevision({ ...medal, also_check: ['x'] })).toBe(itemRevision(medal));
  });
});
