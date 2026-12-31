/**
 * The runner origin's service worker (design 012 D10; plan 105 Phase B), hand-written: no Workbox,
 * no CDN. Registered by the runner page as `/sw.js?r=<release_id>` (its own release, from
 * `/release.json`); the script is byte-identical across releases unless this code changes.
 *
 * - **Caches** (runner/src/offline.ts): `shell2-<release_id>` (the page and its content-hashed
 *   assets, `worker-<hash>.js` included), `pyodide2-<dir>` (the versioned Pyodide runtime, shared by
 *   every book), `packages2-<dir>` (the scientific packages, plan aio-005) and
 *   `book-<book>-<content_hash>` (a book's runner-origin files; none today).
 * - **First use:** shell, Pyodide and package responses are cached as the runner fetches them (no
 *   request of its own); `precache` fetches whatever is still missing, then the book's files, and
 *   writes the confirmed record last. Packages are fetched only for a book that names some.
 * - **Never half a download** (retention.ts): every installing, waiting or active worker holds
 *   the complete shell, Pyodide and package sets of every confirmed record, so any of them can be
 *   the one that serves the next offline visit. An install completes what the records name; a
 *   download has the installing or waiting worker complete its own files before it confirms.
 * - **Serving:** an exact URL from any retained cache (every asset URL is release-specific, so an
 *   exact match is the right file whoever asks, the Python workers included), cloned with the
 *   COOP/COEP/CORP headers set, so `crossOriginIsolated` holds offline. The page itself (a
 *   navigation) comes from the current shell first. `/release.json` and `/sw.js` are never
 *   intercepted (network only), and the stored release description is never served.
 * - **Activation is page-mediated:** no `skipWaiting` on install; the page sends `skip-waiting`
 *   during the update handshake. `activate` deletes nothing; `cleanup` (from a page of this
 *   release) deletes other releases' shell, Pyodide and package caches once no client runs another
 *   release and no worker is installing or waiting.
 *   On start, the active worker sweeps `book-*` caches without a confirmed record.
 * - **Privacy:** it requests nothing but this origin's own release files and the files a precache
 *   names; no push, sync or analytics.
 */
/// <reference lib="webworker" />
import { packageFiles } from '../../deploy/package-sets.mjs';
import type { PackageSets } from '../../deploy/release.mjs';
import { allRecords, putRecord } from './offline-store';
import {
  bookCacheName,
  cleanupAllowed,
  cleanupPlan,
  namesUnserved,
  normaliseNavigation,
  oldPyodideCacheName,
  packagesCacheName,
  parseCacheName,
  pyodideCacheName,
  RELEASE_KEY,
  releaseOfScript,
  replacedBookCaches,
  RUNNER_ISOLATION,
  shellCacheName,
  sweepPlan,
  withIsolation,
  type OfflineRecord,
} from './offline';
import { adopt, answerOther, cleanUp, completeInstall, completeOther, confirm, fill, filled, lockedIfAny, measureOthers, requireLocks, sizeOf, type FileSet } from './retention';

declare const self: ServiceWorkerGlobalScope;

/** This worker's release (its script URL's `?r=`). */
const RELEASE = releaseOfScript(self.location.href) ?? '';
const ASK_TIMEOUT_MS = 2000;

interface RunnerReleaseInfo {
  release_id: string;
  shell: { files: { url: string; bytes: number }[]; bytes: number };
  pyodide: { dir: string; cache: string; files: { url: string; bytes: number }[]; bytes: number };
  packages?: PackageSets;
}

/** While this worker installs: its release's description, once its first cache write is allowed. */
let described: Promise<RunnerReleaseInfo> | null = null;
let info: Promise<RunnerReleaseInfo> | null = null;
function releaseInfo(): Promise<RunnerReleaseInfo> {
  if (described) return described;
  info ??= (async () => {
    const stored = await (await caches.open(shellCacheName(RELEASE))).match(RELEASE_KEY);
    if (!stored) throw new Error('runner service worker: release description missing');
    return (await stored.json()) as RunnerReleaseInfo;
  })();
  info.catch(() => (info = null));
  return info;
}

