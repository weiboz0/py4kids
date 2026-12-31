/**
 * The aio books on the site (plan aio-003 Phase F), on the hand-written aio fixture bundle
 * (test/fixtures/bundles/aio-demo): lesson parts, slide breaks at part boundaries, read-only
 * blocks, collapsed answer reveals, the `unlock: "checklist"` rule, the practice labels, and the
 * mock-test, review and notation views. The py4kids demo fixture keeps its old behaviour.
 */
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadBook } from '../src/lib/bundle';
import { answerUnlocked, eventKindOf, NO_ATTEMPT } from '../src/lib/check-model';
import { answerProjection, bundleFiles, checkProjection, isRunnable, itemRoutes, lessonRunProjection, shipsAnswer } from '../src/lib/checks';
import {
  MOCKTEST_LINE,
  mocktestView,
  OUTPUT_IMAGE_ALT,
  practiceLabel,
  practicePaths,
  practiceView,
  READ_ONLY_LINE,
  readingView,
  renderBlock,
  reviewPaths,
  reviewView,
} from '../src/lib/entry';
import { bookPage, countsText, glossaryView, KIND_LABELS, notationView, PRACTICE_LABELS } from '../src/lib/book-page';
import { blocksByKey, lessonBlocks, lessonParts } from '../src/lib/lesson-blocks';
import { pageContext } from '../src/lib/page-context';
import { slideDecks } from '../src/lib/slide-view';
import { auditBook, buildLessonSlides, buildSlides, DEFAULT_LIMITS, PART_SUFFIX, slideKeys } from '../src/lib/slides';
import type { Block, Item } from '../src/lib/types';

const FIXTURES = join(import.meta.dirname, 'fixtures', 'bundles');
const aio = loadBook(join(FIXTURES, 'aio-demo'));
const demo = loadBook(join(FIXTURES, 'demo'));
const UNIT = '01-F1-demo';
const unit = aio.entries.find((e) => e.record.id === UNIT)!;
const itemByLabel = (label: string): Item => unit.data.items.find((i) => i.label === label)!;

const block = (type: Block['type'], extra: Partial<Block> = {}): Block => ({
  key: `aio-demo/u/lesson/${type}`,
  type,
  needs_prelude: false,
  prelude: [],
  files: [],
  concepts: [],
  probe: null,
  tags: [],
  ...extra,
});

describe('lessonParts', () => {
  it('reads an aio lesson as its titled parts, in order', () => {
    const parts = lessonParts(unit.data.lesson);
    expect(parts.map((p) => p.title)).toEqual(['Scientific Python Demo', 'F1 Session 1 — Arrays']);
    expect(parts.map((p) => p.blocks.length)).toEqual([2, 4]);
  });

  it('reads a py4kids lesson as one untitled part, and no lesson as none', () => {
    const lesson = demo.entries[0]!.data.lesson;
    expect(lessonParts(lesson)).toEqual([{ title: null, blocks: (lesson as { blocks: Block[] }).blocks }]);
    expect(lessonParts(null)).toEqual([]);
  });

  it('flattens the parts in order (block keys for cards, preludes and runs)', () => {
    expect(lessonBlocks(unit.data.lesson).map((b) => b.key.split('/').slice(2).join('/'))).toEqual([
      'lesson/ov1',
      'lesson/ov2',
      '01-arrays/s1',
      '01-arrays/s2',
      '01-arrays/s3',
      '01-arrays/s3#2',
    ]);
    expect(blocksByKey(aio).size).toBe(6);
  });
});

