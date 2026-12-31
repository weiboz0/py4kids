/**
 * The guards around a download (plan aio-005 Phase C) that need no real worker: Web Locks missing, a
 * waiting worker that is old or slow, a record replaced by another tab. The rest, with real service
 * workers, is in site/e2e-pwa/packages.spec.ts.
 */
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { OfflineRecord } from '../src/offline';
import { putRecord, updateRecord } from '../src/offline-store';
import { isReady } from '../src/pwa-page';
import { cleanUp, completeInstall, confirm } from '../src/retention';

afterEach(() => vi.unstubAllGlobals());

const registration = { installing: null, waiting: null } as unknown as ServiceWorkerRegistration;

describe('without Web Locks', () => {
  it('confirms no download and deletes nothing; an install without downloads goes on', async () => {
    vi.stubGlobal('navigator', {});
    vi.stubGlobal('indexedDB', memoryDb());
    const write = vi.fn(async () => {});
    await expect(confirm({ registration, isActive: () => true, completeOther: async () => {}, write })).rejects.toThrow('no Web Locks');
    expect(write).not.toHaveBeenCalled();
    const plan = vi.fn(async () => ['shell2-x']);
    expect(await cleanUp({ registration, isActive: () => true, plan })).toEqual([]);
    expect(plan).not.toHaveBeenCalled();
    await completeInstall(() => []);
  });
});

describe('is the waiting worker ready?', () => {
  type Answer = (port: MessagePort) => void;
  const worker = (answers: { ready?: Answer; release?: Answer }) => ({
    postMessage: (message: { type: 'ready' | 'release' }, ports: unknown) => answers[message.type]?.((ports as MessagePort[])[0]!),
  });
  const old: Answer = (port) => port.postMessage({ type: 'release', release_id: 'x' });
  const release: Answer = (port) => port.postMessage({ type: 'release', release_id: 'x', answers: ['ready'] });

  it('takes its word, however long after its release it comes', async () => {
    for (const ready of [true, false]) {
      for (const late of [0, 400]) {
        const w = worker({ release, ready: (port) => void setTimeout(() => port.postMessage({ type: 'ready', ready }), late) });
        expect(await isReady(w, 2000)).toBe(ready);
      }
    }
  });
  it('is one of an older release when its release answer does not name the question', async () => {
    expect(await isReady(worker({ release: old }), 1000)).toBe(true);
  });
  it('is not, when it takes too long or says nothing at all', async () => {
    expect(await isReady(worker({ release }), 400)).toBe(false);
    expect(await isReady(worker({}), 100)).toBe(false);
  });
});

describe('a record changed by two tabs', () => {
  const record: OfflineRecord = { book: 'aio-ml', content_hash: '1'.repeat(64), release_id: 'a'.repeat(64), bytes: 1, confirmed_at: '2026-01-01T00:00:00.000Z' };
  it('is changed as it is now, or left alone', async () => {
    const db = memoryDb();
    vi.stubGlobal('indexedDB', db);
    await putRecord(record);
    const same = (r: OfflineRecord) => (r.confirmed_at === record.confirmed_at ? { ...r, runner_release_id: r.release_id } : null);
    expect(await updateRecord('aio-ml', same)).toBe(true);
    expect(db.rows.get('aio-ml')).toEqual({ ...record, runner_release_id: record.release_id });
    const other = { ...record, content_hash: '2'.repeat(64), confirmed_at: '2026-01-02T00:00:00.000Z' };
    const [, written] = await Promise.all([putRecord(other), updateRecord('aio-ml', same)]);
    expect(written).toBe(false);
    expect(db.rows.get('aio-ml')).toEqual(other);
    expect(await updateRecord('no-such-book', same)).toBe(false);
  });
});

/** As much of IndexedDB as offline-store.ts uses: one store, one transaction at a time. */
function memoryDb() {
  const rows = new Map<string, OfflineRecord>();
  let last: Promise<void> = Promise.resolve();
  const transaction = () => {
    const tx: Record<string, unknown> = {};
    const jobs: (() => void)[] = [];
    const request = (work: () => unknown) => {
      const r: { result?: unknown; onsuccess?: () => void } = {};
      jobs.push(() => {
        r.result = work();
        r.onsuccess?.();
      });
      return r;
    };
    tx.objectStore = () => ({
      get: (key: string) => request(() => rows.get(key)),
      getAll: () => request(() => [...rows.values()]),
      put: (row: OfflineRecord) => request(() => rows.set(row.book, row)),
    });
    last = last.then(async () => {
      await Promise.resolve();
      while (jobs.length > 0) jobs.shift()!();
      (tx.oncomplete as () => void)();
    });
    return tx;
  };
  return {
    rows,
    open: () => {
      const r: { result?: unknown; onsuccess?: () => void } = { result: { objectStoreNames: { contains: () => true }, transaction, close: () => {} } };
      queueMicrotask(() => r.onsuccess?.());
      return r;
    },
  };
}