// --- records -----------------------------------------------------------------------------------

let records: OfflineRecord[] = [];
async function loadRecords(): Promise<OfflineRecord[]> {
  try {
    records = await allRecords();
  } catch {
    records = [];
  }
  return records;
}

/** Is this the active worker (not one installing or waiting)? */
function isActive(): boolean {
  const me = (self as unknown as { serviceWorker?: ServiceWorker }).serviceWorker;
  return me ? me.state === 'activated' || me.state === 'activating' : self.registration.active?.scriptURL === self.location.href;
}

/** On start, the active worker deletes `book-*` caches no confirmed record names. */
async function sweep(): Promise<void> {
  if (!isActive()) return;
  const recs = await loadRecords();
  for (const name of sweepPlan(await caches.keys(), recs)) await caches.delete(name);
}
const started = sweep().catch(() => {});

// --- the files a download needs ------------------------------------------------------------------

/** The shell and Pyodide: what every download needs. */
const coreSets = (release: RunnerReleaseInfo): FileSet[] => [
  { cache: shellCacheName(RELEASE), files: release.shell.files },
  { cache: release.pyodide.cache, files: release.pyodide.files, from: [oldPyodideCacheName(release.pyodide.dir)] },
];

/** The files of the package sets `names`; throws on a name this release does not serve. */
const packageSets = (release: RunnerReleaseInfo, names: string[]): FileSet[] =>
  names.length === 0 ? [] : [{ cache: release.packages?.cache ?? '', files: packageFiles(release.packages, names).files }];

/** Everything the confirmed `records` need that this release serves (`cleanup` keeps the rest where it is). */
function setsOf(release: RunnerReleaseInfo, records: OfflineRecord[]): FileSet[] {
  if (records.length === 0) return [];
  const served = release.packages?.sets ?? {};
  const names = new Set(records.flatMap((r) => r.packages ?? []).filter((name) => Object.hasOwn(served, name)));
  return [...coreSets(release), ...packageSets(release, [...names])];
}

// --- lifecycle ---------------------------------------------------------------------------------

async function describe(): Promise<RunnerReleaseInfo> {
  if (!RELEASE) throw new Error('runner service worker: registered without ?r=<release_id>');
  // The release's own description (network only, never cached for serving).
  const response = await fetch('/release.json', { cache: 'no-store' });
  if (!response.ok) throw new Error(`release.json: HTTP ${response.status}`);
  const release = (await response.json()) as RunnerReleaseInfo;
  // The server moved on since this page registered: refuse; the next page load registers the newer one.
  if (release.release_id !== RELEASE) throw new Error('release.json names another release');
  // A cleanup already running finishes before this worker's first cache write; a later one sees it.
  await lockedIfAny(async () => {});
  const cache = await caches.open(shellCacheName(RELEASE));
  await cache.put(RELEASE_KEY, new Response(JSON.stringify(release), { headers: { 'Content-Type': 'application/json' } }));
  return release;
}

self.addEventListener('install', (event) => {
  described = describe();
  event.waitUntil(
    (async () => {
      const release = await described!;
      // A downloaded book must survive the update: complete this release's files before it can activate.
      await completeInstall((records) => setsOf(release, records));
      // No skipWaiting: activation is page-mediated (the update handshake).
    })(),
  );
});

// `activate` deletes no cache (plan 105): cleanup and the sweep are the only deletion paths. It
// only re-reads the confirmed records: this worker may have been started (and read them) while it
// was installing or waiting, before a book was downloaded under the previous release.
self.addEventListener('activate', (event) => {
  event.waitUntil(loadRecords());
});

// --- fetch -------------------------------------------------------------------------------------

/**
 * Exact-URL lookup across the retained caches: current shell, other shells, Pyodide, packages,
 * confirmed books (older releases' names included). The release description each shell keeps
 * (`RELEASE_KEY`) is never served.
 */
