/**
 * Downloads stay whole across releases (runner/src/retention.ts; plan aio-005 Phase C): the real
 * service workers of both origins on an origin in memory (helpers/sw-origin.ts), with the
 * interleavings of install, download and cleanup forced through the test points. The same in a
 * browser: e2e-pwa/packages.spec.ts.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { OfflineRecord } from '../../runner/src/offline';
import { isReady as pageAsks } from '../../runner/src/pwa-page';
import { FakeOrigin, HEX, type FakeWorker, type Server } from './helpers/sw-origin';

const A = HEX('a');
const B = HEX('b');
const C = HEX('c');
const HASH = HEX('1');
const file = (url: string, bytes = 1) => ({ url, bytes });

/** A runner release: its shell, its Pyodide folder, and numpy and pandas in its packages folder. */
function runnerRelease(id: string, dir: string, packagesDir = dir): Server {
  const shell = [file('/'), file(`/assets/main-${id[0]}.js`)];
  const pyodide = [file(`/pyodide/${dir}/core`, 10)];
  const p = (name: string) => file(`/pyodide-packages/${packagesDir}/${name}`, 100);
  const sets = { numpy: { files: [p('lock'), p('numpy')], bytes: 200 }, pandas: { files: [p('lock'), p('numpy'), p('pandas')], bytes: 300 } };
  return {
    release: {
      release_id: id,
      shell: { files: shell, bytes: 2 },
      pyodide: { dir, cache: `pyodide2-${dir}`, files: pyodide, bytes: 10 },
      packages: { dir: packagesDir, cache: `packages2-${packagesDir}`, sets },
    },
    files: new Set([...shell, ...pyodide, ...sets.pandas.files].map((f) => f.url)),
  };
}
const shellOf = (id: string) => ['/', `/assets/main-${id[0]}.js`];
const wheels = (dir: string, ...names: string[]) => names.map((n) => `/pyodide-packages/${dir}/${n}`);

/** The records in the origin's store. */
async function records(origin: FakeOrigin): Promise<OfflineRecord[]> {
  const db = await new Promise<IDBDatabase>((resolve, reject) => {
    const open = origin.indexedDB.open('py4kids-offline', 1);
    open.onupgradeneeded = () => open.result.createObjectStore('books', { keyPath: 'book' });
    open.onsuccess = () => resolve(open.result);
    open.onerror = () => reject(open.error);
  });
  const all = await new Promise<OfflineRecord[]>((resolve) => {
    const get = db.transaction('books').objectStore('books').getAll();
    get.onsuccess = () => resolve(get.result as OfflineRecord[]);
  });
  db.close();
  return all;
}
async function confirmEarlier(origin: FakeOrigin, record: Partial<OfflineRecord>): Promise<void> {
  await records(origin);
  const db = await new Promise<IDBDatabase>((resolve) => {
    const open = origin.indexedDB.open('py4kids-offline', 1);
    open.onsuccess = () => resolve(open.result);
  });
  await new Promise<void>((resolve) => {
    const tx = db.transaction('books', 'readwrite');
    tx.objectStore('books').put({ book: 'aio-ml', content_hash: HASH, release_id: A, bytes: 1, confirmed_at: 'x', ...record });
    tx.oncomplete = () => resolve();
  });
  db.close();
}

const precache = (worker: FakeWorker, packages?: string[], book = 'aio-ml') =>
  worker.ask({ type: 'precache', book, content_hash: HASH, files: [], release_id: worker.release, ...(packages ? { packages } : {}) });
const cleanup = async (worker: FakeWorker) => (await worker.ask({ type: 'cleanup' })).answer.deleted as string[];
const until = (what: () => boolean) => vi.waitFor(() => expect(what()).toBe(true), { timeout: 3000, interval: 5 });
/** As the runner page asks a waiting worker. */
const isReady = (worker: FakeWorker) => pageAsks(worker as unknown as ServiceWorker, 2000);
const deferred = () => {
  let resolve = () => {};
  const promise = new Promise<void>((r) => (resolve = r));
  return { promise, resolve };
};

