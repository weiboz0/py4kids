/**
 * In-class Try-its of an aio book on the reading view (plan aio-007 Phase D), over a fixture unit with an
 * overview and a session: a program scored by its cases and a short answer. What a student meets is what the
 * Python and ACSL books show (tryit-site.test.ts), and here also: the given code is open, since no statement
 * shows it; there is no completion line; nothing says that a solution exists.
 */
import { describe, expect, it } from 'vitest';
import { answerProjection, checkProjection, itemRoutes, shipsAnswer } from '../src/lib/checks';
import { practiceView, readingView } from '../src/lib/entry';
import { masteryMap, projectedItem, unitStrip } from '../src/lib/mastery';
import { itemPassed, itemProgress, scoredItem, type ScoreEvent } from '../src/lib/mastery-score';
import { answerHash } from '../src/lib/normalise';
import { GIVEN_ABOVE, GIVEN_HERE } from '../src/lib/tryits';
import { slideDecks } from '../src/lib/slide-view';
import type { Block, Case, Item } from '../src/lib/types';
import type { PackageName } from '../../runner/src/envelope';
import { fakeBook, item } from './helpers/fake-book';

const UNIT = '01-F1-alpha';
const K = (part: string, id: string) => `aio-ml/${UNIT}/${part}/${id}`;
const block = (key: string, extra: Partial<Block>): Block => ({
  key, type: 'prose', needs_prelude: false, prelude: [], files: [], concepts: [], probe: null, tags: [], ...extra,
});
const HASH = `sha256:${'b'.repeat(64)}` as const;
const PROGRAM = K('01-first', 't-centre');
const ANSWER = K('01-first', 't-shape');
const given = 'import numpy as np\n\nprices = np.array([4.0, 7.0])\n';
const editor = '\n# YOUR CODE HERE\ncentred = ...\n';

const base = (key: string, label: string, concept: string): Item => ({
  ...item(key, [concept]), kind: 'try-it', label, title: label, block: `${key}#panel`, runnable: false,
});
const program = (packages: PackageName[] = ['numpy']): Item => ({
  ...base(PROGRAM, 'Try it: centre the prices', 'centring'),
  statement_md: 'Set `centred`: each price less the mean $m$.',
  starter: given + editor,
  runnable: true,
  packages,
  cwd: `units/${UNIT}/lessons`,
  check: { kind: 'program-cases', turtle: false, confirmed: false },
  completion: 'cases+checklist',
  cases: Array.from({ length: 10 }, (_, i): Case => ({ n: i + 1, set: i + 1, part: 0, hash: HASH })),
  program: {
    given, editor, placeholders: [{ target: 'centred', source: '...' }],
    sets: Array.from({ length: 10 }, (_, i) => ({ set: i + 1, ...(i > 0 ? { replace: [{ target: 'prices', expected: 'np.array([4.0, 7.0])', source: `np.array([${i}.0, 2.5])` }] } : {}) })),
    parts: [{ index: 0, what: 'centred', observe: 'centred' }],
  },
});
const short: Item = {
  ...base(ANSWER, 'Try it: a new shape', 'shapes'),
  statement_md: 'What is the shape?',
  check: { kind: 'answer', hash: HASH, answer_format: { case: 'insensitive', hint: 'A shape, written (a, b)', aliases: { ', ': ',' } }, turtle: false, confirmed: false },
};
const exercise: Item = { ...item(`aio-ml/${UNIT}/p01/c0`, ['centring']), kind: 'practice', set: 'B', type: 'drill', difficulty: 'core', label: 'F1-p01' };

function book(items: Item[] = [exercise, program(), short]) {
  const made = fakeBook('aio-ml', [{ id: 'centring', name: 'Centring', category: 'c' }, { id: 'shapes', name: 'Shapes', category: 'c' }],
    [{ id: UNIT, items, concepts: { introduces: ['centring', 'shapes'], practices: [] } }], { content_model: 'aio' });
  const panel = (of: Item): Block => block(`${of.key}#panel`, { type: 'tryit-panel', md: `#### ${of.label}\n\n${of.statement_md}`, code: of.starter, concepts: of.concepts, tags: ['try-it'] });
  made.entries[0]!.data.lesson = {
    parts: [
      { title: 'Overview', blocks: [block(K('lesson', 'o1'), { md: 'Why it matters.' })] },
      { title: 'Session 1', blocks: [
        block(K('01-first', 'a1'), { md: '## Centring\n\nTake the mean away.', teaches: ['centring'] }),
        ...items.filter((i) => i.key === PROGRAM).map(panel),
        block(K('01-first', 'a2'), { md: '## Shapes\n\nRows, then columns.', teaches: ['shapes'] }),
        ...items.filter((i) => i.key === ANSWER).map(panel),
        block(K('01-first', 'a3'), { md: 'After the box.' }),
      ] },
    ],
  };
  return made;
}

