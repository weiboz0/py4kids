/**
 * What the concept strip and the concept map islands share (plan site-ux-001 Phase F; the
 * load-time skip): when to fetch `/<book>/mastery.json`, and which page events refresh them.
 *
 * DOM-free, so the fetch / skip / refresh behaviour is unit-tested (site/test/mastery-island.test.ts)
 * with the in-memory store and plain `EventTarget`s.
 */

import { PROGRESS_IMPORTED_EVENT } from './dom-events';
import type { CardState } from './leitner';
import {
  bookEvidence,
  evidenceText,
  itemsByConcept,
  itemsProgress,
  unitEvidence,
  unitStatus,
  type Evidence,
  type MasteryProjection,
  type UnitStatus,
} from './mastery-score';
import type { ConceptRef } from './types';
import type { ProgressEvent, ProgressStore } from './progress';

/**
 * Whether the device may hold progress for `book`: a card state of the book, or any event of the
 * book in the log. Events cover every other kind of evidence (an item's Check or checklist, a
 * slide, a lesson run), so without a card state and without an event every concept's evidence is
 * "no practice yet" or "not started", exactly what the build renders (text and `data-state`), and
 * the islands skip the projection on page load: it is a large file, and fetching it during the
 * load delayed the largest paint (Lighthouse, mobile).
 *
 * Conservative: a card state answers without reading the log, and a log that cannot be read counts
 * as "may have progress" (the island fetches and renders what it can read), so a failed read never
 * hides progress behind the build-time rows.
 */
export async function hasBookProgress(
  store: Pick<ProgressStore, 'hasEvents'>,
  book: string,
  states: ReadonlyMap<string, unknown>,
): Promise<boolean> {
  if (states.size > 0) return true;
  try {
    return await store.hasEvents(book);
  } catch {
    return true;
  }
}

/** What an island renders from: the book's card states, its projection and its events (item evidence). */
export interface IslandData {
  states: Map<string, CardState>;
  projection: MasteryProjection;
  /** The book's events, read only on the fetch path; null when the log cannot be read. */
  events: ProgressEvent[] | null;
}

/**
 * Reads the store and, unless `skipIfEmpty` and the device holds nothing of the book
 * (hasBookProgress), fetches the projection and reads the event log (the items' evidence, plan
 * cases-001 D.5). `null` means "skipped: the build-time rows are exact". A card read that fails
 * rejects (the island keeps its build-time rows, as before the skip); an event-log read that fails
 * gives `events: null`, and the views below then write only what the cards alone decide.
 */
export async function islandData(
  store: Pick<ProgressStore, 'cards' | 'hasEvents' | 'bookEvents'>,
  book: string,
  loadProjection: (book: string) => Promise<MasteryProjection>,
  skipIfEmpty: boolean,
): Promise<IslandData | null> {
  const states = await store.cards(book);
  if (skipIfEmpty && !(await hasBookProgress(store, book, states))) return null;
  const [projection, events] = await Promise.all([
    loadProjection(book),
    store.bookEvents(book).catch((error: unknown): null => {
      console.warn('py4kids concept progress: the event log could not be read', error);
      return null;
    }),
  ]);
  return { states, projection, events };
}

/**
 * Keeps the concepts an island may write: all of them when the log was read; without it only the
 * concepts with no attributed item, whose evidence is their cards alone. A concept with items keeps
 * what the page shows, never a card-only figure that could be lower than the truth.
 */
function writable(evidence: Map<ConceptRef, Evidence>, items: ReadonlyMap<ConceptRef, readonly string[]>, read: boolean): Map<ConceptRef, Evidence> {
  return read ? evidence : new Map([...evidence].filter(([id]) => (items.get(id) ?? []).length === 0));
}

/**
 * What the concept strip writes from a read: each concept's evidence and the unit status line.
 * With an unread log (`events: null`) the rows with items and the status (item-based) are left as
 * they are (absent here).
 */
export function stripView(data: IslandData, entryId: string): { evidence: Map<ConceptRef, Evidence>; status: UnitStatus | null } {
  const { projection, states, events } = data;
  const progress = itemsProgress(projection, events ?? []);
  const items = new Map(Object.entries(projection.unit_items?.[entryId] ?? {}));
  return {
    evidence: writable(unitEvidence(projection, entryId, states, progress), items, events !== null),
    status: events === null ? null : unitStatus(projection, entryId, states, progress),
  };
}