let origin: FakeOrigin;
/** Release `id`, installed and active. */
async function active(server: Server): Promise<FakeWorker> {
  origin.server = server;
  const worker = await origin.register();
  expect(await worker.installed).toBe(true);
  await origin.activate(worker);
  return worker;
}
/** Does `cacheSet` hold all of a release's files, and pandas's packages? */
const whole = (id: string, dir: string, packagesDir = dir) =>
  origin.has(`shell2-${id}`, shellOf(id)) && origin.has(`pyodide2-${dir}`, [`/pyodide/${dir}/core`]) && origin.has(`packages2-${packagesDir}`, wheels(packagesDir, 'lock', 'numpy', 'pandas'));

beforeEach(() => {
  origin = new FakeOrigin('runner/src/sw.ts');
});
afterEach(() => {
  vi.useRealTimers();
});

describe("the runner's worker: a download with packages", () => {
  it('caches the packages a book names, with an honest total, and records them', async () => {
    const a = await active(runnerRelease(A, '1'));
    const { answer, progress } = await precache(a, ['numpy']);
    expect(answer).toMatchObject({ ok: true, bytes: 212 });
    for (const p of progress) expect(p.total).toBe(212);
    expect(origin.has('packages2-1', wheels('1', 'lock', 'numpy'))).toBe(true);
    expect(origin.has('packages2-1', wheels('1', 'pandas'))).toBe(false);
    expect(await records(origin)).toEqual([expect.objectContaining({ book: 'aio-ml', release_id: A, packages: ['numpy'] })]);
  });
  it('fetches and records none for a book that names none', async () => {
    const a = await active(runnerRelease(A, '1'));
    expect((await precache(a, undefined, 'acsl')).answer).toMatchObject({ ok: true, bytes: 12 });
    expect(origin.fetched.filter((u) => u.includes('packages'))).toEqual([]);
    expect(origin.names()).toEqual(['pyodide2-1', `shell2-${A}`]);
    expect((await records(origin))[0]).not.toHaveProperty('packages');
  });
  it('confirms nothing when a package is refused or unknown', async () => {
    const a = await active(runnerRelease(A, '1'));
    origin.server.files.delete('/pyodide-packages/1/pandas');
    expect((await precache(a, ['pandas'])).answer).toMatchObject({ ok: false });
    expect((await precache(a, ['torch'])).answer).toMatchObject({ ok: false });
    expect(await records(origin)).toEqual([]);
  });
});

describe('an install', () => {
  it('completes the files of the sets the records name, and no others', async () => {
    await precache(await active(runnerRelease(A, '1')), ['numpy']);
    origin.server = runnerRelease(B, '2');
    const b = await origin.register();
    expect(await b.installed).toBe(true);
    expect(origin.has(`shell2-${B}`, shellOf(B)) && origin.has('pyodide2-2', ['/pyodide/2/core'])).toBe(true);
    expect(origin.has('packages2-2', wheels('2', 'lock', 'numpy'))).toBe(true);
    expect(origin.has('packages2-2', wheels('2', 'pandas'))).toBe(false);
  });
  it('fetches nothing when no book is downloaded', async () => {
    await active(runnerRelease(A, '1'));
    expect(origin.fetched).toEqual([]);
  });
  it('fails when it cannot finish, and the old release stays', async () => {
    const a = await active(runnerRelease(A, '1'));
    await precache(a, ['pandas']);
    origin.server = runnerRelease(B, '2');
    origin.server.files.delete('/pyodide-packages/2/pandas');
    const b = await origin.register();
    expect(await b.installed).toBe(false);
    expect(origin.registration).toMatchObject({ active: a, waiting: null, installing: null });
    expect(whole(A, '1')).toBe(true);
  });
  it('copies the Pyodide an older release kept under the old name instead of fetching it', async () => {
    origin.seed('pyodide-1', ['/pyodide/1/core']);
    origin.seed(`shell-${C}`, ['/']);
    // A record from before aio-005 names no packages: none are fetched.
    await confirmEarlier(origin, { release_id: C });
    await active(runnerRelease(A, '1'));
    expect(origin.has('pyodide2-1', ['/pyodide/1/core'])).toBe(true);
    expect(origin.fetched.sort()).toEqual(shellOf(A));
  });
  it('scans again until no record is new', async () => {
    await precache(await active(runnerRelease(A, '1')), ['numpy']);
    origin.server = runnerRelease(B, '2');
    const hold = deferred();
    // While B fetches numpy, another record appears that needs pandas.
    origin.delay = (url) => (url.endsWith('/2/numpy') ? hold.promise : Promise.resolve());
    const b = await origin.register();
    await until(() => origin.fetched.includes('/pyodide-packages/2/numpy'));
    await confirmEarlier(origin, { book: 'aio-dl', packages: ['pandas'] });
    hold.resolve();
    expect(await b.installed).toBe(true);
    expect(whole(B, '2')).toBe(true);
  });
});

