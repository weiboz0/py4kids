/**
 * The concept islands' fetch / skip / refresh behaviour (plan site-ux-001 Phase F, the load-time
 * skip; mastery-island.ts): with nothing of the book on the device the page load and a back-forward
 * restore skip `/<book>/mastery.json`; a card state, an event of the book, or an unreadable event
 * log fetch it; a progress import always fetches it; on the fetch path the book's events (the items'
 * evidence, plan cases-001 D.5) are read, and a failed events read fails the whole read (never a
 * mix of one read's cards with another's items); of overlapping refreshes a read is shown only when newer than the one shown
 * (an older read arriving late is dropped), and a newer refresh that fails or never settles blocks
 * nothing. Uses the in-memory store, IndexedDB through
 * fake-indexeddb (the `book` index count), and plain `EventTarget`s for the page.
 */
import { IDBFactory } from 'fake-indexeddb';
import { describe, expect, it } from 'vitest';
import { PROGRESS_IMPORTED_EVENT } from '../src/lib/dom-events';
import type { CardState } from '../src/lib/leitner';
import { fillMap, fillStrip } from '../src/lib/mastery-fill';
import { bindIsland, hasBookProgress, islandData, mapView, stripView, type IslandData } from '../src/lib/mastery-island';
import type { MasteryProjection } from '../src/lib/mastery-score';
import { MemoryProgress, openProgress, type ProgressEvent, type ProgressStore } from '../src/lib/progress';

const BOOK = 'python-concepts';
const OTHER = 'python-projects';
const HASH = `sha256:${'b'.repeat(64)}`;
const at = '2026-10-07T00:00:00.000Z';
const card = (book = BOOK): CardState => ({ key: `${book}/unit-03-decisions/lesson/u03l003#predict`, book, box: 2, due: at, updated_at: at });
const slide = (book = BOOK) => ({ item_key: `${book}/unit-03-decisions/lesson/u03l003#1`, kind: 'slide' as const, result: 'seen' as const, content_hash: HASH });
const PROJECTION = { book: BOOK, cards: {}, concepts: [], units: {} } as unknown as MasteryProjection;

/** A promise resolved (or rejected) from outside. */
function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: unknown) => void;
  const promise = new Promise<T>((res, rej) => ((resolve = res), (reject = rej)));
  return { promise, resolve, reject };
}
const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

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
    bookEvents: () => Promise.reject(new Error('events: read failed')),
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

    it(`${name}: bookEvents reads one book's events, oldest first`, async () => {
      const store = await open();
      const later = await store.addEvent(slide(), new Date('2026-10-08T00:00:00.000Z'));
      await store.addEvent(slide(OTHER), new Date('2026-10-07T12:00:00.000Z'));
      const earlier = await store.addEvent(slide(), new Date('2026-10-07T00:00:00.000Z'));
      expect((await store.bookEvents(BOOK)).map((e) => e.event_id)).toEqual([earlier.event_id, later.event_id]);
      expect(await store.bookEvents('acsl')).toEqual([]);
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
    expect(await islandData(store, BOOK, load, false)).toEqual({ states: new Map(), projection: PROJECTION, events: [] });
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

  it('an event of the book: the fetch path reads the book\'s events (the items\' evidence), not other books\'', async () => {
    const store = new MemoryProgress();
    const event = await store.addEvent(slide());
    await store.addEvent(slide(OTHER));
    const { load } = loader();
    expect((await islandData(store, BOOK, load, true))!.events).toEqual([event]);
  });

  it('a failed "has events" check still fetches (and renders when the log itself reads)', async () => {
    const store = new MemoryProgress();
    const event = await store.addEvent(slide());
    const flaky = Object.assign(Object.create(store) as ProgressStore, { hasEvents: () => Promise.reject(new Error('count failed')) });
    const { load, fetches } = loader();
    expect((await islandData(flaky, BOOK, load, true))!.events).toEqual([event]);
    expect(fetches).toEqual([BOOK]);
  });

  it('a failed events read fails the whole read (nothing of it is shown)', async () => {
    const withCard = new MemoryProgress();
    await withCard.putCard(card());
    const { load } = loader();
    await expect(islandData(brokenLog(withCard), BOOK, load, true)).rejects.toThrow('events: read failed');
  });

  it('a failed card read rejects (the island keeps its build-time rows)', async () => {
    const store = Object.assign(new MemoryProgress(), { cards: () => Promise.reject(new Error('cards: read failed')) });
    const { load, fetches } = loader();
    await expect(islandData(store, BOOK, load, true)).rejects.toThrow('cards: read failed');
    expect(fetches).toEqual([]);
  });
});

