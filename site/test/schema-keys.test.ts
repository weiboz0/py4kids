/**
 * Every key the site's code reads is declared in the bundle schema (plan 103, Architecture).
 * Add each new bundle-reading view model (Phases B–E) to CONSUMERS.
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadBook, loadBooks, repoRoot, type LoadedBook } from '../src/lib/bundle';
import { bookLinks, catalogCards, releaseTag } from '../src/lib/catalog';
import { bookPage, glossaryView, notationView, referenceView } from '../src/lib/book-page';
import { slideDecks } from '../src/lib/slide-view';
import { deckProjection, deckSummary } from '../src/lib/cards';
import { attribution, masteryMap, masteryProjection, unitStrip } from '../src/lib/mastery';
import { pageContext } from '../src/lib/page-context';
import { unitLinks } from '../src/lib/unit-switcher';
import { entryPaths, mocktestView, practicePaths, practiceView, readingView, reviewPaths, reviewView, warmPipeline } from '../src/lib/entry';
import { answerProjection, bundleFiles, checkProjection, itemRoutes, lessonRunProjection } from '../src/lib/checks';
import { variantsRoutes } from '../src/lib/answer-variants';
import { bookStructure, lessonToc } from '../src/lib/sections';
import { runnableBundle } from './helpers/aio-runs';
import { distinctReads, makeDeclared, Recorder, undeclaredReads } from './helpers/schema-keys';

const FIXTURE = join(import.meta.dirname, 'fixtures', 'bundles', 'demo');
const AIO_FIXTURE = join(import.meta.dirname, 'fixtures', 'bundles', 'aio-demo');
/** aio-ml's pilot items with trial cases (plan aio-006). */
const AIO_CASES = join(import.meta.dirname, 'fixtures', 'aio-cases', 'aio-ml');
const CONTENT = join(repoRoot(), 'site', 'content');
const hasRealBundles = existsSync(CONTENT) && loadable();

function loadable(): boolean {
  try {
    loadBooks({ contentDir: CONTENT });
    return true;
  } catch {
    return false;
  }
}

/** Every function that reads bundle data for a page. */
const CONSUMERS: ((books: LoadedBook[]) => unknown)[] = [
  bookLinks,
  catalogCards,
  (books) => releaseTag(books),
  (books) => books.map((b) => releaseTag(books, b)),
  // Phase E: the book page, the glossary and the quick reference.
  (books) => books.map(bookPage),
  (books) => books.map(glossaryView),
  (books) => books.map(referenceView),
  (books) => books.map(slideDecks),
  // Phase D: the card deck, the mastery map and the progress island's page context.
  (books) => books.map(deckProjection),
  (books) => books.map(deckSummary),
  (books) => books.map((b) => [...attribution(b).cards, ...attribution(b).items]),
  (books) => books.map((b) => masteryMap(b)),
  (books) => books.map(masteryProjection),
  // site-ux-001 Phase F: the map with every concept and its links, and each entry's concept strip.
  (books) => books.map((b) => masteryMap(b, { books })),
  (books) => books.map((b) => b.book.entries.map((e) => unitStrip(b, e.id, { books }))),
  (books) => books.map((b) => b.book.entries.map((e) => pageContext(b, `/${b.id}/${e.id}/`))),
  // Phase B: the reading view, the practice page and the code stylesheet's warm-up.
  (books) => entryPaths(books),
  (books) => practicePaths(books),
  (books) => books.flatMap((b) => b.book.entries.map((e) => readingView(b, e.id))),
  (books) => practicePaths(books).map((p) => practiceView(books.find((b) => b.id === p.book)!, p.entry)),
  (books) => warmPipeline(books),
  // Plan 104 Phase B: the check, answer and lesson-run projections and the served files.
  (books) => itemRoutes(books).map((r) => checkProjection(r.book, r.item)),
  (books) => itemRoutes(books).map((r) => answerProjection(r.item)),
  (books) => books.flatMap((b) => b.entries.map((e) => lessonRunProjection(b, e))),
  (books) => books.map(bundleFiles),
  // Plan sav-001: the short answers' variants files.
  variantsRoutes,
  // Plan aio-003 F.6: the review, notation and mock-test views.
  (books) => reviewPaths(books).map((p) => reviewView(books.find((b) => b.id === p.book)!, p.entry)),
  (books) => books.map(notationView),
  (books) => books.flatMap((b) => b.book.entries.filter((e) => e.kind === 'mocktest').map((e) => mocktestView(b, e.id))),
  // Plan site-ux-001 D/E: the section tree (via its structure report) and the on-page contents.
  (books) => books.map(bookStructure),
  (books) => books.flatMap((b) => b.book.entries.map((e) => lessonToc(b, e.id))),
  // Plan site-ux-002 A: the header's unit switcher, on a book-level page and with each entry current.
  (books) => books.map((b) => unitLinks(b)),
  (books) => books.map((b) => b.book.entries.map((e) => unitLinks(b, { entry: e.id, reading: true }))),
];

function run(books: LoadedBook[]): void {
  for (const consume of CONSUMERS) JSON.stringify(consume(books));
}

