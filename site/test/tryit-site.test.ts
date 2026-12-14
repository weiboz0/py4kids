/**
 * In-class Try-its on the site (plan tryit-001 Phase C; design 015 D4, D5, D7, D8), over a fixture
 * book whose unit has a lesson band, a marked concept card holding a Try-it panel, an exercise and
 * the Try-it item (with a Given block and 10 cases):
 * - C.1 the reading view: the D7 panel (its own class, "Try it" label, anchor) inside its concept
 *   card, holding the practice section's view model (Given panel, editor, Run, Check) at the
 *   panel's placeholder; the route anchor drives the check URL; a colliding card id moves the
 *   panel's anchor, not the route;
 * - C.2 the exclusions: the practice page, its paths, the reading view's count, the map's counts;
 * - C.3 mastery: never core (done ignores it), in the unit strip and the book map under its
 *   concepts, the map's link to its panel, the contents' entry with its score inputs;
 * - C.4 slides: its own fresh `try-it` slide with the statement only.
 */
import { describe, expect, it } from 'vitest';
import { itemRoutes } from '../src/lib/checks';
import { practicePaths, practiceView, readingView, tryitPanels } from '../src/lib/entry';
import { masteryMap, masteryProjection, projectedItem, unitStrip } from '../src/lib/mastery';
import { bookEvidence, itemsProgress, unitEvidence, unitStatus, type ScoreEvent } from '../src/lib/mastery-score';
import { lessonToc } from '../src/lib/sections';
import { buildSlides } from '../src/lib/slides';
import { slideDecks } from '../src/lib/slide-view';
import { isTryit, tryitAnchorsOf } from '../src/lib/tryits';
import type { Block, Case, Item } from '../src/lib/types';
import { fakeBook, item } from './helpers/fake-book';

const BOOK = 'tb';
const UNIT = 'unit-01-start';
const KEY = `${BOOK}/${UNIT}/lesson/u01t1`;
const L = (id: string) => `${BOOK}/${UNIT}/lesson/${id}`;

function prose(key: string, md: string, extra: Partial<Block> = {}): Block {
  return { key, type: 'prose', md, needs_prelude: false, prelude: [], files: [], concepts: [], probe: null, tags: [], ...extra };
}

const panel: Block = {
  key: `${KEY}#panel`,
  type: 'tryit-panel',
  md: '#### Try it: Hot day\n\nPrint `hot` when `temp` is above 25.',
  code: 'temp = 30\n\n# Print hot.\n',
  needs_prelude: false,
  prelude: [],
  files: [],
  concepts: ['if-statement'],
  probe: null,
  tags: ['try-it'],
};

const HASH = `sha256:${'b'.repeat(64)}`;
const cases: Case[] = Array.from({ length: 10 }, (_, i) => ({ n: i + 1, given: { temp: String(20 + i * 2) }, hash: HASH }));

const tryit: Item = {
  ...item(KEY, ['if-statement']),
  kind: 'try-it',
  label: 'Try it: Hot day',
  title: 'Hot day',
  statement_md: 'Print `hot` when `temp` is above 25.',
  starter: 'temp = 30\n\n# Print hot.\n',
  check: { kind: 'expected-output', answer_format: { case: 'sensitive', whitespace: 'normal', hint: '' }, hash: HASH, turtle: false } as unknown as Item['check'],
  given: { names: ['temp'], block: 'temp = 30\n', body: '\n# Print hot.\n' },
  cases,
  block: `${KEY}#panel`,
};

const exercise: Item = { ...item(`${BOOK}/${UNIT}/exercises/e1`, ['if-statement']), label: 'Exercise 1' };

const lesson = (cardTitle = 'The if statement'): Block[] => [
  prose(L('c0'), '## Lesson 1: Deciding'),
  prose(L('c1'), `### ${cardTitle}\n\nAn \`if\` runs its block when the test is true.`, { teaches: ['if-statement'] }),
  panel,
  prose(L('c2'), 'More about tests.'),
  { ...prose(L('c3'), '### Recap\n\nDone.'), type: 'recap' },
];

