/**
 * The lesson section tree (plan site-ux-001 D.1, G.2; design 015 D7): py4kids bands in both
 * heading forms, acsl's opening, aio parts with `##` cards and `### Checkpoint`, a band without
 * `###`, step labels, chips, reserved-id anchor collisions and the flat fallback; the reading
 * view's rendering of the tree, the on-page contents and the slide chip.
 */
import { describe, expect, it } from 'vitest';
import { readingView } from '../src/lib/entry';
import {
  Anchors,
  bookStructure,
  chips,
  isReserved,
  lessonToc,
  lessonTree,
  openingHeading,
  slugify,
  stepBadges,
  stepLabels,
  tocOf,
} from '../src/lib/sections';
import { buildSlides } from '../src/lib/slides';
import { slideDecks } from '../src/lib/slide-view';
import type { Block, Lesson } from '../src/lib/types';
import { fakeBook } from './helpers/fake-book';

let n = 0;
const prose = (md: string, extra: Partial<Block> = {}): Block => ({
  key: `b/u/lesson/c${(n += 1)}`,
  type: 'prose',
  md,
  needs_prelude: false,
  prelude: [],
  files: [],
  concepts: [],
  probe: null,
  tags: [],
  ...extra,
});
const code = (src = 'print(1)\n'): Block => ({ ...prose(''), md: undefined, type: 'code', code: src, output: '1\n' });
const lesson = (blocks: Block[]): Lesson => ({ blocks });

describe('py4kids bands', () => {
  it('opens a band at `## Lesson N:` and `## Lesson N —`, and cards at `###`', () => {
    const blocks = [
      prose('Imagine a robot.', { type: 'opener' }),
      prose('### You will learn\n\n- things', { type: 'goals' }),
      prose('## Lesson 1: Printing\n\nWe start.'),
      prose('### Say hello\n\nText.'),
      code(),
      prose('### Say it twice\n\nMore.'),
      prose('## Lesson 2 — Variables\n\nNext.'),
      prose('### A box with a name'),
      prose('## Final build\n\nBuild it.'),
    ];
    const tree = lessonTree(lesson(blocks), 'py4kids');
    expect(tree.flat).toBe(false);
    expect(tree.opening).toEqual(blocks.slice(0, 2));
    expect(tree.bands.map((b) => b.title)).toEqual(['Lesson 1: Printing', 'Lesson 2 — Variables', 'Final build']);
    expect(tree.bands[0]!.cards.map((c) => [c.title, c.blocks.length])).toEqual([
      ['Say hello', 2],
      ['Say it twice', 1],
    ]);
    expect(tree.bands[0]!.heading).toBe(blocks[2]);
    expect(tree.bands.map((b) => b.id)).toEqual(['lesson-1-printing', 'lesson-2-variables', 'final-build']);
  });

  it('accepts `–` and `-` after the number, and nothing else as a first band', () => {
    for (const sep of ['–', '-', ':', '—']) {
      expect(lessonTree(lesson([prose(`## Lesson 3 ${sep} X`)]), 'py4kids').flat).toBe(false);
    }
    // No number, or no separator: not a lesson band, so the lesson stays flat.
    expect(lessonTree(lesson([prose('## Lesson\n\nHello.')]), 'py4kids').flat).toBe(true);
    expect(lessonTree(lesson([prose('## Lesson 3 Things')]), 'py4kids').flat).toBe(true);
    expect(lessonTree(lesson([prose('## Practice'), prose('## Lesson 1: A')]), 'py4kids').opening).toHaveLength(1);
  });

  it("keeps acsl's opening problem (`## The problem:`, `### Input`/`### Output`, `### You will learn`)", () => {
    const blocks = [
      prose('## The problem: Pairs\n\nRead pairs.\n\n### Input\n\nTwo numbers.\n\n### Output\n\nOne number.', { type: 'opener' }),
      prose('### You will learn\n\n- splitting', { type: 'goals' }),
      prose('## Lesson 1 — How ACSL works\n\nACSL is a contest.'),
      prose('### The divisions'),
    ];
    const tree = lessonTree(lesson(blocks), 'py4kids');
    expect(tree.opening).toEqual(blocks.slice(0, 2));
    expect(tree.bands).toHaveLength(1);
    expect(tree.bands[0]!.cards.map((c) => c.title)).toEqual(['The divisions']);
  });

  it('gives a band without `###` one card holding its blocks after the heading', () => {
    const blocks = [prose('## Lesson 1 — Reading input\n\nTeach.'), code(), prose('More teaching.'), prose('## Count the Operations'), code()];
    const tree = lessonTree(lesson(blocks), 'py4kids');
    expect(tree.bands).toHaveLength(2);
    const [first, second] = tree.bands;
    expect(first!.cards).toHaveLength(1);
    expect(first!.cards[0]!.title).toBeNull();
    expect(first!.cards[0]!.blocks).toEqual(blocks.slice(1, 3));
    expect(second!.cards[0]!.blocks).toEqual([blocks[4]]);
    // A band of only its heading has no card.
    expect(lessonTree(lesson([prose('## Lesson 1: A'), prose('## Lesson 2: B'), prose('Text.')]), 'py4kids').bands[0]!.cards).toEqual([]);
  });

  it('puts blocks between the heading and the first `###` in the band lead', () => {
    const blocks = [prose('## Lesson 1: A'), prose('Lead text.'), prose('### Card')];
    const band = lessonTree(lesson(blocks), 'py4kids').bands[0]!;
    expect(band.lead).toEqual([blocks[1]]);
    expect(band.cards).toHaveLength(1);
  });

  it('counts a heading only when it opens its block (not in a fence, after a comment)', () => {
    expect(openingHeading(prose('<!-- pattern: x -->\n\n### Title `x` *y*'))).toEqual({ level: 3, text: 'Title x y' });
    expect(openingHeading(prose('Text first.\n\n### Later'))).toBeNull();
    expect(openingHeading(prose('```python\n# comment\n```\n### After'))).toBeNull();
    expect(openingHeading(code())).toBeNull();
    const tree = lessonTree(lesson([prose('## Lesson 1: A'), prose('Text.\n\n### Inside')]), 'py4kids');
    expect(tree.bands[0]!.cards.map((c) => c.title)).toEqual([null]);
  });
});

