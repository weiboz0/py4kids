/**
 * The aio books' code on their own pages (plan aio-005 Phases D and E), against the real bundles:
 * lesson blocks with their preludes, folders, sessions and plots; practice items; what the page says
 * while the first Python loads, when its packages cannot, and of code that does not run here.
 * The runner itself is packages.spec.ts's; offline is e2e-pwa/packages.spec.ts's.
 */
import { expect, test } from '@playwright/test';
import type { LessonRun } from '../src/lib/check-model';
import { aioBlock, aioCodeRuns, drawn, fileItem, holderOf, NUMPY, openAndRun, outputOf, partsOf, runBlock, runInItem } from './helpers/aio';
import { RUNNER_URL } from './helpers/env';
import { allItems } from './helpers/content';
import { watchCsp } from './helpers/csp';
import { open, patchCheck, setCode } from './helpers/practice';
import { runnerFrame } from './helpers/runner';
import { stores } from './helpers/site';

test('a numpy block, a scikit-learn fit, a plot and a file-reading item run on their pages, with no CSP violation', async ({ page, context }) => {
  test.setTimeout(240_000);
  const csp = await watchCsp(context);
  await aioCodeRuns(page);
  expect([csp.violations, csp.console]).toEqual([[], []]);
});

test('data files are found from the book root, and by two relative paths from two folders', async ({ page }) => {
  test.setTimeout(240_000);
  // C4 lesson 01 looks upwards for the folder with syllabus.md and curriculum/, or takes AIO_BOOK_ROOT.
  const root = aioBlock('the block that finds the book root', (b) => b.runnable === true && b.code!.includes('AIO_BOOK_ROOT') && b.code!.includes('beans.csv'), '09-C4');
  await expect((await openAndRun(page, root)).locator('.io-output code')).toContainText('n_rows: 90');
  const starts = await runInItem(page, fileItem(), fileItem().item.starter.split('\n\n\n')[0]!);
  await expect(starts.locator('.io-error')).toHaveCount(0);

  // C11: the overview runs in the unit's folder, a lesson in lessons/: the same train.csv.
  const overview = aioBlock("C11's overview", (b, part) => part === 0 && b.runnable === true, '18-C11');
  await expect((await openAndRun(page, overview)).locator('.io-output code')).toContainText('train.csv present');
  const lesson = aioBlock('a C11 lesson that reads it', (b, part) => part === 1 && b.runnable === true && b.code!.includes('read_csv'), '18-C11');
  expect(partsOf('aio-ml', lesson.entry)[0]!.cwd).not.toBe(partsOf('aio-ml', lesson.entry)[1]!.cwd);
  await expect((await runBlock(page, lesson)).locator('.io-output code')).toContainText('shape: (600, 13)');
});

test('each lesson part is a session of its own: part 2, part 4, then part 2 again; and a dependent block straight after Reset', async ({ page }) => {
  test.setTimeout(240_000);
  // F6's parts reuse names (X, S, rng): one namespace would compute with another part's data.
  const last = (part: number) => {
    const blocks = partsOf('aio-ml', '12-F6-svd-spectral')[part]!.blocks.filter((b) => b.type === 'code' && b.runnable && b.prelude.length > 1 && /^[\s\S]+$/.test(b.output ?? ''));
    return { book: 'aio-ml', entry: '12-F6-svd-spectral', part, block: blocks.at(-1)! };
  };
  const [one, three] = [last(1), last(3)];
  await page.goto('/aio-ml/12-F6-svd-spectral/');
  const text = async (b: typeof one) => {
    const out = await runBlock(page, b);
    await expect(out.locator('.io-error')).toHaveCount(0);
    return (await out.locator('.io-output code').innerText()).trim();
  };
  const first = await text(one);
  // Its earlier blocks were replayed first, silently.
  await expect(outputOf(holderOf(page, one)).locator('.run-note').first()).toHaveText('First, the earlier code this example needs was run for you.');
  await expect(outputOf(holderOf(page, one)).locator('canvas')).toHaveCount((one.block.images ?? []).length);
  const other = await text(three);
  expect(other).not.toBe(first);
  // Back in the first part: its own state is still there (nothing is replayed), and gives the same.
  expect(await text(one)).toBe(first);
  await expect(outputOf(holderOf(page, one)).locator('.run-note', { hasText: 'was run for you' })).toHaveCount(0);

  await holderOf(page, three).locator('[data-lesson-reset]').click();
  await expect(outputOf(holderOf(page, three)).locator('.run-note')).toHaveText('Reset: Python starts fresh for this lesson.', { timeout: 90_000 });
  // Reset cleared every part.
  await expect(outputOf(holderOf(page, one))).toBeEmpty();
  expect(await text(three)).toBe(other);
  await expect(outputOf(holderOf(page, three)).locator('.run-note').first()).toHaveText('First, the earlier code this example needs was run for you.');
});

