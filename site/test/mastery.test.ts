/**
 * Concept progress (plan 103 "Mastery map and cards (D8)"; design 015 D5; plan site-ux-001
 * Phase F): attribution, 1/k weighting on python-concepts-like multi-concept cards, the map
 * with every concept and no threshold, the projection's unit-scoped cards, and the unit strip
 * (unit scope, qualified ids from an aio book and a contest book, the anchor fallbacks, both
 * empty states).
 */
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadBooks, repoRoot } from '../src/lib/bundle';
import type { CardState } from '../src/lib/leitner';
import {
  attribution,
  conceptMastery,
  mapConceptState,
  masteryMap,
  masteryProjection,
  OTHER_BOOKS_GROUP,
  resolveConcept,
  stripRowState,
  unitStrip,
} from '../src/lib/mastery';
import * as mastery from '../src/lib/mastery';
import { bookEvidence, evidenceOf, evidenceText, unitEvidence } from '../src/lib/mastery-score';
import { lessonTree } from '../src/lib/sections';
import type { Block, Concept } from '../src/lib/types';
import { block, conceptCard, fakeBook, item, predict } from './helpers/fake-book';

const ids = Array.from({ length: 17 }, (_, i) => `c${i + 1}`);
const concepts: Concept[] = [
  ...ids.map((id, i) => ({ id, name: `Concept ${id}`, category: i < 10 ? 'basics' : 'loops' })),
  { id: 'glossed', name: 'Glossed', category: 'words' },
];
const B = 'pc';
const big = block(`${B}/unit-01/lesson/big`, ids); // one block carrying 17 concept ids
const soloA = block(`${B}/unit-01/lesson/solo-a`, ['c1']);
const soloB = block(`${B}/unit-01/lesson/solo-b`, ['c1', 'c1']); // duplicates count once
const book = fakeBook(B, concepts, [
  {
    id: 'unit-01',
    blocks: [big, soloA, soloB],
    cards: [predict(big.key), predict(soloA.key), predict(soloB.key, 'flip'), conceptCard(B, 'glossed', 'Glossed')],
    items: [
      item(`${B}/unit-01/exercises/e1`, ['c2', 'c4', 'c5', 'c6', 'c3']),
      item(`${B}/unit-01/exercises/e2`, ['c2', 'c4', 'c5', 'c6']),
      item(`${B}/unit-01/exercises/e3`, ['c5', 'glossed', 'glossed']),
    ],
  },
]);
const at = '2026-10-07T00:00:00.000Z';
const state = (key: string, box: number, b = B): CardState => ({ key, book: b, box, due: at, updated_at: at });
const known = (...keys: string[]) => new Map<string, CardState>(keys.map((key) => [key, state(key, 3)]));
const P17 = `${big.key}#predict`;
const P1a = `${soloA.key}#predict`;
const P1b = `${soloB.key}#predict`;

describe('attribution', () => {
  it('takes a predict card from its block, a concept card from its concept, items from their concepts', () => {
    const { cards, items } = attribution(book);
    expect(cards.get(P17)).toEqual(ids);
    expect(cards.get(P1b)).toEqual(['c1']);
    expect(cards.get(`${B}/back-matter/glossary/glossed`)).toEqual(['glossed']);
    expect(items.get('c5')).toBe(3);
    expect(items.get('glossed')).toBe(1);
  });
});