function book(items: Item[] = [exercise, tryit], blocks: Block[] = lesson()) {
  return fakeBook(BOOK, [{ id: 'if-statement', name: 'if', category: 'decisions' }], [
    { id: UNIT, blocks, items, concepts: { introduces: ['if-statement'], practices: [] } },
  ]);
}

describe('C.1 the reading view: a Try-it panel inside its concept card', () => {
  const b = book();
  const view = readingView(b, UNIT);
  const html = view.segments.map((s) => (s.kind === 'html' ? s.html : `[[${s.tryit.key}]]`)).join('');

  it('renders the D7 panel, labelled "Try it", inside the marked concept card, at its placeholder', () => {
    const card = html.slice(html.indexOf('<section class="concept-card is-concept" id="the-if-statement"'));
    const panelAt = card.indexOf('class="block block-tryit-panel panel panel-tryit-panel"');
    expect(panelAt).toBeGreaterThan(0);
    expect(panelAt).toBeLessThan(card.indexOf('</section>'));
    expect(card).toContain(`data-key="${KEY}#panel" data-kind="try-it" data-tryit-anchor="try-it-hot-day"`);
    expect(card).toContain('<p class="panel-label" aria-hidden="true">Try it</p>');
    // The practice section sits inside the panel, before the panel closes.
    const inside = card.slice(panelAt, card.indexOf('</div>', panelAt));
    expect(inside).toContain(`[[${KEY}]]`);
    // The statement is the practice section's (no static copy of the panel's Markdown).
    expect(html).not.toContain('<h4>Try it: Hot day</h4>');
    expect(view.segments.filter((s) => s.kind === 'tryit')).toHaveLength(1);
  });

  it('gives the practice section the PracticeItem view model: Given panel, editor, Run and Check', () => {
    const [t] = view.tryits;
    expect(t).toMatchObject({ key: KEY, blockKey: `${KEY}#panel`, anchor: 'try-it-hot-day', label: 'Try it: Hot day', scoring: 'cases' });
    expect(t!.item).toMatchObject({
      key: KEY,
      anchor: 'try-it-hot-day',
      title: 'Try it: Hot day',
      checkKind: 'cases',
      editor: true,
      givenBlock: 'temp = 30\n',
      starterCode: '\n# Print hot.\n',
      answerHref: null,
      eventKind: 'exercise',
    });
    expect(t!.item.statement).toContain('<code>temp</code>');
    expect(t!.item.checkLine).toContain('10 cases');
    // The check route is the item's route anchor over the full item list.
    const route = itemRoutes([b]).find((r) => r.item.key === KEY)!;
    expect(t!.item.checkHref).toBe(`/${BOOK}/${UNIT}/practice/check/${route.anchor}.json`);
    expect(t!.revision).toMatch(/^sha256:[0-9a-f]{64}$/);
  });

  it('keeps the HTML well formed around the section: the segments rejoin to the static block list', () => {
    const joined = view.segments.map((s) => (s.kind === 'html' ? s.html : `<!--py4kids:try-it:${s.tryit.index}-->`)).join('');
    expect(joined).toBe(view.blocks.join('\n'));
  });

  it('moves the panel anchor, not the check route, when a card already holds the id', () => {
    const clash = book([exercise, tryit], lesson('Try it: Hot day'));
    const [t] = tryitPanels(clash, UNIT);
    expect(t!.anchor).toBe('try-it-hot-day-2');
    expect(t!.item.anchor).toBe('try-it-hot-day-2');
    expect(t!.item.checkHref).toBe(`/${BOOK}/${UNIT}/practice/check/try-it-hot-day.json`);
    expect(tryitAnchorsOf(clash, UNIT, ['exercise-1', 'try-it-hot-day']).get(KEY)).toBe('try-it-hot-day-2');
  });

  it('renders a panel no item names as the static panel (statement and starter)', () => {
    const orphan = readingView(book([exercise]), UNIT);
    expect(orphan.tryits).toEqual([]);
    const all = orphan.segments.map((s) => (s.kind === 'html' ? s.html : '')).join('');
    expect(all).toContain('<p class="panel-label">Try it</p>');
    expect(all).toContain('temp');
  });

  it('lists the Try-it in the contents under its card, with its score inputs (D8)', () => {
    const toc = lessonToc(b, UNIT);
    expect(view.toc!.bands[0]!.cards[0]).toEqual({
      id: 'the-if-statement',
      title: 'The if statement',
      concept: true,
      tryits: [{ id: 'try-it-hot-day', title: 'Try it: Hot day', key: KEY, revision: view.tryits[0]!.revision, scoring: 'cases', cases: 10 }],
    });
    // Without item data the tree alone lists no Try-it.
    expect(toc!.bands[0]!.cards[0]!.tryits).toEqual([]);
  });
});