test('a two-figure plot is drawn on labelled canvases; the note on plots beyond the limit and a warning are not called errors', async ({ page }) => {
  test.setTimeout(180_000);
  const plotting = allItems({ aio: true }).find((f) => f.item.runnable && f.item.packages!.includes('matplotlib'))!;
  const two = await runInItem(page, plotting, 'import matplotlib.pyplot as plt\nplt.plot([1, 2])\nplt.figure()\nplt.bar([1, 2], [3, 1])\nplt.show()\n');
  await expect(two.locator('canvas[role="img"]')).toHaveCount(2);
  await expect(two.getByRole('img', { name: 'Plot 1 of 2 from your code' })).toBeVisible();
  await expect(two.getByRole('img', { name: 'Plot 2 of 2 from your code' })).toBeVisible();
  for (const i of [0, 1]) await expect.poll(() => drawn(two.locator('canvas').nth(i))).toBe(true);
  // Plots are output: the page does not say that nothing was printed.
  await expect(two.locator('.run-note')).toHaveCount(0);

  const many = await runInItem(page, plotting, 'import warnings\nimport matplotlib.pyplot as plt\nwarnings.warn("careful")\nfor i in range(8):\n    plt.figure(figsize=(1, 1))\n');
  await expect(many.locator('canvas')).toHaveCount(6);
  await expect(many.locator('.run-note')).toHaveText('2 plots are not shown (a run shows at most 6 plots, 4 MB in all).');
  await expect(many.locator('.io-label', { hasText: 'Error' })).toHaveCount(0);
  await expect(many.locator('.io-warning .io-label')).toHaveText('Warnings');
  await expect(many.locator('.io-warning code')).toContainText('careful');
  const broken = await runInItem(page, plotting, '1 / 0\n');
  await expect(broken.locator('.io-error .io-label')).toHaveText('Error');
});

test('what the page says while the first Python loads: words, a bar and the seconds; Stop does not wait for it', async ({ page, context }) => {
  test.setTimeout(180_000);
  // The packages are held back until the page has been read.
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await context.route(`${RUNNER_URL}/pyodide-packages/**`, async (route) => {
    if (route.request().url().endsWith('.whl') && !/\/(cycler|six)-/.test(route.request().url())) await held;
    await route.continue();
  });
  const item = await open(page, fileItem());
  await setCode(page, item, 'print("ran")\n');
  await item.locator('[data-run-item]').click();
  const result = item.locator('[data-result]');
  await expect(result.locator('[data-loading-text]')).toHaveText(/^Loading [a-z, -]*numpy[a-z, -]* and [a-z-]+ \(first time only\)…$/);
  await expect(result.locator('progress.loading-bar')).toBeVisible();
  const seconds = async () => Number(/(\d+) s$/.exec((await result.locator('.loading-clock').textContent()) ?? '')?.[1]);
  const before = await seconds();
  await expect.poll(seconds, { timeout: 10_000 }).toBeGreaterThan(before + 1);
  // The runner page was told the set in its URL.
  expect(new URL(runnerFrame(page).url()).searchParams.get('packages')!.split(',')).toContain('numpy');

  const stop = Date.now();
  await item.locator('[data-stop]').click();
  await expect(result).toHaveText('Stopped. Python is still loading in the background, so the next Run starts sooner.');
  expect(Date.now() - stop).toBeLessThan(2000);
  release();
  await item.locator('[data-run-item]').click();
  await expect(result.locator('.io-output code')).toHaveText('ran', { timeout: 90_000 });
});

