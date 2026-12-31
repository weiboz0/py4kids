/**
 * An aio item with test cases on its practice page (plan aio-006 Phase D; design 019 D3, D5, D9, D11),
 * in the browser with the real runner: right, partly right and wrong programs, a ban, a reassigned
 * input, what is not set or not reached, the checklist and the required answers that decide
 * "passed", other input sets, Stop, the time limit, and the page itself (axe, keyboard, phone width).
 *
 * The items are the pilot's, found by label in the exported bundles; a build without test cases for
 * them skips. A build of the pilot items alone: copy test/fixtures/aio-cases/aio-ml to content/.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator, type Page } from '@playwright/test';
import { join } from 'node:path';
import { allItems, type Found } from './helpers/content';
import { watchCsp } from './helpers/csp';
import { check, open, section, setCode } from './helpers/practice';

const cased = allItems({ aio: true }).filter((f) => f.item.program !== undefined);
const LABELS = ['F1-p01', 'F1-p03', 'F1-p13', 'C1-p10', 'C4-p16'];
const found = (label: string): Found => cased.find((f) => f.item.label === label)!;
const total = (label: string) => found(label).item.cases!.length;

test.skip(!LABELS.every((l) => cased.some((f) => f.item.label === l)), 'the pilot items have no test cases in this build');
test.describe.configure({ timeout: 240_000 });

/** Answers of our own, not the solutions'. */
const RIGHT = {
  'F1-p01': `hours = np.arange(24)
markers = np.linspace(0, 23, 5)
blank = np.zeros((7, 24))
tuesday = temps[1, :]
noon = temps[:, 12]
weekend_mornings = temps[5:7, 6:12]
warm_mask = ~(temps < 18)
warm_values = temps[warm_mask]
warm_count = int(np.count_nonzero(warm_mask))
mwf = temps[::2][:3]
picked = np.array([temps[0, 8], temps[3, 20]])
print("done")
`,
  'F1-p03': `gaps = np.abs(np.subtract.outer(a, b))
same_a = np.array_equal(gaps, gaps_loop)
costs = 5.0 + 2.0 * np.maximum(weights - 2.0, 0)
same_b = np.array_equal(costs, costs_loop)
close_count = np.count_nonzero(gaps < 2)
cheap_fraction = np.mean(costs <= 6)
`,
  'C1-p10': `def confusion_counts(y, p):
    both, y1, p1 = int(np.sum(y * p)), int(np.sum(y)), int(np.sum(p))
    return both, p1 - both, y1 - both, len(y) - y1 - p1 + both


def precision_recall_f1(y, p):
    tp, fp, fn, tn = confusion_counts(y, p)
    return tp / (tp + fp), tp / (tp + fn), 2 * tp / (2 * tp + fp + fn)
`,
  'C4-p16': `q = Xs[7]
X_rest, y_rest = Xs[rest], ys[rest]
nn5_raw_labels = y_rest[np.argsort(np.sum((X_rest - q) ** 2, axis=1))[:5]]
vote_raw = pd.Series(nn5_raw_labels).mode()[0]
col_stds = np.std(X_rest, axis=0)
nn5_scaled_labels = y_rest[np.argsort(np.sum(((X_rest - q) / col_stds) ** 2, axis=1))[:5]]
vote_scaled = pd.Series(nn5_scaled_labels).mode()[0]
`,
};

const rows = (item: Locator) => item.locator('.program-cases [data-case]');
const row = (item: Locator, n: number) => item.locator(`.program-cases [data-case="${n}"]`);
const answer = (item: Locator, name: string) => item.locator('.answers > li', { hasText: name });
const verdict = (item: Locator) => item.locator('[data-result] .verdict').first();
const boxes = (item: Locator) => item.locator('[data-also-check] input[type="checkbox"]');
const completion = (item: Locator) => item.locator('[data-completion-status]');
const jump = (page: Page, label: string) => page.locator(`a[data-jump="${found(label).anchor}"] [data-jump-status]`);
/** The item's recorded events on this device. */
const events = (page: Page, label: string) =>
  page.evaluate(async (key) => {
    const names = (await indexedDB.databases()).map((d) => d.name!).filter((n) => n.includes('py4kids'));
    const db = await new Promise<IDBDatabase>((resolve, reject) => {
      const open = indexedDB.open(names[0]!);
      open.onsuccess = () => resolve(open.result);
      open.onerror = () => reject(open.error);
    });
    const all = await new Promise<{ item_key: string; kind: string; result: string; detail: { cases?: unknown[] } }[]>((resolve, reject) => {
      const get = db.transaction('events').objectStore('events').getAll();
      get.onsuccess = () => resolve(get.result);
      get.onerror = () => reject(get.error);
    });
    db.close();
    return all.filter((e) => e.item_key === key).map((e) => ({ kind: e.kind, result: e.result, cases: e.detail.cases?.length ?? 0 }));
  }, found(label).item.key);

