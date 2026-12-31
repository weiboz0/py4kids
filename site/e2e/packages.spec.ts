/**
 * The scientific packages in a real browser (design 019 D1, D11; plan aio-005 Phases A and B):
 * the parts that only a browser can prove. The real client drives the real runner page and its
 * workers from a site page (helpers/runner.ts), as in runner.spec.ts.
 *
 * Proven here: the wheels load from their own folder, and only when a page asks for packages; a
 * file with the wrong sha256, a missing one and a missing lockfile are refused with `boot-failed`
 * at once, and the next request tries again; nothing can be fetched once the packages are loaded;
 * a slow load outlasts the time limit while bytes arrive, and a stalled one does not; Stop answers
 * while packages load; a worker is chosen by its set, within the limits; a `cases` check streams
 * its cases, and ends at the first timeout or at Stop. The warm latencies are recorded.
 */
import { expect, test, type Page, type Route } from '@playwright/test';
import type { CaseResultReply, PackageName, ResultReply, RunOptions } from '../src/lib/runner-client';
import { RUNNER_URL } from './helpers/env';
import { fresh, loadClient, openRunner, run, runnerFrame, workers, type Browserside } from './helpers/runner';

const ALL: PackageName[] = ['matplotlib', 'numpy', 'pandas', 'scikit-learn', 'scipy'];
const WHEELS = `${RUNNER_URL}/pyodide-packages/**`;
const output = { kind: 'output' as const, turtle: false };

/** Embed the runner (prewarmed for `packages`) without waiting for Python. */
async function connect(page: Page, packages: PackageName[] = [], timeouts?: { bootMs?: number; runSlackMs?: number }): Promise<void> {
  await page.goto('/');
  await loadClient(page);
  await page.evaluate(
    ([names, limits]) => {
      const w = window as unknown as Browserside;
      w.runner = w.py4kidsRunnerClient.connectRunner(document.body, undefined, limits, names).client;
    },
    [packages, timeouts] as const,
  );
}

/** Ping for `packages`: `ok`, or the error's name and message, with the time it took. */
const ping = (page: Page, packages: PackageName[]) =>
  page.evaluate(async (names) => {
    const start = performance.now();
    const loads: number[][] = [];
    try {
      await (window as unknown as Browserside).runner.ping({ packages: names, onLoading: (...p) => loads.push(p) });
      return { ok: true, name: '', message: '', ms: performance.now() - start, loads };
    } catch (error) {
      return { ok: false, name: (error as Error).name, message: (error as Error).message, ms: performance.now() - start, loads };
    }
  }, packages);

/** Run a `cases` check; `stopAfter`: press Stop that long after the given case finished. */
const batch = (page: Page, options: RunOptions, stopAfter?: number) =>
  page.evaluate(
    async ([o, stop]) => {
      const start = performance.now();
      const seen: (CaseResultReply & { at: number })[] = [];
      const { runner } = window as unknown as Browserside;
      const { id, result } = runner.run({
        ...o,
        onCase: (reply) => {
          seen.push({ ...reply, at: performance.now() - start });
          if (reply.index === stop) setTimeout(() => runner.interrupt(id), 300);
        },
      });
      return { result: (await result) as ResultReply, seen, ms: performance.now() - start };
    },
    [options, stopAfter] as const,
  );

const sets = (page: Page) =>
  runnerFrame(page).evaluate(() => (globalThis as unknown as { py4kidsRunner: { packages(): Record<'spare' | 'lesson' | 'kept', PackageName[] | null> } }).py4kidsRunner.packages());

const requested = (page: Page) => {
  const paths: string[] = [];
  page.context().on('request', (r) => {
    if (r.url().startsWith(RUNNER_URL)) paths.push(new URL(r.url()).pathname);
  });
  return paths;
};
const packageFiles = (paths: string[]) => [...new Set(paths.filter((p) => p.startsWith('/pyodide-packages/')))];

