/**
 * Scientific packages offline, and downloads that stay whole across releases (plan aio-005
 * Phase C), on both origins' real service workers. The same rules with every interleaving, on an
 * origin in memory: site/test/offline-workers.test.ts.
 *
 * Releases, all served at the baked-in origins:
 * - **A**: the site under test, whose aio-ml names its packages, and the runner built with the test
 *   points of runner/src/retention.ts (a page holds a lock to hold a worker there);
 * - **B**: the same site, and a runner whose packages move to another versioned folder;
 * - **deployed**: site and runner as they were before aio-005 (commit DEPLOYED), whose workers
 *   take no lock and clean up while a newer release waits. Its pages speak envelope 3 and its runner
 *   [2, 3]: saved books keep such pages until they are opened again online, so DEPLOYED stays at that
 *   commit for as long as the runner serves version 3 (plan aio-006, ruling 12). Built once into build/.
 * After a deploy the server has B's files and still A's (`over`), so that a download under A can run.
 * The code runs on aio-ml's own pages (../e2e/helpers/aio.ts).
 */
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import type { BrowserContext, Frame, Page } from '@playwright/test';
import { DIST, RUNNER_URL, SITE } from '../e2e/helpers/env';
import { aioCodeRuns, NUMPY, runBlock } from '../e2e/helpers/aio';
import { allItems } from '../e2e/helpers/content';
import { check, open, setCode } from '../e2e/helpers/practice';
import { loadClient, runnerFrame, type Browserside } from '../e2e/helpers/runner';
import { packageFiles, writeRelease, type RunnerRelease } from '../../deploy/release.mjs';
import type { PackageName, ResultReply, RunOptions } from '../src/lib/runner-client';
import { lessonBlocks } from '../src/lib/lesson-blocks';
import type { EntryFile } from '../src/lib/types';
import { deployedDocument } from './deployed-content';
import { assertOfflineContract, cacheNames, NetLog, offlineRecords } from './helpers';
import { expect, test, type Servers } from './servers';

const ROOT = join(SITE, '..');
const DEPLOYED = '2187c82d';
const BOOK = 'aio-ml';
/** The packages its code uses, from its download manifest. */
const ALL = (JSON.parse(readFileSync(join(DIST, '_offline', readdirSync(join(DIST, '_offline')).find((f) => f.startsWith(`${BOOK}.`))!), 'utf-8')) as { packages: PackageName[] }).packages;
const PLAIN = 'usaco-bronze';
const STATUS = '[data-offline-book] [data-offline-status]';
const LOCK = 'py4kids-offline';

interface Pair {
  site: string;
  runner: string;
}

const command = (what: string, args: string[], cwd: string, env: Record<string, string> = {}) => {
  const done = spawnSync(process.execPath, args, { cwd, env: { ...process.env, ASTRO_TELEMETRY_DISABLED: '1', ...env }, encoding: 'utf-8' });
  expect(done.status, `${what}: ${done.stdout}\n${done.stderr}`).toBe(0);
};
const releaseOf = (dir: string) => JSON.parse(readFileSync(join(dir, 'release.json'), 'utf-8')) as RunnerRelease;
const idOf = (pair: Pair) => releaseOf(pair.runner).release_id;

/** The runner, built with its test points and its packages in `packagesDir`. */
function buildRunner(out: string, packagesDir: string): void {
  command('runner build', [join(ROOT, 'runner', 'scripts', 'build.ts')], join(ROOT, 'runner'), {
    PY4KIDS_RUNNER_OUT: out,
    PY4KIDS_TEST_HOOKS: '1',
    PY4KIDS_TEST_PACKAGES_DIR: packagesDir,
  });
}

let work: string;
let A: Pair;
let B: Pair;
let B_OVER_A: Pair;

/** `next` deployed over `previous`: its files, and the old ones not yet gone. */
function over(name: string, previous: Pair, next: Pair): Pair {
  const out = { site: join(work, `${name}-site`), runner: join(work, `${name}-runner`) };
  for (const origin of ['site', 'runner'] as const) for (const from of [previous, next]) cpSync(from[origin], out[origin], { recursive: true });
  return out;
}

/** The exported bundles as that release's schema (3.3.0) has them. */
function deployedContent(out: string): void {
  for (const book of readdirSync(join(SITE, 'content'))) {
    cpSync(join(SITE, 'content', book), join(out, book), { recursive: true });
    const documents = [join(out, book, 'book.json'), ...readdirSync(join(out, book, 'entries')).map((f) => join(out, book, 'entries', f))];
    for (const path of documents) writeFileSync(path, deployedDocument(book, readFileSync(path, 'utf-8')));
  }
}