describe('C.2 Try-its are not exercises', () => {
  it('stay off the practice page, its paths and every exercise count', () => {
    const b = book();
    expect(practiceView(b, UNIT).items.map((i) => i.key)).toEqual([exercise.key]);
    expect(readingView(b, UNIT).practiceCount).toBe(1);
    expect(practicePaths([book([tryit])])).toEqual([]);
    expect(readingView(book([tryit]), UNIT).practiceHref).toBeNull();
    const row = masteryMap(b).groups[0]!.concepts[0]!;
    expect(row.exercises).toEqual([{ practice: { href: `/${BOOK}/${UNIT}/practice/`, label: 'Unit 1' }, count: 1 }]);
    // Still evidence: the row counts both items.
    expect(row.items).toBe(2);
    expect(isTryit(tryit)).toBe(true);
    expect(isTryit(exercise)).toBe(false);
  });
});

describe('C.3 mastery: counted, linked, never core', () => {
  const b = book();
  const projection = masteryProjection(b);
  const full = (key: string, pass: number): ScoreEvent & { item_key: string; timestamp: string } => ({
    item_key: key,
    kind: 'exercise',
    result: pass === 10 ? 'pass' : 'partial',
    revision: projection.items[key]!.revision,
    detail: { cases: Array.from({ length: 10 }, (_, i) => ({ pass: i < pass })) },
    timestamp: '2026-12-07T00:00:00.000Z',
  });

  it('is never core, so the done rule ignores it', () => {
    expect(projectedItem(tryit).core).toBe(false);
    expect(projectedItem(exercise).core).toBe(true);
    expect(projection.items[KEY]).toMatchObject({ core: false, scoring: 'cases', concepts: ['if-statement'] });
    // The exercise alone decides done (self-check exercise: a done checklist).
    const events = [{ item_key: exercise.key, kind: 'self-check', result: 'done', revision: projection.items[exercise.key]!.revision, timestamp: '2026-12-07T00:00:00.000Z' }];
    expect(unitStatus(projection, UNIT, new Map(), itemsProgress(projection, events))).toBe('done');
    // A Try-it alone never makes the unit done, but it is progress.
    expect(unitStatus(projection, UNIT, new Map(), itemsProgress(projection, [full(KEY, 10)]))).toBe('in-progress');
  });

  it('counts toward its concept in the unit strip and the book map', () => {
    expect(unitStrip(b, UNIT)[0]!.items).toEqual([exercise.key, KEY]);
    expect(projection.unit_items[UNIT]!['if-statement']).toEqual([exercise.key, KEY]);
    const progress = itemsProgress(projection, [full(KEY, 8)]);
    // Two items of weight 1: 0.8 for the Try-it, 0 for the unattempted exercise.
    expect(unitEvidence(projection, UNIT, new Map(), progress).get('if-statement')).toEqual({ state: 'percent', share: 0.4 });
    expect(bookEvidence(projection, new Map(), progress).get('if-statement')).toEqual({ state: 'percent', share: 0.4 });
  });

  it('links each Try-it on the map by its reading-view anchor', () => {
    const row = masteryMap(b).groups[0]!.concepts[0]!;
    expect(row.tryits).toEqual([{ href: `/${BOOK}/${UNIT}/#try-it-hot-day`, label: 'Unit 1: Try it: Hot day' }]);
    // The link resolves to the panel's practice section on that page.
    expect(readingView(b, UNIT).tryits[0]!.item.anchor).toBe('try-it-hot-day');
    const clash = book([exercise, tryit], lesson('Try it: Hot day'));
    expect(masteryMap(clash).groups[0]!.concepts[0]!.tryits[0]!.href).toBe(`/${BOOK}/${UNIT}/#try-it-hot-day-2`);
  });
});