test('Set B: the bans before any Check, then every case, the required answers and the checklist decide "passed"', async ({ page, context }) => {
  const csp = await watchCsp(context);
  const asked: string[] = [];
  page.on('request', (r) => asked.push(r.url()));
  const f = found('F1-p03');
  const item = await open(page, f);
  await expect(item.locator('[data-bans]')).toContainText('may not use');
  await expect(item.locator('[data-given-block]')).toHaveText(f.item.program!.given.trimEnd(), { useInnerText: false });
  await expect(completion(item)).toHaveText(/^To pass: get every case right and tick all \d+ lines above\.$/);
  await setCode(page, item, RIGHT['F1-p03']);
  expect(await check(item)).toBe(`${total('F1-p03')}/${total('F1-p03')} cases passed (100%).`);
  await expect(rows(item)).toHaveCount(total('F1-p03'));
  await expect(item.locator('.program-cases [data-case].case-pass')).toHaveCount(total('F1-p03'));
  await expect(answer(item, 'gaps')).toContainText('gaps: right on all');
  await expect(item.locator('.ticks-count')).toContainText('Passing also needs the ticks');
  await expect(item.locator('details[data-given]')).not.toHaveAttribute('open', '');
  await expect(completion(item)).toHaveText(/^To pass: tick all \d+ lines above\.$/);
  await expect(jump(page, 'F1-p03')).toContainText('100% of the test cases passed, but not finished');
  const count = await boxes(item).count();
  for (let i = 0; i < count; i++) await boxes(item).nth(i).check();
  await expect(completion(item)).toHaveText('Passed.');
  await expect(jump(page, 'F1-p03')).toContainText('✓');
  await expect(item.locator('.ticks-count')).toBeHidden();
  // Unticking undoes it, and a reload remembers.
  await boxes(item).first().uncheck();
  await expect(completion(item)).toContainText('To pass: tick all');
  await expect(item.locator('.ticks-count')).toBeVisible();
  await expect(jump(page, 'F1-p03')).toContainText('not finished');
  await boxes(item).first().check();
  await expect(completion(item)).toHaveText('Passed.');
  await page.reload();
  await expect(completion(section(page, f))).toHaveText('Passed.');
  await expect(boxes(section(page, f)).first()).toBeChecked();
  // Set B's solution is not shown, or asked for.
  await expect(item.locator('[data-answer-slot]')).toHaveCount(0);
  expect(asked.filter((url) => url.includes('/practice/answer/'))).toEqual([]);
  expect([csp.violations, csp.console]).toEqual([[], []]);

  // A new revision (a changed rounding, ban or checklist): nothing of it counts, and the ticks are gone.
  const revision = await section(page, f).getAttribute('data-revision');
  await page.route(`**${f.page}`, async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, body: (await response.text()).replaceAll(revision!, `sha256:${'0'.repeat(64)}`) });
  });
  await page.reload();
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  await expect(completion(section(page, f))).toContainText('To pass: get every case right and tick');
  await expect(boxes(section(page, f)).first()).not.toBeChecked();
  await expect(jump(page, 'F1-p03')).toContainText('passed an earlier version');
});

test('every box ticked with a required answer missing is not passed', async ({ page }) => {
  const item = await open(page, found('F1-p03'));
  test.skip(found('F1-p03').item.program!.presence === undefined, 'no required answers');
  await setCode(page, item, RIGHT['F1-p03'].replace(/^cheap_fraction.*\n/m, 'cheap_fraction = ...\n'));
  for (const box of await boxes(item).all()) await box.check();
  expect(await check(item)).toBe(`${total('F1-p03')}/${total('F1-p03')} cases passed (100%). An answer that is needed but not scored is missing.`);
  await expect(item.locator('[data-result] .case-list').last().locator('li', { hasText: 'cheap_fraction' })).toContainText('not set yet');
  await expect(completion(item)).toHaveText('To pass: set the answers that are needed but not scored.');
});