/** The release before aio-005, built from git for this suite's origins and content (kept in build/). */
function deployedRelease(): Pair {
  const hashes = readdirSync(join(SITE, 'content')).map((b) => (JSON.parse(readFileSync(join(SITE, 'content', b, 'book.json'), 'utf-8')) as { release: { content_hash: string } }).release.content_hash);
  const key = createHash('sha256').update(['content 3', process.env.PY4KIDS_SITE_ORIGIN ?? '', RUNNER_URL, ...hashes].join('|')).digest('hex').slice(0, 16);
  const root = join(ROOT, 'build', `deployed-${DEPLOYED}`, key);
  const pair = { site: join(root, 'out-site'), runner: join(root, 'out-runner') };
  if (existsSync(join(pair.runner, 'release.json'))) return pair;
  rmSync(root, { recursive: true, force: true });
  const making = `${root}.part`;
  rmSync(making, { recursive: true, force: true });
  mkdirSync(making, { recursive: true });
  const tar = spawnSync('bash', ['-c', `git -C "${ROOT}" archive ${DEPLOYED} site runner deploy tools/export/schema books.yaml | tar x -C "${making}"`], { encoding: 'utf-8' });
  expect(tar.status, tar.stderr).toBe(0);
  for (const app of ['site', 'runner']) symlinkSync(join(ROOT, app, 'node_modules'), join(making, app, 'node_modules'));
  deployedContent(join(making, 'site', 'content'));
  const site = join(making, 'site');
  const out = join(making, 'out-site');
  command('deployed site', [join(SITE, 'node_modules', 'astro', 'bin', 'astro.mjs'), 'build', '--silent', '--outDir', out], site);
  command('deployed search', [join(site, 'scripts', 'search-index.ts'), out], site);
  command('deployed pwa-build', [join(site, 'scripts', 'pwa-build.ts'), out], site);
  command('deployed runner', [join(making, 'runner', 'scripts', 'build.ts')], join(making, 'runner'), { PY4KIDS_RUNNER_OUT: join(making, 'out-runner') });
  command('deployed release', [join(making, 'deploy', 'release.mjs'), out, join(making, 'out-runner')], site);
  renameSync(making, root);
  return pair;
}

// A control that is not there fails its step, not the whole test's time.
test.use({ actionTimeout: 60_000 });

/** What `ask` says of the page's own runner frame; `otherwise` until the frame is there. */
const ofRunner = async <T>(page: Page, ask: (frame: Frame) => Promise<T>, otherwise: T): Promise<T> => {
  try {
    return await ask(runnerFrame(page));
  } catch {
    return otherwise;
  }
};

test.beforeAll(() => {
  test.setTimeout(400_000);
  const scratch = join(SITE, 'node_modules', '.cache');
  mkdirSync(scratch, { recursive: true });
  work = mkdtempSync(join(scratch, 'py4kids-packages-'));
  A = { site: join(work, 'a-site'), runner: join(work, 'a-runner') };
  B = { site: join(work, 'b-site'), runner: join(work, 'b-runner') };
  for (const [pair, dir] of [[A, '0.27.8'], [B, '0.27.8-b']] as const) {
    cpSync(DIST, pair.site, { recursive: true });
    buildRunner(pair.runner, dir);
    writeRelease(pair);
  }
  expect(idOf(A)).not.toBe(idOf(B));
  B_OVER_A = over('ba', A, B);
});
test.afterAll(() => rmSync(work, { recursive: true, force: true }));

const serve = async (servers: Servers, pair: Pair) => {
  await servers.stop();
  await servers.start(pair);
};

/** Embed the runner in the open page (without starting a ping) and wait for its frame. */
async function embed(page: Page): Promise<Frame> {
  await loadClient(page);
  await page.evaluate(async () => {
    const w = window as unknown as Browserside;
    const { iframe, client } = w.py4kidsRunnerClient.connectRunner(document.body);
    w.runner = client;
    if (!iframe.contentWindow) throw new Error('no runner');
    // (A runner from before aio-005 answers this client with a version error: it is there too.)
    await client.state(null, 20_000).catch((e: Error) => e.name === 'RunnerVersionError' || Promise.reject(e));
  });
  return runnerFrame(page);
}
const run = (page: Page, options: RunOptions): Promise<ResultReply> => page.evaluate((o) => (window as unknown as Browserside).runner.run(o).result, options);
/** The error a run rejects with. */
const refusal = (page: Page, options: RunOptions): Promise<{ name: string; message: string }> =>
  page.evaluate(
    (o) =>
      (window as unknown as Browserside).runner.run(o).result.then(
        () => ({ name: 'ran', message: '' }),
        (e: Error) => ({ name: e.name, message: e.message }),
      ),
    options,
  );