describe('declared', () => {
  const declared = makeDeclared();
  const raw = (file: string) => loadBook(FIXTURE).entries.find((e) => e.record.file === file)!.data;

  it('follows oneOf branches, items and if/then', () => {
    const unit = raw('entries/unit-01-demo.json');
    const checkpoint = raw('entries/checkpoint-01-demo.json');
    expect(declared('entry_file', checkpoint, ['items', 0, 'check'], 'hash')).toBe(true);
    expect(declared('entry_file', unit, ['items', 0, 'check'], 'hash')).toBe(false); // a self-check
    expect(declared('entry_file', unit, ['items', 0], 'solution')).toBe(false);
    expect(declared('entry_file', unit, ['lesson', 'blocks', 0], 'md')).toBe(true);
    expect(declared('entry_file', unit, ['lesson', 'blocks', 0], 'output')).toBe(true); // optional, absent
    expect(declared('entry_file', unit, ['cards', 1], 'distractors')).toBe(true);
    expect(declared('entry_file', unit, ['cards', 0], 'distractors')).toBe(false); // a predict card
  });

  it('declares the keys of a data map (`answer_format.aliases`), within any `propertyNames` enum', () => {
    const checkpoint = structuredClone(raw('entries/checkpoint-01-demo.json')) as unknown as {
      items: { check: { answer_format: Record<string, unknown> } }[];
    };
    checkpoint.items[0]!.check.answer_format.aliases = { '^': '↑' };
    const format = ['items', 0, 'check', 'answer_format'];
    expect(declared('entry_file', checkpoint, format, 'aliases')).toBe(true);
    expect(declared('entry_file', checkpoint, [...format, 'aliases'], '^')).toBe(true);
    expect(declared('entry_file', checkpoint, format, 'synonyms')).toBe(false);
  });
});

describe('the site reads only declared keys', () => {
  it('catches an undeclared read', () => {
    const recorder = new Recorder();
    const book = loadBook(FIXTURE, { wrap: recorder.wrap });
    void (book.book.book as unknown as Record<string, unknown>).cover;
    void (book.entries[0]!.data.items[0] as unknown as Record<string, unknown>).solution;
    expect(undeclaredReads(recorder)).toEqual([
      'book.json /book cover',
      'entries/unit-01-demo.json /items/0 solution',
    ]);
  });

  it('judges each book.json against its own document (books with and without PDF links)', () => {
    // Every book's manifest is `book.json`: a release where one book has PDF links and the last one
    // loaded has none must not report the first book's link reads as undeclared.
    const recorder = new Recorder();
    const fixture = JSON.parse(readFileSync(join(FIXTURE, 'book.json'), 'utf8')) as Record<string, unknown>;
    const pdfs = Object.fromEntries(['student-print', 'student', 'answer-key', 'teacher'].map((e) => [e, `https://example.org/demo-${e}.pdf`]));
    // Separate copies, as loadBook parses each file: two documents never share an object.
    const withLinks = recorder.wrap({ ...structuredClone(fixture), pdfs }, 'book.json');
    recorder.wrap({ ...structuredClone(fixture), pdfs: null }, 'book.json');
    void (withLinks.pdfs as Record<string, string>).student;
    expect(undeclaredReads(recorder)).toEqual([]);
  });

  it('on the fixture bundle', () => {
    const recorder = new Recorder();
    run([loadBook(FIXTURE, { wrap: recorder.wrap })]);
    expect(undeclaredReads(recorder)).toEqual([]);
    expect(distinctReads(recorder)).toBeGreaterThan(10);
    // The section tree reads each block's `teaches` marker (plan site-ux-001 D).
    expect(recorder.reads.some((r) => r.key === 'teaches')).toBe(true);
  });

  it('on the aio fixture bundle (parts, read-only blocks, reveals, practice and mock-test items)', () => {
    const recorder = new Recorder();
    run([loadBook(AIO_FIXTURE, { wrap: recorder.wrap }), loadBook(FIXTURE, { wrap: recorder.wrap })]);
    expect(undeclaredReads(recorder)).toEqual([]);
    const reads = new Set(recorder.reads.map((r) => r.key));
    for (const key of ['parts', 'runnable', 'images', 'summary', 'set', 'points', 'unlock', 'review', 'mocktest', 'notation_md', 'entries']) {
      expect(reads.has(key), key).toBe(true);
    }
  });

  it('on the aio fixture bundle with code that runs (schema 3.4.0)', () => {
    const recorder = new Recorder();
    run([loadBook(runnableBundle(), { wrap: recorder.wrap })]);
    expect(undeclaredReads(recorder)).toEqual([]);
    const reads = new Set(recorder.reads.map((r) => r.key));
    for (const key of ['packages', 'needs', 'cwd', 'session']) expect(reads.has(key), key).toBe(true);
  });

  it('for an aio book with test cases (plan aio-006)', () => {
    const recorder = new Recorder();
    run([loadBook(AIO_CASES, { wrap: recorder.wrap })]);
    expect(recorder.reads.some((r) => r.key === 'completion')).toBe(true);
    expect(undeclaredReads(recorder)).toEqual([]);
  });

  // Every consumer renders every real book through recording proxies: about a minute once the
  // test cases (plan cases-001) grew the bundles, so it gets a budget well past the default.
  it.skipIf(!hasRealBundles)('on every real bundle under site/content', () => {
    const recorder = new Recorder();
    const books = loadBooks({ contentDir: CONTENT, wrap: recorder.wrap });
    run(books);
    expect(undeclaredReads(recorder)).toEqual([]);
    expect(distinctReads(recorder)).toBeGreaterThan(10 * books.length);
  }, 300_000);
});
