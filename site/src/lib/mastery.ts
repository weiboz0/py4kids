/**
 * Concept progress at build time (design 012 D8; design 015 D5; plan site-ux-001 Phase F): the
 * book page's map, each entry's concept strip, and the islands' projection `/<book>/mastery.json`.
 *
 * - Attribution: a predict card counts toward its lesson block's `concepts`, a concept card
 *   toward its `concept`, an item toward its `concepts`.
 * - Every concept appears: the registry's, and every concept an entry's `concepts` names
 *   (a qualified `<book>:<id>` is named and linked from that book). There is no threshold and
 *   no mode filter (design 015 D5).
 * - Evidence is the concept's cards and items (plan cases-001 Phase D.5): the projection carries
 *   every item's concepts, its check revision (`revision.ts`), how it is scored and whether it is
 *   a core exercise. The score itself lives in `mastery-score.ts`, which the islands import; this
 *   module is build-time only (it reads the glossary and practice-page anchors).
 * - In-class Try-its (plan tryit-001 C.3; design 015 D4, D5) are evidence like exercises: they
 *   count toward their concepts in the strip and the map, and the map links each one by its
 *   reading-view anchor. They are never core (the done rule ignores them) and never counted as
 *   exercises.
 */

import type { LoadedBook } from './bundle';
import { glossaryAnchors, glossaryHref } from './book-page';
import { bookHref } from './catalog';
import { blocksByKey, lessonBlocks } from './lesson-blocks';
import { scoringOf, type MasteryProjection, type ProjectedItem } from './mastery-score';
import { itemRevision } from './revision';
import { contentModel, lessonTree, type LessonTree } from './sections';
import { itemAnchors } from './checks';
import { isTryit, tryitAnchorsOf } from './tryits';
import type { ConceptId, ConceptRef, EntryId, Item } from './types';

export { conceptMastery, type MasteryProjection } from './mastery-score';

/** The heading of the map group for concepts owned by another book. */
export const OTHER_BOOKS_GROUP = 'From other books';
/** The heading of the map group for an unqualified entry concept missing from the registry. */
export const UNREGISTERED_GROUP = 'Other';

/** A teaching link. `teachesKey`: the marked block, when the link targets a teaching marker. */
export interface TeachingLink {
  href: string;
  label: string;
  /** The marked block's key; the strip island resolves it to its section's id on the same page. */
  teachesKey?: string;
}

/** The section id (band or card) holding a marked block on its entry's reading view, or null. */
export type SectionAnchorOf = (book: LoadedBook, entryId: EntryId, blockKey: string) => string | null;

export interface ConceptOptions {
  /** Every loaded book, for qualified ids (defaults to the book alone). */
  books?: readonly LoadedBook[];
  /** Defaults to `sectionAnchor` (the reading view's own section tree). */
  sectionAnchor?: SectionAnchorOf;
}

const trees = new WeakMap<LoadedBook, Map<EntryId, LessonTree | null>>();

/**
 * The id of the band or card holding a block, from the same section tree the reading view
 * renders (`site/src/lib/sections.ts`), so the anchor is the rendered section's id. Null when the
 * lesson renders flat or the block is in its opening.
 */
export const sectionAnchor: SectionAnchorOf = (book, entryId, blockKey) => {
  let byEntry = trees.get(book);
  if (!byEntry) trees.set(book, (byEntry = new Map()));
  if (!byEntry.has(entryId)) {
    const lesson = book.entries.find((e) => e.record.id === entryId)?.data.lesson;
    byEntry.set(entryId, lesson ? lessonTree(lesson, contentModel(book)) : null);
  }
  const tree = byEntry.get(entryId);
  if (!tree || tree.flat) return null;
  const has = (blocks: readonly { key: string }[]) => blocks.some((b) => b.key === blockKey);
  for (const band of tree.bands) {
    if (band.heading?.key === blockKey || has(band.lead)) return band.id;
    for (const card of band.cards) if (has(card.blocks)) return card.id;
  }
  return null;
};

const distinct = <T>(values: readonly T[]): T[] => [...new Set(values)];

// ---------------------------------------------------------------------------------------------
// Attribution

/** Each card's concepts and each concept's item count, from the bundle. */
export function attribution(book: LoadedBook): { cards: Map<string, ConceptId[]>; items: Map<ConceptId, number> } {
  const blocks = blocksByKey(book);
  const cards = new Map<string, ConceptId[]>();
  const items = new Map<ConceptId, number>();
  for (const { data } of book.entries) {
    for (const card of data.cards) {
      const concepts = card.kind === 'predict' ? (blocks.get(card.block)?.concepts ?? []) : [card.concept];
      cards.set(card.key, distinct(concepts));
    }
    for (const item of data.items) for (const id of distinct(item.concepts)) items.set(id, (items.get(id) ?? 0) + 1);
  }
  return { cards, items };
}