test('packages that cannot be loaded: the page says so at once, and what to do; the next Run tries again', async ({ page, context }) => {
  test.setTimeout(180_000);
  const refuse = (route: import('@playwright/test').Route) => route.fulfill({ status: 404, body: '' });
  await context.route(`${RUNNER_URL}/pyodide-packages/**`, refuse);
  const block = aioBlock('a numpy block', (b) => b.runnable === true && b.packages!.length > 0, '01-F1');
  await page.goto(`/${block.book}/${block.entry}/`);
  const out = await runBlock(page, block, 30_000);
  await expect(out.locator('.runner-unavailable')).toContainText("The Python packages for this book aren't on this device. Connect once, or download the book again.");
  await context.unroute(`${RUNNER_URL}/pyodide-packages/**`, refuse);
  await runBlock(page, block);
  await expect(out.locator('.runner-unavailable, .io-error')).toHaveCount(0);
});

test('every run says its packages, even none; an undeclared one is named; code for torch says why it is read-only', async ({ page }) => {
  test.setTimeout(180_000);
  const none = allItems({ aio: true }).find((f) => f.item.runnable && f.item.packages!.length === 0)!;
  const result = await runInItem(page, none, 'import torch_not_here\n');
  await expect(result.locator('.io-error code')).toContainText('ModuleNotFoundError');
  await expect(result.locator('.io-error code')).not.toContainText('does not provide');
  // A page whose worker lacks a package the code asks for.
  const numpy = allItems({ aio: true }).find((f) => f.entry.startsWith('14-F7') && f.item.runnable && f.item.packages!.join() === 'numpy')!;
  const undeclared = await runInItem(page, numpy, 'import pandas\n');
  await expect(undeclared.locator('.io-error code')).toContainText('This exercise does not provide pandas.');

  const torch = aioBlock('a torch block', (b) => b.needs?.join() === 'torch', '', 'aio-dl');
  await page.goto(`/aio-dl/${torch.entry}/`);
  const line = "This code needs PyTorch, which a browser can't run. Run it in Jupyter.";
  // Said under the block when others on the page run, else once for the page.
  const mixed = partsOf('aio-dl', torch.entry).some((p) => p.blocks.some((b) => b.runnable));
  await expect(mixed ? holderOf(page, torch).locator('[data-read-only]') : page.locator('[data-read-only]')).toHaveText(line);
  await expect(holderOf(page, torch).locator('[data-lesson-run]')).toHaveCount(0);
  const run = await page.request.get('/aio-ml/01-F1-scientific-python/run.json');
  const lesson = (await run.json()) as LessonRun;
  for (const block of Object.values(lesson.blocks)) expect(block.packages).toBeDefined();
});

test('an earlier block that never ends: the page says so and runs nothing on its half; the next Run tries it again', async ({ page }) => {
  test.setTimeout(180_000);
  const block = NUMPY();
  const first = block.block.prelude[0]!;
  // One of the blocks replayed before this one is made to hang.
  const spoil = async (route: import('@playwright/test').Route) => {
    const response = await route.fetch();
    const lesson = (await response.json()) as LessonRun;
    await route.fulfill({ response, json: { ...lesson, budget_ms: 1500, blocks: { ...lesson.blocks, [first]: { ...lesson.blocks[first]!, code: 'while True: pass' } } } });
  };
  await page.route('**/run.json', spoil);
  await page.goto(`/${block.book}/${block.entry}/`);
  for (let times = 0; times < 2; times++) await expect(await runBlock(page, block)).toContainText('An earlier example this one needs ran out of time');
  await page.unroute('**/run.json', spoil);
  await openAndRun(page, block);
});

