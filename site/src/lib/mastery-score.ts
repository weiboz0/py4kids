/**
 * The concept-mastery score (design 015 D5; plan cases-001 Phase D), shared by the book map's
 * island (src/scripts/mastery-map.ts), the unit strip's island (src/scripts/concept-strip.ts) and
 * the practice pager's status (src/lib/pager.ts). Dependency-free apart from the Leitner box rule,
 * so no island pulls build-time code (or the check runtime) into the browser.
 *
 * - **Cards:** a card attributed to k concepts weighs 1/k for each (design 012 D8). It scores 1
 *   when its Leitner box is at least 3, else 0.
 * - **Items** (exercises, checkpoint and project problems): an item attributed to k concepts weighs
 *   1/k for each. It scores its best on its **current revision** (`itemProgress`), 0..1:
 *   - a case item: the maximum, over its events with the current revision and a result for each
 *     of its N cases (N >= 10, plan acsl-cases-002), of passes / N (a stopped Check, with fewer
 *     results, is never scored);
 *   - a single-check item: 1 when an event with the current revision passed, else 0 (a partial
 *     assert or fixtures run never counts as full);
 *   - a self-check item: 1 when its latest checklist on the current revision is done.
 *   - an aio case item (`completion: 'cases+checklist'`, plan aio-006; design 019 D5) scores as a case
 *     item, and is **passed** only when a full Check also found its required unscored answers (such
 *     an event's result is `pass`) and every line of its checklist is ticked on the current
 *     revision; the unit rule asks for both too. An item without that field, checklist
 *     beside it or not, passes on its cases alone. `itemPassed` and `meetsUnitRule` are the one place
 *     that says so: the pager, the strip, the map, the contents and the unit status read them.
 *   Events without a revision (written before revisions existed) or with another revision are
 *   history only: they never count, and a pass among them shows as "earlier version".
 * - mastery = sum(weight x score) / sum(weight) over the concept's attributed cards and items. An
 *   unreviewed card and an unattempted item score 0, so the bar shows progress through the
 *   concept's practice, not only accuracy.
 * - Nothing attributed: "no practice yet". Something attributed, nothing reviewed or attempted
 *   (on the current revision): "not started".
 * - A unit is **done** when every core (non-stretch) exercise's current-revision best is at least
 *   0.8 (`meetsUnitRule`), and **in progress** once anything in it is attempted; challenges never block done.
 */

import { boxOf, KNOWN_BOX, type CardState } from './leitner';
import type { ConceptRef, EntryId } from './types';

/** How an item is scored: its test cases, its single check, or its self-check list. */
export type Scoring = 'cases' | 'check' | 'self';

/** What an item's progress is derived from, besides its events. */
export interface ScoredItem {
  /** Its current check revision (`revision.ts`). */
  revision: string;
  scoring: Scoring;
  /** A case item's number of cases (plan acsl-cases-002); absent: `MIN_CASES`. */
  cases?: number;
  /** Passed only with its checklist and its required unscored answers too (aio items, plan aio-006). */
  completion?: Completion;
  /** With `completion`: how many lines its checklist has; absent or 0, there is nothing to tick. */
  checklist?: number;
}
export type Completion = 'cases+checklist';

/** An item in the islands' projection. */
export interface ProjectedItem extends ScoredItem {
  /** Every distinct concept it is attributed to (k = its length). */
  concepts: ConceptRef[];
  /** A core exercise: not a stretch (Challenge) item. Only core items decide "done". */
  core: boolean;
}

/** The islands' projection (`/<book>/mastery.json`), built by `masteryProjection` (mastery.ts). */
export interface MasteryProjection {
  book: string;
  /** Every card of the book -> every distinct concept it is attributed to (k = its length). */
  cards: Record<string, ConceptRef[]>;
  /** Every concept of the book: the registry's, then any other named by an entry's `concepts`. */
  concepts: ConceptRef[];
  /** Entry -> each concept of its strip (introduced, then practised) -> the entry's own cards attributed to it. */
  units: Record<EntryId, Record<ConceptRef, string[]>>;
  /** Every item of the book, by item key. */
  items: Record<string, ProjectedItem>;
  /** Entry -> each concept of its strip -> the entry's own items attributed to it. */
  unit_items: Record<EntryId, Record<ConceptRef, string[]>>;
  /** Entry -> every item of the entry, in order (its unit status). */
  entry_items: Record<EntryId, string[]>;
}

export type Evidence =
  | { state: 'no-practice' }
  | { state: 'not-started' }
  /** `share` in [0, 1]. */
  | { state: 'percent'; share: number };

export const NO_PRACTICE_TEXT = 'no practice yet';
export const NOT_STARTED_TEXT = 'not started';