describe('a download and an install, in either order', () => {
  it('scan first: the download sees the waiting worker, which completes its own files before the record is written', async () => {
    const a = await active(runnerRelease(A, '1'));
    const hold = deferred();
    origin.delay = (url) => (url.endsWith('/1/pandas') ? hold.promise : Promise.resolve());
    const download = precache(a, ['pandas']);
    await until(() => origin.fetched.includes('/pyodide-packages/1/pandas'));
    origin.server = { ...runnerRelease(B, '2'), files: new Set([...runnerRelease(A, '1').files, ...runnerRelease(B, '2').files]) };
    const b = await origin.register();
    expect(await b.installed).toBe(true);
    // B found no record, so it holds nothing yet.
    expect(whole(B, '2')).toBe(false);
    const late = deferred();
    origin.delay = (url) => (url.endsWith('/2/pandas') ? late.promise : Promise.resolve());
    hold.resolve();
    await until(() => origin.fetched.includes('/pyodide-packages/2/pandas'));
    expect(await records(origin)).toEqual([]);
    late.resolve();
    const { answer, progress } = await download;
    expect(answer).toMatchObject({ ok: true });
    expect(whole(B, '2')).toBe(true);
    // Both releases' files count.
    for (const p of progress) expect(p.bytes).toBeLessThanOrEqual(p.total);
  });
  it('write first: the install that starts during the write sees the record', async () => {
    const a = await active(runnerRelease(A, '1'));
    const release = await origin.locks.hold('py4kids-test:record-write');
    const download = precache(a, ['pandas']);
    // A has checked for other workers (there are none) and holds the lock, about to write.
    await until(() => origin.locks.waitingFor('py4kids-test:record-write') === 1);
    origin.server = runnerRelease(B, '2');
    const b = await origin.register();
    await until(() => origin.locks.waitingFor('py4kids-offline') === 1);
    expect(origin.names()).not.toContain(`shell2-${B}`);
    release();
    expect((await download).answer).toMatchObject({ ok: true });
    expect(await b.installed).toBe(true);
    expect(whole(B, '2')).toBe(true);
  });
  it('an install held before its last scan is completed by the download', async () => {
    const a = await active(runnerRelease(A, '1'));
    const release = await origin.locks.hold('py4kids-test:install-scan');
    origin.server = { ...runnerRelease(B, '2'), files: new Set([...runnerRelease(A, '1').files, ...runnerRelease(B, '2').files]) };
    const b = await origin.register();
    await until(() => origin.locks.waitingFor('py4kids-test:install-scan') === 1);
    expect((await precache(a, ['pandas'])).answer).toMatchObject({ ok: true });
    expect(whole(B, '2')).toBe(true);
    release();
    expect(await b.installed).toBe(true);
  });
  it('reports failure and confirms nothing when the waiting worker cannot finish', async () => {
    const a = await active(runnerRelease(A, '1'));
    const both = new Set([...runnerRelease(A, '1').files, ...runnerRelease(B, '2').files]);
    both.delete('/pyodide-packages/2/pandas');
    origin.server = { ...runnerRelease(B, '2'), files: both };
    expect(await (await origin.register()).installed).toBe(true);
    expect((await precache(a, ['pandas'])).answer).toMatchObject({ ok: false, error: expect.stringContaining('waiting release') });
    expect(await records(origin)).toEqual([]);
    // Once it can, the same download succeeds, with a total that counts both from the start.
    both.add('/pyodide-packages/2/pandas');
    const { answer, progress } = await precache(a, ['pandas']);
    expect(answer).toMatchObject({ ok: true });
    for (const p of progress) expect(p.total).toBe(2 * 312);
  });
  it('confirms nothing for a worker that is no longer the active one', async () => {
    const a = await active(runnerRelease(A, '1'));
    const hold = deferred();
    origin.delay = (url) => (url.endsWith('/1/core') ? hold.promise : Promise.resolve());
    const download = precache(a);
    await until(() => origin.fetched.includes('/pyodide/1/core'));
    origin.server = { ...runnerRelease(B, '2'), files: new Set([...runnerRelease(A, '1').files, ...runnerRelease(B, '2').files]) };
    const b = await origin.register();
    await b.installed;
    await origin.activate(b);
    hold.resolve();
    expect((await download).answer).toMatchObject({ ok: false });
    expect(await records(origin)).toEqual([]);
  });
});