// ---------------------------------------------------------------------------------------------
// Concept references

const QUALIFIED = /^([a-z0-9][a-z0-9-]*):(.+)$/;

export interface ResolvedConcept {
  /** The reference as the entry names it. */
  id: ConceptRef;
  /** The book that owns the concept. */
  bookId: string;
  /** Its id in that book's registry. */
  localId: ConceptId;
  name: string;
  /** The owning book, when it is loaded. */
  owner: LoadedBook | undefined;
}

/** A concept reference's owning book, registry id and name. */
export function resolveConcept(ref: ConceptRef, book: LoadedBook, books: readonly LoadedBook[] = [book]): ResolvedConcept {
  const match = QUALIFIED.exec(ref);
  const bookId = match ? match[1]! : book.id;
  const localId = match ? match[2]! : ref;
  const owner = bookId === book.id ? book : books.find((b) => b.id === bookId);
  const name = owner?.book.concepts.find((c) => c.id === localId)?.name ?? localId;
  return { id: ref, bookId, localId, name, owner };
}

export const entryLabel = (book: LoadedBook, entryId: EntryId): string => {
  const record = book.book.entries.find((r) => r.id === entryId);
  if (!record) return entryId;
  const kind = { unit: 'Unit', checkpoint: 'Checkpoint', project: 'Project', mocktest: 'Mock test' }[record.kind];
  if (record.number === null) return record.title;
  // A title that already names its kind and number ("Unit 1 — Reading the Input", "Checkpoint 01: …") is used as is.
  if (new RegExp(`^${kind}\\s+0*${record.number}\\b`, 'i').test(record.title)) return record.title;
  return `${kind} ${record.number}: ${record.title}`;
};

const entryHref = (bookId: string, entryId: EntryId) => `${bookHref(bookId)}${entryId}/`;

/** The entries of a book that introduce a concept (by its registry id), in syllabus order. */
function introducingEntries(book: LoadedBook, localId: ConceptId): EntryId[] {
  return book.entries.filter((e) => e.data.entry.concepts?.introduces.includes(localId)).map((e) => e.record.id);
}

/**
 * A concept's teaching link: the marked card's or band's anchor; else its introducing unit's page
 * (in the named book, for a qualified id); else the owning book's glossary entry; else null. It
 * never invents an introduction.
 */
export function teachingLink(concept: ResolvedConcept, options: ConceptOptions = {}): TeachingLink | null {
  const owner = concept.owner;
  if (!owner) return null;
  const introducers = introducingEntries(owner, concept.localId);
  // The marker: in an introducing entry first, then anywhere in the owning book.
  const order = [
    ...introducers.map((id) => owner.entries.find((e) => e.record.id === id)!),
    ...owner.entries.filter((e) => !introducers.includes(e.record.id)),
  ];
  for (const entry of order) {
    const marked = lessonBlocks(entry.data.lesson).find((b) => b.teaches?.includes(concept.localId));
    if (!marked) continue;
    const anchor = (options.sectionAnchor ?? sectionAnchor)(owner, entry.record.id, marked.key);
    const base = entryHref(owner.id, entry.record.id);
    return { href: anchor ? `${base}#${anchor}` : base, label: entryLabel(owner, entry.record.id), teachesKey: marked.key };
  }
  if (introducers.length > 0) {
    return { href: entryHref(owner.id, introducers[0]!), label: entryLabel(owner, introducers[0]!) };
  }
  const index = owner.book.glossary.findIndex((t) => t.concept === concept.localId);
  if (index >= 0) return { href: `${glossaryHref(owner.id)}#${glossaryAnchors(owner)[index]}`, label: 'Glossary' };
  return null;
}

// ---------------------------------------------------------------------------------------------
// The unit strip

export interface StripRow extends Omit<ResolvedConcept, 'owner'> {
  role: 'introduces' | 'practices';
  anchor: TeachingLink | null;
  /** The entry's own cards attributed to the concept (its unit-scoped evidence). */
  cards: string[];
  /** The entry's own items attributed to the concept (the rest of its unit-scoped evidence). */
  items: string[];
}

/** An entry's cards attributed to a concept reference (a qualified ref matches only itself). */
function unitCards(book: LoadedBook, entryId: EntryId, cards: Map<string, ConceptId[]>): Map<ConceptRef, string[]> {
  const out = new Map<ConceptRef, string[]>();
  const entry = book.entries.find((e) => e.record.id === entryId);
  for (const card of entry?.data.cards ?? []) {
    for (const id of cards.get(card.key) ?? []) {
      const list = out.get(id);
      if (list) list.push(card.key);
      else out.set(id, [card.key]);
    }
  }
  return out;
}