describe('the map without a threshold', () => {
  const shown = () => new Map(masteryMap(book).groups.flatMap((g) => g.concepts.map((c) => [c.id, c] as const)));

  it('has no MIN_ATTRIBUTED and no mode', () => {
    expect('MIN_ATTRIBUTED' in mastery).toBe(false);
    for (const g of masteryMap(book).groups) for (const c of g.concepts) expect('mode' in c).toBe(false);
  });

  it('lists every registry concept, however little evidence it has', () => {
    const map = shown();
    expect([...map.keys()].sort()).toEqual(concepts.map((c) => c.id).sort());
    expect(map.get('c1')).toMatchObject({ cards: 3, items: 0 });
    expect(map.get('c3')).toMatchObject({ cards: 1, items: 1 }); // the old N = 3 dropped it
    expect(map.get('glossed')).toMatchObject({ cards: 1, items: 1 });
  });

  it('lists a concept with no attributed evidence at all', () => {
    const bare = fakeBook(B, [{ id: 'lonely', name: 'Lonely', category: 'basics' }], [{ id: 'unit-01' }]);
    expect(masteryMap(bare).groups).toEqual([
      { category: 'basics', concepts: [{ id: 'lonely', name: 'Lonely', cards: 0, items: 0, introduced: null, practisedIn: [], exercises: [], tryits: [] }] },
    ]);
    const projection = masteryProjection(bare);
    expect(projection.concepts).toEqual(['lonely']);
    expect(bookEvidence(projection, new Map()).get('lonely')).toEqual({ state: 'no-practice' });
  });

  it('groups by registry category, in registry order, then concepts from other books', () => {
    const withLoops = fakeBook(B, concepts, [
      { id: 'unit-01', concepts: { introduces: ['c11'], practices: ['c1', 'other-book:thing'] } },
    ]);
    expect(masteryMap(withLoops).groups.map((g) => g.category)).toEqual(['basics', 'loops', 'words', OTHER_BOOKS_GROUP]);
  });

  it('links where a concept is introduced and practised, and each unit’s practice page with its exercise count', () => {
    const units = fakeBook(B, concepts, [
      { id: 'unit-01', concepts: { introduces: ['c1'], practices: [] }, items: [item(`${B}/unit-01/exercises/e1`, ['c1'])] },
      {
        id: 'unit-02',
        concepts: { introduces: [], practices: ['c1'] },
        items: [item(`${B}/unit-02/exercises/e1`, ['c1']), { ...item(`${B}/unit-02/exercises/e2`, ['c1']), label: 'Exercise 2' }],
      },
      { id: 'checkpoint-01', kind: 'checkpoint', concepts: { introduces: [], practices: ['c1'] }, items: [item(`${B}/checkpoint-01/q/e1`, ['c1'])] },
    ]);
    const c1 = masteryMap(units).groups[0]!.concepts.find((c) => c.id === 'c1')!;
    expect(c1.introduced).toEqual({ href: '/pc/unit-01/', label: 'Unit 1' });
    expect(c1.practisedIn.map((p) => p.href)).toEqual(['/pc/unit-02/', '/pc/checkpoint-01/']);
    // Unit exercises only: one link per unit, to its practice page, with the count.
    expect(c1.exercises).toEqual([
      { practice: { href: '/pc/unit-01/practice/', label: 'Unit 1' }, count: 1 },
      { practice: { href: '/pc/unit-02/practice/', label: 'Unit 2' }, count: 2 },
    ]);
  });
});

describe('1/k weighting', () => {
  const projection = masteryProjection(book);

  it('projects every card and every concept', () => {
    expect(Object.keys(projection.cards).sort()).toEqual([P17, P1a, P1b, `${B}/back-matter/glossary/glossed`].sort());
    expect(projection.concepts).toEqual(concepts.map((c) => c.id));
  });

  it('lets a 17-concept card add only 1/17 to each concept', () => {
    // c1: P17 (weight 1/17), P1a (1), P1b (1). Only the 17-concept card known:
    const m = conceptMastery(projection, known(P17));
    expect(m.get('c1')).toBeCloseTo(1 / 17 / (2 + 1 / 17), 10);
    expect(m.get('c1')).toBeLessThan(0.03);
  });

  it('counts a single-concept card at full weight', () => {
    expect(conceptMastery(projection, known(P1a)).get('c1')).toBeCloseTo(1 / (2 + 1 / 17), 10);
    expect(conceptMastery(projection, known(P1a, P1b, P17)).get('c1')).toBe(1);
  });

  it('gives a concept whose only card is the 17-concept card that card’s 1/17 weight beside its items', () => {
    // c2: P17 (1/17) and the unattempted items e1 (5 concepts, 1/5) and e2 (4 concepts, 1/4), which score 0.
    expect(conceptMastery(projection, known(P17)).get('c2')).toBeCloseTo(1 / 17 / (1 / 17 + 1 / 5 + 1 / 4), 10);
    expect(conceptMastery(projection, known()).get('c2')).toBe(0);
    // c7 has the 17-concept card only: its full share.
    expect(conceptMastery(projection, known(P17)).get('c7')).toBe(1);
  });

  it('counts a card as known only from box 3', () => {
    expect(conceptMastery(projection, new Map([[P1a, state(P1a, 2)]])).get('c1')).toBe(0);
  });
});