describe('cleanup', () => {
  it('does nothing while a worker is installing or waiting, and deletes the old release after it', async () => {
    const a = await active(runnerRelease(A, '1'));
    await precache(a, ['pandas']);
    const release = await origin.locks.hold('py4kids-test:install-scan');
    origin.server = runnerRelease(B, '2');
    const b = await origin.register();
    await until(() => origin.locks.waitingFor('py4kids-test:install-scan') === 1);
    expect(await cleanup(a)).toEqual([]);
    release();
    await b.installed;
    expect(await cleanup(a)).toEqual([]);
    expect(whole(B, '2')).toBe(true);
    await origin.activate(b);
    expect((await cleanup(b)).sort()).toEqual(['packages2-1', 'pyodide2-1', `shell2-${A}`]);
    expect(whole(B, '2')).toBe(true);
  });
  it('that already holds the lock finishes before a new install writes anything', async () => {
    const a = await active(runnerRelease(A, '1'));
    await precache(a, ['pandas']);
    const release = await origin.locks.hold('py4kids-test:cleanup');
    const cleaning = cleanup(a);
    await until(() => origin.locks.waitingFor('py4kids-test:cleanup') === 1);
    origin.server = runnerRelease(B, '2');
    const b = await origin.register();
    await until(() => origin.locks.waitingFor('py4kids-offline') === 1);
    expect(origin.names()).not.toContain(`shell2-${B}`);
    release();
    await cleaning;
    expect(await b.installed).toBe(true);
    expect(whole(B, '2')).toBe(true);
  });
  it('waits until every set a record names is complete', async () => {
    const a = await active(runnerRelease(A, '1'));
    await precache(a, ['pandas']);
    origin.seed('pyodide2-0', ['/x']);
    origin.stores.get('packages2-1')!.files.delete('/pyodide-packages/1/pandas');
    expect(await cleanup(a)).toEqual([]);
    await precache(a, ['pandas']);
    expect(await cleanup(a)).toEqual(['pyodide2-0']);
  });
  it('removes the old names, keeping a Pyodide it can still use', async () => {
    origin.seed(`shell-${C}`, ['/']);
    origin.seed('pyodide-1', ['/pyodide/1/core']);
    const a = await active(runnerRelease(A, '1'));
    expect((await cleanup(a)).sort()).toEqual(['pyodide-1', `shell-${C}`]);
    expect(origin.has('pyodide2-1', ['/pyodide/1/core'])).toBe(true);
    expect(origin.fetched).toEqual([]);
  });
});