test('wheels load from their own folder, only for a page that asks, and the figures come back as images', async ({ page }) => {
  const paths = requested(page);
  await openRunner(page);
  expect((await run(page, { session: fresh(), code: 'print(1)', check: output })).stdout).toBe('1\n');
  expect(packageFiles(paths)).toEqual([]);
  // The core's own lockfile, exactly as before.
  expect(paths).toContain('/pyodide/0.27.8/pyodide-lock.json');

  const out = await run(page, {
    session: 'part-1',
    code: 'import numpy as np\nimport matplotlib.pyplot as plt\nplt.plot(np.arange(3))\nplt.show()\nnp.arange(3)',
    packages: ['numpy', 'matplotlib'],
    echo: true,
    budget_ms: 20_000,
  });
  expect(out).toMatchObject({ status: 'ok', stdout: 'array([0, 1, 2])\n', stderr: '' });
  expect(out.images).toHaveLength(1);
  const drawn = await page.evaluate(async (png) => {
    const bitmap = await createImageBitmap(new Blob([Uint8Array.from(atob(png), (c) => c.charCodeAt(0))], { type: 'image/png' }));
    return [bitmap.width, bitmap.height];
  }, out.images![0]!.png);
  expect(drawn).toEqual([out.images![0]!.width, out.images![0]!.height]);
  const files = packageFiles(paths);
  expect(files.filter((p) => /\/lock-[0-9a-f]{12}\.json$/.test(p))).toHaveLength(1);
  expect(files.some((p) => /\/numpy-.*\.whl$/.test(p))).toBe(true);
  expect(files.some((p) => /\/(pandas|scipy|scikit_learn)-/.test(p))).toBe(false);
  // No wheel was looked for beside the core.
  expect(paths.filter((p) => p.startsWith('/pyodide/') && p.endsWith('.whl'))).toEqual([]);
});

test('a wrong sha256 is refused, and so are a missing wheel and a missing lockfile; the next request tries again', async ({ page }) => {
  await connect(page);
  const numpy = `${RUNNER_URL}/pyodide-packages/*/numpy-*.whl`;
  const refused = async (what: string) => {
    const answer = await ping(page, ['numpy']);
    expect(answer, what).toMatchObject({ ok: false, name: 'RunnerBootError' });
    expect(answer.message, what).toBe("The Python packages for this book aren't on this device. Connect once, or download the book again.");
    expect(answer.ms, what).toBeLessThan(30_000);
  };
  // One byte changed: the same length, a valid response, the wrong hash.
  const tamper = async (route: Route) => {
    const response = await route.fetch();
    const body = await response.body();
    body[body.length - 1]! ^= 1;
    await route.fulfill({ response, body });
  };
  await page.context().route(numpy, tamper);
  await refused('tampered');
  await page.context().unroute(numpy, tamper);
  const gone = (route: Route) => route.fulfill({ status: 404, body: 'gone' });
  await page.context().route(numpy, gone);
  await refused('404');
  const results = await page.evaluate(async () => {
    const { runner } = window as unknown as Browserside;
    const name = (p: Promise<unknown>) => p.then(() => 'ok', (e: Error) => e.name);
    return [await name(runner.run({ session: 'u1', code: '1', packages: ['numpy'] }).result), await name(runner.reset('u1', { packages: ['numpy'] }))];
  });
  expect(results).toEqual(['RunnerBootError', 'RunnerBootError']);
  // A request that needs no package still runs.
  expect((await run(page, { session: 'u2', code: 'print(2)', packages: [] })).stdout).toBe('2\n');
  await page.context().unroute(numpy, gone);
  const lock = `${RUNNER_URL}/pyodide-packages/*/lock-*.json`;
  await page.context().route(lock, (route) => route.abort());
  await refused('no lockfile');
  await page.context().unroute(lock);
  expect(await ping(page, ['numpy'])).toMatchObject({ ok: true });
  const out = await run(page, { session: 'u1', code: 'import numpy\nprint(numpy.__version__)', packages: ['numpy'] });
  expect(out).toMatchObject({ status: 'ok', stdout: '2.0.2\n' });
});