/**
 * The fewest cases a case item has (check-model.ts `MIN_CASES`; a test keeps the two equal). An
 * item whose count is not given (a page or projection built before plan acsl-cases-002) is scored
 * as having this many, as before.
 */
export const MIN_CASES = 10;

/**
 * What the page says of an item's scoring, in the `data-` attributes of its section
 * (`PracticeItem.astro`) and of its Try-it contents link (`LessonToc.astro`).
 */
export interface ScoredData {
  revision?: string;
  scoring?: string;
  cases?: string;
  /** Present on an item that declares fewer cases than `MIN_CASES` (`single_set`, plan aio-006). */
  singleSet?: string;
  completion?: string;
  checklist?: string;
}

/** The item that those attributes describe. */
export function scoredItem(data: ScoredData): ScoredItem {
  const completion = data.completion === 'cases+checklist' ? data.completion : undefined;
  return {
    revision: data.revision ?? '',
    scoring: (data.scoring ?? 'check') as Scoring,
    cases: caseCount(data.cases, data.singleSet !== undefined),
    ...(completion ? { completion, checklist: Number(data.checklist ?? 0) || 0 } : {}),
  };
}

/**
 * A Try-it contents link's score text from its events (oldest first) and its data attributes:
 * "best N%" once attempted on its current revision, else null (the score stays hidden).
 */
export function tryitLinkScore(events: readonly ScoreEvent[], data: ScoredData): string | null {
  const progress = itemProgress(events, scoredItem(data));
  return progress.attempted ? `best ${Math.round(progress.best * 100)}%` : null;
}

/**
 * A `data-cases` attribute's case count: a whole number of at least `MIN_CASES` (of at least 1 for a
 * `single_set` item, whose data cannot vary), else undefined (the minimum).
 */
export function caseCount(attribute: string | undefined, singleSet = false): number | undefined {
  const n = attribute === undefined ? NaN : Number(attribute);
  return Number.isInteger(n) && n >= (singleSet ? 1 : MIN_CASES) ? n : undefined;
}

/** The share of core exercises' best a unit needs for "done" (each at least this). */
export const DONE_THRESHOLD = 0.8;

// ---------------------------------------------------------------------------------------------
// Items

/** The fields of a progress event the scores read (`progress.ts` ProgressEvent). */
export interface ScoreEvent {
  kind: string;
  result: string;
  revision?: string;
  detail?: { cases?: readonly { pass: boolean }[]; checklist?: readonly boolean[] };
}

/** The kinds a Check (or a typed answer) writes. */
const CHECK_KINDS = new Set(['exercise', 'checkpoint', 'project']);

/** An item's progress, from its events (oldest first). */
export interface ItemProgress {
  /** The best score on the current revision, in [0, 1]. */
  best: number;
  /** Some attempt was recorded on the current revision. */
  attempted: boolean;
  /** Some event was recorded at all (any revision, or none; an `also_check` list too). */
  touched: boolean;
  /** A pass (a done checklist, for a self-check item) on a revisionless or other revision. */
  earlier: boolean;
  /** Only on a `completion` item: what its cases do not show and it still needs. */
  open?: {
    checklist: boolean;
    /** Its best Check did not find every required answer that is not scored. */
    answers: boolean;
    /** The best score of a Check that did. */
    complete: number;
  };
}

export const NO_PROGRESS: ItemProgress = { best: 0, attempted: false, touched: false, earlier: false };

/** The scoring of a practice item from its check kind (`data-check-kind`). */
export const scoringOf = (checkKind: string): Scoring => (checkKind === 'cases' ? 'cases' : checkKind === 'self-check' ? 'self' : 'check');

/** Is the item passed: every case, and all else that its `completion` asks for? */
export const itemPassed = (progress: ItemProgress): boolean => (progress.open?.complete ?? progress.best) >= 1 && !progress.open?.checklist;

/** Does the item count toward its unit's "done"? */
export const meetsUnitRule = (progress: ItemProgress | undefined): boolean =>
  progress !== undefined && (progress.open?.complete ?? progress.best) >= DONE_THRESHOLD && !progress.open?.checklist;

/** Is every line ticked in the last checklist that `events` recorded at `revision`? */
function ticked(events: readonly ScoreEvent[], revision: string | undefined, lines: number): boolean {
  if (lines === 0) return true;
  const last = events.filter((e) => e.kind === 'self-check' && e.revision !== undefined && e.revision === revision).at(-1);
  const list = last?.detail?.checklist ?? [];
  return list.length === lines && list.every(Boolean);
}