describe('slides', () => {
  const parts = lessonParts(unit.data.lesson);

  it('break at every part boundary, each part opening with its title slide', () => {
    const slides = buildLessonSlides(parts);
    const titles = slides.filter((s) => s.kind === 'title');
    expect(titles.map((s) => (s.parts[0] as { title: string }).title)).toEqual(['Scientific Python Demo', 'F1 Session 1 — Arrays']);
    expect(slides[0]!.kind).toBe('title');
    // The second part's title slide comes right after the first part's last slide.
    const second = slides.findIndex((s, i) => i > 0 && s.kind === 'title');
    expect(slides.slice(1, second).every((s) => s.parts.every((p) => p.key.includes('/lesson/')))).toBe(true);
    expect(slides.slice(second + 1).every((s) => s.parts.every((p) => p.key.includes('/01-arrays/')))).toBe(true);
    // Packing never merges two parts: the same blocks as one list would pack differently.
    expect(slides.length).toBe(2 + parts.reduce((n, p) => n + buildSlides(p.blocks).length, 0));
  });

  it('key a title slide by its part\'s first block, and keep every other slide on its block key', () => {
    const keys = slideKeys(buildLessonSlides(parts));
    expect(keys[0]).toBe(`aio-demo/${UNIT}/lesson/ov1${PART_SUFFIX}`);
    expect(keys).toContain(`aio-demo/${UNIT}/lesson/ov1`);
    expect(new Set(keys).size).toBe(keys.length);
  });

  it('leave a py4kids lesson exactly as buildSlides makes it', () => {
    const blocks = lessonBlocks(demo.entries[0]!.data.lesson);
    expect(buildLessonSlides([{ title: null, blocks }])).toEqual(buildSlides(blocks));
  });

  it('render the title slide and a code slide with its output image in the deck', () => {
    const deck = slideDecks(aio).find((d) => d.entry === UNIT)!;
    expect(deck.slides[0]!.parts).toEqual([{ kind: 'title', title: 'Scientific Python Demo' }]);
    const image = deck.slides.flatMap((s) => s.parts).find((p) => p.kind === 'code' && p.images.length > 0);
    expect(image && image.kind === 'code' && image.images[0]).toMatch(/^\/aio-demo\/files\/01-F1-demo\/_outputs\/[0-9a-f]{64}\.png$/);
    // Mock tests have no lesson, so no deck.
    expect(slideDecks(aio).map((d) => d.entry)).toEqual([UNIT]);
  });

  it('leave an answer-reveal off the slides (it stays a collapsed page block)', () => {
    const prose = (n: number) => block('prose', { key: `aio-demo/u/lesson/p${n}`, md: `Paragraph ${n}.` });
    const reveal = block('answer-reveal', { md: 'The answer.', summary: 'Self-quiz answers' });
    const slides = buildSlides([prose(1), reveal, prose(2)]);
    expect(slides.flatMap((s) => s.parts).map((p) => p.key)).not.toContain(reveal.key);
    expect(slides.every((s) => s.kind !== 'code')).toBe(true);
  });

  it('audit a parted lesson without counting the title slides as findings', () => {
    const audit = auditBook('aio-demo', [{ id: UNIT, parts }], { ...DEFAULT_LIMITS, allow: [] });
    expect(audit.slides).toBe(buildLessonSlides(parts).length);
    expect(audit.findings).toEqual([]);
  });
});

