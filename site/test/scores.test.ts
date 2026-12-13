/**
 * Item scores, the D5 formula with items, and unit status (design 015 D5; plan cases-001 Phase
 * D.3, D.5-D.7): per-revision bests derived from events, a stopped Check never scored, legacy
 * (revisionless) and old-revision events as history only, the 1/k formula over cards and items
 * (an unattempted item scores 0), the done rule (every core exercise >= 0.8; challenges never
 * block), and the full-unit mastery regression (every unit item at 100% and every unit card known
 * gives full bars under the unit's title, while the book-wide map does not).
 */
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadBooks, repoRoot, type LoadedBook } from '../src/lib/bundle';
import { MIN_CASES as CHECK_MIN_CASES } from '../src/lib/check-model';
import type { CardState } from '../src/lib/leitner';
import { masteryProjection, unitStrip } from '../src/lib/mastery';
import {
  bookEvidence,
  conceptMastery,
  evidenceOf,
  itemProgress,
  caseCount,
  itemsProgress,
  MIN_CASES,
  unitEvidence,
  unitStatus,
  type MasteryProjection,
  type ScoreEvent,
} from '../src/lib/mastery-score';
import { itemRevision } from '../src/lib/revision';
import type { Case, Item } from '../src/lib/types';
import { block, conceptCard, fakeBook, item, predict } from './helpers/fake-book';

const REV = `sha256:${'1'.repeat(64)}`;
const OLD = `sha256:${'2'.repeat(64)}`;
const run = (passes: number, total = 10) => Array.from({ length: total }, (_, i) => ({ n: i + 1, pass: i < passes }));
/** A Check event; `revision` null: written before revisions existed. */
const ev = (result: string, revision: string | null, cases?: { pass: boolean }[], kind = 'exercise'): ScoreEvent => ({
  kind,
  result,
  ...(revision !== null ? { revision } : {}),
  ...(cases ? { detail: { cases } } : {}),
});
const cased = { revision: REV, scoring: 'cases' as const };
const single = { revision: REV, scoring: 'check' as const };
const self = { revision: REV, scoring: 'self' as const };