/** An item's progress on its current revision (see the module comment). */
export function itemProgress(events: readonly ScoreEvent[], item: ScoredItem): ItemProgress {
  const self = item.scoring === 'self';
  const attempts = events.filter((e) => (self ? e.kind === 'self-check' : CHECK_KINDS.has(e.kind)));
  const current = attempts.filter((e) => e.revision !== undefined && e.revision === item.revision);
  const passed = (e: ScoreEvent) => e.result === (self ? 'done' : 'pass');
  let best = 0;
  let complete = 0;
  if (item.scoring === 'cases') {
    const total = item.cases ?? MIN_CASES;
    for (const e of current) {
      const cases = e.detail?.cases ?? [];
      if (cases.length !== total) continue; // stopped (or not a full case run): never scored
      const share = cases.filter((c) => c.pass).length / total;
      best = Math.max(best, share);
      // A Check records whether it found the required answers beside its cases (`detail.checklist`).
      if (e.detail?.checklist?.every(Boolean) ?? (share < 1 || passed(e))) complete = Math.max(complete, share);
    }
  } else if (self) {
    best = current.length > 0 && passed(current[current.length - 1]!) ? 1 : 0;
  } else {
    best = current.some(passed) ? 1 : 0;
  }
  const progress: ItemProgress = {
    best,
    attempted: current.length > 0,
    touched: events.length > 0,
    earlier: attempts.some((e) => e.revision !== item.revision && passed(e)),
  };
  if (item.completion === undefined) return progress;
  const lines = item.checklist ?? 0;
  progress.open = {
    checklist: !ticked(events, item.revision, lines),
    answers: best > complete,
    complete,
  };
  // An earlier version was passed only with its own checklist (as long as it was then).
  progress.earlier = attempts.some((e) => {
    if (e.revision === undefined || e.revision === item.revision || !passed(e)) return false;
    const list = events.filter((x) => x.kind === 'self-check' && x.revision === e.revision).at(-1)?.detail?.checklist;
    return list === undefined ? lines === 0 : list.every(Boolean);
  });
  return progress;
}

/** Every projected item's progress, from the store's events (any order; any book). */
export function itemsProgress(projection: MasteryProjection, events: readonly (ScoreEvent & { item_key: string; timestamp?: string })[]): Map<string, ItemProgress> {
  const byKey = new Map<string, (ScoreEvent & { timestamp?: string })[]>();
  for (const e of events) {
    if (!Object.hasOwn(projection.items, e.item_key)) continue;
    const list = byKey.get(e.item_key);
    if (list) list.push(e);
    else byKey.set(e.item_key, [e]);
  }
  const out = new Map<string, ItemProgress>();
  for (const [key, list] of byKey) {
    list.sort((a, b) => (a.timestamp ?? '').localeCompare(b.timestamp ?? ''));
    out.set(key, itemProgress(list, projection.items[key]!));
  }
  return out;
}

// ---------------------------------------------------------------------------------------------
// Evidence

/** The items side of a concept's evidence: its attributed item keys and their progress. */
export interface ItemEvidence {
  keys: readonly string[];
  items: Readonly<Record<string, ProjectedItem>>;
  progress: ReadonlyMap<string, ItemProgress>;
}

const weightOf = (concepts: readonly string[] | undefined) => 1 / Math.max(1, concepts?.length ?? 1);

/** The D5 score over a concept's attributed card keys and (optionally) item keys. */
export function evidenceOf(
  keys: readonly string[],
  cards: Readonly<Record<string, readonly string[]>>,
  states: ReadonlyMap<string, CardState>,
  items?: ItemEvidence,
): Evidence {
  const itemKeys = items?.keys ?? [];
  if (keys.length === 0 && itemKeys.length === 0) return { state: 'no-practice' };
  const started =
    keys.some((key) => states.has(key)) || itemKeys.some((key) => items!.progress.get(key)?.attempted === true);
  if (!started) return { state: 'not-started' };
  let total = 0;
  let known = 0;
  for (const key of keys) {
    const weight = weightOf(cards[key]);
    total += weight;
    if (boxOf(states.get(key)) >= KNOWN_BOX) known += weight;
  }
  for (const key of itemKeys) {
    const weight = weightOf(items!.items[key]?.concepts);
    total += weight;
    known += weight * (items!.progress.get(key)?.best ?? 0);
  }
  return { state: 'percent', share: total > 0 ? Math.min(1, known / total) : 0 };
}

function byConcept(concepts: readonly ConceptRef[], attributed: Iterable<[string, readonly ConceptRef[]]>): Map<ConceptRef, string[]> {
  const out = new Map<ConceptRef, string[]>(concepts.map((id) => [id, []]));
  for (const [key, ids] of attributed) {
    for (const id of ids) {
      const list = out.get(id);
      if (list) list.push(key);
      else out.set(id, [key]);
    }
  }
  return out;
}

