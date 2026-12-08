/**
 * The concept-mastery score (design 015 D5, card evidence only until plan cases-001), shared by
 * the book map's island (src/scripts/mastery-map.ts) and the unit strip's island
 * (src/scripts/concept-strip.ts). Dependency-free apart from the Leitner box rule, so neither
 * island pulls build-time code into the browser.
 *
 * - A card attributed to k concepts weighs 1/k for each (design 012 D8).
 * - It scores 1 when its Leitner box is at least 3, else 0. An unreviewed card scores 0, so the
 *   bar shows progress through the concept's practice, not only accuracy.
 * - mastery = sum(weight x score) / sum(weight) over the concept's attributed cards.
 * - No attributed card: "no practice yet". Attributed cards, none reviewed: "not started".
 */

import { boxOf, KNOWN_BOX, type CardState } from './leitner';
import type { ConceptRef, EntryId } from './types';

/** The islands' projection (`/<book>/mastery.json`), built by `masteryProjection` (mastery.ts). */
export interface MasteryProjection {
  book: string;
  /** Every card of the book -> every distinct concept it is attributed to (k = its length). */
  cards: Record<string, ConceptRef[]>;
  /** Every concept of the book: the registry's, then any other named by an entry's `concepts`. */
  concepts: ConceptRef[];
  /** Entry -> each concept of its strip (introduced, then practised) -> the entry's own cards attributed to it. */
  units: Record<EntryId, Record<ConceptRef, string[]>>;
}

export type Evidence =
  | { state: 'no-practice' }
  | { state: 'not-started' }
  /** `share` in [0, 1]. */
  | { state: 'percent'; share: number };

export const NO_PRACTICE_TEXT = 'no practice yet';
export const NOT_STARTED_TEXT = 'not started';

/** The D5 score over a concept's attributed card keys. */
export function evidenceOf(
  keys: readonly string[],
  cards: Readonly<Record<string, readonly string[]>>,
  states: ReadonlyMap<string, CardState>,
): Evidence {
  if (keys.length === 0) return { state: 'no-practice' };
  if (!keys.some((key) => states.has(key))) return { state: 'not-started' };
  let total = 0;
  let known = 0;
  for (const key of keys) {
    const weight = 1 / Math.max(1, cards[key]?.length ?? 1);
    total += weight;
    if (boxOf(states.get(key)) >= KNOWN_BOX) known += weight;
  }
  return { state: 'percent', share: total > 0 ? known / total : 0 };
}

/** Each concept's attributed card keys, book-wide. */
export function cardsByConcept(projection: MasteryProjection): Map<ConceptRef, string[]> {
  const out = new Map<ConceptRef, string[]>(projection.concepts.map((id) => [id, []]));
  for (const [key, concepts] of Object.entries(projection.cards)) {
    for (const id of concepts) {
      const list = out.get(id);
      if (list) list.push(key);
      else out.set(id, [key]);
    }
  }
  return out;
}

/** Every concept's book-wide evidence (the book page's map). */
export function bookEvidence(projection: MasteryProjection, states: ReadonlyMap<string, CardState>): Map<ConceptRef, Evidence> {
  const out = new Map<ConceptRef, Evidence>();
  for (const [id, keys] of cardsByConcept(projection)) out.set(id, evidenceOf(keys, projection.cards, states));
  return out;
}

/** One entry's strip evidence, scoped to the entry's own cards. */
export function unitEvidence(
  projection: MasteryProjection,
  entryId: EntryId,
  states: ReadonlyMap<string, CardState>,
): Map<ConceptRef, Evidence> {
  const out = new Map<ConceptRef, Evidence>();
  for (const [id, keys] of Object.entries(projection.units[entryId] ?? {})) out.set(id, evidenceOf(keys, projection.cards, states));
  return out;
}

/**
 * Each concept's book-wide mastery in [0, 1]: the 1/k-weighted share of its cards in box >= 3
 * (an unreviewed card counts as box 1; a concept with no card is 0).
 */
export function conceptMastery(projection: MasteryProjection, states: ReadonlyMap<string, CardState>): Map<ConceptRef, number> {
  const out = new Map<ConceptRef, number>();
  for (const [id, keys] of cardsByConcept(projection)) {
    const e = evidenceOf(keys, projection.cards, states);
    out.set(id, e.state === 'percent' ? e.share : 0);
  }
  return out;
}

/**
 * Whether the device holds any progress for `book`: a card state, or an event of the book. Without
 * any, every concept's evidence is "no practice yet" or "not started", exactly what the build
 * renders (text and `data-state`), so the islands skip the projection on page load: it is a large
 * file, and fetching it during the load delayed the largest paint (Lighthouse, mobile).
 */
export function hasBookProgress(book: string, states: ReadonlyMap<string, unknown>, events: readonly { book: string }[]): boolean {
  return states.size > 0 || events.some((e) => e.book === book);
}

/** What a row shows: the bar's value (null hides the bar) and its text. */
export function evidenceText(e: Evidence): { pct: number | null; text: string } {
  if (e.state === 'no-practice') return { pct: null, text: NO_PRACTICE_TEXT };
  if (e.state === 'not-started') return { pct: null, text: NOT_STARTED_TEXT };
  const pct = Math.round(e.share * 100);
  return { pct, text: `${pct}%` };
}