test('a banned tool scores zero; a reassigned input is not scored at all; each says why', async ({ page }) => {
  const item = await open(page, found('F1-p03'));
  await setCode(page, item, `${RIGHT['F1-p03']}for k in a:\n    pass\n`);
  expect(await check(item)).toBe(`0/${total('F1-p03')} cases passed (0%).`);
  await expect(item.locator('[data-result]')).toContainText('does not allow a for loop');
  await expect.poll(() => events(page, 'F1-p03')).toEqual([{ kind: 'exercise', result: 'fail', cases: total('F1-p03') }]);
  await setCode(page, item, `a = np.array([1.0, 2.0, 3.0, 4.0])\n${RIGHT['F1-p03']}`);
  expect(await check(item)).toContain('Nothing was scored');
  await expect(item.locator('[data-result]')).toContainText('sets a again');
  expect(await events(page, 'F1-p03')).toHaveLength(1);
});

test('Set A: not set yet, not reached and a wrong value in words; the solution only after an attempt', async ({ page }) => {
  const f = found('F1-p01');
  const asked: string[] = [];
  page.on('request', (r) => asked.push(r.url()));
  const item = await open(page, f);
  const slot = item.locator('[data-answer-slot]');
  await item.locator('[data-run-item]').click();
  await expect(item.locator('[data-result] .io-output')).toContainText('(7, 24)', { timeout: 90_000 });
  await expect(slot).toBeHidden();
  expect(asked.filter((url) => url.includes('/practice/answer/'))).toEqual([]);
  await setCode(page, item, 'hours = np.arange(24)\nmarkers = np.arange(5)\ntuesday = temps[9]\nnoon = temps[:, 12]\n');
  const text = await check(item);
  expect(text).toMatch(/^1\/\d+ cases passed \(\d+%\)\.$/);
  await expect(row(item, 1)).toContainText('✓');
  await expect(row(item, 2)).toContainText('not the expected value. Yours: shape (5,): [0, 1, 2, 3, 4]');
  const stopped = item.locator('.program-cases .case-group');
  await expect(stopped).toHaveCount(1);
  await expect(stopped).toContainText('IndexError');
  await expect(stopped.locator('+ ul > li', { hasText: 'tuesday' })).toBeVisible();
  await expect(item.locator('[data-result]')).toContainText('Show the error');
  await expect(slot).toBeVisible();
  expect(asked.filter((url) => url.includes('/practice/answer/'))).toHaveLength(1);
  // The starter: nothing is set yet.
  await setCode(page, item, f.item.program!.editor);
  expect(await check(item)).toBe(`0/${total('F1-p01')} cases passed (0%).`);
  await expect(row(item, 1)).toContainText('hours is not set yet');
});

test('Try other values steps over the sets; Run and "Check these values" on one record nothing', async ({ page }) => {
  const f = found('F1-p03');
  const item = await open(page, f);
  const given = item.locator('[data-given-block]');
  const printed = await given.textContent();
  const sets = Math.max(...f.item.program!.sets.map((s) => s.set));
  await setCode(page, item, RIGHT['F1-p03']);
  await expect(item.locator('[data-variant-values]')).toHaveText("Values: the problem's own (set 1)");
  await expect(item.locator('[data-variant-feedback]')).toBeHidden();
  await item.locator('[data-variant-next]').click();
  await expect(item.locator('[data-variant-values]')).toHaveText(`Values: set 2 of ${sets}`);
  await expect(given).toContainText(f.item.program!.sets.find((s) => s.set === 2)!.replace![0]!.source);
  await expect(given).toBeVisible();
  await expect(given.locator('mark')).toHaveCount(3);
  await expect(item.locator('[data-given-words]')).toContainText('Changed, and marked: a, b and weights');
  await item.getByRole('button', { name: 'Run on set 2' }).click();
  await expect(item.locator('[data-result]')).toContainText('Your answers on these values:', { timeout: 90_000 });
  await expect(item.locator('[data-result]')).not.toContainText('✓');
  await item.locator('[data-variant-check]').click();
  await expect(verdict(item)).toHaveText('Set 2: 2/2 cases passed (100%).', { timeout: 90_000 });
  await expect(rows(item)).toHaveCount(f.item.cases!.filter((c) => c.set === 2).length);
  await expect(item.locator('[data-variant-feedback]')).toHaveText(`Practised with other values: 1 of ${sets - 1} sets right`);
  await setCode(page, item, 'gaps = a[:, None] - b\n');
  await item.locator('[data-variant-check]').click();
  await expect(verdict(item)).toContainText('Set 2: 0/2');
  expect(await events(page, 'F1-p03')).toEqual([]);
  await expect(jump(page, 'F1-p03')).toBeEmpty();
  // A full Check goes back to the problem's own values first.
  await setCode(page, item, RIGHT['F1-p03']);
  expect(await check(item)).toContain('(100%)');
  await expect(item.locator('[data-result]')).toContainText('Your own output with other values (set 2)');
  await expect(item.locator('[data-variant-values]')).toHaveText("Values: the problem's own (set 1)");
  expect(await given.textContent()).toBe(printed);
});