/**
 * What the map writes from a read: each concept's evidence, and whether to open it (a reviewed
 * card or an attempted item). With an unread log the rows with items are left as they are.
 */
export function mapView(data: IslandData): { evidence: Map<ConceptRef, Evidence>; open: boolean } {
  const { projection, states, events } = data;
  const progress = itemsProgress(projection, events ?? []);
  return {
    evidence: writable(bookEvidence(projection, states, progress), itemsByConcept(projection), events !== null),
    open: states.size > 0 || [...progress.values()].some((p) => p.attempted),
  };
}

/** An island's read (store and projection) and how it shows a read on the page. */
export interface Island<T> {
  read(skipIfEmpty: boolean): Promise<T>;
  /**
   * Shows a read; never called with a read older than one already shown. It computes every value
   * first and then writes them (rowWrites, writeRows), and marks the island ready last.
   */
  apply(data: T): void;
  /** A failed read of the newest refresh, or a failed `apply` (the page keeps what it shows). */
  fail(error: unknown): void;
}

/**
 * Wires an island's refreshes: the page load and a back-forward cache restore may skip the
 * projection (`refresh(true)`); a progress import always fetches it (`refresh(false)`), since it
 * just wrote to the store.
 *
 * Refreshes may overlap (an import while the load still waits for the projection), and their reads
 * may finish out of order. Each refresh takes a generation number, and a read is shown only when it
 * is newer than the read already shown (monotonic apply): an older read that arrives after a newer
 * one was shown is dropped, so older evidence never overwrites newer evidence; but a newer refresh
 * that fails, or never settles, blocks nothing, so an older read still reaches the page. A failed
 * read is reported only for the newest refresh. A read counts as shown only once its `apply`
 * returned: an `apply` that throws is reported (never an unhandled rejection) and blocks nothing,
 * so a pending older read may still apply. Returns the refresh function (its promise settles once the read is shown,
 * dropped or reported).
 */
export function bindIsland<T>(doc: EventTarget, win: EventTarget, island: Island<T>): (skipIfEmpty: boolean) => Promise<void> {
  let started = 0;
  let shown = 0;
  const refresh = async (skipIfEmpty: boolean): Promise<void> => {
    const generation = ++started;
    let data: T;
    try {
      data = await island.read(skipIfEmpty);
    } catch (error) {
      if (generation === started) island.fail(error);
      return;
    }
    if (generation <= shown) return;
    try {
      island.apply(data);
    } catch (error) {
      // Nothing counts as shown: a pending older read may still apply.
      island.fail(error);
      return;
    }
    shown = generation;
  };
  void refresh(true);
  doc.addEventListener(PROGRESS_IMPORTED_EVENT, () => void refresh(false));
  win.addEventListener('pageshow', (event) => {
    if ((event as PageTransitionEvent).persisted) void refresh(true);
  });
  return refresh;
}

/** One row's values, computed before any write (an island's apply is atomic in effect). */
export interface RowWrite {
  row: HTMLElement;
  state: Evidence['state'];
  pct: number | null;
  text: string;
}

/** The writes for the rows with evidence (`idOf` names a row's concept); a row without evidence keeps what it shows. */
export function rowWrites(
  rows: Iterable<HTMLElement>,
  idOf: (row: HTMLElement) => string | undefined,
  evidence: ReadonlyMap<string, Evidence>,
): RowWrite[] {
  const out: RowWrite[] = [];
  for (const row of rows) {
    const e = evidence.get(idOf(row) ?? '');
    if (e) out.push({ row, state: e.state, ...evidenceText(e) });
  }
  return out;
}

/** Writes computed rows: the bar (`barSelector`), the text (`textSelector`) and `data-state`. */
export function writeRows(writes: readonly RowWrite[], barSelector: string, textSelector: string): void {
  for (const { row, state, pct, text } of writes) {
    const bar = row.querySelector<HTMLProgressElement>(barSelector);
    const label = row.querySelector<HTMLElement>(textSelector);
    if (bar) {
      bar.hidden = pct === null;
      bar.value = pct ?? 0;
    }
    if (label) label.textContent = text;
    row.dataset.state = state;
  }
}