describe('item bests, per revision', () => {
  it('keeps the case minimum in step with the check model', () => {
    expect(MIN_CASES).toBe(CHECK_MIN_CASES);
  });

  it('scores an item with more than ten cases over its own count (plan acsl-cases-002)', () => {
    const eleven = { ...cased, cases: 11 };
    expect(itemProgress([ev('partial', REV, run(10, 11))], eleven).best).toBeCloseTo(10 / 11);
    expect(Math.round(itemProgress([ev('partial', REV, run(10, 11))], eleven).best * 100)).toBe(91);
    expect(itemProgress([ev('pass', REV, run(11, 11))], eleven).best).toBe(1);
    // A stopped Check of an 11-case item (10 results) is never scored, even with every one passed.
    expect(itemProgress([ev('partial', REV, run(10, 10))], eleven)).toEqual({ best: 0, attempted: true, touched: true, earlier: false });
  });

  it('scores an item without its count as ten cases, as before (a page built before acsl-cases-002)', () => {
    expect(itemProgress([ev('partial', REV, run(7))], cased).best).toBe(0.7);
    expect(itemProgress([ev('partial', REV, run(10, 11))], cased).best).toBe(0);
  });

  it('reads a data-cases attribute as a count of at least ten, else the minimum', () => {
    expect(caseCount('11')).toBe(11);
    expect(caseCount('10')).toBe(10);
    expect(caseCount(undefined)).toBeUndefined();
    expect(caseCount('')).toBeUndefined();
    expect(caseCount('9')).toBeUndefined();
    expect(caseCount('10.5')).toBeUndefined();
  });

  it('scores a case item as its best passes / 10 over full runs on the current revision', () => {
    expect(itemProgress([ev('partial', REV, run(3)), ev('partial', REV, run(7)), ev('partial', REV, run(5))], cased).best).toBe(0.7);
    expect(itemProgress([ev('pass', REV, run(10))], cased).best).toBe(1);
    // print("Gold") on Medal Ladder: 1 of 10.
    expect(itemProgress([ev('partial', REV, run(1))], cased).best).toBe(0.1);
  });

  it('never scores a stopped Check (fewer than 10 case results)', () => {
    const stopped = itemProgress([ev('partial', REV, run(4, 4))], cased);
    expect(stopped).toEqual({ best: 0, attempted: true, touched: true, earlier: false });
    expect(itemProgress([ev('partial', REV, run(4, 4)), ev('partial', REV, run(2))], cased).best).toBe(0.2);
    // Nor a 1-case typed-answer-shaped event on a case item.
    expect(itemProgress([ev('pass', REV, run(1, 1))], cased).best).toBe(0);
  });

  it('scores a single-check item 1 only on a current-revision pass, never above 1 or on a partial', () => {
    expect(itemProgress([ev('fail', REV), ev('pass', REV), ev('pass', REV)], single).best).toBe(1);
    expect(itemProgress([ev('partial', REV, run(9))], single).best).toBe(0);
    expect(itemProgress([ev('fail', REV)], single)).toMatchObject({ best: 0, attempted: true });
  });

  it('scores a self-check item 1 when its latest current-revision checklist is done', () => {
    expect(itemProgress([ev('partial', REV, undefined, 'self-check'), ev('done', REV, undefined, 'self-check')], self).best).toBe(1);
    expect(itemProgress([ev('done', REV, undefined, 'self-check'), ev('partial', REV, undefined, 'self-check')], self).best).toBe(0);
    // An also_check list on an automatic item is not its check.
    expect(itemProgress([ev('done', REV, undefined, 'self-check')], single)).toMatchObject({ best: 0, attempted: false, touched: true });
  });

  it('keeps revisionless and old-revision events as history only ("earlier version")', () => {
    const legacy = itemProgress([ev('pass', null, run(1, 1))], cased);
    expect(legacy).toEqual({ best: 0, attempted: false, touched: true, earlier: true });
    expect(itemProgress([ev('pass', OLD, run(10))], cased)).toMatchObject({ best: 0, earlier: true });
    expect(itemProgress([ev('pass', null)], single)).toMatchObject({ best: 0, earlier: true });
    expect(itemProgress([ev('done', null, undefined, 'self-check')], self)).toMatchObject({ best: 0, earlier: true });
    // A new pass beside a legacy one counts; the legacy one still does not.
    expect(itemProgress([ev('pass', null), ev('pass', REV)], single).best).toBe(1);
    expect(itemProgress([ev('pass', null), ev('partial', REV, run(6))], cased).best).toBe(0.6);
  });

  it('derives every item’s progress from the store’s events, any order, other books ignored', () => {
    const projection = {
      items: { 'b/u/e/x': { concepts: ['c'], revision: REV, scoring: 'self', core: true } },
    } as unknown as MasteryProjection;
    const events = [
      { ...ev('partial', REV, undefined, 'self-check'), item_key: 'b/u/e/x', timestamp: '2026-01-02T00:00:00Z' },
      { ...ev('done', REV, undefined, 'self-check'), item_key: 'b/u/e/x', timestamp: '2026-01-01T00:00:00Z' },
      { ...ev('pass', REV), item_key: 'other/u/e/y', timestamp: '2026-01-01T00:00:00Z' },
    ];
    const progress = itemsProgress(projection, events);
    expect([...progress.keys()]).toEqual(['b/u/e/x']);
    expect(progress.get('b/u/e/x')!.best).toBe(0); // the later checklist is not done
  });
});

