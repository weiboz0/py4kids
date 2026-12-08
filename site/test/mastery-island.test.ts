/**
 * The concept islands' fetch / skip / refresh behaviour (plan site-ux-001 Phase F, the load-time
 * skip; mastery-island.ts): with nothing of the book on the device the page load and a back-forward
 * restore skip `/<book>/mastery.json`; a card state, an event of the book, or an unreadable event
 * log fetch it; a progress import always fetches it. Uses the in-memory store, IndexedDB through
 * fake-indexeddb (the `book` index count), and plain `EventTarget`s for the page.
 */
import { IDBFactory } from 'fake-indexeddb';
import { describe, expect, it } from 'vitest';
import { PROGRESS_IMPORTED_EVENT } from '../src/lib/dom-events';
import type { CardState } from '../src/lib/leitner';
import { bindIsland, hasBookProgress, islandData } from '../src/lib/mastery-island';
import type { MasteryProjection } from '../src/lib/mastery-score';
import { MemoryProgress, openProgress, type ProgressStore } from '../src/lib/progress';

const BOOK = 'python-concepts';
const OTHER = 'python-projects';
const HASH = `sha256:${'b'.repeat(64)}`;
const at = '2026-10-07T00:00:00.000Z';
const card = (book = BOOK): CardState => ({ key: `${book}/unit-03-decisions/lesson/u03l003#predict`, book, box: 2, due: at, updated_at: at });
const slide = (book = BOOK) => ({ item_key: `${book}/unit-03-decisions/lesson/u03l003#1`, kind: 'slide' as const, result: 'seen' as const, content_hash: HASH });
const PROJECTION = { book: BOOK, cards: {}, concepts: [], units: {} } as unknown as MasteryProjection;

/** A projection loader that counts its fetches. */
function loader(): { load: (book: string) => Promise<MasteryProjection>; fetches: string[] } {
  const fetches: string[] = [];
  return { fetches, load: async (book) => (fetches.push(book), PROJECTION) };
}

/** A store whose event log cannot be read (cards still can). */
function brokenLog(store: ProgressStore): ProgressStore {
  return Object.assign(Object.create(store) as ProgressStore, {
    hasEvents: () => Promise.reject(new Error('events: read failed')),
    events: () => Promise.reject(new Error('events: read failed')),
  });
}

describe('ProgressStore.hasEvents (a count over the book index, not the whole log)', () => {
  for (const [name, open] of [
    ['memory', async () => new MemoryProgress()],
    ['IndexedDB', () => openProgress({ indexedDB: new IDBFactory() })],
  ] as const) {
    it(`${name}: false on an empty log and with only another book's events; true with one of the book`, async () => {
      const store = await open();
      expect(await store.hasEvents(BOOK)).toBe(false);
      await store.addEvent(slide(OTHER));
      expect(await store.hasEvents(BOOK)).toBe(false);
      expect(await store.hasEvents(OTHER)).toBe(true);
      await store.addEvent(slide());
      expect(await store.hasEvents(BOOK)).toBe(true);
    });
  }
});

describe('hasBookProgress', () => {
  it('a card state answers without reading the log', async () => {
    const store = brokenLog(new MemoryProgress());
    expect(await hasBookProgress(store, BOOK, new Map([[card().key, card()]]))).toBe(true);
  });

  it('an unreadable log counts as "may have progress"', async () => {
    expect(await hasBookProgress(brokenLog(new MemoryProgress()), BOOK, new Map())).toBe(true);
  });
});