async function lookup(request: Request | string): Promise<Response | undefined> {
  if (new URL(typeof request === 'string' ? request : request.url, self.location.origin).pathname === RELEASE_KEY) return undefined;
  const names = await caches.keys();
  const confirmed = new Set(records.map((r) => bookCacheName(r.book, r.content_hash)));
  const ordered = [
    shellCacheName(RELEASE),
    ...names.filter((n) => n !== shellCacheName(RELEASE) && parseCacheName(n)?.kind === 'shell'),
    ...names.filter((n) => parseCacheName(n)?.kind === 'pyodide'),
    ...names.filter((n) => parseCacheName(n)?.kind === 'packages'),
    ...names.filter((n) => confirmed.has(n)),
  ];
  for (const name of ordered) {
    if (!names.includes(name)) continue;
    const hit = await (await caches.open(name)).match(request, { ignoreVary: true });
    if (hit) return hit;
  }
  return undefined;
}

/** The cache a fetched URL belongs to on first use, if any: this release's shell, a Pyodide or a package folder. */
async function homeOf(path: string): Promise<string | null> {
  const pyodide = /^\/pyodide\/([^/]+)\//.exec(path);
  if (pyodide) return pyodideCacheName(pyodide[1]!);
  const packages = /^\/pyodide-packages\/([^/]+)\//.exec(path);
  if (packages) return packagesCacheName(packages[1]!);
  try {
    if ((await releaseInfo()).shell.files.some((f) => f.url === path)) return shellCacheName(RELEASE);
  } catch {
    // Not installed yet: cache nothing.
  }
  return null;
}

async function fromNetwork(request: Request, path: string): Promise<Response> {
  const response = await fetch(request);
  if (response.ok && response.type === 'basic' && !response.redirected) {
    const home = await homeOf(path);
    if (home) {
      const copy = response.clone();
      // Cache on first use; a failure to store never fails the request.
      void caches.open(home).then((c) => c.put(path, copy)).catch(() => {});
    }
  }
  return response;
}

/**
 * Has this release's shell only been begun, on a device with a downloaded book? Only after the first
 * upgrade (retention.ts), whose visits online cache it piece by piece: half of it must not take the
 * place of the older release's whole one.
 */
let shellWhole = false;
async function onlyBegun(): Promise<boolean> {
  if (shellWhole || records.length === 0) return false;
  try {
    shellWhole = await filled([{ cache: shellCacheName(RELEASE), files: (await releaseInfo()).shell.files }]);
  } catch {
    return false;
  }
  return !shellWhole;
}

/**
 * The page `path` from another release's shell: from a whole one, by the description each keeps of
 * itself (releases before aio-005 too), first of a release that confirmed a book, then the newest.
 * When none is whole, from any.
 */
async function fromOtherShell(path: string): Promise<Response | undefined> {
  const confirmed = new Set(records.map((r) => r.release_id));
  const whole: { response: Response; recorded: boolean }[] = [];
  let any: Response | undefined;
  for (const name of await caches.keys()) {
    const shell = parseCacheName(name);
    if (name === shellCacheName(RELEASE) || shell?.kind !== 'shell') continue;
    const cache = await caches.open(name);
    const response = await cache.match(path);
    if (!response) continue;
    any ??= response;
    const files = await cache.match(RELEASE_KEY).then((r) => r?.json() as Promise<RunnerReleaseInfo> | undefined).then((r) => r?.shell.files, () => undefined);
    if (files && (await filled([{ cache: name, files }]))) whole.unshift({ response, recorded: confirmed.has(shell.release_id) });
  }
  return (whole.find((w) => w.recorded) ?? whole[0])?.response ?? any;
}

