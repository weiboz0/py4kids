/**
 * A split formula (plan aio-014) looks, reads and is copied as the whole one: against the unsplit rendering of the
 * same build in the same page, every formula that stays on one line has the same glyphs in the same places, the
 * accessibility tree has the same formulas, and axe finds nothing.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import { readdirSync } from 'node:fs';
import { join } from 'node:path';
import { DIST } from './helpers/env';

/** The aio pages: a lesson, its practice and its review for each unit. */
const pages = ['aio-ml', 'aio-dl'].flatMap((book) =>
  readdirSync(join(DIST, book), { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && /^(\d\d-|B2-)/.test(entry.name))
    .flatMap((entry) => ['', 'practice/', 'review/'].map((kind) => `/${book}/${entry.name}/${kind}`)),
);
const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const MANY = '/aio-ml/12-F6-svd-spectral/';
const LABEL = '/aio-dl/B2-023-generative-models-diffusion/practice/';

const openAll = (page: Page) => page.evaluate(() => document.querySelectorAll('details').forEach((d) => (d.open = true)));
/** Put the unsplit rendering in the place of every split formula, as the page had it before. */
const unsplit = (page: Page) =>
  page.evaluate(() => {
    for (const whole of document.querySelectorAll('.math-whole')) {
      const host = whole.parentElement!;
      const tail = [...(host.querySelector('.math-tail')?.childNodes ?? [])].filter((n) => n.nodeType === 3).map((n) => n.textContent!);
      host.replaceChildren(...whole.childNodes);
      host.after(...tail);
    }
  });

test.describe('without script', () => {
  test.use({ javaScriptEnabled: false, viewport: { width: 1280, height: 900 } });
  test('on a wide line nothing moves: every glyph is where the whole formula has it', async ({ page }) => {
    test.setTimeout(240_000);
    const moved: string[] = [];
    let split = 0;
    let oneLine = 0;
    let largest = 0;
    for (const path of pages) {
      await page.goto(path);
      await openAll(page);
      const found = await page.evaluate(() => {
        interface Glyph { text: string; box: number[] }
        const glyphs = (maths: Iterable<Element>): Glyph[] =>
          [...maths].flatMap((math) =>
            [...math.querySelectorAll('mo, mi, mn, mtext, msqrt, mfrac')].map((g) => {
              const { left, top, width, height } = g.getBoundingClientRect();
              return { text: g.textContent!, box: [left, top, width, height] };
            }),
          );
        const report = { split: 0, oneLine: 0, largest: 0, moved: [] as string[] };
        for (const whole of document.querySelectorAll('.math-whole')) {
          const host = whole.parentElement!;
          if (host.getClientRects().length === 0) continue;
          report.split++;
          const pieces = host.innerHTML;
          const tail = [...(host.querySelector('.math-tail')?.childNodes ?? [])].filter((n) => n.nodeType === 3).map((n) => n.textContent!);
          host.innerHTML = pieces; // both versions are put in by this script
          const shown = [...host.querySelectorAll('[aria-hidden] math')];
          const lines = shown.map((m) => m.getBoundingClientRect());
          const stays = lines.every((box, i) => i === 0 || box.left >= lines[i - 1]!.right - 1);
          const now = glyphs(shown);
          host.innerHTML = host.querySelector('.math-whole')!.innerHTML;
          host.append(...tail);
          const before = glyphs(host.querySelectorAll('math'));
          host.innerHTML = pieces;
          if (!stays) continue;
          report.oneLine++;
          const tex = host.querySelector('annotation')!.textContent!;
          if (now.length !== before.length || now.some((g, i) => g.text !== before[i]!.text)) {
            report.moved.push(`other glyphs: ${tex}`);
            continue;
          }
          const most = Math.max(...now.flatMap((g, i) => g.box.map((v, k) => Math.abs(v - before[i]!.box[k]!))));
          report.largest = Math.max(report.largest, most);
          if (most > 1) report.moved.push(`${most.toFixed(2)} px: ${tex}`);
        }
        return report;
      });
      split += found.split;
      oneLine += found.oneLine;
      largest = Math.max(largest, found.largest);
      moved.push(...found.moved.map((text) => `${path}: ${text}`));
    }
    console.log(`${pages.length} pages at 1280 px: ${split} split formulas, ${oneLine} on one line, moved by at most ${largest.toFixed(2)} px`);
    expect(split).toBeGreaterThan(500);
    expect(oneLine).toBeGreaterThan(split / 2);
    expect(moved).toEqual([]);
  });

  test('a screen reader and a copy get each formula once', async ({ page }) => {
    // The last one has a split formula in the label of a checkbox, whose name it is.
    for (const path of [MANY, `${MANY}practice/`, LABEL]) {
      await page.goto(path);
      await openAll(page);
      const read = () => page.locator('main').ariaSnapshot();
      const copied = () =>
        page.evaluate(() => {
          const selection = getSelection()!;
          selection.selectAllChildren(document.querySelector('main')!);
          const text = selection.toString();
          selection.removeAllRanges();
          return text.replace(/\s+/g, '');
        });
      const [tree, text] = [await read(), await copied()];
      if (path === LABEL) expect(await page.locator('.self-check label .math-whole').count()).toBeGreaterThan(0);
      await unsplit(page);
      expect(await page.locator('.math-whole').count()).toBe(0);
      expect(tree).toContain('- math');
      expect(tree).toBe(await read());
      expect(text).toBe(await copied());
    }
  });
});

test('axe finds nothing on a page with many split formulas at phone width', async ({ page }) => {
  test.setTimeout(240_000);
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto(MANY);
  await openAll(page);
  expect(await page.locator('.math-whole').count()).toBeGreaterThan(20);
  expect((await new AxeBuilder({ page }).withTags(WCAG_AA).analyze()).violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' ')}`)).toEqual([]);
});
