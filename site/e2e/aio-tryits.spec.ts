/**
 * The aio books' in-class Try-its in the browser with the real runner (plan aio-007 Phase F; design 015 D4, D5,
 * D7, D8; design 019 D8): a program and a short answer solved in the reading view, what moves then (the strip,
 * the contents), a page whose lesson code does not run and whose Try-it does, the map, the practice page, the
 * slides, the page without JavaScript, axe, and phone width. Offline: e2e-pwa/offline.spec.ts.
 *
 * A build without the pilot's Try-its skips.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator, type Page } from '@playwright/test';
import { join } from 'node:path';
import { aioTryits, answer, giveAnswer, openTryit, program, readingPage, tryitId } from './helpers/aio-tryits';
import { allItems, type Found } from './helpers/content';
import { check, setCode } from './helpers/practice';
import { stores } from './helpers/site';

const all = aioTryits();
const named = (id: string): Found => all.find((f) => tryitId(f) === id)!;
/** A numpy program with bans, a plain-Python one in a lesson whose code does not run, a tuple, and a plot. */
const IDS = ['f1-try-broadcasting', 'c7-try-python-inheritance', 'c7-try-torch-tensors', 'f1-try-matplotlib-basics'] as const;
const [NUMPY, PLAIN, TUPLE, PLOT] = IDS;
const total = (id: string) => named(id).item.cases!.length;
const full = (id: string) => `${total(id)}/${total(id)} cases passed (100%).`;

test.skip(!IDS.every((id) => all.some((f) => tryitId(f) === id)), "the pilot's Try-its are not in this build");
test.describe.configure({ timeout: 240_000 });

const moved = (page: Page, f: Found) => page.locator(`[data-concept-strip] [data-strip-concept="${f.item.concepts[0]}"]`);
const best = (page: Page, f: Found) => page.locator(`a[data-toc-tryit="${f.item.key}"] [data-toc-score]`);
const eventsOf = async (page: Page, f: Found) => ((await stores(page)).events ?? []).filter((e) => e.item_key === f.item.key);
const overflow = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

/** Pictures for review, when PY4KIDS_SHOTS names a folder. */
async function shot(item: Locator, name: string): Promise<void> {
  const dir = process.env.PY4KIDS_SHOTS;
  if (dir) await item.locator('xpath=..').screenshot({ path: join(dir, `aio-tryit-${name}.png`) });
}

test('a program: its data in view, partly right, then right; the strip and the contents move, and no solution is asked for', async ({ page }) => {
  const asked: string[] = [];
  page.on('request', (r) => asked.push(r.url()));
  const f = named(NUMPY);
  const item = await openTryit(page, f);
  const panel = item.locator('xpath=..');
  await expect(panel.locator('> .panel-label')).toHaveText('Try it');
  // In a card of its lesson: its concept's own, or a later one of the same section (`teaching-check` places it).
  expect(await panel.evaluate((el) => el.closest('section.concept-card') !== null)).toBe(true);
  await expect(item.locator('h3')).toHaveText(f.item.label);
  await expect(item.locator('[data-given-block]')).toBeVisible();
  await expect(item.locator('[data-given-block]')).toHaveText(f.item.program!.given.trimEnd(), { useInnerText: false });
  await expect(item.locator('[data-given-words]')).toHaveText('Given code; it runs before yours');
  await expect(item.locator('[data-bans]')).toContainText('may not use');
  await expect(item.locator('input[type="checkbox"], [data-completion-status], [data-answer-slot]')).toHaveCount(0);
  await expect(moved(page, f)).not.toHaveAttribute('data-state', 'percent');
  await shot(item, 'start');

  // The first array alone: half of the cases.
  const right = program(f);
  await setCode(page, item, `${right}\nfair_times = clock_fixed\n`);
  expect(await check(item)).toBe(`${total(NUMPY) / 2}/${total(NUMPY)} cases passed (50%).`);
  await expect(item.locator('.answers > li', { hasText: 'clock_fixed' })).toContainText('right on all');
  await expect(item.locator('.answers > li', { hasText: 'fair_times' }).first()).toContainText('wrong on');
  await expect(best(page, f)).toHaveText('best 50%');
  await shot(item, 'half');

  await setCode(page, item, right);
  expect(await check(item)).toBe(full(NUMPY));
  await expect(item.locator('.ticks-count')).toHaveCount(0);
  await expect(moved(page, f)).toHaveAttribute('data-state', 'percent');
  await expect(best(page, f)).toHaveText('best 100%');
  await expect(page.locator('[data-unit-status]')).not.toContainText(/done/i); // a Try-it alone finishes no unit
  expect((await eventsOf(page, f)).map((e) => `${e.kind} ${e.result}`).sort()).toEqual(['exercise partial', 'exercise pass']);
  await expect(item).not.toContainText(/solution/i);
  expect(asked.filter((url) => /\/practice\/answer\/|solution/.test(url))).toEqual([]);
  await shot(item, 'right');

  await page.reload();
  await expect(best(page, f)).toHaveText('best 100%');
  await expect(moved(page, f)).toHaveAttribute('data-state', 'percent');
});