test('the network is sealed once the packages are loaded', async ({ page }) => {
  await connect(page, ['numpy']);
  expect(await ping(page, ['numpy'])).toMatchObject({ ok: true });
  await run(page, { session: 'sealed', code: 'import numpy', packages: ['numpy'] });
  // The spare that starts after a hand-out fetches the same files: let it finish first.
  await ping(page, ['numpy']);
  await expect.poll(async () => (await sets(page)).spare).toEqual(['numpy']);
  await run(page, { session: fresh(), code: 'print(1)', packages: ['numpy'], check: { kind: 'case' }, case: { n: 1 } });
  await page.waitForTimeout(4000);
  const paths = requested(page);
  const out = await run(page, {
    session: 'sealed',
    packages: ['numpy'],
    budget_ms: 20_000,
    code: [
      'import js, pyodide_js, numpy',
      'names = ["fetch", "XMLHttpRequest", "importScripts", "WebSocket", "Worker", "postMessage", "caches", "indexedDB"]',
      'print([n for n in names if hasattr(js, n)], numpy.arange(2).sum())',
      'try:\n    from pyodide.http import open_url\n    open_url("/pyodide-packages/x")\n    print("fetched")\nexcept Exception as e:\n    print("refused")',
      'pyodide_js.loadPackage("pandas")',
    ].join('\n'),
  });
  expect(out.stdout).toBe('[] 1\nrefused\n');
  await page.waitForTimeout(500);
  expect(paths).toEqual([]);
});

test('a slow load outlasts the limit while bytes arrive; a stalled one ends at it', async ({ page }) => {
  const limit = 6000;
  await connect(page, [], { bootMs: limit, runSlackMs: limit });
  // Python first, so that only the packages are slow.
  await ping(page, []);
  let held = 0;
  const slow = async (route: Route) => {
    // One file every 1.5 s: together well over the limit, each gap well under it.
    if (route.request().url().endsWith('.whl')) await new Promise((r) => setTimeout(r, 1500 * ++held));
    await route.continue();
  };
  await page.context().route(WHEELS, slow);
  const answer = await ping(page, ['matplotlib']);
  expect(answer).toMatchObject({ ok: true });
  expect(held).toBeGreaterThan(6);
  expect(answer.ms).toBeGreaterThan(limit * 1.5);
  expect(answer.loads.length).toBeGreaterThan(3);
  for (const [i, [loaded, total]] of answer.loads.entries()) {
    // Bytes grow; once all are there, one more message comes for each module imported.
    const before = answer.loads[i - 1]?.[0] ?? 0;
    if (before < total!) expect(loaded).toBeGreaterThan(before);
    expect(loaded).toBeLessThanOrEqual(total!);
  }
  expect(answer.loads.at(-1)![0]).toBe(answer.loads.at(-1)![1]);
  await page.context().unroute(WHEELS, slow);

  // pandas needs two wheels more; one of them never comes.
  await page.context().route(`${RUNNER_URL}/pyodide-packages/*/pandas-*.whl`, () => {});
  const stalled = await ping(page, ['pandas']);
  expect(stalled).toMatchObject({ ok: false, name: 'RunnerUnavailableError' });
  expect(stalled.ms).toBeGreaterThan(limit);
  expect(stalled.ms).toBeLessThan(limit * 3);
});

test('Stop answers at once while packages load, and the worker is ready for the next Run', async ({ page }) => {
  await connect(page);
  await ping(page, []);
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.context().route(`${RUNNER_URL}/pyodide-packages/*/numpy-*.whl`, async (route) => {
    await held;
    await route.continue();
  });
  const stopped = await page.evaluate(async () => {
    const { runner } = window as unknown as Browserside;
    const { id, result } = runner.run({ session: 'check-stop', code: 'print(1)', check: { kind: 'output', turtle: false }, packages: ['numpy'] });
    await new Promise((r) => setTimeout(r, 2500));
    const start = performance.now();
    runner.interrupt(id);
    const { status } = await result;
    return { status, ms: performance.now() - start };
  });
  expect(stopped.status).toBe('interrupted');
  expect(stopped.ms).toBeLessThan(500);
  release();
  const next = await run(page, { session: fresh(), code: 'import numpy\nprint(numpy.arange(3))', check: output, packages: ['numpy'] });
  expect(next).toMatchObject({ status: 'ok', stdout: '[0 1 2]\n' });
});