const workerUrl = (target: Page | Frame, which: 'active' | 'waiting' | 'installing') =>
  target.evaluate(async (w) => (await navigator.serviceWorker.getRegistration('/'))?.[w]?.scriptURL ?? '', which);
const register = (frame: Frame, id: string) => frame.evaluate((r) => void navigator.serviceWorker.register(`/sw.js?r=${r}`, { scope: '/', updateViaCache: 'none' }), id);

/** Hold the lock `name` from the page or frame until `letGo`. */
const hold = (target: Page | Frame, name: string) =>
  target.evaluate(
    (n) =>
      new Promise<void>((ready) => {
        const w = window as unknown as { held?: Record<string, () => void> };
        void navigator.locks.request(n, () => new Promise<void>((release) => (((w.held ??= {})[n] = release), ready())));
      }),
    name,
  );
const letGo = (target: Page | Frame, name: string) => target.evaluate((n) => (window as unknown as { held: Record<string, () => void> }).held[n]!(), name);
const pending = (target: Page | Frame, name: string) => target.evaluate(async (n) => (await navigator.locks.query()).pending!.filter((l) => l.name === n).length, name);
/** Ask the active worker to clean up; the caches it deleted (null: no answer yet, when not waited for). */
const cleanup = (target: Page | Frame) =>
  target.evaluate(
    async () =>
      new Promise<string[]>((resolve) => {
        const channel = new MessageChannel();
        channel.port1.onmessage = (e: MessageEvent<{ deleted: string[] }>) => resolve(e.data.deleted);
        void navigator.serviceWorker.getRegistration('/').then((reg) => reg!.active!.postMessage({ type: 'cleanup' }, [channel.port2]));
      }),
  );

/** The files of the runner release `id` that a record of BOOK needs, and the runner lacks. */
async function lacking(frame: Frame, pair: Pair): Promise<string[]> {
  const release = releaseOf(pair.runner);
  const wanted = [
    [`shell2-${release.release_id}`, release.shell.files],
    [release.pyodide.cache, release.pyodide.files],
    [release.packages!.cache, packageFiles(release.packages, ALL).files],
  ] as const;
  return frame.evaluate(
    async (sets) => {
      const out: string[] = [];
      for (const [name, urls] of sets) for (const url of urls) if (!(await caches.has(name)) || !(await (await caches.open(name)).match(url))) out.push(`${name} ${url}`);
      return out;
    },
    wanted.map(([name, files]) => [name, files.map((f) => f.url)] as [string, string[]]),
  );
}

/** Open `/` twice, so that both origins' workers of the served release are active and in control. */
async function settleOn(page: Page, id: string): Promise<void> {
  for (let i = 0; i < 2; i++) {
    await page.goto('/about/');
    await page.evaluate(async () => void (await navigator.serviceWorker.ready));
    const frame = await embed(page);
    await expect.poll(() => workerUrl(frame, 'active'), { timeout: 60_000 }).toContain(id);
  }
  await expect.poll(() => page.evaluate(() => navigator.serviceWorker.controller?.scriptURL ?? ''), { timeout: 30_000 }).toContain(id);
}

async function clickDownload(page: Page, book = BOOK): Promise<void> {
  // The page says why a download failed to the console only.
  page.on('console', (m) => m.type() === 'warning' && console.log(m.text()));
  await page.goto(`/${book}/`);
  await expect(page.locator(STATUS)).toHaveText('Not downloaded yet.', { timeout: 30_000 });
  await page.locator('[data-offline-book]').getByRole('button', { name: 'Download this book' }).click();
}
const available = (page: Page) => expect(page.locator(STATUS)).toHaveText('Available offline.', { timeout: 300_000 });

/** Close every tab (the browser then activates a waiting worker by itself) and open a new one, offline. */
async function reopenOffline(context: BrowserContext, servers: Servers, path: string): Promise<Page> {
  await servers.stop();
  for (const p of context.pages()) await p.close();
  await new Promise((r) => setTimeout(r, 1500));
  const page = await context.newPage();
  await page.goto(path);
  return page;
}