test('a function item: its arguments in a panel of their own, every set in one Check', async ({ page }) => {
  const f = found('C1-p10');
  const item = await open(page, f);
  await setCode(page, item, RIGHT['C1-p10']);
  await item.locator('[data-variant-next]').click();
  await expect(item.locator('[data-variant-panel]')).toBeVisible();
  await expect(item.locator('[data-variant-text]')).toContainText('labels = np.array(');
  expect(await check(item)).toBe(`${total('C1-p10')}/${total('C1-p10')} cases passed (100%).`);
  await expect(item.locator('[data-variant-panel]')).toBeHidden();
  // The right numbers in the wrong type.
  await setCode(page, item, RIGHT['C1-p10'].replace('return both, p1 - both, y1 - both, len(y) - y1 - p1 + both', 'return np.int64(both), p1 - both, y1 - both, len(y) - y1 - p1 + both'));
  expect(await check(item)).not.toContain('100%');
  await expect(item.locator('.answers > .case-fail').first()).toContainText('must be a plain Python int');
});

test('an item with one input set and three cases reaches "passed", and offers no other values', async ({ page }) => {
  const item = await open(page, found('C4-p16'));
  await expect(item.locator('[data-variant-next]')).toHaveCount(0);
  await setCode(page, item, 'q = Xs[7]\nX_rest = Xs[rest]\n');
  expect(await check(item)).toBe('2/3 cases passed (67%).');
  await expect(completion(item)).toContainText('your best so far is 67%');
  await setCode(page, item, RIGHT['C4-p16']);
  expect(await check(item)).toBe('3/3 cases passed (100%).');
  for (const box of await boxes(item).all()) await box.check();
  await expect(completion(item)).toHaveText('Passed.');
});

test('Stop midway keeps what was answered and is never scored; a loop that never ends costs one time limit', async ({ page }) => {
  const f = found('F1-p03');
  const item = await open(page, f);
  // Fast on the first set it is given; it loops on the second.
  const first = f.item.program!.sets[0]!.replace![0]!.source;
  const slow = `${RIGHT['F1-p03'].replace(/for|while/g, '')}\n`;
  await setCode(page, item, slow);
  await check(item);
  const loops = `import itertools\n${slow}if not np.array_equal(a, ${first}):\n    sum(map(int, itertools.repeat(1)))\n`;
  await setCode(page, item, loops);
  await item.locator('[data-check-item]').click();
  await expect(answer(item, 'costs').or(item.locator('.program-cases > li', { hasText: 'costs' }))).toContainText('1 of', { timeout: 90_000 });
  await item.locator('[data-stop]').click();
  await expect(item.locator('[data-result]')).toContainText('A stopped Check does not count toward your score.', { timeout: 30_000 });
  await expect(answer(item, 'costs')).toContainText('not run');
  await expect(item.locator('[data-check-item]')).toBeEnabled();
  await expect(completion(item)).toContainText('tick all');

  const started = Date.now();
  expect(await check(item)).toMatch(/^2\/\d+ cases passed/);
  expect(Date.now() - started).toBeLessThan(60_000);
  await expect(answer(item, 'costs')).toContainText('not run');
  await expect(row(item, total('F1-p03'))).toContainText('not run: time limit');
  await expect(item.locator('[data-result]')).toContainText('Look for a loop that never ends');
});