describe('the D5 evidence states', () => {
  const cards = { a: ['x'], b: ['x', 'y'] };

  it('is "no practice yet" with no attributed card', () => {
    expect(evidenceOf([], cards, new Map())).toEqual({ state: 'no-practice' });
    expect(evidenceText({ state: 'no-practice' })).toEqual({ pct: null, text: 'no practice yet' });
  });

  it('is "not started" with attributed cards, none reviewed', () => {
    expect(evidenceOf(['a', 'b'], cards, new Map([['other', state('other', 5)]]))).toEqual({ state: 'not-started' });
    expect(evidenceText({ state: 'not-started' })).toEqual({ pct: null, text: 'not started' });
  });

  it('scores an unreviewed card 0 once anything is reviewed', () => {
    // a (weight 1) known, b (weight 1/2) unreviewed: 1 / 1.5.
    const e = evidenceOf(['a', 'b'], cards, new Map([['a', state('a', 3)]]));
    expect(e).toEqual({ state: 'percent', share: 1 / 1.5 });
    expect(evidenceText(e)).toEqual({ pct: 67, text: '67%' });
    expect(evidenceText(evidenceOf(['a'], cards, new Map([['a', state('a', 1)]])))).toEqual({ pct: 0, text: '0%' });
  });
});

// ---------------------------------------------------------------------------------------------
// The unit strip

const prose = (key: string, md: string, teaches?: string[]): Block => ({
  ...block(key, [], ''),
  type: 'prose',
  code: undefined,
  output: undefined,
  md,
  ...(teaches ? { teaches } : {}),
});

// python-projects: owns `accumulator`, introduced (with a marker) in its unit 2.
const PP = 'python-projects';
const ppLesson = [
  prose(`${PP}/unit-02/lesson/h`, '## Lesson 1: Running totals'),
  prose(`${PP}/unit-02/lesson/t`, '### Keeping a running total', ['accumulator']),
];
const pythonProjects = fakeBook(
  PP,
  [
    { id: 'accumulator', name: 'Accumulator pattern', category: 'patterns' },
    { id: 'counter', name: 'Counter pattern', category: 'patterns' },
  ],
  [
    { id: 'unit-01' },
    { id: 'unit-02', blocks: ppLesson, concepts: { introduces: ['accumulator', 'counter'], practices: [] } },
  ],
);

// aio-ml: owns `numpy-arrays`, introduced in a unit with no marker (aio parts carry none).
const aioMl = fakeBook(
  'aio-ml',
  [{ id: 'numpy-arrays', name: 'NumPy arrays', category: 'tools' }],
  [{ id: '01-numpy', concepts: { introduces: ['numpy-arrays'], practices: [] } }],
  { content_model: 'aio' },
);

// The book under test (python-concepts-like), unit 3 with markers in its bands and cards.
const PC = 'python-concepts';
const u3 = `${PC}/unit-03/lesson`;
const opening = prose(`${u3}/open`, 'Welcome to decisions.');
const band1 = prose(`${u3}/b1`, '## Lesson 1: Making choices', ['bool']);
const card1 = prose(`${u3}/c1`, '### The if statement', ['if-statement']);
const code1 = block(`${u3}/code1`, ['if-statement', 'comparison']);
const card2 = prose(`${u3}/c2`, '### Two-way choices', ['else']);
const code2 = block(`${u3}/code2`, ['else', 'if-statement']);
const pcConcepts: Concept[] = [
  { id: 'variable', name: 'Variables', category: 'basics' },
  { id: 'comparison', name: 'Comparison operators', category: 'decisions' },
  { id: 'bool', name: 'Booleans', category: 'decisions' },
  { id: 'if-statement', name: 'if statements', category: 'decisions' },
  { id: 'else', name: 'else branches', category: 'decisions' },
  { id: 'elif', name: 'elif chains', category: 'decisions' },
  { id: 'glossary-only', name: 'Glossary only', category: 'words' },
  { id: 'nowhere', name: 'Nowhere', category: 'words' },
];
const pythonConcepts = fakeBook(
  PC,
  pcConcepts,
  [
    {
      id: 'unit-01',
      blocks: [block(`${PC}/unit-01/lesson/v`, ['variable', 'comparison'])],
      cards: [predict(`${PC}/unit-01/lesson/v`)],
      concepts: { introduces: ['variable'], practices: [] },
    },
    { id: 'unit-02', concepts: { introduces: ['comparison'], practices: ['variable'] } },
    {
      id: 'unit-03',
      blocks: [opening, band1, card1, code1, card2, code2],
      cards: [predict(code1.key), predict(code2.key), conceptCard(PC, 'bool', 'bool')],
      concepts: {
        introduces: ['bool', 'if-statement', 'else', 'elif'],
        practices: ['comparison', 'variable', 'glossary-only', 'nowhere', `${PP}:accumulator`, 'aio-ml:numpy-arrays'],
      },
    },
  ],
  { glossary: [{ term: 'glossary only', definition_md: 'x', concept: 'glossary-only', units: [] }] },
);
const BOOKS = [pythonConcepts, pythonProjects, aioMl];
const strip = (entry = 'unit-03') => new Map(unitStrip(pythonConcepts, entry, { books: BOOKS }).map((r) => [r.id, r] as const));