test('a book with packages: the size counts them, and offline a numpy block, a fit, a plot and a file-reading item run', async ({ page, context, servers }) => {
  test.setTimeout(400_000);
  await serve(servers, A);
  await page.goto(`/${BOOK}/`);
  await expect(page.locator('[data-offline-size]')).toHaveText(/plus 1\d MB for Python and 4\d MB for its packages, stored once for every book\.$/, { timeout: 30_000 });
  await clickDownload(page);
  // The bar's maximum counts the packages too.
  const release = releaseOf(A.runner);
  const wheels = packageFiles(release.packages, ALL).bytes;
  await expect.poll(() => page.locator('[data-offline-progress]').evaluate((p: HTMLProgressElement) => p.max)).toBeGreaterThan(wheels + release.pyodide.bytes);
  await available(page);
  expect(await offlineRecords(runnerFrame(page))).toEqual([expect.objectContaining({ book: BOOK, packages: ALL })]);
  expect(await offlineRecords(page)).toEqual([expect.objectContaining({ book: BOOK, packages: ALL })]);
  expect(await lacking(runnerFrame(page), A)).toEqual([]);

  // A kept wheel that is damaged is fetched again, and replaced, while there is a network.
  const numpy = releaseOf(A.runner).packages!.sets.numpy!.files.find((f) => f.url.includes('/numpy-'))!;
  const kept = (write: boolean) =>
    runnerFrame(page).evaluate(
      async ([url, w]) => {
        const cache = await caches.open('packages2-0.27.8');
        if (w) await cache.put(url, new Response('damaged'));
        return (await (await cache.match(url))!.arrayBuffer()).byteLength;
      },
      [numpy.url, write] as const,
    );
  expect(await kept(true)).toBe(7);
  await embed(page);
  expect(await run(page, { session: 'mend', code: 'import numpy\nprint("mended")', packages: ['numpy'] })).toMatchObject({ status: 'ok', stdout: 'mended\n' });
  await expect.poll(() => kept(false)).toBe(numpy.bytes);

  await servers.stop();
  const log = new NetLog(context);
  await page.goto(`/${BOOK}/`);
  await available(page);
  await aioCodeRuns(page);
  await log.settle();
  assertOfflineContract(log);
});

test('a book without packages: no package file is fetched or cached', async ({ page, context, servers }) => {
  test.setTimeout(400_000);
  const log = new NetLog(context);
  await serve(servers, A);
  await page.goto(`/${PLAIN}/`);
  await expect(page.locator('[data-offline-size]')).toHaveText(/plus 1\d MB for Python, stored once for every book\.$/, { timeout: 30_000 });
  await clickDownload(page, PLAIN);
  await available(page);
  await embed(page);
  expect((await run(page, { session: 's', code: 'print(1)' })).stdout).toBe('1\n');
  await log.settle();
  expect(log.all.filter((e) => e.url.includes('/pyodide-packages/')).map((e) => e.url)).toEqual([]);
  expect((await cacheNames(runnerFrame(page))).filter((n) => n.startsWith('packages'))).toEqual([]);
  expect((await offlineRecords(runnerFrame(page)))[0]).not.toHaveProperty('packages');
});

for (const how of ['the update is accepted', 'every tab is closed and the site reopened offline'] as const) {
  test(`the packages move to another folder, and the book is downloaded while the new release waits (its scan came first): once ${how}, everything runs offline`, async ({ page, context, servers }) => {
    test.setTimeout(500_000);
    const [idA, idB] = [idOf(A), idOf(B)];
    await serve(servers, A);
    await settleOn(page, idA);
    await serve(servers, B_OVER_A);
    // Another tab keeps the runner on A: without one, B would activate by itself on that origin as
    // soon as this tab moves to a page that has no runner frame yet.
    const holder = await context.newPage();
    await holder.goto('/about/');
    let frame = await embed(holder);
    await expect.poll(() => workerUrl(frame, 'waiting'), { timeout: 60_000 }).toContain(idB);
    // B scanned the records and found none: it holds nothing yet.
    expect((await lacking(frame, B)).length).toBeGreaterThan(20);
    await clickDownload(page);
    await available(page);
    frame = runnerFrame(page);
    expect(await workerUrl(frame, 'active')).toContain(idA);
    expect(await lacking(frame, A)).toEqual([]);
    expect(await lacking(frame, B)).toEqual([]);
    // Cleanup asked for while B waits deletes nothing.
    expect(await cleanup(frame)).toEqual([]);
    expect(await cleanup(page)).toEqual([]);
    expect(await lacking(frame, B)).toEqual([]);
    await holder.close();

    let open = page;
    if (how === 'the update is accepted') {
      await page.goto('/about/');
      const update = page.locator('[data-pwa-update]');
      await expect(update).toBeVisible({ timeout: 60_000 });
      await Promise.all([page.waitForEvent('load', { timeout: 120_000 }), update.getByRole('button', { name: 'Reload to update' }).click()]);
      await servers.stop();
      await page.goto(`/${BOOK}/`);
    } else {
      open = await reopenOffline(context, servers, `/${BOOK}/`);
    }
    await expect(open.locator('[data-offline-book]')).toBeVisible();
    frame = await embed(open);
    expect(await workerUrl(frame, 'active')).toContain(idB);
    await aioCodeRuns(open);
  });
}

