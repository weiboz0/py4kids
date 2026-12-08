/**
 * The structure report (plan site-ux-001 D.4; design 015 D7): `pnpm -C site structure-report`.
 *
 * For every site bundle under site/content (or $PY4KIDS_SITE_CONTENT) it builds each lesson's
 * section tree with the reading view's own rules (src/lib/sections.ts) and records, per lesson,
 * its bands, cards, chips and step badges, or "flat" with the reason. It writes
 * build/structure-report.json (git-ignored) and prints one summary line per book, then each
 * flat lesson. scripts/build-site.sh runs it after `astro build`; test/structure.test.ts runs the
 * same function over site/content and fails on a flat lesson that is not allowed
 * (test/fixtures/structure-allow.json). This script only reports: exit status 0 unless no bundle
 * loads.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { loadBooks, repoRoot } from '../src/lib/bundle.ts';
import { bookStructure, formatStructure } from '../src/lib/sections.ts';

const books = loadBooks();
if (books.length === 0) {
  console.error('structure-report: FAIL: no site bundle under site/content (run the export first)');
  process.exit(1);
}
const report = books.map(bookStructure);
const out = join(repoRoot(), 'build', 'structure-report.json');
mkdirSync(join(repoRoot(), 'build'), { recursive: true });
writeFileSync(out, `${JSON.stringify({ books: report }, null, 2)}\n`);
for (const book of report) {
  console.log(formatStructure(book));
  for (const lesson of book.lessons.filter((l) => l.flat)) console.log(`  flat: ${lesson.entry} (${lesson.reason})`);
}
console.log(`structure-report: wrote ${out}`);