describe('the views and the fills (each read is shown whole)', () => {
  // carded: a card only; looped: an item only; both: a card and an item.
  const ITEM = `${BOOK}/u/exercises/e1`;
  const projection: MasteryProjection = {
    book: BOOK,
    cards: { k: ['carded', 'both'] },
    concepts: ['carded', 'looped', 'both'],
    units: { u: { carded: ['k'], looped: [], both: ['k'] } },
    items: { [ITEM]: { concepts: ['looped', 'both'], revision: 'r1', scoring: 'check', core: true } },
    unit_items: { u: { carded: [], looped: [ITEM], both: [ITEM] } },
    entry_items: { u: [ITEM] },
  };
  const states = new Map([['k', { ...card(), key: 'k', box: 3 }]]);
  const passed = { item_key: ITEM, kind: 'exercise', result: 'pass', revision: 'r1', timestamp: at } as unknown as ProgressEvent;
  const read: IslandData = { projection, states, events: [passed] };

  /** A stand-in element: the attribute it carries (for `[attr]` selectors), its children and the fields the fills write. */
  class El {
    dataset: Record<string, string> = {};
    hidden = true;
    value = 0;
    open = false;
    textContent = '';
    constructor(readonly attr: string, readonly children: El[] = []) {}
    querySelectorAll(selector: string): El[] {
      const attr = selector.slice(1, -1);
      return this.children.flatMap((c) => [...(c.attr === attr ? [c] : []), ...c.querySelectorAll(selector)]);
    }
    querySelector(selector: string): El | null {
      return this.querySelectorAll(selector)[0] ?? null;
    }
  }
  const BUILT = { state: 'not-started', text: 'not started' };
  function stripPage(): { strip: HTMLElement; row: (id: string) => El; status: El } {
    const rows = ['carded', 'looped', 'both'].map((id) => {
      const row = new El('data-strip-concept', [new El('data-strip-bar'), Object.assign(new El('data-strip-text'), { textContent: BUILT.text })]);
      row.dataset = { stripConcept: id, state: BUILT.state };
      return row;
    });
    const status = new El('data-unit-status');
    return {
      strip: new El('data-concept-strip', [...rows, status]) as unknown as HTMLElement,
      row: (id) => rows.find((r) => r.dataset.stripConcept === id)!,
      status,
    };
  }
  const shows = (row: El) => [row.dataset.state, row.querySelector('[data-strip-text]')!.textContent];

  it('stripView / mapView: every row, the status, the map open', () => {
    const strip = stripView(read, 'u');
    expect([...strip.evidence.keys()]).toEqual(['carded', 'looped', 'both']);
    expect(strip.evidence.get('looped')).toEqual({ state: 'percent', share: 1 });
    expect(strip.status).toBe('done');
    const map = mapView(read);
    expect([...map.evidence.keys()].sort()).toEqual(['both', 'carded', 'looped']);
    expect(map.open).toBe(true);
  });

  it('DOM: fillStrip and fillMap write every row and the status line of a read', () => {
    const page = stripPage();
    fillStrip(page.strip, 'u', read);
    expect(['carded', 'looped', 'both'].map((id) => shows(page.row(id)))).toEqual([
      ['percent', '100%'],
      ['percent', '100%'],
      ['percent', '100%'],
    ]);
    expect([page.status.hidden, page.status.dataset.state]).toEqual([false, 'done']);
    const rows = ['carded', 'looped'].map((id) => {
      const row = new El('data-concept', [new El('data-mastery-bar'), new El('data-mastery-pct')]);
      row.dataset = { concept: id, state: BUILT.state };
      return row;
    });
    const details = new El('data-mastery-details', rows);
    fillMap(new El('data-mastery', [details]) as unknown as HTMLElement, read);
    expect(rows.map((r) => r.dataset.state)).toEqual(['percent', 'percent']);
    expect(details.open).toBe(true);
  });

  it('an events read failing fails the newest read; an older complete read still applies, whole', async () => {
    const good = new MemoryProgress();
    await good.putCard({ ...card(), key: 'k', box: 3 });
    const slow = deferred<MasteryProjection>();
    const olderRead = () => islandData(good, BOOK, () => slow.promise, false);
    const newerStore = new MemoryProgress();
    await newerStore.putCard({ ...card(), key: 'k', box: 1 });
    const newerRead = () => islandData(brokenLog(newerStore), BOOK, async () => projection, false);
    let n = 0;
    const page = stripPage();
    const failed: string[] = [];
    let ready = false;
    const doc = new EventTarget();
    bindIsland<IslandData | null>(doc, new EventTarget(), {
      read: () => (n++ === 0 ? olderRead() : newerRead()),
      apply: (data) => {
        if (data) fillStrip(page.strip, 'u', data);
        ready = true;
      },
      fail: (error) => failed.push((error as Error).message),
    });
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    await settle();
    expect(failed).toEqual(['events: read failed']);
    expect(shows(page.row('carded'))).toEqual([BUILT.state, BUILT.text]); // nothing of the failed read
    expect(ready).toBe(false);
    slow.resolve(projection);
    await settle();
    // The older read, whole: its cards (box 3) on every row, never the newer read's box 1.
    expect(shows(page.row('carded'))).toEqual(['percent', '100%']);
    expect(page.row('both').dataset.state).toBe('percent');
    expect(ready).toBe(true);
  });
});