/** An entry's items attributed to a concept reference. */
function unitItems(book: LoadedBook, entryId: EntryId): Map<ConceptRef, string[]> {
  const out = new Map<ConceptRef, string[]>();
  const entry = book.entries.find((e) => e.record.id === entryId);
  for (const item of entry?.data.items ?? []) {
    for (const id of distinct(item.concepts)) {
      const list = out.get(id);
      if (list) list.push(item.key);
      else out.set(id, [item.key]);
    }
  }
  return out;
}

/** The concepts of an entry's strip: its `introduces`, then its `practices` (each once). */
function stripRefs(book: LoadedBook, entryId: EntryId): { id: ConceptRef; role: StripRow['role'] }[] {
  const concepts = book.entries.find((e) => e.record.id === entryId)?.data.entry.concepts;
  if (!concepts) return [];
  const introduces = distinct(concepts.introduces);
  const practices = distinct(concepts.practices).filter((id) => !introduces.includes(id));
  return [...introduces.map((id) => ({ id, role: 'introduces' as const })), ...practices.map((id) => ({ id, role: 'practices' as const }))];
}

/** The strip under an entry's title (build time): a row per introduced, then practised, concept. */
export function unitStrip(book: LoadedBook, entryId: EntryId, options: ConceptOptions = {}): StripRow[] {
  if (!book.entries.some((e) => e.record.id === entryId)) throw new Error(`${book.id}: no entry ${entryId}`);
  const books = options.books ?? [book];
  const byConcept = unitCards(book, entryId, attribution(book).cards);
  const itemsOf = unitItems(book, entryId);
  return stripRefs(book, entryId).map(({ id, role }) => {
    const concept = resolveConcept(id, book, books);
    const { owner: _owner, ...named } = concept;
    return { ...named, role, anchor: teachingLink(concept, options), cards: byConcept.get(id) ?? [], items: itemsOf.get(id) ?? [] };
  });
}

/**
 * A strip row's build-time state: what the island shows on a device with no progress for the book
 * (`unitEvidence` with no card state and no item progress), so it may skip the projection then (mastery-island.ts).
 */
export function stripRowState(row: Pick<StripRow, 'cards' | 'items'>): 'no-practice' | 'not-started' {
  return row.cards.length === 0 && row.items.length === 0 ? 'no-practice' : 'not-started';
}

// ---------------------------------------------------------------------------------------------
// The book map

export interface MapLink {
  href: string;
  label: string;
}

export interface MapConcept {
  id: ConceptRef;
  name: string;
  cards: number;
  items: number;
  /** Where it is introduced (its teaching anchor), or null. */
  introduced: TeachingLink | null;
  /** The entries whose `concepts.practices` name it. */
  practisedIn: MapLink[];
  /** Per unit with exercises attributed to it: the unit's practice page and how many (Try-its aside). */
  exercises: { practice: MapLink; count: number }[];
  /** Each in-class Try-it attributed to it: its panel on the unit's reading view (plan tryit-001 C.3). */
  tryits: MapLink[];
}

export interface MasteryMap {
  groups: { category: string; concepts: MapConcept[] }[];
}

/** A map row's build-time state: `bookEvidence` with no card state and no item progress (see stripRowState). */
export function mapConceptState(c: Pick<MapConcept, 'cards' | 'items'>): 'no-practice' | 'not-started' {
  return c.cards === 0 && c.items === 0 ? 'no-practice' : 'not-started';
}

/** Every concept of the book: the registry's in order, then others named by entries' `concepts`. */
export function bookConcepts(book: LoadedBook): ConceptRef[] {
  const out = book.book.concepts.map((c) => c.id);
  const seen = new Set(out);
  for (const { data } of book.entries) {
    const concepts = data.entry.concepts;
    if (!concepts) continue;
    for (const id of [...concepts.introduces, ...concepts.practices]) {
      if (!seen.has(id)) {
        seen.add(id);
        out.push(id);
      }
    }
  }
  return out;
}

function cardCounts(cards: Map<string, ConceptId[]>): Map<ConceptId, number> {
  const out = new Map<ConceptId, number>();
  for (const concepts of cards.values()) for (const id of concepts) out.set(id, (out.get(id) ?? 0) + 1);
  return out;
}