describe('the flat fallback', () => {
  it('renders a lesson with no band flat, with its reason', () => {
    const blocks = [prose('Hello.'), code()];
    const tree = lessonTree(lesson(blocks), 'py4kids');
    expect(tree).toMatchObject({ flat: true, bands: [], opening: blocks, flatReason: 'no `## Lesson N` heading' });
    expect(tocOf(tree)).toBeNull();
  });
});

describe('aio parts', () => {
  it('bands each part, cards at `##`, with `### Checkpoint` inside its card', () => {
    const parts = [
      { title: 'Overview', blocks: [prose('This unit shows arrays.'), code()] },
      {
        title: 'F1 Session 1 — Arrays',
        blocks: [
          prose('Before any section.'),
          prose('## Making arrays\n\nAn array.'),
          code(),
          prose('### Checkpoint\n\nWhat is the sum?'),
          prose('## Indexing'),
        ],
      },
    ];
    const tree = lessonTree({ parts }, 'aio');
    expect(tree.model).toBe('aio');
    expect(tree.opening).toEqual([]);
    expect(tree.bands.map((b) => [b.id, b.title, b.partIndex])).toEqual([
      ['part-1', 'Overview', 0],
      ['part-2', 'F1 Session 1 — Arrays', 1],
    ]);
    expect(tree.bands[0]!.cards.map((c) => [c.title, c.blocks.length])).toEqual([[null, 2]]);
    const second = tree.bands[1]!;
    expect(second.lead).toHaveLength(1);
    expect(second.cards.map((c) => [c.title, c.blocks.length])).toEqual([
      ['Making arrays', 3],
      ['Indexing', 1],
    ]);
    expect(second.heading).toBeNull();
    // aio parts carry no chips (design 015 D7 clarification).
    expect(tree.bands.every((b) => b.teaches.length === 0)).toBe(true);
  });
});

