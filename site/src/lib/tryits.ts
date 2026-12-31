/**
 * In-class Try-its on the site (design 015 D4, D5, D7, D8; plan tryit-001 Phase C).
 *
 * A Try-it (schema 3.0.0) is an item of `kind: 'try-it'` whose `block` names its lesson
 * `tryit-panel` block (`…/lesson/<id>#panel`). It is practice, not assessment:
 * - it is off the practice page and every exercise count (`practiceView`, `practicePaths`,
 *   `readingView.practiceCount`, the map's exercise counts);
 * - it is never core for the unit's done rule (`projectedItem`);
 * - it counts toward its concepts' mastery (the strip and the map), and the map links it by its
 *   reading-view anchor (`tryitAnchors`), the id of its practice section inside the panel.
 *
 * Its check route and files are an exercise's (`checks.ts` `itemRoutes`, anchored over the full
 * item list), so the panel's Check fetches `/<book>/<entry>/practice/check/<route anchor>.json`.
 * Its reading-view anchor starts from that same route anchor and moves on only when the lesson's
 * own section ids (bands and cards) or a reserved id already hold it.
 *
 * Kept free of the Markdown pipeline: it reads item labels and the section tree only.
 */

import type { LoadedBook } from './bundle';
import { contentModel, isReserved, lessonTree } from './sections';
import type { Item } from './types';

/** Is the item an in-class Try-it (schema 3.0.0)? */
export const isTryit = (item: Item): boolean => item.kind === 'try-it';

/** The label of a Try-it's panel in the reading view and of its slide (design 015 D7). */
export const TRYIT_LABEL = 'Try it';

/** An aio item's Given code: closed under its statement, which shows the same code. */
export const GIVEN_ABOVE = 'Given code, as above; it runs before yours';
/** A Try-it's statement shows no code, so its Given code stands open, and is not "above". */
export const GIVEN_HERE = 'Given code; it runs before yours';

/**
 * Each Try-it's anchor on its entry's reading view, by item key, in item order: its route anchor
 * (`itemAnchors(items)[i]`, given as `routeAnchors`), with `-2`, `-3`, … when a band or card of the
 * lesson, a reserved id or an earlier Try-it already holds it.
 */
export function tryitAnchorsOf(book: LoadedBook, entryId: string, routeAnchors: readonly string[]): Map<string, string> {
  const entry = book.entries.find((e) => e.record.id === entryId);
  const out = new Map<string, string>();
  if (!entry) return out;
  const items = entry.data.items;
  if (!items.some(isTryit)) return out;
  const taken = new Set<string>();
  const tree = entry.data.lesson ? lessonTree(entry.data.lesson, contentModel(book)) : null;
  for (const band of tree?.bands ?? []) {
    taken.add(band.id);
    for (const card of band.cards) taken.add(card.id);
  }
  items.forEach((item, i) => {
    if (!isTryit(item)) return;
    const base = routeAnchors[i] ?? `try-it-${i + 1}`;
    let id = base;
    for (let n = 2; taken.has(id) || isReserved(id); n += 1) id = `${base}-${n}`;
    taken.add(id);
    out.set(item.key, id);
  });
  return out;
}