describe('read-only blocks', () => {
  const code = lessonBlocks(unit.data.lesson).find((b) => b.key.endsWith('/01-arrays/s2'))!;

  it('are not runnable, so there is no Run and no run.json', () => {
    expect(code.runnable).toBe(false);
    expect(isRunnable(code)).toBe(false);
    expect(isRunnable({ ...code, runnable: undefined })).toBe(true);
    expect(Object.keys(lessonRunProjection(aio, unit)!.blocks)).toEqual([]);
    const view = readingView(aio, UNIT);
    expect(view.runHref).toBeNull();
    expect(view.blocks.join('\n')).not.toContain('data-run');
  });

  it('show their code, output and images: a lazy <img> named "Output of the code above"', () => {
    const html = renderBlock(code, 'H', { runnable: true, book: 'aio-demo' });
    expect(html).toContain('class="block block-code block-read-only"');
    expect(html).toContain('class="shiki');
    expect(html).toContain('<p class="io-label">Output</p>');
    expect(html).toMatch(/<img class="output-image" src="\/aio-demo\/files\/01-F1-demo\/_outputs\/[0-9a-f]{64}\.png" alt="Output of the code above" loading="lazy">/);
    expect(OUTPUT_IMAGE_ALT).toBe('Output of the code above');
    expect(bundleFiles(aio)).toEqual([code.images![0]!]);
  });

  it('say once for the page why nothing on it runs', () => {
    expect(readingView(aio, UNIT).readOnlyNote).toBe(READ_ONLY_LINE);
    expect(readingView(aio, UNIT).blocks.join('')).not.toContain('data-read-only');
    expect(readingView(demo, 'unit-01-demo').readOnlyNote).toBeNull();
    expect(READ_ONLY_LINE).toBe("This code doesn't run on this site. Run it in Jupyter.");
  });
});

describe('answer reveals', () => {
  it('render as a native <details>, collapsed, labelled by the summary', () => {
    const html = renderBlock(block('answer-reveal', { md: '**Sum** is 6 <b>x</b>', summary: 'Checkpoint answers' }), 'H');
    expect(html).toMatch(/^<details class="block block-answer-reveal" data-key="[^"]+">\n<summary>Checkpoint answers<\/summary>/);
    expect(html).not.toMatch(/<details[^>]*\sopen/);
    expect(html).toContain('<strong>Sum</strong>');
    // The Markdown renderer stays html: false: raw HTML in an answer is escaped.
    expect(html).toContain('&lt;b&gt;x&lt;/b&gt;');
  });

  it('render in the reading view, with a heading per titled part', () => {
    const view = readingView(aio, UNIT);
    const html = view.blocks.join('\n');
    // Each part is a band (plan site-ux-001 D) under its `part-N` heading.
    expect(view.blocks[0]).toMatch(/^<section class="lesson-band lesson-band-part">/);
    expect(view.blocks[0]).toContain('<h2 class="lesson-part-title" id="part-1">Scientific Python Demo</h2>');
    expect(html).toContain('<h2 class="lesson-part-title" id="part-2">F1 Session 1 — Arrays</h2>');
    expect(html).toContain('<summary>Checkpoint answers</summary>');
    expect(readingView(demo, 'unit-01-demo').blocks.join('\n')).not.toContain('lesson-part-title');
  });
});

describe('the unlock rule', () => {
  const history = { ...NO_ATTEMPT, checklistDone: true };

  it('unlocks a checklist-unlock self-check on the checklist alone, with no run', () => {
    expect(answerUnlocked({ gated: true, kind: 'self-check', unlock: 'checklist' }, history)).toBe(true);
    expect(answerUnlocked({ gated: true, kind: 'self-check', unlock: 'checklist' }, NO_ATTEMPT)).toBe(false);
    expect(answerUnlocked({ gated: false, kind: 'self-check', unlock: 'checklist' }, history)).toBe(false);
  });

  it('still needs a run for a py4kids self-check', () => {
    expect(answerUnlocked({ gated: true, kind: 'self-check' }, history)).toBe(false);
    expect(answerUnlocked({ gated: true, kind: 'self-check' }, { ...history, runs: 1 })).toBe(true);
  });

  it('writes exercise events for practice and mock-test items', () => {
    expect(eventKindOf('practice')).toBe('exercise');
    expect(eventKindOf('mocktest')).toBe('exercise');
    expect(eventKindOf('checkpoint')).toBe('checkpoint');
  });
});