test('other values: the changed lines are marked, and the example comes back with its data still open', async ({ page }) => {
  const item = await openTryit(page, named(NUMPY));
  const given = item.locator('[data-given-block]');
  const printed = await given.textContent();
  await item.locator('[data-work]').scrollIntoViewIfNeeded();
  await item.locator('[data-variant-next]').click();
  await expect(given.locator('mark').first()).toBeVisible();
  await item.locator('[data-variant-back]').click();
  await expect(given).toBeVisible();
  await expect(item.locator('[data-given-words]')).toHaveText('Given code; it runs before yours');
  expect(await given.textContent()).toBe(printed);
});

test('a short answer: the form beside the field, wrong, then right with or without its spaces, and no Python', async ({ page }) => {
  const f = named(TUPLE);
  const item = await openTryit(page, f);
  const field = item.locator('textarea[data-answer]');
  const hint = item.locator('.format-hint');
  await expect(hint).toHaveText(`Answer format: ${(f.item.check as { answer_format: { hint: string } }).answer_format.hint}`);
  expect((await field.getAttribute('aria-describedby'))!.split(' ')).toContain(await hint.getAttribute('id'));
  await expect(item.locator('[data-run-item], [data-check-item], [data-scratch]')).toHaveCount(0);
  await shot(item, 'answer');
  const right = answer(f);
  expect(right).toMatch(/^\(.*, .*\)$/);
  expect(await giveAnswer(item, right.replace(/\d+/, (n) => `${n}1`))).toBe('Not yet: that is not the expected answer.');
  await expect(best(page, f)).toHaveText('best 0%');
  for (const typed of [right, right.replaceAll(' ', ''), `  ${right.replace(', ', ',  ')} `]) expect(await giveAnswer(item, typed), typed).toBe('Correct.');
  await expect(best(page, f)).toHaveText('best 100%');
  await expect(moved(page, f)).toHaveAttribute('data-state', 'percent');
  await expect(page.locator('iframe')).toHaveCount(0);
});

test('a lesson whose code needs PyTorch: a plain program still runs, and the page does not say otherwise', async ({ page }) => {
  const f = named(PLAIN);
  const item = await openTryit(page, f);
  await expect(page.locator('.read-only-note[data-read-only]:not(article.lesson *)')).toHaveCount(0);
  await expect(page.locator('article.lesson [data-lesson-run]')).toHaveCount(0);
  await expect(item.locator('[data-run-item]')).toBeVisible();
  await setCode(page, item, program(f));
  expect(await check(item)).toBe(full(PLAIN));
});

test('a plot is graded by what was drawn', async ({ page }) => {
  const f = named(PLOT);
  const item = await openTryit(page, f);
  await setCode(page, item, program(f));
  expect(await check(item)).toBe(full(PLOT));
});