async function respond(request: Request, url: URL): Promise<Response> {
  await started;
  if (request.mode === 'navigate') {
    const key = normaliseNavigation(url);
    const current = await (await caches.open(shellCacheName(RELEASE))).match(key);
    if (current && (await onlyBegun())) {
      // Online, the new page (its files are on their way); offline, the older release's.
      const online = await fetch(request).then((r) => (r.ok ? r : null), () => null);
      return online ?? withIsolation((await fromOtherShell(key)) ?? current, RUNNER_ISOLATION);
    }
    if (current) return withIsolation(current, RUNNER_ISOLATION);
    try {
      return await fromNetwork(request, key);
    } catch (error) {
      // Offline: any retained copy, with the records read afresh (another worker may have
      // confirmed a book since this one last read them).
      await loadRecords();
      const any = await fromOtherShell(key);
      if (any) return withIsolation(any, RUNNER_ISOLATION);
      throw error;
    }
  }
  // A Python worker that found a package file damaged asks for it anew (packages.ts); it replaces the kept copy.
  const anew = request.cache === 'reload' && url.pathname.startsWith('/pyodide-packages/');
  const hit = anew ? undefined : await lookup(request);
  if (hit) return withIsolation(hit, RUNNER_ISOLATION);
  try {
    return await fromNetwork(request, url.pathname);
  } catch (error) {
    await loadRecords();
    const again = await lookup(request);
    if (again) return withIsolation(again, RUNNER_ISOLATION);
    throw error;
  }
}

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  // Network only, never answered from a cache: the update check, the worker script, and the
  // internal key the release description is stored under.
  if (url.pathname === '/release.json' || url.pathname === '/sw.js' || url.pathname === RELEASE_KEY) return;
  event.respondWith(respond(request, url));
});

// --- messages from this origin's pages ---------------------------------------------------------

interface PrecacheMessage {
  type: 'precache';
  book: string;
  content_hash: string;
  files: string[];
  release_id: string;
  /** The book's scientific packages (absent: none). */
  packages?: string[];
}

async function precache(message: PrecacheMessage, port: MessagePort): Promise<void> {
  await started;
  try {
    if (message.release_id !== RELEASE || !isActive()) {
      port.postMessage({ type: 'done', ok: false, bytes: 0, error: 'release' });
      return;
    }
    requireLocks();
    const release = await releaseInfo();
    const packages = message.packages ?? [];
    const bookCache = bookCacheName(message.book, message.content_hash);
    const bookFiles = message.files.map((url) => ({ url, bytes: 0 }));
    const sets = [...coreSets(release), ...packageSets(release, packages), ...(bookFiles.length > 0 ? [{ cache: bookCache, files: bookFiles }] : [])];
    const mine = sizeOf(sets);
    // What another release that is installing or waiting must fetch counts too.
    let theirs = await measureOthers(self.registration, { packages });
    let done = 0;
    let last = 0;
    const report = (bytes: number) => {
      const now = Date.now();
      if (now - last < 200) return;
      last = now;
      port.postMessage({ type: 'progress', bytes, total: mine + theirs });
    };
    await fill(sets, (file) => {
      done += file.bytes;
      report(done);
    });
    let othersDone = 0;
    // The record is written last: confirmation, not cache existence.
    const record: OfflineRecord = {
      book: message.book,
      content_hash: message.content_hash,
      release_id: RELEASE,
      bytes: done,
      confirmed_at: new Date().toISOString(),
      ...(packages.length > 0 ? { packages } : {}),
    };
    await confirm({
      registration: self.registration,
      isActive,
      completeOther: async (worker) => {
        const before = othersDone;
        await completeOther(worker, { packages }, (bytes, total) => {
          othersDone = before + bytes;
          theirs = Math.max(theirs, before + total);
          report(done + othersDone);
        });
      },
      write: () => putRecord(record),
    });
    await loadRecords();
    for (const name of replacedBookCaches(await caches.keys(), record)) await caches.delete(name);
    port.postMessage({ type: 'done', ok: true, bytes: done });
  } catch (error) {
    port.postMessage({ type: 'done', ok: false, bytes: 0, error: String(error).slice(0, 300) });
  }
}

/**
 * Ask a window client which release it runs (`null` if it does not answer in time). A page takes the
 * release of the worker that served it for its own, so one served from an older shell is told by its
 * script, which is not among `files` (this release's; a page from before aio-005 names none).
 */