describe('the D5 formula with items', () => {
  const at = '2026-10-07T00:00:00.000Z';
  const known = (key: string): [string, CardState] => [key, { key, book: 'b', box: 3, due: at, updated_at: at }];
  const items = {
    i1: { concepts: ['x'], revision: REV, scoring: 'cases' as const, core: true },
    i2: { concepts: ['x', 'y'], revision: REV, scoring: 'check' as const, core: true },
  };

  it('weighs each item 1/k with its best, and an unattempted item 0', () => {
    // card a (1), i1 (1) at 0.7, i2 (1/2) unattempted: (1 + 0.7) / 2.5.
    const progress = new Map([['i1', itemProgress([ev('partial', REV, run(7))], cased)]]);
    const e = evidenceOf(['a'], { a: ['x'] }, new Map([known('a')]), { keys: ['i1', 'i2'], items, progress });
    expect(e.state).toBe('percent');
    expect(e.state === 'percent' && e.share).toBeCloseTo(1.7 / 2.5, 12);
  });

  it('is "not started" until a card is reviewed or an item attempted on its current revision', () => {
    const legacyOnly = new Map([['i1', itemProgress([ev('pass', null)], cased)]]);
    expect(evidenceOf([], {}, new Map(), { keys: ['i1'], items, progress: legacyOnly })).toEqual({ state: 'not-started' });
    expect(evidenceOf([], {}, new Map(), { keys: [], items, progress: legacyOnly })).toEqual({ state: 'no-practice' });
    const tried = new Map([['i1', itemProgress([ev('fail', REV, run(0))], cased)]]);
    expect(evidenceOf([], {}, new Map(), { keys: ['i1'], items, progress: tried })).toEqual({ state: 'percent', share: 0 });
  });
});

// ---------------------------------------------------------------------------------------------
// A unit-3-like book: case items, a single-check item, a self-check item, a challenge, and cards.

const PC = 'python-concepts';
const U3 = `${PC}/unit-03-decisions`;
const casesOf = (): Case[] => Array.from({ length: 10 }, (_, i) => ({ n: i + 1, given: { score: String(100 - i * 7) }, hash: `sha256:${String(i).repeat(64)}` }));
const caseItem = (key: string, concepts: string[], extra: Partial<Item> = {}): Item => ({
  ...item(key, concepts),
  check: { kind: 'expected-output', hash: `sha256:${'e'.repeat(64)}`, answer_format: { case: 'sensitive', hint: 'one line' }, turtle: false, confirmed: true },
  given: { names: ['score'], block: 'score = 100\n', body: '' },
  cases: casesOf(),
  ...extra,
});
const singleItem = (key: string, concepts: string[]): Item => ({
  ...item(key, concepts),
  check: { kind: 'asserts', source: 'assert f(1) == 1\n', functions: ['f'], turtle: false, confirmed: true },
});
const code1 = block(`${U3}/lesson/code1`, ['if-statement', 'comparison']);
const code2 = block(`${U3}/lesson/code2`, ['else', 'if-statement']);
const unit3Items = [
  caseItem(`${U3}/exercises/medal`, ['if-statement', 'elif', 'comparison']),
  caseItem(`${U3}/exercises/border`, ['else', 'comparison']),
  singleItem(`${U3}/exercises/judge`, ['if-statement', 'bool']),
  item(`${U3}/exercises/reflect`, ['bool']), // self-check
  { ...caseItem(`${U3}/exercises/closed`, ['bool', 'elif']), kind: 'challenge' as const, stretch: true },
];
const book = fakeBook(
  PC,
  ['variable', 'comparison', 'bool', 'if-statement', 'else', 'elif'].map((id) => ({ id, name: id, category: 'decisions' })),
  [
    {
      id: 'unit-01',
      blocks: [block(`${PC}/unit-01/lesson/v`, ['variable', 'comparison'])],
      cards: [predict(`${PC}/unit-01/lesson/v`)],
      items: [caseItem(`${PC}/unit-01/exercises/e1`, ['comparison', 'if-statement'])],
      concepts: { introduces: ['variable'], practices: [] },
    },
    {
      id: 'unit-03',
      blocks: [code1, code2],
      cards: [predict(code1.key), predict(code2.key), conceptCard(PC, 'bool', 'bool')],
      items: unit3Items,
      concepts: { introduces: ['bool', 'if-statement', 'else', 'elif'], practices: ['comparison', 'variable'] },
    },
  ],
);

