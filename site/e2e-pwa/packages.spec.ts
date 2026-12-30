/**
 * Scientific packages offline, and downloads that stay whole across releases (plan aio-005
 * Phase C), on both origins' real service workers. The same rules with every interleaving, on an
 * origin in memory: site/test/offline-workers.test.ts.
 *
 * Releases, all served at the baked-in origins:
 * - **A**: the site under test, with one book whose manifest names packages, and the runner built
 *   with the test points of runner/src/retention.ts (a page holds a lock to hold a worker there);
 * - **B**: the same site, and a runner whose packages move to another versioned folder;
 * - **deployed**: site and runner as they were before aio-005 (commit DEPLOYED), whose workers
 *   take no lock and clean up while a newer release waits. Built once into build/.
 * After a deploy the server has B's files and still A's (`over`), so that a download under A can run.
 *
 * Until the export names packages (plan aio-005 Phase D), `BOOK` stands in for aio-ml: the fixture
 * writes `packages` into its download manifest, and the code runs through the runner's client.
 */
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import type { BrowserContext, Frame, Page } from '@playwright/test';
import { DIST, RUNNER_URL, SITE } from '../e2e/helpers/env';
import { loadClient, runnerFrame, type Browserside } from '../e2e/helpers/runner';
import { packageFiles, writeRelease, type RunnerRelease } from '../../deploy/release.mjs';
import type { PackageName, ResultReply, RunOptions } from '../src/lib/runner-client';
import { assertOfflineContract, cacheNames, NetLog, offlineRecords } from './helpers';
import { expect, test, type Servers } from './servers';

const ROOT = join(SITE, '..');
const DEPLOYED = '2187c82d';
const ALL: PackageName[] = ['matplotlib', 'numpy', 'pandas', 'scikit-learn', 'scipy'];
const BOOK = 'python-concepts';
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

/** The site under test, with `packages` in BOOK's download manifest. */
function siteWithPackages(out: string, packages: PackageName[] = ALL): void {
  cpSync(DIST, out, { recursive: true });
  const name = readdirSync(join(out, '_offline')).find((f) => f.startsWith(`${BOOK}.`))!;
  const path = join(out, '_offline', name);
  writeFileSync(path, JSON.stringify({ ...(JSON.parse(readFileSync(path, 'utf-8')) as object), packages }));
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

/** The release before aio-005, built from git for this suite's origins (kept in build/). */
function deployedRelease(): Pair {
  const key = Buffer.from(`${process.env.PY4KIDS_SITE_ORIGIN ?? 'local'}|${RUNNER_URL}`).toString('hex').slice(0, 40);
  const root = join(ROOT, 'build', `deployed-${DEPLOYED}`, key);
  const pair = { site: join(root, 'out-site'), runner: join(root, 'out-runner') };
  if (existsSync(join(pair.runner, 'release.json'))) return pair;
  rmSync(root, { recursive: true, force: true });
  const making = `${root}.part`;
  rmSync(making, { recursive: true, force: true });
  mkdirSync(making, { recursive: true });
  const tar = spawnSync('bash', ['-c', `git -C "${ROOT}" archive ${DEPLOYED} site runner deploy | tar x -C "${making}"`], { encoding: 'utf-8' });
  expect(tar.status, tar.stderr).toBe(0);
  for (const app of ['site', 'runner']) symlinkSync(join(ROOT, app, 'node_modules'), join(making, app, 'node_modules'));
  symlinkSync(join(SITE, 'content'), join(making, 'site', 'content'));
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

test.beforeAll(() => {
  test.setTimeout(400_000);
  const scratch = join(SITE, 'node_modules', '.cache');
  mkdirSync(scratch, { recursive: true });
  work = mkdtempSync(join(scratch, 'py4kids-packages-'));
  A = { site: join(work, 'a-site'), runner: join(work, 'a-runner') };
  B = { site: join(work, 'b-site'), runner: join(work, 'b-runner') };
  for (const [pair, dir] of [[A, '0.27.8'], [B, '0.27.8-b']] as const) {
    siteWithPackages(pair.site);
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

/** A numpy block, a scikit-learn fit, a plot and a file-reading item, on the open page. */
async function packageCodeRuns(page: Page): Promise<void> {
  const base = { packages: ALL, budget_ms: 20_000 };
  const block = await run(page, { ...base, session: 'part-1', code: 'import numpy as np\nnp.arange(6).reshape(2, 3).sum(axis=0)', echo: true });
  expect(block, block.stderr).toMatchObject({ status: 'ok', stdout: 'array([3, 5, 7])\n' });
  const fit = await run(page, {
    ...base,
    session: 'check-fit',
    check: { kind: 'output', turtle: false },
    code: 'import numpy as np\nfrom sklearn.linear_model import LinearRegression\nX = np.arange(8).reshape(-1, 1)\nprint(LinearRegression().fit(X, 3 * X[:, 0] + 1).coef_.round(3))',
  });
  expect(fit, fit.stderr).toMatchObject({ status: 'ok', stdout: '[3.]\n' });
  const plot = await run(page, { ...base, session: 'part-1', code: 'import matplotlib.pyplot as plt\nplt.plot([1, 3, 2])\nplt.show()' });
  expect(plot.images, plot.stderr).toHaveLength(1);
  const item = await run(page, {
    ...base,
    session: 'check-file',
    check: { kind: 'output', turtle: false },
    files: [{ path: 'units/u1/practice/data/beans.csv', data: 'mass\n1\n2.5\n', encoding: 'utf-8' }],
    cwd: 'units/u1/practice',
    code: 'import pandas as pd\nprint(pd.read_csv("data/beans.csv").mass.sum())',
  });
  expect(item, item.stderr).toMatchObject({ status: 'ok', stdout: '3.5\n' });
}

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
  await embed(page);
  await packageCodeRuns(page);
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
    await packageCodeRuns(open);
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
  await serve(servers, B_OVER_A);
  await register(holder, idB);
  await expect.poll(() => pending(holder, LOCK), { timeout: 30_000 }).toBe(1);
  expect(await workerUrl(holder, 'installing')).toContain(idB);
  expect(await cacheNames(holder)).not.toContain(`shell2-${idB}`);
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
  await embed(open);
  await packageCodeRuns(open);
});