describe('an aio Try-it in its lesson', () => {
  const view = readingView(book(), UNIT);
  const [centre, shape] = view.tryits;

  it('stands inside the card of its concept, with the text after it still below', () => {
    const html = view.segments.map((s) => (s.kind === 'html' ? s.html : `[[${s.tryit.key}]]`)).join('');
    const at = [`id="centring"`, `[[${PROGRAM}]]`, `id="shapes"`, `[[${ANSWER}]]`, 'After the box.'].map((text) => html.indexOf(text));
    expect(at.every((n, i) => n > (at[i - 1] ?? -1)), JSON.stringify(at)).toBe(true);
    expect(html.match(/class="card-label">Concept</g)).toHaveLength(2);
    expect(html).toContain('<p class="panel-label" aria-hidden="true">Try it</p>');
  });

  it('shows its data: the given code is open, and does not claim to be above', () => {
    expect(centre!.item).toMatchObject({ tryit: true, givenBlock: given, starterCode: editor, editor: true, checkKind: 'cases', caseForm: 'program' });
    expect(GIVEN_HERE).toBe('Given code; it runs before yours');
    expect(GIVEN_ABOVE).toContain('as above');
    expect(practiceView(book(), UNIT).items.every((i) => !i.tryit)).toBe(true);
  });

  it('is done when every case is right, with nothing to tick and nothing more to say', () => {
    expect(centre!.item).toMatchObject({ alsoCheck: null, selfCheck: null, cases: 10, singleSet: false });
    const scored = scoredItem({ revision: 'r', scoring: 'cases', cases: '10', completion: 'cases+checklist', checklist: '0' });
    const checked = (right: number): ScoreEvent => ({ kind: 'exercise', result: right === 10 ? 'pass' : 'partial', revision: 'r', detail: { cases: Array.from({ length: 10 }, (_, i) => ({ pass: i < right })) } });
    expect([9, 10].map((right) => itemPassed(itemProgress([checked(right)], scored)))).toEqual([false, true]);
  });

  it('names the page its packages, though no lesson code uses them', () => {
    expect(view.packages).toEqual(['numpy']);
    expect(readingView(book([program([])]), UNIT).packages).toEqual([]);
    expect(readingView(book([short]), UNIT).packages).toBeNull();
  });

  it('does not say that nothing runs here when a Try-it does', () => {
    const lesson = (items: Item[]) => {
      const b = book(items);
      const parts = (b.entries[0]!.data.lesson as { parts: { blocks: Block[] }[] }).parts;
      parts[0]!.blocks.push(block(K('lesson', 'o2'), { type: 'code', code: 'import torch', runnable: false, needs: ['torch'] }));
      return readingView(b, UNIT);
    };
    const torch = "This code needs PyTorch, which a browser can't run. Run it in Jupyter.";
    const html = (view: ReturnType<typeof lesson>) => view.segments.map((s) => (s.kind === 'html' ? s.html : '')).join('').replaceAll('&#39;', "'");
    // Nothing runs: one line for the page. A Try-it runs: the line stands under the code that it is about.
    const still = lesson([short]);
    expect([still.readOnlyNote, still.runHref]).toEqual([torch, null]);
    expect(html(still)).not.toContain(torch);
    const mixed = lesson([program([]), short]);
    expect([mixed.readOnlyNote, mixed.runHref]).toEqual([null, null]);
    expect(html(mixed)).toContain(torch);
  });

  it('offers no solution and no solution link', () => {
    for (const one of [program(), short]) {
      expect(shipsAnswer(one)).toBe(false);
      expect(answerProjection(one)).toBeNull();
    }
    expect([centre!.item.answerHref, shape!.item.answerHref]).toEqual([null, null]);
    expect(JSON.stringify(view)).not.toMatch(/solution|"answer_md"/i);
  });

  it('is a short answer with its form in words beside the field, and no code box', () => {
    expect(shape!.item).toMatchObject({ typed: true, editor: false, scratch: false, starter: null, readOnlyNote: null, formatHint: 'A shape, written (a, b)', checkKind: 'answer' });
    expect(checkProjection('aio-ml', short)).toMatchObject({ kind: 'answer', format: { hint: 'A shape, written (a, b)', aliases: { ', ': ',' } } });
  });

  it('takes a tuple with or without its spaces, and no other', async () => {
    const format = { case: 'insensitive', aliases: { ', ': ',' } } as const;
    const right = await answerHash(ANSWER, '((5, 9), (5, 2))', format);
    for (const typed of ['((5,9),(5,2))', ' ((5, 9),(5,  2)) ']) expect(await answerHash(ANSWER, typed, format)).toBe(right);
    for (const typed of ['((5,9),(2,5))', '(59),(52)', '5, 9, 5, 2']) expect(await answerHash(ANSWER, typed, format)).not.toBe(right);
  });
});

describe('an aio Try-it elsewhere on the site', () => {
  const b = book();

  it('is in the contents under its card, off the practice page and never core', () => {
    const view = readingView(b, UNIT);
    const cards = view.toc!.bands[1]!.cards;
    expect(cards.map((c) => c.tryits.map((t) => t.key))).toEqual([[PROGRAM], [ANSWER]]);
    expect(view.practiceCount).toBe(1);
    expect(practiceView(b, UNIT).items.map((i) => i.label)).toEqual(['F1-p01']);
    expect(projectedItem(program()).core).toBe(false);
    expect(itemRoutes([b]).map((r) => r.item.key)).toContain(PROGRAM);
  });

  it('is reached from its concept: the strip opens the card, the map the box', () => {
    const strip = unitStrip(b, UNIT, { books: [b] });
    expect(strip.map((row) => row.anchor?.href)).toEqual([`/aio-ml/${UNIT}/#centring`, `/aio-ml/${UNIT}/#shapes`]);
    const map = masteryMap(b, { books: [b] }).groups.flatMap((g) => g.concepts);
    expect(map.map((c) => c.tryits.map((t) => t.href))).toEqual([[`/aio-ml/${UNIT}/#try-it-centre-the-prices`], [`/aio-ml/${UNIT}/#try-it-a-new-shape`]]);
  });

  it('is one slide with its statement, and no code', () => {
    const deck = JSON.stringify(slideDecks(b));
    expect(deck).toContain('Try it: centre the prices');
    expect(deck).not.toContain('YOUR CODE HERE');
  });
});