test('a waiting release that cannot finish: the download fails and confirms nothing; once it can, it succeeds', async ({ page, servers }) => {
  test.setTimeout(400_000);
  const broken = over('broken', A, B);
  const wheel = join('pyodide-packages', '0.27.8-b', readdirSync(join(B.runner, 'pyodide-packages', '0.27.8-b')).find((f) => f.startsWith('pandas-'))!);
  rmSync(join(broken.runner, wheel));
  await serve(servers, A);
  await settleOn(page, idOf(A));
  await serve(servers, broken);
  const holder = await page.context().newPage();
  await holder.goto('/about/');
  const frame = await embed(holder);
  await expect.poll(() => workerUrl(frame, 'waiting'), { timeout: 60_000 }).toContain(idOf(B));
  await clickDownload(page);
  await expect(page.locator(STATUS)).toHaveText(/^The download did not finish/, { timeout: 200_000 });
  expect(await offlineRecords(runnerFrame(page))).toEqual([]);
  cpSync(join(B.runner, wheel), join(broken.runner, wheel));
  await page.locator('[data-offline-book]').getByRole('button', { name: 'Try again' }).click();
  await available(page);
  expect(await lacking(runnerFrame(page), B)).toEqual([]);
});

test('an install that starts while the record is being written writes nothing before it, and then sees the record', async ({ page, servers }) => {
  test.setTimeout(400_000);
  const idB = idOf(B);
  await serve(servers, A);
  await settleOn(page, idOf(A));
  await page.goto('/about/');
  const holder = await embed(page);
  await hold(holder, 'py4kids-test:record-write');
  const second = await page.context().newPage();
  await clickDownload(second);
  // A has looked for other workers, found none, and is about to write.
  await expect.poll(() => pending(holder, 'py4kids-test:record-write'), { timeout: 120_000 }).toBe(1);
  // The site's own part must not be on its way when the servers change; and the pages' own cleanups,
  // up to 15 s after they load, queue for the lock too.
  await expect.poll(() => siteRecord(second, BOOK), { timeout: 120_000 }).toMatchObject({ release_id: idOf(A) });
  await second.waitForTimeout(16_000);
  await serve(servers, B_OVER_A);
  const queued = await pending(holder, LOCK);
  await register(holder, idB);
  await expect.poll(() => pending(holder, LOCK), { timeout: 30_000 }).toBe(queued + 1);
  expect(await workerUrl(holder, 'installing')).toContain(idB);
  expect(await cacheNames(holder)).not.toContain(`shell2-${idB}`);
  // (The one more that waits is still the install.)
  expect(await pending(holder, LOCK)).toBe(queued + 1);
  expect(await offlineRecords(holder)).toEqual([]);
  await letGo(holder, 'py4kids-test:record-write');
  await available(second);
  await expect.poll(() => workerUrl(holder, 'waiting'), { timeout: 120_000 }).toContain(idB);
  expect(await lacking(holder, B)).toEqual([]);
});

test('a cleanup that already holds the lock finishes before an install writes anything', async ({ page, servers }) => {
  test.setTimeout(400_000);
  const idB = idOf(B);
  await serve(servers, A);
  await clickDownload(page);
  await available(page);
  // (The page's own cleanups, up to 15 s after it loads, would queue here too.)
  await page.goto('/about/');
  const holder = await embed(page);
  await page.waitForTimeout(16_000);
  await hold(holder, 'py4kids-test:cleanup');
  const cleaned = cleanup(holder);
  await expect.poll(() => pending(holder, 'py4kids-test:cleanup'), { timeout: 30_000 }).toBe(1);
  await serve(servers, B_OVER_A);
  await register(holder, idB);
  await expect.poll(() => pending(holder, LOCK), { timeout: 30_000 }).toBe(1);
  expect(await cacheNames(holder)).not.toContain(`shell2-${idB}`);
  await letGo(holder, 'py4kids-test:cleanup');
  expect((await cleaned).filter((n) => n.includes(idB) || n === 'packages2-0.27.8-b')).toEqual([]);
  await expect.poll(() => workerUrl(holder, 'waiting'), { timeout: 120_000 }).toContain(idB);
  expect(await lacking(holder, B)).toEqual([]);
  expect(await lacking(holder, A)).toEqual([]);
});