test('the page prewarms its set; a worker is chosen by its set, at most two with pandas', async ({ page }) => {
  await connect(page, ['numpy']);
  expect(await ping(page, ['numpy'])).toMatchObject({ ok: true });
  expect(await sets(page)).toEqual({ spare: ['numpy'], lesson: null, kept: null });
  let max = 0;
  const poll = setInterval(() => void workers(page).then((n) => (max = Math.max(max, n))).catch(() => {}), 50);
  try {
    // A missing package is named, once per run; the prewarmed worker (a superset) serves it.
    const undeclared = await run(page, { session: 'lesson', code: 'import pandas as pd', packages: [] });
    expect(undeclared.status).toBe('error');
    expect(undeclared.stderr).toMatch(/ModuleNotFoundError[\s\S]*\nThis exercise does not provide pandas\.\n$/);
    expect((await sets(page)).lesson).toEqual(['numpy']);
    max = 0;
    const out = await run(page, { session: 'lesson', code: 'import pandas as pd\nprint(pd.Series([1, 2]).sum())', packages: ['pandas'], budget_ms: 20_000 });
    expect(out).toMatchObject({ status: 'ok', stdout: '3\n', session_new: true });
    expect((await sets(page)).lesson).toEqual(['numpy', 'pandas']);
    // A reset keeps the set.
    await page.evaluate(() => (window as unknown as Browserside).runner.reset('lesson'));
    expect((await run(page, { session: 'lesson', code: 'import pandas\nprint("yes")', packages: ['pandas'] })).stdout).toBe('yes\n');
  } finally {
    clearInterval(poll);
  }
  expect(max).toBeLessThanOrEqual(3);
  expect(await workers(page)).toBeLessThanOrEqual(2);
});

test('a cases check streams its cases, and the first timeout ends it', async ({ page }) => {
  await connect(page, ['numpy']);
  await ping(page, ['numpy']);
  const cases = [1, 2, 3, 4].map((n) => ({ n, given_block: `n = ${n}\n` }));
  const code = 'import time\nimport numpy as np\nprint("case", n)\nif n == 3:\n    while True:\n        pass\ntime.sleep(0.7)\nprint(np.arange(n).sum())\n';
  // Two good cases take 1.4 s together: the budget is each case's own.
  const { result, seen } = await batch(page, { session: fresh(), code, check: { kind: 'cases' }, cases, packages: ['numpy'], budget_ms: 1200 });
  expect(seen.map((c) => [c.index, c.status, c.observation])).toEqual([
    [0, 'ok', { stdout: 'case 1\n0\n', observed: false }],
    [1, 'ok', { stdout: 'case 2\n1\n', observed: false }],
  ]);
  expect(seen[1]!.at - seen[0]!.at).toBeGreaterThan(500);
  for (const c of seen) expect(c.run_ms).toBeGreaterThan(600);
  expect(result).toMatchObject({ status: 'timeout', ran: 2, interrupts: 'sab', stdout: 'case 3\n' });
  expect(result.stderr).toContain('time limit');
  // The worker is replaced; a full batch then runs to its end.
  expect((await sets(page)).kept).toBeNull();
  const good = await batch(page, { session: fresh(), code: 'print(n)', check: { kind: 'cases' }, cases, packages: ['numpy'] });
  expect(good.result).toMatchObject({ status: 'ok', ran: 4, stdout: '' });
  expect(good.seen.map((c) => c.stdout)).toEqual(['1\n', '2\n', '3\n', '4\n']);
  expect((await sets(page)).kept).toEqual(['numpy']);
});