describe('practice items', () => {
  const view = practiceView(aio, UNIT);
  const byLabel = (label: string) => view.items.find((i) => i.label === label)!;

  it('label each item with its set, type and difficulty', () => {
    expect(byLabel('F1-p01').practiceLabel).toBe('Set A · mc · intro');
    expect(byLabel('F1-p03').practiceLabel).toBe('Set B · proof · core');
    expect(practiceLabel(demo.entries[0]!.data.items[0]!)).toBeNull();
    expect(practiceView(demo, 'unit-01-demo').items[0]!.practiceLabel).toBeNull();
  });

  it('a Set A MC item checks a typed letter and ships its answer after an attempt', () => {
    const mc = byLabel('F1-p01');
    expect(mc.checkKind).toBe('answer');
    expect(mc.typed).toBe(true);
    expect(mc.formatHint).toBe('One letter, A–E');
    expect(mc.answerHref).toBe(`/aio-demo/${UNIT}/practice/answer/f1-p01.json`);
    expect(shipsAnswer(itemByLabel('F1-p01'))).toBe(true);
    expect(answerProjection(itemByLabel('F1-p01'))!.html).toContain('<strong>Explanation.</strong>');
  });

  it('a read-only item has no Run: its starter opens in a scratch editor, with the D4 line', () => {
    for (const label of ['F1-p01', 'F1-p02']) {
      const item = byLabel(label);
      expect(item.readOnly).toBe(true);
      expect(item.editor).toBe(false);
      expect(item.scratch).toBe(true);
      expect(item.starter).toBeNull();
      expect(item.starterCode).toBe(itemByLabel(label).starter);
    }
    // No starter: no scratch editor.
    expect(byLabel('F1-p03').scratch).toBe(false);
    // py4kids items are unchanged.
    const py = practiceView(demo, 'unit-01-demo').items[0]!;
    expect([py.readOnly, py.editor, py.scratch, py.unlock]).toEqual([false, true, false, null]);
  });

  it('a Set A self-check unlocks on its checklist and ships its answer; a Set B item never does', () => {
    const a = byLabel('F1-p02');
    expect([a.checkKind, a.unlock]).toEqual(['self-check', 'checklist']);
    expect(a.answerHref).not.toBeNull();
    const b = byLabel('F1-p03');
    expect([b.checkKind, b.unlock, b.answerHref]).toEqual(['self-check', 'checklist', null]);
    expect(shipsAnswer(itemByLabel('F1-p03'))).toBe(false);
    expect(answerProjection(itemByLabel('F1-p03'))).toBeNull();
  });

  it('only Set A items have an answer projection, and no check projection carries an answer', () => {
    const routes = itemRoutes([aio]);
    const shipped = routes.filter((r) => answerProjection(r.item) !== null).map((r) => r.item.label);
    expect(shipped).toEqual(['F1-p01', 'F1-p02']);
    for (const r of routes) expect(JSON.stringify(checkProjection(r.book, r.item))).not.toContain('answer_md');
  });
});

describe('the mock-test view', () => {
  it('a one-day test: points, time, instructions and the problems with no day heading', () => {
    const view = mocktestView(aio, 'r1-001');
    expect(view.totalPoints).toBe('30 points');
    expect(view.time).toBe('180 minutes');
    expect(view.instructions).toEqual(['Answer every part.']);
    expect(view.days).toHaveLength(1);
    expect(view.days[0]!.heading).toBeNull();
    expect(view.days[0]!.items.map((i) => [i.label, i.points])).toEqual([
      ['Problem 1', '10 points'],
      ['Problem 2', '20 points'],
    ]);
    for (const item of view.days[0]!.items) {
      expect([item.checkKind, item.unlock, item.answerHref, item.readOnly]).toEqual(['self-check', 'checklist', null, true]);
      expect(item.eventKind).toBe('exercise');
    }
    expect(view.intro.join('')).toContain('Work alone.');
    expect(MOCKTEST_LINE).toBe('Data files and solutions are not provided online.');
  });

  it('a two-day test groups its problems by day', () => {
    const view = mocktestView(aio, 'r2-001');
    expect(view.time).toBe('2 days, 240 minutes each');
    expect(view.days.map((d) => [d.heading, d.items.map((i) => i.label)])).toEqual([
      ['Day 1 (240 minutes)', ['Problem 1']],
      ['Day 2 (240 minutes)', ['Problem 2']],
    ]);
    expect(view.days[1]!.items[0]!.day).toBe(2);
  });

  it('is only for mock tests; a mock test has no lesson, slides or run data', () => {
    expect(() => mocktestView(aio, UNIT)).toThrow(/not a mock test/);
    const view = readingView(aio, 'r1-001');
    expect([view.kind, view.hasLesson, view.slidesHref, view.runHref]).toEqual(['mocktest', false, null, null]);
    expect(practicePaths([aio]).map((p) => p.entry)).toEqual([UNIT, 'r1-001', 'r2-001']);
  });
});