describe('C.4 slides: a Try-it is a fresh statement slide', () => {
  const notice: Block = { ...prose(L('n1'), 'Watch the colon.'), type: 'notice' };

  it('has its own slide kind, never shares a slide and takes no notice', () => {
    const slides = buildSlides([prose(L('p1'), 'Short text.'), notice, panel, notice]);
    const tryitSlides = slides.filter((s) => s.kind === 'try-it');
    expect(tryitSlides).toHaveLength(1);
    expect(tryitSlides[0]!.parts.map((p) => p.key)).toEqual([`${KEY}#panel`]);
    expect(tryitSlides[0]!.words).toBe(12); // the statement's words, heading included
  });

  it('shows the statement only on the deck: no code, no editor', () => {
    const deck = slideDecks(book())[0]!;
    const slide = deck.slides.find((s) => s.kind === 'try-it')!;
    expect(slide.key).toBe(`${KEY}#panel`);
    expect(slide.parts).toHaveLength(1);
    const part = slide.parts[0]!;
    expect(part.kind).toBe('tryit');
    if (part.kind !== 'tryit') return;
    expect(part.label).toBe('Try it');
    expect(part.html).toContain('Try it: Hot day');
    expect(part.html).toContain('<code>temp</code>');
    expect(part.html).not.toContain('# Print hot.');
    expect(JSON.stringify(slide)).not.toContain('textarea');
  });
});

describe('an answer Try-it (plan acsl-tryit-001): a typed box, no starter, scored 0 or 1', () => {
  const AKEY = `${BOOK}/${UNIT}/lesson/u01t2`;
  const answerPanel: Block = { ...panel, key: `${AKEY}#panel`, md: '#### Try it: Base five\n\nWrite 5 in base two.', code: '' };
  const answer: Item = {
    ...item(AKEY, ['if-statement']),
    kind: 'try-it',
    label: 'Try it: Base five',
    title: 'Base five',
    statement_md: 'Write 5 in base two.',
    starter: '',
    check: { kind: 'answer', answer_format: { case: 'sensitive', hint: 'a number' }, hash: HASH, turtle: false, confirmed: true } as unknown as Item['check'],
    block: `${AKEY}#panel`,
  };
  const blocks = [...lesson().slice(0, 3), answerPanel, ...lesson().slice(3)];
  const b = book([exercise, tryit, answer], blocks);

  it('projects a typed answer box with no starter block and no editor', () => {
    const t = readingView(b, UNIT).tryits.find((x) => x.key === AKEY)!;
    expect(t.scoring).toBe('check');
    expect(t.item).toMatchObject({ checkKind: 'answer', typed: true, editor: false, starter: null, starterCode: '', formatHint: 'a number', cases: null, answerHref: null });
  });

  it('counts toward its concept, is never core and stays off the practice page', () => {
    expect(projectedItem(answer).core).toBe(false);
    expect(masteryProjection(b).items[AKEY]).toMatchObject({ core: false, scoring: 'check', concepts: ['if-statement'] });
    expect(unitStrip(b, UNIT)[0]!.items).toEqual([exercise.key, KEY, AKEY]);
    expect(practiceView(b, UNIT).items.map((i) => i.key)).toEqual([exercise.key]);
  });
});
