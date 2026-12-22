/**
 * Short-answer variants (design 018 D4; plan sav-001 Part 3): the build-time side of an `answer`
 * item's `variants`. `variantsFile` is the one builder of the file the browser fetches,
 * `/<book>/<entry>/practice/variants/<anchor>.<version8>.json`; the practice page, the reading
 * view and the route all call it, so a page and its file cannot disagree.
 *
 * - The envelope is exactly `{version, answer_format, variants: [{n, statement_html, hash}]}`,
 *   ordered by `n` (2..K; variant 1 is the page's own statement). No answer is in it: `hash` is the
 *   answer's, salted with `<item key>#v<n>` (`variantKey`).
 * - `answer_format` is what grades: the check format's `case`, `whitespace` and `aliases` as the
 *   bundle has them. The hint is display text, already on the page.
 * - `version` is the SHA-256 (hex) of the canonical JSON of the rest, so a renderer change or a
 *   format change gives a new file name. It has no `sha256:` prefix: it is a file version, and no
 *   page carries a check hash's form.
 *
 * Build-time only (`node:crypto` and the Markdown pipeline): the island imports its types, and
 * `variantKey` from `variants.ts`.
 */

import { createHash } from 'node:crypto';
import { itemRoutes, type ItemRoute } from './checks';
import { focusableMath, renderMarkdown } from './markdown';
import { canonicalJson } from './revision';
import type { LoadedBook } from './bundle';
import type { Item } from './types';
import type { VariantFormat, VariantsFile } from './variants';

/** An item's statement as its page shows it (variant 1), and as each variant shows its own. */
export const renderStatement = (md: string, aio = false): string => (aio ? focusableMath(renderMarkdown(md)) : renderMarkdown(md));

/** The item's variants file; null for an item without variants, and for any but a unit exercise or a Try-it. */
export function variantsFile(item: Item): VariantsFile | null {
  const check = item.check;
  if (check.kind !== 'answer' || (item.kind !== 'unit' && item.kind !== 'try-it')) return null;
  const rows = item.variants ?? [];
  if (rows.length === 0) return null;
  const format = check.answer_format;
  const answer_format: VariantFormat = { case: format.case };
  if (format.whitespace !== undefined) answer_format.whitespace = format.whitespace;
  if (format.aliases !== undefined) answer_format.aliases = { ...format.aliases };
  // Neither kind is an aio book's, so the statement's renderer is the plain one.
  const variants = rows
    .map((row) => ({ n: row.n, statement_html: renderStatement(row.statement_md), hash: row.hash }))
    .sort((a, b) => a.n - b.n);
  const rest = { answer_format, variants };
  return { version: createHash('sha256').update(canonicalJson(rest), 'utf8').digest('hex'), ...rest };
}

/** The part of a version in the file's name. */
export const version8 = (version: string): string => version.slice(0, 8);

export const variantsUrl = (book: string, entry: string, anchor: string, version: string): string =>
  `/${book}/${entry}/practice/variants/${anchor}.${version8(version)}.json`;

export interface VariantsRoute extends ItemRoute {
  file: VariantsFile;
}

/** Every item with variants, with its file: exactly the files the site ships. */
export function variantsRoutes(books: LoadedBook[]): VariantsRoute[] {
  return itemRoutes(books).flatMap((route) => {
    const file = variantsFile(route.item);
    return file === null ? [] : [{ ...route, file }];
  });
}