test('the map opens the box, and the practice page has none of them', async ({ page }) => {
  const f = named(NUMPY);
  await page.goto(`/${f.book}/`);
  const link = page.locator(`[data-mastery] a[data-mastery-tryit][href="${readingPage(f)}#${await anchorOf(page, f)}"]`);
  await expect(link).toHaveCount(1);
  await page.goto((await link.getAttribute('href'))!);
  await expect(page.locator(':target')).toHaveAttribute('data-item-key', f.item.key);
  await page.goto(`${readingPage(f)}practice/`);
  const practice = allItems({ aio: true }).filter((one) => one.book === f.book && one.entry === f.entry).length;
  await expect(page.locator('section.practice-item')).toHaveCount(practice);
  await expect(page.locator(`section.practice-item[data-item-key="${f.item.key}"]`)).toHaveCount(0);
});

/** The box's own anchor, read from its lesson; the page is then where it was. */
async function anchorOf(page: Page, f: Found): Promise<string> {
  const back = page.url();
  const id = (await (await openTryit(page, f)).getAttribute('id'))!;
  await page.goto(back);
  return id;
}

test('the slides hold each statement, and no code of a starter', async ({ page }) => {
  const f = named(NUMPY);
  await page.goto(`${readingPage(f)}slides/`);
  const boxes = page.locator('.slide-tryit-panel');
  await expect(boxes).toHaveCount(all.filter((one) => one.book === f.book && one.entry === f.entry).length);
  await expect(boxes.filter({ hasText: f.item.label })).toHaveCount(1);
  expect((await boxes.allTextContents()).join('\n')).not.toContain('YOUR CODE HERE');
});

test.describe('without JavaScript', () => {
  test.use({ javaScriptEnabled: false });
  test('the statement, the data, the starter and the form can be read', async ({ page }) => {
    const box = (f: Found) => page.locator(`section.practice-item[data-item-key="${f.item.key}"]`);
    await page.goto(readingPage(named(NUMPY)));
    await expect(box(named(NUMPY)).locator('.statement')).toBeVisible();
    await expect(box(named(NUMPY)).locator('[data-given-block]')).toBeVisible();
    await expect(box(named(NUMPY)).locator('textarea[data-code]')).toHaveValue(named(NUMPY).item.program!.editor);
    await page.goto(readingPage(named(TUPLE)));
    await expect(box(named(TUPLE)).locator('.format-hint')).toBeVisible();
  });
});

for (const scheme of ['light', 'dark'] as const) {
  test.describe(scheme, () => {
    test.use({ colorScheme: scheme });
    test(`${scheme}: axe finds nothing in a lesson with a checked program and a checked answer`, async ({ page }) => {
      const axe = async () => expect((await new AxeBuilder({ page }).analyze()).violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' ')}`)).toEqual([]);
      const item = await openTryit(page, named(NUMPY));
      await setCode(page, item, 'clock_fixed = lap_times\n');
      await check(item);
      await axe();
      await shot(item, scheme);
      await giveAnswer(await openTryit(page, named(TUPLE)), '(1, 2)');
      await axe();
    });
  });
}

test.describe('phone', () => {
  for (const width of [360, 390]) {
    test(`at ${width} px no lesson with Try-its is wider than the screen, before a Check and after`, async ({ page }) => {
      await page.setViewportSize({ width, height: 740 });
      const units = new Map(all.map((f) => [readingPage(f), f]));
      for (const [where, f] of units) {
        await openTryit(page, f);
        expect(await overflow(page), where).toBeLessThanOrEqual(0);
        for (const box of await page.locator('article.lesson section.practice-item').all()) {
          const at = (await box.boundingBox())!;
          expect(at.x, where).toBeGreaterThanOrEqual(0);
          expect(at.x + at.width, where).toBeLessThanOrEqual(width);
        }
      }
      const item = await openTryit(page, named(NUMPY));
      await setCode(page, item, 'clock_fixed = lap_times\n');
      await check(item);
      expect(await overflow(page)).toBeLessThanOrEqual(0);
      await shot(item, `phone-${width}`);
    });
  }
});
