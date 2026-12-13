/**
 * The structural leak check for converted contest programs (schema 3.1.0; plan acsl-cases-001),
 * on a built `dist/`. A `stdin-cases` item's expected outputs exist only as case hashes, so:
 *
 * - no fixture file of it (`<book>/files/<entry>/fixtures/ex<N>/...`, `.in` or `.out`) is served;
 * - its check projection (`<book>/<entry>/practice/check/<anchor>.json`) carries exactly the
 *   `cases` projection's keys, and each case only the case keys: no expected-output field.
 *
 * Structural, never textual: a short number that a statement or an input shows legitimately (an
 * ACSL output is often one) can never raise a false alarm, and a planted expected field is caught
 * whatever it holds.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { LoadedBook } from '../../src/lib/bundle';
import { CASE_KEYS, CASES_CHECK_KEYS } from '../../src/lib/check-model';
import { itemAnchors } from '../../src/lib/checks';

function filesUnder(dir: string): string[] {
  if (!existsSync(dir)) return [];
  return readdirSync(dir, { withFileTypes: true }).flatMap((d) => (d.isDirectory() ? filesUnder(join(dir, d.name)) : [join(dir, d.name)]));
}

/** Every `stdin-cases` item of the books, with its entry and anchor. */
export function stdinCasesItems(books: LoadedBook[]) {
  return books.flatMap((book) =>
    book.entries.flatMap((entry) => {
      const anchors = itemAnchors(entry.data.items);
      return entry.data.items
        .map((item, i) => ({ book: book.id, entry: entry.record.id, anchor: anchors[i]!, item }))
        .filter((r) => r.item.check.kind === 'stdin-cases');
    }),
  );
}

/** One line per structural leak of a converted item in `dist` (empty: none). */
export function stdinCasesLeakFindings(dist: string, books: LoadedBook[]): string[] {
  const out: string[] = [];
  for (const r of stdinCasesItems(books)) {
    // A unit exercise's fixtures are ex<N>/, a checkpoint question's q<N>/ (plan acsl-cases-005).
    const stem = `${r.item.kind === 'checkpoint' ? 'q' : 'ex'}${r.item.number}`;
    const fixtures = join(dist, r.book, 'files', r.entry, 'fixtures', stem);
    for (const file of filesUnder(fixtures)) out.push(`${r.item.key}: fixture file ${file} is served`);
    const path = join(dist, r.book, r.entry, 'practice', 'check', `${r.anchor}.json`);
    if (!existsSync(path)) {
      out.push(`${r.item.key}: no check projection`);
      continue;
    }
    const projection = JSON.parse(readFileSync(path, 'utf-8')) as Record<string, unknown>;
    for (const key of Object.keys(projection)) {
      if (!(CASES_CHECK_KEYS as readonly string[]).includes(key)) out.push(`${r.item.key}: projection field ${key}`);
    }
    if (projection.kind !== 'cases') out.push(`${r.item.key}: projection kind ${String(projection.kind)}`);
    const cases = Array.isArray(projection.cases) ? (projection.cases as Record<string, unknown>[]) : [];
    // Ten is a minimum (plan acsl-cases-002): the projection carries exactly the bundle item's cases.
    const own = r.item.cases?.length ?? 0;
    if (cases.length !== own || cases.length < 10) out.push(`${r.item.key}: ${cases.length} cases (the item has ${own})`);
    for (const c of cases) {
      for (const key of Object.keys(c)) {
        if (!(CASE_KEYS as readonly string[]).includes(key)) out.push(`${r.item.key}: case ${String(c.n)} field ${key}`);
      }
    }
  }
  return out;
}