/** The book page's map layout (build time): every concept, grouped by registry category. */
export function masteryMap(book: LoadedBook, options: ConceptOptions = {}): MasteryMap {
  const books = options.books ?? [book];
  const { cards, items } = attribution(book);
  const counts = cardCounts(cards);
  const categories = new Map(book.book.concepts.map((c) => [c.id, c.category]));

  // Practising entries and attributed unit exercises, per concept.
  const practisedIn = new Map<ConceptRef, MapLink[]>();
  const exercises = new Map<ConceptRef, { practice: MapLink; count: number }[]>();
  const tryits = new Map<ConceptRef, MapLink[]>();
  for (const { record, data } of book.entries) {
    const entry = { href: entryHref(book.id, record.id), label: entryLabel(book, record.id) };
    for (const id of distinct(data.entry.concepts?.practices ?? [])) practisedIn.set(id, [...(practisedIn.get(id) ?? []), entry]);
    if (record.kind !== 'unit') continue;
    const practice = { href: `${entryHref(book.id, record.id)}practice/`, label: entry.label };
    const counts = new Map<ConceptRef, number>();
    for (const item of data.items) {
      if (isTryit(item)) continue;
      for (const id of distinct(item.concepts)) counts.set(id, (counts.get(id) ?? 0) + 1);
    }
    for (const [id, count] of counts) exercises.set(id, [...(exercises.get(id) ?? []), { practice, count }]);
    // Each Try-it by its panel's anchor on the reading view (design 015 D5).
    const anchors = tryitAnchorsOf(book, record.id, itemAnchors(data.items));
    for (const item of data.items) {
      const anchor = anchors.get(item.key);
      if (anchor === undefined) continue;
      const link = { href: `${entry.href}#${anchor}`, label: `${entry.label}: ${item.label}` };
      for (const id of distinct(item.concepts)) tryits.set(id, [...(tryits.get(id) ?? []), link]);
    }
  }

  const groups: MasteryMap['groups'] = [];
  for (const id of bookConcepts(book)) {
    const concept = resolveConcept(id, book, books);
    const category = categories.get(id) ?? (concept.bookId !== book.id ? OTHER_BOOKS_GROUP : UNREGISTERED_GROUP);
    let group = groups.find((g) => g.category === category);
    if (!group) {
      group = { category, concepts: [] };
      groups.push(group);
    }
    group.concepts.push({
      id,
      name: concept.name,
      cards: counts.get(id) ?? 0,
      items: items.get(id) ?? 0,
      introduced: teachingLink(concept, options),
      practisedIn: practisedIn.get(id) ?? [],
      exercises: exercises.get(id) ?? [],
      tryits: tryits.get(id) ?? [],
    });
  }
  // The foreign and unregistered groups after the registry's categories.
  const rank = (c: string) => (c === OTHER_BOOKS_GROUP ? 1 : c === UNREGISTERED_GROUP ? 2 : 0);
  groups.sort((a, b) => rank(a.category) - rank(b.category));
  return { groups };
}

/** An item's projection: its concepts, its current check revision, its scoring, core or not. */
export function projectedItem(item: Item): ProjectedItem {
  const cased = item.cases !== undefined && item.cases.length > 0;
  return {
    concepts: distinct(item.concepts),
    revision: itemRevision(item),
    scoring: scoringOf(cased ? 'cases' : item.check.kind),
    ...(cased ? { cases: item.cases!.length } : {}),
    // Only an aio case item is passed with its checklist too (plan aio-006).
    ...(item.completion !== undefined ? { completion: item.completion, checklist: (item.also_check ?? []).length } : {}),
    // A Try-it is practice, never core: the unit's done rule ignores it (design 015 D4).
    core: !item.stretch && item.kind !== 'challenge' && !isTryit(item),
  };
}

/**
 * The islands' projection (build time): every card, every concept, each entry's strip cards and
 * items, and every item's concepts, revision, scoring and core flag (plan cases-001 D.5).
 */
export function masteryProjection(book: LoadedBook): MasteryProjection {
  const { cards: attributed } = attribution(book);
  const cards: Record<string, ConceptId[]> = Object.fromEntries(attributed);
  const units: MasteryProjection['units'] = {};
  const unit_items: MasteryProjection['unit_items'] = {};
  const entry_items: MasteryProjection['entry_items'] = {};
  const items: MasteryProjection['items'] = {};
  for (const { record, data } of book.entries) {
    for (const item of data.items) items[item.key] = projectedItem(item);
    if (data.items.length > 0) entry_items[record.id] = data.items.map((item) => item.key);
    const refs = stripRefs(book, record.id);
    if (refs.length === 0) continue;
    const byConcept = unitCards(book, record.id, attributed);
    const itemsOf = unitItems(book, record.id);
    units[record.id] = Object.fromEntries(refs.map(({ id }) => [id, byConcept.get(id) ?? []]));
    unit_items[record.id] = Object.fromEntries(refs.map(({ id }) => [id, itemsOf.get(id) ?? []]));
  }
  return { book: book.id, cards, concepts: bookConcepts(book), units, items, unit_items, entry_items };
}
