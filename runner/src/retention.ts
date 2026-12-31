/**
 * Keeping downloads whole across releases (plan aio-005 Phase C), shared by both origins' service
 * workers.
 *
 * **Invariant: every installing, waiting or active worker holds the complete files of every
 * confirmed record.** A browser may activate a waiting worker by itself when the last tab closes,
 * so nothing may depend on the update handshake having run. (One exception: the release before
 * aio-005 may confirm a book after this one's scan. Its caches then serve the book, and cleanup keeps
 * them until this release's files are complete.) Three steps decide together under one
 * exclusive Web Lock per origin, and the long downloads between them run outside it:
 * - an **install**'s scan of the records (`completeInstall`). It also takes and releases the lock
 *   before its first cache write, so a cleanup already running finishes first;
 * - a **download**'s "is another worker installing or waiting?" plus its record write (`confirm`).
 *   If the scan came first, the other worker is seen here and completes the book's files before the
 *   record is written; if the write came first, the scan sees the record. There is no third order;
 * - **cleanup** (`cleanUp`), which does nothing while any worker is installing or waiting.
 */
import { allRecords } from './offline-store';
import { chunks, type OfflineRecord } from './offline';

export const LOCK = 'py4kids-offline';
const CONCURRENCY = 6;
/** Another worker that says nothing for this long is not completing its files. */
export const OTHER_STALL_MS = 60_000;

/** Build-time: true only in a PY4KIDS_TEST_HOOKS=1 build. */
declare const __PY4KIDS_TEST_HOOKS__: boolean;

export interface File {
  url: string;
  bytes: number;
}
/** Files that belong in `cache`; `from`: caches to copy them from before using the network. */
export interface FileSet {
  cache: string;
  files: File[];
  from?: string[];
}

/**
 * Refuse a download where there are no Web Locks: without them nothing keeps it whole. (Every
 * browser that runs these workers and cross-origin isolation has them.)
 */
export function requireLocks(): void {
  if (!navigator.locks) throw new Error('this browser has no Web Locks: a download cannot be kept whole');
}

/** Run `task` alone among this origin's workers; throws without Web Locks. */
export async function locked<T>(task: () => Promise<T>): Promise<T> {
  requireLocks();
  return navigator.locks.request(LOCK, task) as Promise<T>;
}

/** The same for an install, which without Web Locks has no download or cleanup to keep apart from. */
export const lockedIfAny = <T>(task: () => Promise<T>): Promise<T> => (navigator.locks ? locked(task) : task());

/**
 * Test builds only: a point a test can hold the worker at, by holding the lock of that name from a
 * page of the origin (and see that it is reached, in `navigator.locks.query()`).
 */
export async function testPoint(name: 'install-scan' | 'record-write' | 'cleanup'): Promise<void> {
  if (typeof __PY4KIDS_TEST_HOOKS__ !== 'undefined' && __PY4KIDS_TEST_HOOKS__) await navigator.locks.request(`py4kids-test:${name}`, { mode: 'shared' }, async () => {});
}

/** Put every missing file of `sets` in its cache; `onFile` is told of each file, there already or not. */
export async function fill(sets: FileSet[], onFile: (file: File) => void = () => {}, signal?: AbortSignal): Promise<void> {
  for (const { cache: name, files, from = [] } of sets) {
    const cache = await caches.open(name);
    for (const group of chunks(files, CONCURRENCY)) {
      signal?.throwIfAborted();
      await Promise.all(
        group.map(async (file) => {
          if (!(await cache.match(file.url))) await cache.put(file.url, (await copyFrom(from, file.url)) ?? (await download(file.url, signal)));
          onFile(file);
        }),
      );
    }
  }
}

async function download(url: string, signal?: AbortSignal): Promise<Response> {
  const response = await fetch(url, { cache: 'no-cache', credentials: 'same-origin', signal });
  if (!response.ok || response.redirected) throw new Error(`${url}: HTTP ${response.status}`);
  return response;
}

async function copyFrom(names: string[], url: string): Promise<Response | undefined> {
  for (const name of names) {
    const hit = (await caches.has(name)) ? await (await caches.open(name)).match(url) : undefined;
    if (hit) return hit;
  }
  return undefined;
}

/** Copy what `sets` can take from their `from` caches, without the network. */
export async function adopt(sets: FileSet[]): Promise<void> {
  for (const { cache: name, files, from = [] } of sets) {
    for (const { url } of files) {
      const hit = await copyFrom(from, url);
      if (!hit) continue;
      const cache = await caches.open(name);
      if (!(await cache.match(url))) await cache.put(url, hit);
    }
  }
}

export async function filled(sets: FileSet[]): Promise<boolean> {
  for (const { cache: name, files } of sets) {
    if (files.length === 0) continue;
    if (!(await caches.has(name))) return false;
    const cache = await caches.open(name);
    for (const { url } of files) if (!(await cache.match(url))) return false;
  }
  return true;
}

export const sizeOf = (sets: FileSet[]): number => sets.reduce((n, s) => n + s.files.reduce((m, f) => m + f.bytes, 0), 0);

/**
 * The rest of an install once its release is described: complete what the confirmed records need
 * (`needs`), and scan them again until none is new. Throws, so that the install fails and the old
 * release stays, when a file or the records cannot be read.
 */