test('scratch work from before an exercise could run is shown beside its editor, until an attempt of their own or its button removes it', async ({ page }) => {
  test.setTimeout(180_000);
  const found = fileItem();
  const mine = 'rows = 90  # my own notes';
  const reload = async () => {
    await page.reload();
    await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  };
  const keep = () => page.evaluate(([key, text]) => localStorage.setItem(`py4kids-scratch:${key}`, text!), [found.item.key, mine]);
  const item = await open(page, found);
  const earlier = item.locator('[data-earlier-scratch]');
  await expect(earlier).toHaveCount(0);
  await keep();
  await reload();
  await expect(earlier).toContainText('Your earlier scratch work');
  await expect(earlier.locator('code')).toHaveText(mine);
  // The program itself is the starter still, and running it changes nothing.
  await item.locator('[data-work][data-editor-ready]').waitFor();
  await expect(item.locator('.cm-content')).not.toContainText('my own notes');
  await item.locator('[data-run-item]').click();
  await expect(item.locator('[data-run-item]')).toBeEnabled({ timeout: 90_000 });
  await reload();
  await expect(earlier).toHaveCount(1);

  await earlier.getByRole('button', { name: 'Delete this scratch work' }).click();
  await expect(earlier).toHaveCount(0);
  await reload();
  await expect(earlier).toHaveCount(0);
  await keep();
  await runInItem(page, found, 'print(1)\n');
  await reload();
  await expect(earlier).toHaveCount(0);
});

test('Stop, pressed while the data files are on their way, stops the run', async ({ page }) => {
  test.setTimeout(180_000);
  const found = fileItem();
  // Python first, so that only the files are waited for.
  await runInItem(page, found, 'print(1)\n');
  await page.reload();
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  let asked = false;
  await page.route('**/beans.csv*', async (route) => {
    asked = true;
    await held;
    await route.continue();
  });
  const item = await open(page, found);
  await setCode(page, item, 'print("ran")\n');
  await item.locator('[data-run-item]').click();
  await expect.poll(() => asked, { timeout: 90_000 }).toBe(true);
  await item.locator('[data-stop]').click();
  release();
  await expect(item.locator('[data-result]')).toHaveText('Stopped.');
  await expect(item.locator('[data-run-item]')).toBeEnabled();
});

test('a check file of a later release, of a kind this page does not know: Run still works, with its packages and files', async ({ page }) => {
  test.setTimeout(180_000);
  await patchCheck(page, fileItem(), (check) => ({ ...check, kind: 'program-cases', cases: [] }) as unknown as typeof check);
  const result = await runInItem(page, fileItem(), 'import pandas as pd\nprint(len(pd.read_csv("data/beans.csv")))\n');
  await expect(result.locator('.io-output code')).toHaveText('90');
});

test('Check on such a file asks for a reload and records nothing, for a program and for a typed answer', async ({ page }) => {
  test.setTimeout(240_000);
  const newer = "This problem has been updated. To check it, accept the site's update, or close every tab of this site and open it again.";
  const recorded = ({ events, attempts }: Awaited<ReturnType<typeof stores>>) => ({ events: events ?? [], attempts: attempts ?? [] });
  const program = allItems().find((f) => f.item.check.kind === 'asserts' && f.item.cases === undefined)!;
  await patchCheck(page, program, (check) => ({ ...check, kind: 'program-cases', cases: [] }) as unknown as typeof check);
  const item = await open(page, program);
  const before = await stores(page);
  await setCode(page, item, 'pass\n');
  await item.locator('[data-check-item]').click();
  await expect(item.locator('[data-result]')).toHaveText(newer, { timeout: 90_000 });
  expect(recorded(await stores(page))).toEqual(recorded(before));

  const typed = allItems().find((f) => f.item.check.kind === 'answer')!;
  await patchCheck(page, typed, (check) => ({ ...check, kind: 'later' }) as unknown as typeof check);
  const short = await open(page, typed);
  const earlier = await stores(page);
  await short.locator('textarea[data-answer]').fill('1');
  await short.locator('[data-answer-form] button[type=submit]').first().click();
  await expect(short.locator('[data-result]')).toHaveText(newer);
  expect(recorded(await stores(page))).toEqual(recorded(earlier));
});