for (const scheme of ['light', 'dark'] as const) {
  test.describe(scheme, () => {
    test.use({ colorScheme: scheme });
    test(`${scheme}: axe finds nothing, with a partly right Check and a set's values shown; the keyboard is enough`, async ({ page }) => {
      const item = await open(page, found('F1-p03'));
      const axe = async () => expect((await new AxeBuilder({ page }).analyze()).violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' ')}`)).toEqual([]);
      await setCode(page, item, 'gaps = np.abs(np.subtract.outer(a, b))\ncosts = weights\nsame_a = 1\n');
      await page.keyboard.press('Escape');
      await item.locator('[data-check-item]').focus();
      await page.keyboard.press('Enter');
      await expect(verdict(item)).toContainText('(50%)', { timeout: 90_000 });
      await expect(item.locator('[data-check-item]')).toBeFocused();
      await axe();
      await shot(page, item, `check-${scheme}`);
      await page.keyboard.press('Tab');
      await expect(item.locator('[data-variant-next]')).toBeFocused();
      await page.keyboard.press('Enter');
      await expect(item.locator('[data-variant-check]')).toBeVisible();
      await expect(item.locator('[data-variant-next]')).toBeFocused();
      await axe();
      await shot(page, item, `values-${scheme}`);
    });
  });
}

test.describe('phone', () => {
  test.use({ viewport: { width: 375, height: 740 } });
  test('at phone width nothing is wider than the screen', async ({ page }) => {
    const item = await open(page, found('F1-p01'));
    await shot(page, item, 'start-phone');
    await setCode(page, item, 'hours = np.arange(24)\nmarkers = np.arange(5)\ntuesday = temps[9]\n');
    await check(item);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
    await shot(page, item, 'check-phone');
  });
});

/* The review pictures: PY4KIDS_SHOTS only. */
for (const [size, viewport] of [['desktop', { width: 1280, height: 900 }], ['phone', { width: 375, height: 740 }]] as const) {
  test.describe(`pictures ${size}`, () => {
    test.skip(!process.env.PY4KIDS_SHOTS, 'pictures only when PY4KIDS_SHOTS names a folder');
    test.use({ viewport });
    test(`${size}: the states of an item`, async ({ page }) => {
      let item = await open(page, found('F1-p01'));
      await item.locator('[data-work]').scrollIntoViewIfNeeded();
      await item.locator('[data-work][data-editor-ready]').waitFor();
      await page.waitForTimeout(500);
      await shot(page, item, `1-untouched-${size}`);
      await setCode(page, item, 'hours = np.arange(24)\nmarkers = np.arange(5)\ntuesday = temps[9]\n');
      await check(item);
      await shot(page, item, `2-partly-causes-${size}`);
      item = await open(page, found('F1-p03'));
      await setCode(page, item, `${RIGHT['F1-p03']}for k in a:\n    pass\n`);
      await check(item);
      await shot(page, item, `3-ban-${size}`);
      await setCode(page, item, 'gaps = np.abs(np.subtract.outer(a, b))\ncosts = weights\n');
      await item.locator('[data-variant-next]').click();
      await item.getByRole('button', { name: 'Run on set 2' }).click();
      await expect(item.locator('[data-result]')).toContainText('Your answers on these values:', { timeout: 90_000 });
      await shot(page, item, `4-other-values-run-${size}`);
      await item.locator('[data-variant-check]').click();
      await expect(verdict(item)).toContainText('Set 2:', { timeout: 90_000 });
      await shot(page, item, `5-other-values-check-${size}`);
      await setCode(page, item, RIGHT['F1-p03']);
      await check(item);
      for (const box of await boxes(item).all()) await box.check();
      await expect(completion(item)).toHaveText('Passed.');
      await shot(page, item, `6-finished-${size}`);
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
    });
  });
}

/** Pictures for review, when PY4KIDS_SHOTS names a folder. */
async function shot(page: Page, item: Locator, name: string): Promise<void> {
  const dir = process.env.PY4KIDS_SHOTS;
  if (dir) await item.screenshot({ path: join(dir, `${name}.png`) });
}