test('from the deployed release: its lock-free cleanup spares this one, which then opens offline by itself; its download lacks the packages, and is offered again', async ({ page, context, servers }) => {
  test.setTimeout(700_000);
  const deployed = deployedRelease();
  const [idD, idA] = [idOf(deployed), idOf(A)];
  await serve(servers, deployed);
  await settleOn(page, idD);
  await clickDownload(page);
  await available(page);
  expect(await cacheNames(runnerFrame(page))).toEqual(expect.arrayContaining([`shell-${idD}`, 'pyodide-0.27.8']));

  // This release installs beside it (its Pyodide copied, not fetched) and waits, on both origins.
  await serve(servers, over('ad', deployed, A));
  const log = new NetLog(context);
  await page.goto('/about/');
  let frame = await embed(page);
  for (const target of [page, frame]) await expect.poll(() => workerUrl(target, 'waiting'), { timeout: 120_000 }).toContain(idA);
  const mine = ['pyodide2-0.27.8', `shell2-${idA}`];
  expect(await cacheNames(frame)).toEqual(expect.arrayContaining(mine));
  await log.settle();
  expect(log.all.filter((e) => e.bySw && e.url.includes('/pyodide/')).map((e) => e.url)).toEqual([]);

  // The deployed workers, still active, clean up: they delete none of ours.
  for (const target of [page, frame]) {
    expect(await workerUrl(target, 'active')).toContain(idD);
    // What this release's shell would have been called: the cleanup does run, and deletes it.
    await target.evaluate((name) => caches.open(name), `shell-${idA}`);
    expect(await cleanup(target)).toEqual([`shell-${idA}`]);
    expect(await cacheNames(target)).toContain(`shell2-${idA}`);
  }
  expect(await cacheNames(frame)).toEqual(expect.arrayContaining(mine));

  // Every tab closed, and the site opened again offline: this release serves it.
  let open = await reopenOffline(context, servers, `/${BOOK}/`);
  await expect(open.locator('[data-offline-book]')).toBeVisible();
  await expect.poll(() => workerUrl(open, 'active'), { timeout: 30_000 }).toContain(idA);
  frame = await embed(open);
  expect(await workerUrl(frame, 'active')).toContain(idA);
  const plain = await run(open, { session: 'plain', code: 'print(6 * 7)' });
  expect(plain).toMatchObject({ status: 'ok', stdout: '42\n' });
  // The old download has no packages: a Run says so at once.
  const refused = await refusal(open, { session: 'np', code: 'import numpy', packages: ['numpy'] });
  expect(refused.name).toBe('RunnerBootError');
  expect(refused.message).toContain("aren't on this device. Connect once, or download the book again.");
  // Offline, the book page is still the old release's, which knows of no packages. Online once, it
  // confirms the book for this release, without them; the page is then this release's, and offers
  // the download again (here as a device with no network does).
  await servers.start(A);
  await open.goto(`/${BOOK}/`);
  await available(open);
  await servers.stop();
  await context.setOffline(true);
  await open.goto(`/${BOOK}/`);
  await expect(open.locator(STATUS)).toHaveText(/^The Python packages for this book are not saved on this device/, { timeout: 30_000 });
  await expect(open.locator('[data-offline-book]').getByRole('button', { name: 'Download again' })).toBeVisible();
  expect((await offlineRecords(open))[0]).not.toHaveProperty('packages');

  // Back online, it downloads them; then the package code runs offline, and the old caches go.
  await context.setOffline(false);
  await servers.start(A);
  await open.goto(`/${BOOK}/`);
  await available(open);
  expect(await lacking(runnerFrame(open), A)).toEqual([]);
  await expect.poll(async () => [...(await cacheNames(open)), ...(await cacheNames(runnerFrame(open)))].filter((n) => /^(shell|pyodide)-/.test(n)), { timeout: 40_000 }).toEqual([]);
  open = await reopenOffline(context, servers, `/${BOOK}/`);
  await aioCodeRuns(open);
});