describe('the build-time rows equal the islands with no progress (the load-time skip is exact)', () => {
  it('every strip row of every entry: stripRowState == unitEvidence with no card state and no item progress', () => {
    for (const b of [...BOOKS, book]) {
      const projection = masteryProjection(b);
      for (const { record } of b.entries) {
        const evidence = unitEvidence(projection, record.id, new Map(), new Map());
        const rows = unitStrip(b, record.id, { books: BOOKS });
        expect([...evidence.keys()], `${b.id}/${record.id}`).toEqual(rows.map((r) => r.id));
        for (const row of rows) expect(evidence.get(row.id)?.state, `${b.id}/${record.id} ${row.id}`).toBe(stripRowState(row));
      }
    }
  });

  it('every map row of every book: mapConceptState == bookEvidence with no card state and no item progress', () => {
    for (const b of [...BOOKS, book]) {
      const evidence = bookEvidence(masteryProjection(b), new Map(), new Map());
      const concepts = masteryMap(b, { books: BOOKS }).groups.flatMap((g) => g.concepts);
      expect(concepts.length).toBeGreaterThan(0);
      for (const c of concepts) expect(evidence.get(c.id)?.state, `${b.id} ${c.id}`).toBe(mapConceptState(c));
    }
  });

  it('a concept with items and no card is "not started" in both views; one with neither, "no practice yet"', () => {
    const only = fakeBook('io', [{ id: 'looped', name: 'Looped', category: 'x' }, { id: 'bare', name: 'Bare', category: 'x' }], [
      { id: 'unit-01', concepts: { introduces: ['looped', 'bare'], practices: [] }, items: [item('io/unit-01/exercises/e1', ['looped'])] },
    ]);
    const rows = unitStrip(only, 'unit-01');
    expect(rows.map((r) => [r.id, r.cards.length, r.items.length, stripRowState(r)])).toEqual([
      ['looped', 0, 1, 'not-started'],
      ['bare', 0, 0, 'no-practice'],
    ]);
    const projection = masteryProjection(only);
    expect([...unitEvidence(projection, 'unit-01', new Map(), new Map()).values()].map((e) => e.state)).toEqual(['not-started', 'no-practice']);
    const concepts = masteryMap(only).groups.flatMap((g) => g.concepts);
    expect(concepts.map((c) => [c.id, c.cards, c.items, mapConceptState(c)])).toEqual([
      ['looped', 0, 1, 'not-started'],
      ['bare', 0, 0, 'no-practice'],
    ]);
    expect([...bookEvidence(projection, new Map(), new Map()).values()].map((e) => e.state)).toEqual(['not-started', 'no-practice']);
  });

  it('a hand-made projection: "not started" with cards, "no practice yet" without', () => {
    // (A variable, not a literal argument: the projection gains item fields in plan cases-001.)
    const projection = { book: 'b', cards: { k: ['x'] }, concepts: ['x', 'y'], units: { u: { x: ['k'], y: [] } }, items: {}, unit_items: {}, entry_items: {} };
    expect([...bookEvidence(projection, new Map()).values()].map((e) => e.state)).toEqual(['not-started', 'no-practice']);
    expect([...unitEvidence(projection, 'u', new Map()).values()].map((e) => e.state)).toEqual(['not-started', 'no-practice']);
  });
});