/** Every event that gives each item its full score on its current revision. */
function fullMarks(b: LoadedBook, entryId: string): (ScoreEvent & { item_key: string })[] {
  const entry = b.entries.find((e) => e.record.id === entryId)!;
  return entry.data.items.map((it) => {
    const revision = itemRevision(it);
    if (it.cases !== undefined && it.cases.length > 0) return { ...ev('pass', revision, run(it.cases.length, it.cases.length)), item_key: it.key };
    if (it.check.kind === 'self-check') return { ...ev('done', revision, undefined, 'self-check'), item_key: it.key };
    return { ...ev('pass', revision), item_key: it.key };
  });
}

/** Every card of the entry known (box 3). */
function allKnown(b: LoadedBook, entryId: string): Map<string, CardState> {
  const at = '2026-10-07T00:00:00.000Z';
  const entry = b.entries.find((e) => e.record.id === entryId)!;
  return new Map(entry.data.cards.map((c) => [c.key, { key: c.key, book: b.id, box: 3, due: at, updated_at: at }]));
}

describe('the projection carries items', () => {
  const projection = masteryProjection(book);

  it('gives each item its concepts, revision, scoring and core flag', () => {
    expect(projection.items[`${U3}/exercises/medal`]).toEqual({
      concepts: ['if-statement', 'elif', 'comparison'],
      revision: itemRevision(unit3Items[0]!),
      scoring: 'cases',
      cases: 10,
      core: true,
    });
    expect(projection.items[`${U3}/exercises/judge`]!.scoring).toBe('check');
    expect(projection.items[`${U3}/exercises/reflect`]!.scoring).toBe('self');
    expect(projection.items[`${U3}/exercises/closed`]!.core).toBe(false);
    expect(projection.entry_items['unit-03']).toEqual(unit3Items.map((i) => i.key));
    expect(projection.unit_items['unit-03']!['bool']).toEqual([`${U3}/exercises/judge`, `${U3}/exercises/reflect`, `${U3}/exercises/closed`]);
    // The strip rows carry the same unit-scoped items.
    const rows = new Map(unitStrip(book, 'unit-03').map((r) => [r.id, r]));
    expect(rows.get('elif')!.items).toEqual([`${U3}/exercises/medal`, `${U3}/exercises/closed`]);
    expect(rows.get('variable')!.items).toEqual([]);
  });
});

describe('full-unit mastery regression', () => {
  it('shows full bars under unit 3’s title when every unit-3 item is at 100% and every unit-3 card is known', () => {
    const projection = masteryProjection(book);
    const states = allKnown(book, 'unit-03');
    const progress = itemsProgress(projection, fullMarks(book, 'unit-03'));
    const strip = unitEvidence(projection, 'unit-03', states, progress);
    for (const [id, e] of strip) {
      if (id === 'variable') expect(e).toEqual({ state: 'no-practice' }); // no unit-3 evidence at all
      else expect(e, id).toEqual({ state: 'percent', share: 1 });
    }
    // Book-wide, unit 1's unattempted evidence keeps the map below full.
    const map = conceptMastery(projection, states, progress);
    expect(map.get('comparison')).toBeLessThan(1);
    expect(map.get('else')).toBe(1);
    expect(unitStatus(projection, 'unit-03', states, progress)).toBe('done');
  });

  it('does not count earlier-version passes toward the bars', () => {
    const projection = masteryProjection(book);
    const legacy = fullMarks(book, 'unit-03').map(({ revision: _r, ...e }) => e);
    const progress = itemsProgress(projection, legacy);
    const strip = unitEvidence(projection, 'unit-03', new Map(), progress);
    expect(strip.get('elif')).toEqual({ state: 'not-started' });
    expect(unitStatus(projection, 'unit-03', new Map(), progress)).toBe('in-progress');
    expect(bookEvidence(projection, new Map(), progress).get('elif')).toEqual({ state: 'not-started' });
  });
});