test('Stop ends a cases check, and so does a program that ignores the interrupt', async ({ page }) => {
  await connect(page, ['numpy']);
  await ping(page, ['numpy']);
  const cases = [1, 2, 3].map((n) => ({ n, given_block: `n = ${n}\n` }));
  const loop = 'if n == 2:\n    while True:\n        pass\nprint(n)';
  const stopped = await batch(page, { session: fresh(), code: loop, check: { kind: 'cases' }, cases, packages: ['numpy'], budget_ms: 20_000 }, 0);
  expect(stopped.seen.map((c) => c.index)).toEqual([0]);
  expect(stopped.result).toMatchObject({ status: 'interrupted', ran: 1, interrupts: 'sab' });
  expect((await sets(page)).kept).toBeNull();
  const stubborn = 'while n == 2:\n    try:\n        while True:\n            pass\n    except KeyboardInterrupt:\n        pass\nprint(n)';
  const killed = await batch(page, { session: fresh(), code: stubborn, check: { kind: 'cases' }, cases, packages: ['numpy'], budget_ms: 1000 });
  expect(killed.seen.map((c) => c.index)).toEqual([0]);
  expect(killed.result).toMatchObject({ status: 'timeout', ran: 1, interrupts: 'restart' });
  // A swallowed interrupt that then finishes does not count either.
  const swallowed = 'if n == 2:\n    try:\n        while True:\n            pass\n    except KeyboardInterrupt:\n        pass\nprint(n)';
  const late = await batch(page, { session: fresh(), code: swallowed, check: { kind: 'cases' }, cases, packages: ['numpy'], budget_ms: 1000 });
  expect(late.seen.map((c) => c.index)).toEqual([0]);
  expect(late.result).toMatchObject({ status: 'timeout', ran: 1 });
});

test('warm latencies (design 019 D11): ten cases, and a second practice Run', async ({ page }) => {
  test.setTimeout(240_000);
  const lines: string[] = [];
  const cases = Array.from({ length: 10 }, (_, i) => ({ n: i + 1, given_block: `n = ${i + 1}\n` }));
  const work: [string, PackageName[], string, number][] = [
    ['numpy', ['numpy'], 'import numpy as np\nX = np.random.rand(200, 5)\nprint((X.T @ X).trace() * n)', 5000],
    [
      'all five',
      ALL,
      'import numpy as np, pandas as pd, matplotlib.pyplot as plt\nfrom scipy import stats\nfrom sklearn.linear_model import LogisticRegression\nX = np.random.rand(200, 5)\ny = (X[:, 0] > 0.5).astype(int)\nm = LogisticRegression().fit(X, y)\ndf = pd.DataFrame(X).assign(y=y)\nplt.plot(X[:, 0])\nprint(m.score(X, y), df.groupby("y").mean().shape, stats.norm.cdf(0), n)',
      10_000,
    ],
  ];
  for (const [name, packages, code, target] of work) {
    await connect(page, packages);
    const boot = await ping(page, packages);
    expect(boot).toMatchObject({ ok: true });
    const first = await batch(page, { session: fresh(), code, check: { kind: 'cases' }, cases, packages, budget_ms: 20_000 });
    const second = await batch(page, { session: fresh(), code, check: { kind: 'cases' }, cases, packages, budget_ms: 20_000 });
    for (const { result } of [first, second]) expect(result).toMatchObject({ status: 'ok', ran: 10 });
    const timed = async () => {
      const start = Date.now();
      const out = await run(page, { session: fresh(), code: `n = 1\n${code}`, check: output, packages, budget_ms: 20_000 });
      expect(out.status, out.stderr).toBe('ok');
      return Date.now() - start;
    };
    const runs = [await timed(), await timed()];
    lines.push(`${name}: boot ${Math.round(boot.ms)} ms; ten cases ${Math.round(first.ms)} ms, again ${Math.round(second.ms)} ms; practice Run ${runs[0]} ms, second ${runs[1]} ms`);
    expect(first.ms).toBeLessThan(target);
    expect(second.ms).toBeLessThan(target);
    expect(runs[1]).toBeLessThan(2000);
  }
  for (const text of lines) {
    test.info().annotations.push({ type: 'latency', description: text });
    console.log(`packages, ${text}`);
  }
});