describe('unitStrip', () => {
  it('lists the introduced concepts, then the practised ones, in manifest order', () => {
    const rows = unitStrip(pythonConcepts, 'unit-03', { books: BOOKS });
    expect(rows.map((r) => [r.id, r.role])).toEqual([
      ['bool', 'introduces'],
      ['if-statement', 'introduces'],
      ['else', 'introduces'],
      ['elif', 'introduces'],
      ['comparison', 'practices'],
      ['variable', 'practices'],
      ['glossary-only', 'practices'],
      ['nowhere', 'practices'],
      [`${PP}:accumulator`, 'practices'],
      ['aio-ml:numpy-arrays', 'practices'],
    ]);
    expect(rows.find((r) => r.id === 'if-statement')!.name).toBe('if statements');
  });

  it('scopes the evidence to the unit’s own cards', () => {
    const rows = strip();
    expect(rows.get('if-statement')!.cards).toEqual([`${code1.key}#predict`, `${code2.key}#predict`]);
    expect(rows.get('else')!.cards).toEqual([`${code2.key}#predict`]);
    expect(rows.get('bool')!.cards).toEqual([`${PC}/back-matter/glossary/bool`]);
    // comparison has a unit-1 card, which is not unit 3's evidence.
    expect(rows.get('comparison')!.cards).toEqual([`${code1.key}#predict`]);
    expect(rows.get('variable')!.cards).toEqual([]);
    // The projection carries the same unit-scoped keys for the island.
    const projection = masteryProjection(pythonConcepts);
    expect(projection.units['unit-03']!['if-statement']).toEqual(rows.get('if-statement')!.cards);
    expect(projection.units['unit-03']!['variable']).toEqual([]);
    expect(projection.units['unit-01']!['variable']).toEqual([`${PC}/unit-01/lesson/v#predict`]);
    // Unit scope vs book scope: comparison's unit-1 card known moves the map, not unit 3's strip.
    const states = known(`${PC}/unit-01/lesson/v#predict`);
    expect(bookEvidence(projection, states).get('comparison')).toEqual({ state: 'percent', share: 0.5 });
    expect(unitEvidence(projection, 'unit-03', states).get('comparison')).toEqual({ state: 'not-started' });
  });

  it('shows both empty states', () => {
    const projection = masteryProjection(pythonConcepts);
    const unit3 = unitEvidence(projection, 'unit-03', new Map());
    expect(unit3.get('elif')).toEqual({ state: 'no-practice' }); // no attributed card
    expect(unit3.get('variable')).toEqual({ state: 'no-practice' });
    expect(unit3.get('if-statement')).toEqual({ state: 'not-started' }); // cards, none reviewed
    const reviewed = unitEvidence(projection, 'unit-03', new Map([[`${code2.key}#predict`, state(`${code2.key}#predict`, 2)]]));
    expect(reviewed.get('else')).toEqual({ state: 'percent', share: 0 });
    expect(reviewed.get('if-statement')).toEqual({ state: 'percent', share: 0 });
  });

  it('resolves a qualified id from a contest book against python-projects', () => {
    const row = strip().get(`${PP}:accumulator`)!;
    expect(row).toMatchObject({ bookId: PP, localId: 'accumulator', name: 'Accumulator pattern', cards: [] });
    expect(row.anchor).toMatchObject({ href: `/${PP}/unit-02/#keeping-a-running-total`, teachesKey: `${PP}/unit-02/lesson/t` });
  });

  it('resolves a qualified aio id against aio-ml, linking its introducing unit', () => {
    const row = strip().get('aio-ml:numpy-arrays')!;
    expect(row).toMatchObject({ bookId: 'aio-ml', localId: 'numpy-arrays', name: 'NumPy arrays' });
    expect(row.anchor).toEqual({ href: '/aio-ml/01-numpy/', label: 'Unit 1' });
  });

  it('names a qualified id of a book that is not loaded by its id, with no link', () => {
    const lone = new Map(unitStrip(pythonConcepts, 'unit-03').map((r) => [r.id, r] as const));
    expect(lone.get('aio-ml:numpy-arrays')).toMatchObject({ name: 'numpy-arrays', anchor: null });
    expect(resolveConcept('aio-ml:numpy-arrays', pythonConcepts, BOOKS).owner).toBe(aioMl);
  });

  describe('the anchor fallback chain', () => {
    const tree = lessonTree(pythonConcepts.entries[2]!.data.lesson, 'py4kids');
    const band = tree.bands[0]!;

    it('links a concept marked on a card to that card’s section', () => {
      expect(strip().get('if-statement')!.anchor).toEqual({
        href: `/${PC}/unit-03/#${band.cards[0]!.id}`,
        label: 'Unit 3',
        teachesKey: card1.key,
      });
      expect(strip().get('else')!.anchor!.href).toBe(`/${PC}/unit-03/#${band.cards[1]!.id}`);
    });

    it('links a concept marked on a band heading to the band', () => {
      expect(strip().get('bool')!.anchor!.href).toBe(`/${PC}/unit-03/#${band.id}`);
    });

    it('falls back to the introducing unit’s page without a marker', () => {
      expect(strip().get('elif')!.anchor).toEqual({ href: `/${PC}/unit-03/`, label: 'Unit 3' });
      expect(strip().get('comparison')!.anchor).toEqual({ href: `/${PC}/unit-02/`, label: 'Unit 2' });
    });

    it('falls back to the glossary, then to no link', () => {
      expect(strip().get('glossary-only')!.anchor).toEqual({ href: `/${PC}/glossary/#term-glossary-only`, label: 'Glossary' });
      expect(strip().get('nowhere')!.anchor).toBeNull();
    });

    it('links the page itself when the lesson renders flat', () => {
      const flat = fakeBook(PC, pcConcepts, [
        { id: 'unit-01', blocks: [prose(`${PC}/unit-01/lesson/x`, 'No headings here.', ['variable'])], concepts: { introduces: ['variable'], practices: [] } },
      ]);
      expect(unitStrip(flat, 'unit-01')[0]!.anchor).toEqual({ href: `/${PC}/unit-01/`, label: 'Unit 1', teachesKey: `${PC}/unit-01/lesson/x` });
    });
  });

  it('is empty for an entry without concepts, and refuses an unknown entry', () => {
    expect(unitStrip(book, 'unit-01')).toEqual([]);
    expect(() => unitStrip(book, 'unit-99')).toThrow(/no entry unit-99/);
  });

  it('puts every entry concept in the projection and the map', () => {
    const projection = masteryProjection(pythonConcepts);
    expect(projection.concepts).toEqual([...pcConcepts.map((c) => c.id), `${PP}:accumulator`, 'aio-ml:numpy-arrays']);
    const other = masteryMap(pythonConcepts, { books: BOOKS }).groups.find((g) => g.category === OTHER_BOOKS_GROUP)!;
    expect(other.concepts.map((c) => [c.id, c.name])).toEqual([
      [`${PP}:accumulator`, 'Accumulator pattern'],
      ['aio-ml:numpy-arrays', 'NumPy arrays'],
    ]);
    expect(bookEvidence(projection, new Map()).get(`${PP}:accumulator`)).toEqual({ state: 'no-practice' });
  });
});