export async function completeInstall(needs: (records: OfflineRecord[]) => FileSet[]): Promise<void> {
  const have = new Set<string>();
  const key = (cache: string, file: File) => `${cache} ${file.url}`;
  for (;;) {
    await testPoint('install-scan');
    const missing = await lockedIfAny(async () =>
      needs(await allRecords())
        .map((s) => ({ ...s, files: s.files.filter((f) => !have.has(key(s.cache, f))) }))
        .filter((s) => s.files.length > 0),
    );
    if (missing.length === 0) return;
    await fill(missing);
    for (const s of missing) for (const f of s.files) have.add(key(s.cache, f));
  }
}

/** The registration's workers that are not active yet. */
export const others = (registration: ServiceWorkerRegistration): ServiceWorker[] =>
  [registration.installing, registration.waiting].filter((w): w is ServiceWorker => Boolean(w));

/**
 * Write a confirmed record (`write`), once every worker that is installing or waiting has the
 * files it needs too (`completeOther`; its failure is the download's).
 */
export async function confirm(options: {
  registration: ServiceWorkerRegistration;
  isActive: () => boolean;
  completeOther: (worker: ServiceWorker) => Promise<void>;
  write: () => Promise<void>;
}): Promise<void> {
  const completed = new Set<ServiceWorker>();
  for (;;) {
    const rest = await locked(async () => {
      if (!options.isActive()) throw new Error('not the active worker');
      const waiting = others(options.registration).filter((w) => !completed.has(w));
      if (waiting.length > 0) return waiting;
      await testPoint('record-write');
      await options.write();
      return [];
    });
    if (rest.length === 0) return;
    for (const worker of rest) {
      await options.completeOther(worker);
      completed.add(worker);
    }
  }
}

/** Delete the caches `plan` names; nothing while another worker is installing or waiting. */
export async function cleanUp(options: { registration: ServiceWorkerRegistration; isActive: () => boolean; plan: () => Promise<string[]> }): Promise<string[]> {
  if (!navigator.locks) return [];
  return locked(async () => {
    if (!options.isActive() || others(options.registration).length > 0) return [];
    await testPoint('cleanup');
    const names = await options.plan();
    for (const name of names) await caches.delete(name);
    return names;
  });
}

/**
 * Ask another worker of this origin (`message`), passing its `progress` on; resolves with its
 * answer. Rejects when it says nothing for `stallMs`. A worker that is given up by the browser
 * meanwhile resolves null: nothing depends on it any more.
 */
export function askWorker(worker: ServiceWorker, message: object, stallMs: number, onProgress: (bytes: number, total: number) => void = () => {}): Promise<Record<string, unknown> | null> {
  return new Promise((resolve, reject) => {
    const channel = new MessageChannel();
    let stall: ReturnType<typeof setTimeout>;
    const end = (settle: () => void) => {
      clearTimeout(stall);
      clearInterval(watch);
      channel.port1.close();
      settle();
    };
    const wait = () => {
      clearTimeout(stall);
      stall = setTimeout(() => end(() => reject(new Error('the other release did not answer'))), stallMs);
    };
    const watch = setInterval(() => {
      if (worker.state === 'redundant') end(() => resolve(null));
    }, 250);
    channel.port1.onmessage = ({ data }: MessageEvent<Record<string, unknown>>) => {
      if (data.type !== 'progress') return end(() => resolve(data));
      wait();
      onProgress(Number(data.bytes) || 0, Number(data.total) || 0);
    };
    wait();
    worker.postMessage(message, [channel.port2]);
  });
}

/**
 * The two messages every release answers while it is installing or waiting, on `port`:
 * - `measure`: the size of `sets`;
 * - `complete`: fill them, with `progress`, then `done`.
 */
export async function answerOther(type: 'measure' | 'complete', sets: () => Promise<FileSet[]>, port: MessagePort): Promise<void> {
  try {
    const wanted = await sets();
    const total = sizeOf(wanted);
    if (type === 'complete') {
      let bytes = 0;
      await fill(wanted, (file) => {
        bytes += file.bytes;
        port.postMessage({ type: 'progress', bytes, total });
      });
    }
    port.postMessage({ type: 'done', ok: true, total });
  } catch (error) {
    port.postMessage({ type: 'done', ok: false, total: 0, error: String(error).slice(0, 300) });
  }
}

/** The size of what the other workers must hold for `message`, for an honest total (0: unknown). */
export async function measureOthers(registration: ServiceWorkerRegistration, message: object): Promise<number> {
  const sizes = await Promise.all(others(registration).map((w) => askWorker(w, { ...message, type: 'measure' }, 2000).then((a) => Number(a?.total) || 0, () => 0)));
  return sizes.reduce((n, size) => n + size, 0);
}

/** Have `worker` complete its files for `message`; throws unless it did. */
export async function completeOther(worker: ServiceWorker, message: object, onProgress: (bytes: number, total: number) => void): Promise<void> {
  const answer = await askWorker(worker, { ...message, type: 'complete' }, OTHER_STALL_MS, onProgress);
  if (answer && answer.ok !== true) throw new Error(`the waiting release could not be completed: ${String(answer.error)}`);
}