describe('the review and notation views', () => {
  it('a unit with a review links to it; the review shows its blocks, reveals collapsed', () => {
    expect(readingView(aio, UNIT).reviewHref).toBe(`/aio-demo/${UNIT}/review/`);
    expect(readingView(demo, 'unit-01-demo').reviewHref).toBeNull();
    expect(reviewPaths([aio, demo])).toEqual([{ book: 'aio-demo', entry: UNIT }]);
    const view = reviewView(aio, UNIT);
    expect(view.title).toBe('Unit Review');
    expect(view.unitTitle).toBe('Scientific Python Demo');
    expect(view.readOnlyNote).toBe(READ_ONLY_LINE);
    const html = view.blocks.join('\n');
    expect(html).toContain('<summary>Self-quiz answers</summary>');
    expect(html).not.toMatch(/<details[^>]*\sopen/);
    expect(() => reviewView(demo, 'unit-01-demo')).toThrow(/no review/);
  });

  it('the notation page renders notation_md, linked from the book page', () => {
    const view = notationView(aio);
    expect(view.ownHeading).toBe(true);
    expect(view.html).toContain('<math');
    expect(bookPage(aio).notationHref).toBe('/aio-demo/notation/');
    expect(bookPage(demo).notationHref).toBeNull();
  });
});

describe('labels and counts', () => {
  it('name mock tests on the book page and count them', () => {
    const page = bookPage(aio);
    expect(page.counts).toEqual({ unit: 1, checkpoint: 0, project: 0, mocktest: 2 });
    expect(countsText(page.counts)).toBe('1 unit, 2 mock tests');
    expect(countsText(bookPage(demo).counts)).toBe('1 unit, 1 checkpoint');
    const mock = page.entries.find((e) => e.id === 'r1-001')!;
    expect([mock.kindLabel, mock.practice]).toEqual(['Mock test', { href: '/aio-demo/r1-001/practice/', label: 'Problems', count: 2 }]);
    expect([KIND_LABELS.mocktest, PRACTICE_LABELS.mocktest]).toEqual(['Mock test', 'Problems']);
    expect(page.entries.find((e) => e.id === UNIT)!.slidesHref).toBe(`/aio-demo/${UNIT}/slides/`);
  });

  it('label mock-test and review pages for the resume link', () => {
    expect(pageContext(aio, '/aio-demo/r1-001/').resumeTitle).toBe('Mock Test r1-001 (mock test)');
    expect(pageContext(aio, '/aio-demo/r1-001/practice/').resumeTitle).toBe('Mock Test r1-001 (problems)');
    expect(pageContext(aio, `/aio-demo/${UNIT}/review/`).resumeTitle).toBe('Scientific Python Demo (review)');
  });

  it('link a glossary term to its first teaching entry', () => {
    const term = glossaryView(aio).terms[0]!;
    expect(term.firstTaught).toEqual({ label: 'Unit 1: Scientific Python Demo', href: `/aio-demo/${UNIT}/` });
    expect(glossaryView(demo).terms[0]!.firstTaught).toEqual({ label: 'Unit 1', href: '/demo/unit-01-demo/' });
  });
});