describe('bindIsland (which page events refresh, whether they may skip, and which read wins)', () => {
  const pageshow = (persisted: boolean) => Object.assign(new Event('pageshow'), { persisted });
  /** An island over `read` that records what it applies and the errors it reports. */
  function recorder<T>(read: (skipIfEmpty: boolean) => Promise<T>) {
    const applied: T[] = [];
    const failed: unknown[] = [];
    return { applied, failed, island: { read, apply: (data: T) => applied.push(data), fail: (error: unknown) => failed.push(error) } };
  }

  it('load and back-forward restore may skip; an import forces a fetch; a plain pageshow does nothing', async () => {
    const doc = new EventTarget();
    const win = new EventTarget();
    const calls: boolean[] = [];
    bindIsland(doc, win, recorder(async (skipIfEmpty) => calls.push(skipIfEmpty)).island);
    expect(calls).toEqual([true]);
    win.dispatchEvent(pageshow(false));
    expect(calls).toEqual([true]);
    win.dispatchEvent(pageshow(true));
    expect(calls).toEqual([true, true]);
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    expect(calls).toEqual([true, true, false]);
  });

  it('overlapping refreshes finishing out of order: the newest read wins, the older one is dropped', async () => {
    const reads = [deferred<string>(), deferred<string>()];
    let n = 0;
    const r = recorder((_skip: boolean) => reads[n++]!.promise);
    const doc = new EventTarget();
    bindIsland(doc, new EventTarget(), r.island); // the load: waits on reads[0]
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT)); // an import: reads[1]
    reads[1]!.resolve('newer evidence');
    await settle();
    expect(r.applied).toEqual(['newer evidence']);
    reads[0]!.resolve('older evidence'); // the slower, older read finishes last
    await settle();
    expect(r.applied).toEqual(['newer evidence']);
  });

  it('in order, each newest read is applied; a superseded read that fails is not reported', async () => {
    const reads = [deferred<string>(), deferred<string>()];
    let n = 0;
    const r = recorder((_skip: boolean) => reads[n++]!.promise);
    const refresh = bindIsland(new EventTarget(), new EventTarget(), r.island);
    reads[0]!.resolve('first');
    await settle();
    const second = refresh(false);
    reads[1]!.resolve('second');
    await second;
    expect(r.applied).toEqual(['first', 'second']);

    const more = [deferred<string>(), deferred<string>()];
    let m = 0;
    const q = recorder((_skip: boolean) => more[m++]!.promise);
    const again = bindIsland(new EventTarget(), new EventTarget(), q.island);
    const newest = again(false);
    more[0]!.reject(new Error('old read failed'));
    more[1]!.resolve('newest');
    await newest;
    await settle();
    expect(q.failed).toEqual([]);
    expect(q.applied).toEqual(['newest']);
  });

  it('an older read pending, the newest fails: the older read is still shown (and reported failure is the newest\'s)', async () => {
    const reads = [deferred<string>(), deferred<string>()];
    let n = 0;
    const r = recorder((_skip: boolean) => reads[n++]!.promise);
    const doc = new EventTarget();
    bindIsland(doc, new EventTarget(), r.island); // the load: reads[0], pending
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT)); // an import: reads[1]
    reads[1]!.reject(new Error('import read failed'));
    await settle();
    expect(r.failed.map((e) => (e as Error).message)).toEqual(['import read failed']);
    reads[0]!.resolve('load');
    await settle();
    expect(r.applied).toEqual(['load']);
  });

  it('an older read pending, the newest never settles: the older read is still shown', async () => {
    const never = new Promise<string>(() => {});
    const load = deferred<string>();
    let n = 0;
    const r = recorder((_skip: boolean) => (n++ === 0 ? load.promise : never));
    const doc = new EventTarget();
    bindIsland(doc, new EventTarget(), r.island);
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    load.resolve('load');
    await settle();
    expect(r.applied).toEqual(['load']);
    expect(r.failed).toEqual([]);
  });

  it('an older read failing while a newer one is pending is not reported; the newer read is shown', async () => {
    const reads = [deferred<string>(), deferred<string>()];
    let n = 0;
    const r = recorder((_skip: boolean) => reads[n++]!.promise);
    const doc = new EventTarget();
    bindIsland(doc, new EventTarget(), r.island);
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    reads[0]!.reject(new Error('load read failed'));
    await settle();
    expect(r.failed).toEqual([]);
    reads[1]!.resolve('import');
    await settle();
    expect(r.applied).toEqual(['import']);
    expect(r.failed).toEqual([]);
  });

  it('the newest apply throws while an older read is pending: the older read still applies and the island is ready', async () => {
    const reads = [deferred<string>(), deferred<string>()];
    let n = 0;
    const applied: string[] = [];
    const failed: string[] = [];
    let ready = false;
    const doc = new EventTarget();
    bindIsland(doc, new EventTarget(), {
      read: () => reads[n++]!.promise,
      apply: (data) => {
        if (data === 'import') throw new Error('apply broke');
        applied.push(data);
        ready = true; // as the islands mark data-ready: last, after the writes
      },
      fail: (error) => failed.push((error as Error).message),
    });
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    reads[1]!.resolve('import');
    await settle();
    expect(failed).toEqual(['apply broke']);
    expect(ready).toBe(false);
    reads[0]!.resolve('load');
    await settle();
    expect(applied).toEqual(['load']);
    expect(ready).toBe(true);
  });

  it('an apply that throws is reported through fail, never an unhandled rejection', async () => {
    const failed: unknown[] = [];
    const refresh = bindIsland(new EventTarget(), new EventTarget(), {
      read: async () => 'data',
      apply: () => {
        throw new Error('apply broke');
      },
      fail: (error) => failed.push(error),
    });
    await settle();
    await expect(refresh(false)).resolves.toBeUndefined();
    expect(failed.map((e) => (e as Error).message)).toEqual(['apply broke', 'apply broke']);
  });

  it('with the real store: an import during a slow load shows the import, not the load', async () => {
    const store = new MemoryProgress();
    const slow = deferred<MasteryProjection>();
    let fetches = 0;
    const load = (_book: string) => (++fetches === 1 ? slow.promise : Promise.resolve(PROJECTION));
    await store.putCard(card()); // the load fetches (and waits on the slow projection)
    const r = recorder((skip: boolean) => islandData(store, BOOK, load, skip));
    const doc = new EventTarget();
    bindIsland(doc, new EventTarget(), r.island);
    await settle();
    await store.putCard({ ...card(), box: 3 }); // an import writes a newer state
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    await settle();
    slow.resolve(PROJECTION);
    await settle();
    expect(r.applied.map((d) => d?.states.get(card().key)?.box)).toEqual([3]);
  });

  it('end to end on a fresh device: load and restore fetch nothing, an import fetches', async () => {
    const store = new MemoryProgress();
    const { load, fetches } = loader();
    const doc = new EventTarget();
    const win = new EventTarget();
    const r = recorder((skip: boolean) => islandData(store, BOOK, load, skip));
    bindIsland(doc, win, r.island);
    win.dispatchEvent(pageshow(true));
    await settle();
    expect(fetches).toEqual([]);
    expect(r.applied).toEqual([null, null]); // the load, then the restore: both skipped, in order
    doc.dispatchEvent(new Event(PROGRESS_IMPORTED_EVENT));
    await settle();
    expect(fetches).toEqual([BOOK]);
  });

  it('end to end after a review: a restore fetches', async () => {
    const store = new MemoryProgress();
    const { load, fetches } = loader();
    const win = new EventTarget();
    bindIsland(new EventTarget(), win, recorder((skip: boolean) => islandData(store, BOOK, load, skip)).island);
    await settle();
    expect(fetches).toEqual([]);
    await store.putCard(card());
    win.dispatchEvent(pageshow(true));
    await settle();
    expect(fetches).toEqual([BOOK]);
  });
});