/** Each concept's attributed card keys, book-wide. */
export function cardsByConcept(projection: MasteryProjection): Map<ConceptRef, string[]> {
  return byConcept(projection.concepts, Object.entries(projection.cards));
}

/** Each concept's attributed item keys, book-wide. */
export function itemsByConcept(projection: MasteryProjection): Map<ConceptRef, string[]> {
  return byConcept(
    projection.concepts,
    Object.entries(projection.items ?? {}).map(([key, item]) => [key, item.concepts] as [string, ConceptRef[]]),
  );
}

const NO_ITEM_PROGRESS: ReadonlyMap<string, ItemProgress> = new Map();

/** Every concept's book-wide evidence (the book page's map). */
export function bookEvidence(
  projection: MasteryProjection,
  states: ReadonlyMap<string, CardState>,
  progress: ReadonlyMap<string, ItemProgress> = NO_ITEM_PROGRESS,
): Map<ConceptRef, Evidence> {
  const cards = cardsByConcept(projection);
  const items = itemsByConcept(projection);
  const out = new Map<ConceptRef, Evidence>();
  for (const id of new Set([...cards.keys(), ...items.keys()])) {
    out.set(id, evidenceOf(cards.get(id) ?? [], projection.cards, states, { keys: items.get(id) ?? [], items: projection.items ?? {}, progress }));
  }
  return out;
}

/** One entry's strip evidence, scoped to the entry's own cards and items. */
export function unitEvidence(
  projection: MasteryProjection,
  entryId: EntryId,
  states: ReadonlyMap<string, CardState>,
  progress: ReadonlyMap<string, ItemProgress> = NO_ITEM_PROGRESS,
): Map<ConceptRef, Evidence> {
  const unitItems = projection.unit_items?.[entryId] ?? {};
  const out = new Map<ConceptRef, Evidence>();
  for (const [id, keys] of Object.entries(projection.units[entryId] ?? {})) {
    out.set(id, evidenceOf(keys, projection.cards, states, { keys: unitItems[id] ?? [], items: projection.items ?? {}, progress }));
  }
  return out;
}

/**
 * Each concept's book-wide mastery in [0, 1]: the 1/k-weighted mean of its cards (box >= 3 scores
 * 1) and its items (their current-revision best); a concept with nothing attributed is 0.
 */
export function conceptMastery(
  projection: MasteryProjection,
  states: ReadonlyMap<string, CardState>,
  progress: ReadonlyMap<string, ItemProgress> = NO_ITEM_PROGRESS,
): Map<ConceptRef, number> {
  const out = new Map<ConceptRef, number>();
  for (const [id, e] of bookEvidence(projection, states, progress)) out.set(id, e.state === 'percent' ? e.share : 0);
  return out;
}

/** What a row shows: the bar's value (null hides the bar) and its text. */
export function evidenceText(e: Evidence): { pct: number | null; text: string } {
  if (e.state === 'no-practice') return { pct: null, text: NO_PRACTICE_TEXT };
  if (e.state === 'not-started') return { pct: null, text: NOT_STARTED_TEXT };
  const pct = Math.round(e.share * 100);
  return { pct, text: `${pct}%` };
}

// ---------------------------------------------------------------------------------------------
// Unit status

export type UnitStatus = 'done' | 'in-progress' | 'not-started';

/**
 * An entry's status: done when it has core exercises and every one meets the unit rule
 * (`meetsUnitRule`); in progress once any of its items has an event or any of its strip cards
 * is reviewed; else not started.
 */
export function unitStatus(
  projection: MasteryProjection,
  entryId: EntryId,
  states: ReadonlyMap<string, CardState>,
  progress: ReadonlyMap<string, ItemProgress>,
): UnitStatus {
  const keys = projection.entry_items?.[entryId] ?? [];
  const core = keys.filter((key) => projection.items[key]?.core);
  if (core.length > 0 && core.every((key) => meetsUnitRule(progress.get(key)))) return 'done';
  const touched = keys.some((key) => progress.get(key)?.touched === true);
  const reviewed = Object.values(projection.units[entryId] ?? {}).some((cards) => cards.some((key) => states.has(key)));
  return touched || reviewed ? 'in-progress' : 'not-started';
}

/** The unit status line's text (empty when not started). */
export const UNIT_STATUS_TEXT: Record<UnitStatus, string> = {
  done: 'Unit status: done (every core exercise at 80% or more)',
  'in-progress': 'Unit status: in progress',
  'not-started': '',
};