/** A Python book's own pages: a lesson block prints what it should, and a Check runs its cases. */
async function pythonBookRuns(page: Page): Promise<void> {
  const lesson = (() => {
    for (const file of readdirSync(join(SITE, 'content', PLAIN, 'entries')).sort()) {
      const entry = JSON.parse(readFileSync(join(SITE, 'content', PLAIN, 'entries', file), 'utf-8')) as EntryFile;
      const block = lessonBlocks(entry.lesson).find((b) => b.type === 'code' && b.probe === 'standalone' && b.files.length === 0 && /\S/.test(b.output ?? '') && !/input\(|random|time/.test(b.code!));
      if (block) return { entry: entry.entry.id, block };
    }
    throw new Error(`${PLAIN}: no standalone lesson block`);
  })();
  await page.goto(`/${PLAIN}/${lesson.entry}/`);
  const holder = page.locator(`article.lesson [data-key="${lesson.block.key}"]`);
  await holder.locator('[data-lesson-run]').click();
  await expect(holder.locator('[data-run-output] .io-output code')).toHaveText(lesson.block.output!.trimEnd(), { timeout: 90_000 });
  const found = allItems().find((f) => f.book === PLAIN && f.item.check.kind === 'fixtures')!;
  const item = await open(page, found);
  await setCode(page, item, 'print("no")\n');
  expect(await check(item)).toMatch(/^Not yet: 0 of/);
}
/** The release the site's record of `book` names. */
const siteRecord = async (page: Page, book: string) => (await offlineRecords(page)).find((r) => r.book === book);

test('the deployed release confirms books after this one has scanned: this one, activated by the browser, serves them offline from the old files, and completes its own once online', async ({ page, context, servers }) => {
  test.setTimeout(900_000);
  const deployed = deployedRelease();
  const [idD, idA] = [idOf(deployed), idOf(A)];
  await serve(servers, deployed);
  await settleOn(page, idD);
  const second = await context.newPage();
  const tabs = [[page, BOOK], [second, PLAIN]] as const;
  for (const [tab, book] of tabs) {
    await tab.goto(`/${book}/`);
    await expect(tab.locator(STATUS)).toHaveText('Not downloaded yet.', { timeout: 30_000 });
  }

  // This release installs beside it, in another tab, with nothing downloaded: it completes nothing.
  // The pages it serves are still the old ones: a download whose files came before the change, and
  // whose record is written after it. (Later the old scripts are gone, and such a download fails.)
  const late = over('late', A, deployed);
  for (const origin of ['site', 'runner'] as const) for (const file of ['release.json', 'sw.js']) cpSync(join(A[origin], file), join(late[origin], file));
  await serve(servers, late);
  const other = await context.newPage();
  await other.goto('/about/');
  const frame = await embed(other);
  for (const target of [other, frame]) await expect.poll(() => workerUrl(target, 'waiting'), { timeout: 120_000 }).toContain(idA);
  expect(await lacking(frame, A)).not.toEqual([]);

  // Only now the first tabs, still the deployed release's, download their books.
  for (const [tab, book] of tabs) {
    await tab.locator('[data-offline-book]').getByRole('button', { name: 'Download this book' }).click();
    await available(tab);
    expect(await siteRecord(tab, book)).toMatchObject({ release_id: idD });
  }

  // Every tab closed without an update: the browser activates this release, whose files are not
  // complete. The deployed release's pages, with its runner, go on working.
  const open = await reopenOffline(context, servers, `/${BOOK}/`);
  await context.setOffline(true);
  await expect(open.locator('[data-offline-book]')).toBeVisible();
  await expect.poll(() => workerUrl(open, 'active'), { timeout: 30_000 }).toContain(idA);
  await pythonBookRuns(open);
  const offline = runnerFrame(open);
  expect(await workerUrl(offline, 'active')).toContain(idA);
  expect(await cleanup(offline)).toEqual([]);
  expect(await cacheNames(offline)).toEqual(expect.arrayContaining([`shell-${idD}`, 'pyodide-0.27.8']));

  // Online again, the old page confirms the book for this release, and the next visit's page, this
  // release's, adds the packages it did not know of.
  await context.setOffline(false);
  await servers.start(A);
  await open.goto(`/${BOOK}/`);
  await expect.poll(async () => (await siteRecord(open, BOOK))?.runner_release_id, { timeout: 300_000 }).toBe(idA);
  await open.goto(`/${BOOK}/`);
  await expect.poll(() => ofRunner(open, (f) => lacking(f, A), ['not yet']), { timeout: 300_000 }).toEqual([]);
  await available(open);
  const last = await reopenOffline(context, servers, `/${BOOK}/`);
  await aioCodeRuns(last);
  // The other book, not visited since, still has the old pages, and they run.
  expect(await siteRecord(last, PLAIN)).toMatchObject({ release_id: idD });
  await pythonBookRuns(last);
});

for (const [visited, tabs] of [[PLAIN, 1], [BOOK, 1], [PLAIN, 2]] as const) test(`an update cut off between the origins: the new pages beside the old runner still run a Python book offline, and say of package code that the update must be finished; ${tabs === 1 ? `a visit online to ${visited} finishes it` : 'with a second tab open the page asks to close every tab, and that finishes it'}`, async ({ page, context, servers }) => {
  test.setTimeout(900_000);
  const deployed = deployedRelease();
  const [idD, idA] = [idOf(deployed), idOf(A)];
  await serve(servers, deployed);
  await settleOn(page, idD);
  for (const book of [BOOK, PLAIN]) {
    await clickDownload(page, book);
    await available(page);
  }

  // Only the site's update reaches the device: its worker installs, and the browser activates it.
  await serve(servers, { site: A.site, runner: deployed.runner });
  await page.goto('/about/');
  await expect.poll(() => workerUrl(page, 'waiting'), { timeout: 120_000 }).toContain(idA);
  await page.close();
  await new Promise((r) => setTimeout(r, 1500));
  const tab = await context.newPage();
  for (const book of [BOOK, PLAIN]) {
    await tab.goto(`/${book}/`);
    await expect.poll(async () => (await siteRecord(tab, book))?.release_id, { timeout: 120_000 }).toBe(idA);
    // That was the old release's page, from its cache; the next visit shows this release's, which knows
    // that trying again cannot help (this server has no new runner yet).
    await tab.goto(`/${book}/`);
    await expect(tab.locator(STATUS)).toHaveText(/^The update of this site is not finished on this device\. Close every tab/, { timeout: 60_000 });
  }

  await servers.stop();
  await context.setOffline(true);
  await tab.goto(`/${PLAIN}/`);
  await expect(tab.locator(STATUS)).toHaveText(/^The update of this book is not finished\. Connect to the internet/, { timeout: 30_000 });
  await pythonBookRuns(tab);
  expect(await workerUrl(runnerFrame(tab), 'active')).toContain(idD);
  const numpy = NUMPY();
  await tab.goto(`/${BOOK}/${numpy.entry}/`);
  await expect((await runBlock(tab, numpy)).locator('.runner-unavailable')).toContainText('The update of this site is not finished on this device');

  // Online with a second tab open: the waiting runner is left waiting under both, and the page says what
  // to do. Closing both does it.
  if (tabs === 2) {
    await context.setOffline(false);
    await servers.start(A);
    const other = await context.newPage();
    await other.goto('/about/');
    await tab.goto(`/${visited}/`);
    await expect(tab.locator(STATUS)).toHaveText(/^The update of this site is not finished on this device\. Close every tab/, { timeout: 300_000 });
    expect(await workerUrl(runnerFrame(tab), 'waiting')).toContain(idA);
    expect(await workerUrl(runnerFrame(tab), 'active')).toContain(idD);
    await tab.close();
    await other.close();
    await new Promise((r) => setTimeout(r, 1500));
    const again = await context.newPage();
    await again.goto(`/${visited}/`);
    await available(again);
    expect(await siteRecord(again, visited)).toMatchObject({ release_id: idA, runner_release_id: idA });
    return;
  }

  // Online, with this the only tab, the page has the waiting runner take over and downloads the
  // book; a book with packages needs one reload, as the page is still connected to the old runner.
  await context.setOffline(false);
  await servers.start(A);
  await tab.goto(`/${visited}/`);
  if (visited === BOOK) {
    await expect(tab.locator(STATUS)).toHaveText(/^Python has been updated\. Reload this page/, { timeout: 300_000 });
    await tab.locator('[data-offline-book]').getByRole('button', { name: 'Reload the page' }).click();
  }
  await available(tab);
  expect(await siteRecord(tab, visited)).toMatchObject({ release_id: idA, runner_release_id: idA });
  const last = await reopenOffline(context, servers, `/${visited}/`);
  await (visited === BOOK ? aioCodeRuns(last) : pythonBookRuns(last));
});

test('an update cut off the other way round: the old pages beside this runner still run a Python book offline, and a visit online finishes it', async ({ page, context, servers }) => {
  test.setTimeout(900_000);
  const deployed = deployedRelease();
  const [idD, idA] = [idOf(deployed), idOf(A)];
  await serve(servers, deployed);
  await settleOn(page, idD);
  await clickDownload(page, PLAIN);
  await available(page);

  // Only the runner's update reaches the device: it installs beside the old one, complete, and waits.
  await serve(servers, { site: deployed.site, runner: over('ra', deployed, A).runner });
  await page.goto('/about/');
  const frame = await embed(page);
  await expect.poll(() => workerUrl(frame, 'waiting'), { timeout: 120_000 }).toContain(idA);
  const tab = await reopenOffline(context, servers, `/${PLAIN}/`);
  await context.setOffline(true);
  await expect(tab.locator('[data-offline-book]')).toBeVisible();
  await pythonBookRuns(tab);
  expect(await workerUrl(tab, 'active')).toContain(idD);
  expect(await workerUrl(runnerFrame(tab), 'active')).toContain(idA);

  // Online: the site's update comes too, and the book is confirmed for this release.
  await context.setOffline(false);
  await servers.start(A);
  await tab.goto('/about/');
  await expect.poll(() => workerUrl(tab, 'waiting'), { timeout: 120_000 }).toContain(idA);
  await tab.close();
  await new Promise((r) => setTimeout(r, 1500));
  const again = await context.newPage();
  await again.goto(`/${PLAIN}/`);
  await expect.poll(async () => (await siteRecord(again, PLAIN))?.release_id, { timeout: 300_000 }).toBe(idA);
  await again.goto(`/${PLAIN}/`);
  await available(again);
  await pythonBookRuns(await reopenOffline(context, servers, `/${PLAIN}/`));
});
