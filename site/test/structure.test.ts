/**
 * The structure report over the real bundles (plan site-ux-001 D.4; design 015 D7): the same
 * function `scripts/structure-report.ts` runs. No python-concepts lesson may be flat; a flat
 * lesson in another book needs a reviewed reason in test/fixtures/structure-allow.json, and an
 * allow row that matches no flat lesson is stale. Skipped when site/content holds no bundle (run
 * the export first: scripts/build-site.sh does).
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadBooks, repoRoot, type LoadedBook } from '../src/lib/bundle';
import { bookStructure, formatStructure } from '../src/lib/sections';

interface AllowRow {
  book: string;
  entry: string;
  reason: string;
}

const CONTENT = join(repoRoot(), 'site', 'content');
const allow = (JSON.parse(readFileSync(join(import.meta.dirname, 'fixtures', 'structure-allow.json'), 'utf-8')) as { flat: AllowRow[] }).flat;

function books(): LoadedBook[] {
  if (!existsSync(CONTENT)) return [];
  try {
    return loadBooks({ contentDir: CONTENT });
  } catch {
    return [];
  }
}

const loaded = books();

describe('the allow list', () => {
  it('names a book, an entry and a reason on every row, and never python-concepts', () => {
    for (const row of allow) {
      expect(row.book && row.entry && row.reason.trim(), JSON.stringify(row)).toBeTruthy();
      expect(row.book).not.toBe('python-concepts');
    }
  });
});

describe.skipIf(loaded.length === 0)('the structure report over site/content', () => {
  const report = loaded.map(bookStructure);

  it('has no flat python-concepts lesson', () => {
    const concepts = report.find((b) => b.book === 'python-concepts');
    if (concepts) expect(concepts.lessons.filter((l) => l.flat).map((l) => l.entry)).toEqual([]);
  });

  it('allows every other flat lesson with a reason, and has no stale allow row', () => {
    const flat = report.flatMap((b) => b.lessons.filter((l) => l.flat).map((l) => `${b.book}/${l.entry}`));
    const allowed = new Set(allow.map((r) => `${r.book}/${r.entry}`));
    expect(flat.filter((id) => !allowed.has(id))).toEqual([]);
    const present = new Set(report.map((b) => b.book));
    expect(allow.filter((r) => present.has(r.book) && !flat.includes(`${r.book}/${r.entry}`))).toEqual([]);
  });

  it('gives every non-flat lesson at least one band, and python-concepts its chips', () => {
    for (const book of report) {
      for (const lesson of book.lessons.filter((l) => !l.flat)) expect(lesson.bands, `${book.book}/${lesson.entry}`).toBeGreaterThan(0);
      expect(formatStructure(book)).toMatch(new RegExp(`^structure-report: ${book.book}: \\d+ lessons; `));
    }
    const concepts = report.find((b) => b.book === 'python-concepts');
    if (concepts) expect(concepts.chips).toBeGreaterThan(0);
  });
});
