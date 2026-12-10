/** The header's unit switcher (plan site-ux-002 Phase A) on the demo and aio fixtures. */
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadBook, type LoadedBook } from '../src/lib/bundle';
import { isReadingPage, pageContext } from '../src/lib/page-context';
import { UNITS_LABEL, unitLinks } from '../src/lib/unit-switcher';

const FIXTURES = join(import.meta.dirname, 'fixtures', 'bundles');
const demo = loadBook(join(FIXTURES, 'demo'));
const aio = loadBook(join(FIXTURES, 'aio-demo'));

/** The view on `pathname`, as Base.astro computes it. */
function viewAt(book: LoadedBook, pathname: string) {
  const { entry } = pageContext(book, pathname);
  return unitLinks(book, entry ? { entry, reading: isReadingPage(book, pathname) } : undefined);
}
const marked = (view: ReturnType<typeof unitLinks>) => view.links.filter((l) => l.current).map((l) => [l.id, l.current]);

describe('isReadingPage', () => {
  it("is the entry's own page, for every kind, and nothing else", () => {
    expect(isReadingPage(demo, '/demo/unit-01-demo/')).toBe(true);
    expect(isReadingPage(demo, '/demo/checkpoint-01-demo/')).toBe(true);
    expect(isReadingPage(aio, '/aio-demo/r1-001/')).toBe(true); // a mock test's page is its reading page
    expect(isReadingPage(demo, '/demo/unit-01-demo')).toBe(true); // no trailing slash
    expect(isReadingPage(demo, '/demo/unit-01-demo/index.html')).toBe(true);
    expect(isReadingPage(demo, '/demo/unit-01-demo/practice/')).toBe(false);
    expect(isReadingPage(demo, '/demo/unit-01-demo/slides/')).toBe(false);
    expect(isReadingPage(aio, '/aio-demo/01-F1-demo/review/')).toBe(false);
    expect(isReadingPage(demo, '/demo/')).toBe(false);
    expect(isReadingPage(demo, '/demo/glossary/')).toBe(false);
    expect(isReadingPage(demo, '/demo/no-such-entry/')).toBe(false);
  });
});

describe('unitLinks', () => {
  it('lists every entry in syllabus order, with its title, kind and reading-page href', () => {
    expect(unitLinks(demo).links).toEqual([
      { id: 'unit-01-demo', href: '/demo/unit-01-demo/', title: 'Unit 1 — Demo', kind: 'unit', current: null },
      { id: 'checkpoint-01-demo', href: '/demo/checkpoint-01-demo/', title: 'Checkpoint 1 — Demo', kind: 'checkpoint', current: null },
    ]);
  });

  it("marks the current entry 'page' on its reading page", () => {
    const view = viewAt(demo, '/demo/unit-01-demo/');
    expect(view.label).toBe('Unit 1 — Demo');
    expect(marked(view)).toEqual([['unit-01-demo', 'page']]);
    // The demo fixture has no project: checkpoints stand for the non-unit py4kids kinds.
    const checkpoint = viewAt(demo, '/demo/checkpoint-01-demo/');
    expect(checkpoint.label).toBe('Checkpoint 1 — Demo');
    expect(marked(checkpoint)).toEqual([['checkpoint-01-demo', 'page']]);
  });

  it("marks it 'true' on its practice page, where the link leads elsewhere", () => {
    const view = viewAt(demo, '/demo/unit-01-demo/practice/');
    expect(view.label).toBe('Unit 1 — Demo');
    expect(marked(view)).toEqual([['unit-01-demo', 'true']]);
    expect(marked(viewAt(demo, '/demo/checkpoint-01-demo/practice/'))).toEqual([['checkpoint-01-demo', 'true']]);
  });

  it('reads "Units" with no marked link on a book-level page', () => {
    for (const path of ['/demo/', '/demo/glossary/', '/demo/reference/', '/demo/cards/']) {
      const view = viewAt(demo, path);
      expect(view.label, path).toBe(UNITS_LABEL);
      expect(marked(view), path).toEqual([]);
    }
  });

  it('lists an aio book\'s unit and mock tests, marking a mock test "page" and a review "true"', () => {
    expect(unitLinks(aio).links.map((l) => [l.id, l.kind, l.title])).toEqual([
      ['01-F1-demo', 'unit', 'Scientific Python Demo'],
      ['r1-001', 'mocktest', 'Mock Test r1-001'],
      ['r2-001', 'mocktest', 'Mock Test r2-001'],
    ]);
    const mocktest = viewAt(aio, '/aio-demo/r2-001/');
    expect(mocktest.label).toBe('Mock Test r2-001');
    expect(marked(mocktest)).toEqual([['r2-001', 'page']]);
    const review = viewAt(aio, '/aio-demo/01-F1-demo/review/');
    expect(review.label).toBe('Scientific Python Demo');
    expect(marked(review)).toEqual([['01-F1-demo', 'true']]);
    expect(marked(viewAt(aio, '/aio-demo/01-F1-demo/'))).toEqual([['01-F1-demo', 'page']]);
  });
});