describe('unit status (the done rule)', () => {
  const projection = masteryProjection(book);
  const key = (name: string) => `${U3}/exercises/${name}`;
  const progressOf = (events: (ScoreEvent & { item_key: string })[]) => itemsProgress(projection, events);
  const at = (name: string, passes: number) => ({ ...ev('partial', projection.items[key(name)]!.revision, run(passes)), item_key: key(name) });
  const core = (medal: number, border: number) => [
    at('medal', medal),
    at('border', border),
    { ...ev('pass', projection.items[key('judge')]!.revision), item_key: key('judge') },
    { ...ev('done', projection.items[key('reflect')]!.revision, undefined, 'self-check'), item_key: key('reflect') },
  ];

  it('is done when every core exercise is at least 80%, the challenge untouched', () => {
    expect(unitStatus(projection, 'unit-03', new Map(), progressOf(core(8, 10)))).toBe('done');
  });

  it('is in progress when one core exercise is below 80%, or a core exercise is unattempted', () => {
    expect(unitStatus(projection, 'unit-03', new Map(), progressOf(core(7, 10)))).toBe('in-progress');
    expect(unitStatus(projection, 'unit-03', new Map(), progressOf(core(10, 10).slice(1)))).toBe('in-progress');
    // A challenge at 100% does not stand in for a core exercise.
    expect(unitStatus(projection, 'unit-03', new Map(), progressOf([at('closed', 10)]))).toBe('in-progress');
  });

  it('is in progress once a card is reviewed, and not started with nothing', () => {
    const t = '2026-10-07T00:00:00.000Z';
    const card = `${code1.key}#predict`;
    expect(unitStatus(projection, 'unit-03', new Map([[card, { key: card, book: PC, box: 1, due: t, updated_at: t }]]), new Map())).toBe('in-progress');
    expect(unitStatus(projection, 'unit-03', new Map(), new Map())).toBe('not-started');
  });

  it('applies the 80% rule to an item\'s own count: 8/11 is not done, 9/11 is (plan acsl-cases-002)', () => {
    const elevenProjection: MasteryProjection = {
      ...projection,
      items: { ...projection.items, [key('medal')]: { ...projection.items[key('medal')]!, cases: 11 } },
    };
    const of11 = (passes: number) =>
      core(10, 10).map((e) => (e.item_key === key('medal') ? { ...e, detail: { cases: run(passes, 11) } } : e));
    expect(unitStatus(elevenProjection, 'unit-03', new Map(), itemsProgress(elevenProjection, of11(8)))).toBe('in-progress');
    expect(unitStatus(elevenProjection, 'unit-03', new Map(), itemsProgress(elevenProjection, of11(9)))).toBe('done');
  });

  it('never counts a stopped Check toward done', () => {
    const stopped = core(10, 10).map((e) => (e.item_key === key('medal') ? { ...e, detail: { cases: run(8, 8) } } : e));
    expect(unitStatus(projection, 'unit-03', new Map(), progressOf(stopped))).toBe('in-progress');
  });
});

const CONTENT = join(repoRoot(), 'site', 'content');
describe.skipIf(!existsSync(CONTENT))('real python-concepts unit 3', () => {
  it('shows full bars under unit 3’s title when every unit-3 item is at 100% and every unit-3 card is known', () => {
    const real = loadBooks({ contentDir: CONTENT }).find((b) => b.id === PC);
    if (!real) return;
    const unit = real.entries.find((e) => e.record.id.startsWith('unit-03'));
    if (!unit) return;
    const projection = masteryProjection(real);
    const progress = itemsProgress(projection, fullMarks(real, unit.record.id));
    const strip = unitEvidence(projection, unit.record.id, allKnown(real, unit.record.id), progress);
    for (const [id, e] of strip) if (e.state !== 'no-practice') expect(e, id).toEqual({ state: 'percent', share: 1 });
    expect(unitStatus(projection, unit.record.id, allKnown(real, unit.record.id), progress)).toBe('done');
  });
});