describe('islandData (the page load may skip the projection; nothing else does)', () => {
  it('fresh device: the load skips (null, no fetch); an import fetches', async () => {
    const store = new MemoryProgress();
    const { load, fetches } = loader();
    expect(await islandData(store, BOOK, load, true)).toBeNull();
    expect(fetches).toEqual([]);
    expect(await islandData(store, BOOK, load, false)).toEqual({ states: new Map(), projection: PROJECTION });
    expect(fetches).toEqual([BOOK]);
  });

  it('only another book on the device: still skips', async () => {
    const store = new MemoryProgress();
    await store.putCard(card(OTHER));
    await store.addEvent(slide(OTHER));
    const { load, fetches } = loader();
    expect(await islandData(store, BOOK, load, true)).toBeNull();
    expect(fetches).toEqual([]);
  });

  it('a card-only store (no event of the book): fetches and renders the card states', async () => {
    const store = new MemoryProgress();
    await store.putCard(card());
    const { load, fetches } = loader();
    const data = await islandData(store, BOOK, load, true);
    expect(fetches).toEqual([BOOK]);
    expect([...data!.states.keys()]).toEqual([card().key]);
  });

  it('an event of the book and no card state: fetches', async () => {
    const store = new MemoryProgress();
    await store.addEvent(slide());
    const { load, fetches } = loader();
    expect(await islandData(store, BOOK, load, true)).not.toBeNull();
    expect(fetches).toEqual([BOOK]);
  });

  it('a failed events read never hides card progress, and on its own still fetches', async () => {
    const withCard = new MemoryProgress();
    await withCard.putCard(card());
    const a = loader();
    const data = await islandData(brokenLog(withCard), BOOK, a.load, true);
    expect(a.fetches).toEqual([BOOK]);
    expect(data!.states.size).toBe(1);
    const b = loader();
    expect(await islandData(brokenLog(new MemoryProgress()), BOOK, b.load, true)).not.toBeNull();
    expect(b.fetches).toEqual([BOOK]);
  });

  it('a failed card read rejects (the island keeps its build-time rows)', async () => {
    const store = Object.assign(new MemoryProgress(), { cards: () => Promise.reject(new Error('cards: read failed')) });
    const { load, fetches } = loader();
    await expect(islandData(store, BOOK, load, true)).rejects.toThrow('cards: read failed');
    expect(fetches).toEqual([]);
  });
});

describe('bindIsland (which page events refresh, and whether they may skip)', () => {
  const pageshow = (persisted: boolean) => Object.assign(new Event('pageshow'), { persisted });

  it('load and back-forward restore may skip; an import forces a fetch; a plain pageshow does nothing', () => {
    const doc = new EventTarget();
    const win = new EventTarget();
    const calls: boolean[] = [];
    bindIsland(doc, win, (skipIfEmpty) => calls.push(skipIfEmpty));
    expect(calls).toEqual([true]);
    win.dispatchEvent(pageshow(false));
    expect(calls).toEqual([true]);
    win.dispatchEvent(pageshow(true));
    expect(calls).toEqual([true, true]);
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    expect(calls).toEqual([true, true, false]);
  });

  it('end to end on a fresh device: load and restore fetch nothing, an import fetches', async () => {
    const store = new MemoryProgress();
    const { load, fetches } = loader();
    const doc = new EventTarget();
    const win = new EventTarget();
    const renders: Promise<unknown>[] = [];
    bindIsland(doc, win, (skip) => renders.push(islandData(store, BOOK, load, skip)));
    win.dispatchEvent(pageshow(true));
    await Promise.all(renders);
    expect(fetches).toEqual([]);
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    await Promise.all(renders);
    expect(fetches).toEqual([BOOK]);
  });

  it('end to end after a review: a restore fetches', async () => {
    const store = new MemoryProgress();
    const { load, fetches } = loader();
    const win = new EventTarget();
    const renders: Promise<unknown>[] = [];
    bindIsland(new EventTarget(), win, (skip) => renders.push(islandData(store, BOOK, load, skip)));
    await Promise.all(renders);
    expect(fetches).toEqual([]);
    await store.putCard(card());
    win.dispatchEvent(pageshow(true));
    await Promise.all(renders);
    expect(fetches).toEqual([BOOK]);
  });
});