describe('a release that waited while an older one confirmed a book', () => {
  it('says it is not ready, completes its files, and then is', async () => {
    await active(runnerRelease(A, '1'));
    origin.server = runnerRelease(B, '2');
    const b = await origin.register();
    await b.installed;
    expect(await isReady(b)).toBe(true);
    await confirmEarlier(origin, {});
    expect(await isReady(b)).toBe(false);
    await until(() => origin.has('pyodide2-2', ['/pyodide/2/core']));
    expect(await isReady(b)).toBe(true);
  });
  it('the deployed release confirms after the scan, and the browser activates this one: the old files serve the book until the new ones are whole', async () => {
    const old = runnerRelease(C, '0');
    delete old.release.packages;
    Object.assign(old.release.pyodide as object, { cache: 'pyodide-0' });
    origin.server = old;
    const deployed = await origin.register(true);
    expect(await deployed.installed).toBe(true);
    await origin.activate(deployed);
    origin.server = { ...runnerRelease(A, '1'), files: new Set([...old.files, ...runnerRelease(A, '1').files]) };
    const a = await origin.register();
    expect(await a.installed).toBe(true);
    // A page must not take the old worker for one that is still busy, nor wait for it for ever.
    expect(await isReady(deployed)).toBe(true);
    expect((await precache(deployed)).answer).toMatchObject({ ok: true });
    expect(await records(origin)).toEqual([expect.objectContaining({ release_id: C })]);
    expect(whole(A, '1')).toBe(false);

    await origin.activate(a);
    origin.offline = true;
    expect(await origin.get('/', 'navigate')).toBe('/');
    for (const url of ['/assets/main-c.js', '/pyodide/0/core']) expect(await origin.get(url), url).toBe(url);
    expect(await cleanup(a)).toEqual([]);

    origin.offline = false;
    expect(await cleanup(a)).toEqual([]);
    expect((await precache(a, ['pandas'])).answer).toMatchObject({ ok: true });
    expect(whole(A, '1')).toBe(true);
    expect((await cleanup(a)).sort()).toEqual(['pyodide-0', `shell-${C}`]);
  });
  /** The deployed release's worker, with the book downloaded, and then release A active, its shell only begun. */
  async function begun(): Promise<{ a: FakeWorker; mine: { files: Map<string, Response> } }> {
    const old = { ...runnerRelease(C, '0'), bodies: { '/': 'the old page' } };
    delete old.release.packages;
    Object.assign(old.release.pyodide as object, { cache: 'pyodide-0' });
    origin.server = old;
    const deployed = await origin.register(true);
    await deployed.installed;
    await origin.activate(deployed);
    const next = runnerRelease(A, '1');
    origin.server = { ...next, files: new Set([...old.files, ...next.files]), bodies: { '/': 'the old page' } };
    const a = await origin.register();
    await a.installed;
    await precache(deployed);
    await origin.activate(a);
    origin.server.bodies = { '/': 'the new page' };
    // A visit online began this release's shell (cached on first use), and was cut off.
    const mine = origin.stores.get(`shell2-${A}`)!;
    mine.files.set('/', new Response('the new page'));
    return { a, mine };
  }
  /** Another release's shell in the cache: its description, and only some of its files. */
  function shellIn(name: string, id: string, bodies: Record<string, string>): void {
    origin.seed(name, []);
    const { files } = origin.stores.get(name)!;
    files.set('/__py4kids-sw/release.json', new Response(JSON.stringify(runnerRelease(id, '0').release)));
    for (const [url, body] of Object.entries(bodies)) files.set(url, new Response(body));
  }
  /** Make `name` the first cache. */
  const first = (name: string) => {
    const all = [...origin.stores];
    origin.stores.clear();
    for (const [n, c] of [...all.filter(([n]) => n === name), ...all.filter(([n]) => n !== name)]) origin.stores.set(n, c);
  };

  it('its runner page is the old release\'s, offline, as long as its own shell is only begun', async () => {
    const { mine } = await begun();
    expect(await origin.get('/', 'navigate')).toBe('the new page');
    origin.offline = true;
    expect(await origin.get('/', 'navigate')).toBe('the old page');
    expect(await origin.get('/assets/main-c.js')).toBe('/assets/main-c.js');
    mine.files.set('/assets/main-a.js', new Response('new'));
    expect(await origin.get('/', 'navigate')).toBe('the new page');
  });
  it('and it is a whole one: not that of a release in between which was only begun too', async () => {
    const { mine } = await begun();
    shellIn(`shell2-${B}`, B, { '/': 'the page in between' });
    first(`shell2-${B}`);
    origin.offline = true;
    expect(origin.stores.keys().next().value).toBe(`shell2-${B}`);
    expect(await origin.get('/', 'navigate')).toBe('the old page');
    expect(await origin.get('/assets/main-c.js')).toBe('/assets/main-c.js');
    // The same when this release has not cached its page at all.
    mine.files.delete('/');
    expect(await origin.get('/', 'navigate')).toBe('the old page');
    // None is whole: any page is better than none.
    origin.stores.get(`shell-${C}`)!.files.delete('/assets/main-c.js');
    expect(await origin.get('/', 'navigate')).toBe('the page in between');
  });
  it('of two whole ones, that of the release which confirmed the book', async () => {
    await begun();
    shellIn(`shell2-${B}`, B, { '/': 'the page in between', '/assets/main-b.js': 'b' });
    origin.offline = true;
    for (const name of [`shell2-${B}`, `shell-${C}`]) {
      first(name);
      expect(await origin.get('/', 'navigate')).toBe('the old page');
    }
  });
  /** Release A active with a downloaded book, and B waiting: its site is B's already. */
  async function halfUpdated(deployed = false): Promise<{ a: FakeWorker; b: FakeWorker }> {
    const withWorker = (id: string, dir: string): Server => {
      const s = runnerRelease(id, dir);
      const worker = `/assets/worker-${id[0]}.js`;
      (s.release.shell as { files: object[] }).files.push(file(worker));
      s.files.add(worker);
      return s;
    };
    const old = withWorker(A, '1');
    if (deployed) {
      delete old.release.packages;
      Object.assign(old.release.pyodide as object, { cache: 'pyodide-1' });
    }
    origin.server = old;
    const a = await origin.register(deployed);
    await a.installed;
    await origin.activate(a);
    expect((await precache(a, deployed ? undefined : ['numpy'])).answer).toMatchObject({ ok: true });
    const next = withWorker(B, '2');
    origin.server = { ...next, files: new Set([...old.files, ...next.files]) };
    const b = await origin.register();
    expect(await b.installed).toBe(true);
    return { a, b };
  }
  /** The runner's step of a takeover, as the page's `prepare-activate` ends in it. */
  const takeOver = async (b: FakeWorker) => {
    b.postMessage({ type: 'skip-waiting' });
    await until(() => origin.registration.active === b && b.state === 'activated');
  };

  for (const deployed of [false, true]) {
    const which = deployed ? 'the deployed release' : 'a release since aio-005';
    it(`before a takeover the old runner (${which}) refuses every download the new site's pages ask for, so none can be running`, async () => {
      const { a } = await halfUpdated(deployed);
      const before = [...origin.fetched];
      const answer = (await a.ask({ type: 'precache', book: 'acsl', content_hash: HEX('2'), files: [], release_id: B })).answer;
      expect(answer).toMatchObject({ ok: false, error: 'release' });
      expect(origin.fetched).toEqual(before);
    });
    it(`a takeover cuts off only what a closed page of the old release (${which}) had begun: the finished book stays, and the other downloads again`, async () => {
      const { a, b } = await halfUpdated(deployed);
      const hold = deferred();
      origin.server.files.add('/late');
      origin.delay = (url) => (url === '/late' ? hold.promise : Promise.resolve());
      const second = a.ask({ type: 'precache', book: 'acsl', content_hash: HEX('2'), files: ['/late'], release_id: A });
      await until(() => origin.fetched.includes('/late'));
      await takeOver(b);
      hold.resolve();
      const { answer } = await second;
      // (The deployed release's worker writes its record even then; its files are whole.)
      expect(answer.ok).toBe(deployed);
      expect((await records(origin)).map((r) => r.book).sort()).toEqual(deployed ? ['acsl', 'aio-ml'] : ['aio-ml']);
      origin.offline = true;
      expect(await origin.get('/assets/worker-a.js')).toBe('/assets/worker-a.js');
      origin.offline = false;
      expect((await b.ask({ type: 'precache', book: 'acsl', content_hash: HEX('2'), files: ['/late'], release_id: B })).answer).toMatchObject({ ok: true });
      expect((await records(origin)).find((r) => r.book === 'acsl')).toMatchObject({ release_id: B });
    });
    it(`a second tab opened just before a takeover keeps its old runner page (${which}): what its Runs and Checks load is served, and kept until it closes`, async () => {
      const { b } = await halfUpdated(deployed);
      // The second tab's runner page came from the old worker, after the first one counted the tabs.
      const theirs = { release_id: A, ...(deployed ? {} : { script: '/assets/main-a.js' }) };
      await takeOver(b);
      const mine = { release_id: B, script: '/assets/main-b.js' };
      expect((await precache(b, ['numpy'])).answer).toMatchObject({ ok: true });
      // A Run starts a worker, and so does every Check: its script, Python and packages.
      const loads = ['/assets/worker-a.js', '/pyodide/1/core', ...(deployed ? [] : wheels('1', 'lock', 'numpy'))];
      const allThere = async () => {
        for (const offline of [false, true]) {
          origin.offline = offline;
          for (const url of loads) expect(await origin.get(url), url).toBe(url);
        }
        origin.offline = false;
      };
      origin.windows = [mine, theirs];
      expect(await cleanup(b)).toEqual([]);
      await allThere();
      // The same when that page was opened during the takeover, and takes the new worker's release for its own.
      origin.windows = [mine, { ...theirs, release_id: B }];
      expect(await cleanup(b)).toEqual([]);
      await allThere();
      origin.windows = [mine];
      expect(await cleanup(b)).toEqual(expect.arrayContaining(deployed ? [`shell-${A}`, 'pyodide-1'] : [`shell2-${A}`, 'pyodide2-1', 'packages2-1']));
    });
  }
  it('cleanup leaves the old shell while one of its pages is open, though this release\'s worker served it', async () => {
    const { a } = await begun();
    expect((await precache(a, ['pandas'])).answer).toMatchObject({ ok: true });
    // It takes the release of the worker that served it for its own, and names no script.
    origin.windows = [{ release_id: A }, { release_id: A, script: '/assets/main-a.js' }];
    expect(await cleanup(a)).toEqual([]);
    // One of a later release than aio-005 names its own script.
    origin.windows = [{ release_id: A, script: '/assets/main-c.js' }];
    expect(await cleanup(a)).toEqual([]);
    origin.windows = [{ release_id: A, script: '/assets/main-a.js' }];
    expect(await cleanup(a)).toContain(`shell-${C}`);
  });
  it('keeps an older release\'s packages while a record names one this release dropped', async () => {
    const a = await active(runnerRelease(A, '1'));
    await precache(a, ['numpy', 'pandas']);
    const next = runnerRelease(B, '2');
    delete (next.release.packages as { sets: Record<string, unknown> }).sets.pandas;
    origin.server = next;
    const b = await origin.register();
    expect(await b.installed).toBe(true);
    await origin.activate(b);
    expect(await cleanup(b)).not.toContain('packages2-1');
    expect(origin.has('packages2-1', wheels('1', 'pandas'))).toBe(true);
    // Once the book is confirmed without it, the old cache goes.
    await precache(b, ['numpy']);
    expect(await cleanup(b)).toEqual(['packages2-1']);
  });
});