describe('steps and chips', () => {
  it('finds step labels and renders them as badges', () => {
    const b = prose('**Minimal:** one line.\n\n**One twist:** two.\n\n**Realistic:** three.\n\n**Real input:** four.\n\n**Other:** no.');
    expect(stepLabels(b)).toEqual(['Minimal', 'One twist', 'Realistic', 'Real input']);
    expect(stepLabels(prose('```\n**Minimal:** in code\n```'))).toEqual([]);
    expect(stepBadges('<p><strong>Minimal:</strong> one line.</p>')).toBe('<p class="step"><span class="step-badge">Minimal</span> one line.</p>');
    expect(stepBadges('<p>See <strong>Minimal:</strong></p>')).toBe('<p>See <strong>Minimal:</strong></p>');
  });

  it("takes a card's chips from its opening block and a band's from its heading block", () => {
    const blocks = [
      prose('## Lesson 1: A', { teaches: ['run-program'] }),
      prose('### Variables', { teaches: ['variable', 'assignment'] }),
      prose('More.', { teaches: ['ignored-not-opening'] }),
      prose('### Recap'),
    ];
    const band = lessonTree(lesson(blocks), 'py4kids').bands[0]!;
    expect(band.teaches).toEqual(['run-program']);
    expect(band.cards.map((c) => c.teaches)).toEqual([['variable', 'assignment'], []]);
    const book = fakeBook('b', [{ id: 'variable', name: 'Variables', category: 'basics' }], []);
    expect(chips(book, ['variable', 'assignment'])).toEqual([
      { id: 'variable', name: 'Variables' },
      { id: 'assignment', name: 'assignment' },
    ]);
  });
});

describe('anchors', () => {
  it('slugs headings and suffixes collisions', () => {
    const a = new Anchors();
    expect(a.next('Say `hello`!')).toBe('say-hello');
    expect(a.next('Say hello')).toBe('say-hello-2');
    expect(a.next('Say hello')).toBe('say-hello-3');
    expect(slugify('***')).toBe('section');
    expect(slugify('2 + 2')).toBe('s-2-2');
    expect(slugify('Café — naïve')).toBe('cafe-naive');
  });

  it('never produces a reserved id (part-N, main, page chrome)', () => {
    const a = new Anchors();
    expect(a.next('Part 1')).toBe('part-1-2');
    expect(a.next('Main')).toBe('main-2');
    expect(a.next('Theme toggle')).toBe('theme-toggle-2');
    expect(a.next('Your progress')).toBe('your-progress-2');
    expect(a.next('Day 2')).toBe('day-2-2');
    for (const id of ['part-7', 'main', 'lesson-toc', 'jump-group-3', 'toc-band-0', 'mastery-heading']) expect(isReserved(id)).toBe(true);
    expect(isReserved('part-one')).toBe(false);
  });

  it('keeps every id in a lesson unique, an aio band taking its part-N', () => {
    const tree = lessonTree({ parts: [{ title: 'Part 1', blocks: [prose('## Part 2'), prose('## Main')] }, { title: 'X', blocks: [] }] }, 'aio');
    const ids = [...tree.bands.map((b) => b.id), ...tree.bands.flatMap((b) => b.cards.map((c) => c.id))];
    expect(ids).toEqual(['part-1', 'part-2', 'part-2-2', 'main-2']);
    const py = lessonTree(lesson([prose('## Lesson 1: Loops'), prose('### Loops'), prose('### Loops')]), 'py4kids');
    expect([py.bands[0]!.id, ...py.bands[0]!.cards.map((c) => c.id)]).toEqual(['lesson-1-loops', 'loops', 'loops-2']);
  });
});