function askRelease(client: Client, files: { url: string }[]): Promise<string | null> {
  return new Promise((resolve) => {
    const channel = new MessageChannel();
    const timer = setTimeout(() => resolve(null), ASK_TIMEOUT_MS);
    channel.port1.onmessage = (event: MessageEvent<{ release_id?: unknown; script?: unknown }>) => {
      clearTimeout(timer);
      const r = event.data?.release_id;
      resolve(typeof r === 'string' && files.some((f) => f.url === event.data.script) ? r : null);
    };
    client.postMessage({ type: 'which-release' }, [channel.port2]);
  });
}

async function cleanup(port: MessagePort | undefined): Promise<void> {
  await started;
  let deleted: string[] = [];
  try {
    const release = await releaseInfo();
    const clients = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    const releases = await Promise.all(clients.map((client) => askRelease(client, release.shell.files)));
    deleted = await cleanUp({
      registration: self.registration,
      isActive,
      plan: async () => {
        // (Records that cannot be read stop the cleanup: they may name anything.)
        const confirmed = await allRecords();
        const complete = await filled([...coreSets(release), ...setsOf(release, confirmed)]);
        // Gated on complete files only when this origin holds a confirmed book (offline.ts `cleanupAllowed`).
        const allowed = cleanupAllowed(complete, confirmed.length);
        const plan = cleanupPlan(await caches.keys(), { release_id: RELEASE, pyodideCache: release.pyodide.cache, packagesCache: release.packages?.cache, keepPackages: namesUnserved(confirmed, release.packages?.sets ?? {}) }, releases, allowed);
        // A Pyodide this device already has is kept under its new name.
        if (plan.includes(oldPyodideCacheName(release.pyodide.dir))) await adopt(coreSets(release));
        return plan;
      },
    });
  } catch {
    deleted = [];
  }
  port?.postMessage({ type: 'cleaned', deleted });
}

/**
 * Does this waiting worker hold everything the records need? It does (retention.ts), but for a book
 * a release before aio-005 confirmed while this one waited: then it completes its files now, in
 * the background, and the page asks again.
 */
let completing: Promise<void> | null = null;
async function ready(port: MessagePort): Promise<void> {
  try {
    const sets = setsOf(await releaseInfo(), await allRecords());
    const complete = await filled(sets);
    port.postMessage({ type: 'ready', ready: complete });
    if (!complete) await (completing ??= fill(sets).finally(() => (completing = null)));
  } catch {
    port.postMessage({ type: 'ready', ready: false });
  }
}

self.addEventListener('message', (event) => {
  const data = event.data as { type?: unknown; packages?: unknown } | null;
  if (!data || typeof data !== 'object') return;
  const port = event.ports[0];
  // From the active worker of this origin, while this one is installing or waiting.
  if (data.type === 'measure' || data.type === 'complete') {
    const names = Array.isArray(data.packages) ? (data.packages as string[]) : [];
    const sets = async () => {
      const release = await releaseInfo();
      return [...coreSets(release), ...packageSets(release, names)];
    };
    if (port) event.waitUntil(answerOther(data.type, sets, port));
    return;
  }
  if (!(event.source instanceof Client)) return;
  switch (data.type) {
    case 'ready':
      if (port) event.waitUntil(ready(port));
      return;
    case 'skip-waiting':
      // The update handshake (the page decides; plan 105): only a waiting worker acts on it.
      event.waitUntil(self.skipWaiting());
      return;
    case 'precache':
      if (port) event.waitUntil(precache(data as PrecacheMessage, port));
      return;
    case 'cleanup':
      event.waitUntil(cleanup(port));
      return;
    case 'release':
      // `answers`: a page knows by it a worker that can say whether it is `ready` (a release before
      // aio-005 names nothing).
      port?.postMessage({ type: 'release', release_id: RELEASE, answers: ['ready'] });
      return;
    default:
      return;
  }
});