describe("the site's worker keeps the same rules for its shell", () => {
  const siteRelease = (id: string): Server => {
    const book = { content_hash: HASH, bytes: 5, count: 1, manifest: '/_offline/aio-ml.json', packages: ['numpy'], package_bytes: 200 };
    return {
      release: { release_id: id, shell: { files: [file('/'), file(`/_astro/${id[0]}.js`)], bytes: 2 }, books: { 'aio-ml': book }, runner: { bytes: 12 } },
      files: new Set(['/', `/_astro/${id[0]}.js`, '/aio-ml/', '/_offline/aio-ml.json']),
    };
  };
  const shell = (id: string) => origin.has(`shell2-${id}`, ['/', `/_astro/${id[0]}.js`]);
  beforeEach(() => {
    origin = new FakeOrigin('site/src/sw.ts');
    // Served as JSON: the book's manifest.
    const parse = Response.prototype.json;
    vi.spyOn(Response.prototype, 'json').mockImplementation(async function (this: Response) {
      const text = await this.clone().text();
      return text === '/_offline/aio-ml.json' ? { book: 'aio-ml', content_hash: HASH, bytes: 5, count: 1, files: [file('/aio-ml/', 5)] } : parse.call(this);
    });
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('passes the packages on in its status', async () => {
    const a = await active(siteRelease(A));
    expect((await a.ask({ type: 'status' })).answer).toMatchObject({ books: { 'aio-ml': { packages: ['numpy'], package_bytes: 200 } } });
  });
  it('completes a waiting release before it confirms a book, and cleans up only after it is active', async () => {
    const a = await active(siteRelease(A));
    origin.server = { ...siteRelease(B), files: new Set([...siteRelease(A).files, ...siteRelease(B).files]) };
    const b = await origin.register();
    await b.installed;
    expect(shell(B)).toBe(false);
    const { answer, progress } = await a.ask({ type: 'download', book: 'aio-ml' });
    expect(answer).toMatchObject({ ok: true });
    for (const p of progress) expect(p.total).toBe(5 + 2 + 2);
    expect(progress.at(-1)!.bytes).toBeLessThanOrEqual(9);
    expect(shell(B)).toBe(true);
    expect(await cleanup(a)).toEqual([]);
    await origin.activate(b);
    expect(await cleanup(b)).toEqual([`shell2-${A}`]);
  });
  it('activated by the browser after the deployed release confirmed a book, it opens the book from the old files', async () => {
    origin.server = siteRelease(C);
    const deployed = await origin.register(true);
    expect(await deployed.installed).toBe(true);
    await origin.activate(deployed);
    origin.server = { ...siteRelease(A), files: new Set([...siteRelease(C).files, ...siteRelease(A).files]) };
    const a = await origin.register();
    expect(await a.installed).toBe(true);
    expect((await deployed.ask({ type: 'download', book: 'aio-ml' })).answer).toMatchObject({ ok: true });
    expect(shell(A)).toBe(false);
    await origin.activate(a);
    origin.offline = true;
    expect(await origin.get('/aio-ml/', 'navigate')).toBe('/aio-ml/');
    expect(await origin.get('/_astro/c.js')).toBe('/_astro/c.js');
    expect(await cleanup(a)).toEqual([]);
    origin.offline = false;
    expect((await a.ask({ type: 'download', book: 'aio-ml' })).answer).toMatchObject({ ok: true });
    expect(shell(A)).toBe(true);
    expect(await cleanup(a)).toEqual([`shell-${C}`]);
  });
});