describe('the reading view renders the tree', () => {
  const blocks = [
    prose('A hook.', { type: 'opener' }),
    prose('## Lesson 1: Printing\n\nWe start.', { teaches: ['run-program'] }),
    prose('### Say hello\n\n**Minimal:** one line.', { teaches: ['print'] }),
    code(),
    prose('Note this.', { type: 'notice' }),
    prose('### Recap'),
  ];
  const book = fakeBook('b', [{ id: 'print', name: 'print()', category: 'basics' }, { id: 'run-program', name: 'Running a program', category: 'basics' }], [
    { id: 'unit-01', blocks },
  ]);
  const view = readingView(book, 'unit-01');
  const html = view.blocks.join('\n');

  it('as an opening, bands and cards, with chips and step badges', () => {
    expect(view.blocks).toHaveLength(2);
    expect(view.blocks[0]).toMatch(/^<section class="lesson-opening">/);
    expect(view.blocks[1]).toMatch(/^<section class="lesson-band" id="lesson-1-printing">\n<div class="band-header">/);
    expect(html).toContain('<section class="concept-card is-concept" id="say-hello">');
    expect(html).toContain('<section class="concept-card" id="recap">');
    expect(html).toContain('<span class="card-label">Concept</span><ul class="concept-chips" aria-label="Concepts taught here"><li class="concept-chip" data-concept="print">print()</li></ul>');
    expect(html).toContain('data-concept="run-program">Running a program</li>');
    expect(html).toContain('<p class="step"><span class="step-badge">Minimal</span> one line.</p>');
    // Panels keep their classes.
    expect(html).toContain('class="block block-notice panel panel-notice"');
    // Every block appears once, in order.
    const keys = [...html.matchAll(/data-key="([^"]+)"/g)].map((m) => m[1]);
    expect(keys).toEqual(blocks.map((b) => b.key));
  });

  it('with its contents: every band and titled card', () => {
    expect(view.toc).toEqual({
      bands: [
        {
          id: 'lesson-1-printing',
          title: 'Lesson 1: Printing',
          cards: [
            { id: 'say-hello', title: 'Say hello', concept: true, tryits: [] },
            { id: 'recap', title: 'Recap', concept: false, tryits: [] },
          ],
          tryits: [],
        },
      ],
    });
    expect(lessonToc(book, 'unit-01')).toEqual(view.toc);
  });

  it('marks a band’s single untitled card for its band', () => {
    const b2 = fakeBook('c', [], [{ id: 'u', blocks: [prose('## Lesson 1 — Input'), code()] }]);
    expect(readingView(b2, 'u').blocks.join('\n')).toContain('<section class="concept-card is-implicit" id="lesson-1-input-notes" data-toc-band="lesson-1-input">');
    expect(lessonToc(b2, 'u')!.bands[0]!.cards).toEqual([]);
  });

  it('flat when the lesson has no band', () => {
    const flat = fakeBook('d', [], [{ id: 'u', blocks: [prose('Hello.'), code()] }]);
    const v = readingView(flat, 'u');
    expect(v.toc).toBeNull();
    expect(v.blocks).toHaveLength(2);
    expect(v.blocks.join('')).not.toContain('<section');
  });

  it('reports the structure per lesson', () => {
    expect(bookStructure(book)).toMatchObject({ book: 'b', bands: 1, cards: 2, chips: 2, steps: 1, flat: 0 });
  });

  it('puts the chip on a marked section’s first slide only', () => {
    const slides = buildSlides(blocks);
    const marked = slides.filter((s) => s.teaches);
    expect(marked.map((s) => s.teaches)).toEqual([['run-program'], ['print']]);
    const deck = slideDecks(book)[0]!;
    expect(deck.slides.filter((s) => s.chips).map((s) => s.chips)).toEqual([
      [{ id: 'run-program', name: 'Running a program' }],
      [{ id: 'print', name: 'print()' }],
    ]);
    // Unmarked slides carry no chip key at all.
    expect(deck.slides.filter((s) => !s.chips).every((s) => !('chips' in s))).toBe(true);
  });
});