const CONTENT = join(repoRoot(), 'site', 'content');
describe.skipIf(!existsSync(CONTENT))('real bundles', () => {
  it('builds a map, a projection and every entry strip for every book', () => {
    const books = loadBooks({ contentDir: CONTENT });
    for (const real of books) {
      const map = masteryMap(real, { books });
      const proj = masteryProjection(real);
      const listed = map.groups.flatMap((g) => g.concepts.map((c) => c.id));
      // Every registry concept appears (no threshold).
      for (const c of real.book.concepts) expect(listed, `${real.id} ${c.id}`).toContain(c.id);
      expect(new Set(proj.concepts)).toEqual(new Set(listed));
      for (const { record } of real.entries) {
        const rows = unitStrip(real, record.id, { books });
        for (const row of rows) {
          expect(row.name, `${real.id}/${record.id} ${row.id}`).not.toBe('');
          if (row.bookId !== real.id) expect(books.some((b) => b.id === row.bookId), `${real.id}/${record.id} ${row.id}`).toBe(true);
        }
      }
    }
  });
});

describe('entryLabel (content review [opus] R1)', () => {
  const titled = (title: string, kind: 'unit' | 'checkpoint' = 'unit', number = 1) => {
    const book = fakeBook('demo', [], [{ id: 'e1', items: [] }]);
    book.book.entries[0] = { ...book.book.entries[0]!, title, kind, number };
    return book;
  };
  it('prefixes a plain title with its kind and number', () => {
    expect(mastery.entryLabel(titled('Decisions', 'unit', 3), 'e1')).toBe('Unit 3: Decisions');
  });
  it('keeps a title that already names its kind and number', () => {
    expect(mastery.entryLabel(titled('Unit 1 — Reading the Input'), 'e1')).toBe('Unit 1 — Reading the Input');
    expect(mastery.entryLabel(titled('Checkpoint 01: Foundations', 'checkpoint', 1), 'e1')).toBe('Checkpoint 01: Foundations');
  });
  it('does not mistake Unit 10 for Unit 1', () => {
    expect(mastery.entryLabel(titled('Unit 10 — Graphs', 'unit', 1), 'e1')).toBe('Unit 1: Unit 10 — Graphs');
  });
});
