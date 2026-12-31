/**
 * A split formula (plan aio-014) looks, reads and is copied as the whole one: against the unsplit rendering of the
 * same build in the same page, every formula that stays on one line has the same box and baseline and the same
 * glyphs in the same places, in a paragraph of the same height with its text in the same places; the accessibility
 * tree has the same formulas, and axe finds nothing.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import { eachCard, openEverything, pagesIn, visit } from './helpers/phone';

const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const MANY = '/aio-ml/12-F6-svd-spectral/';
/** This one has a split formula in the label of a checkbox, whose name it is. */
const LABEL = '/aio-dl/B2-023-generative-models-diffusion/practice/';

interface Moved {
  split: number;
  /** The formulas that stay on one line: only these can be compared, a new line break moves what follows. */
  oneLine: number;
  /** How many pieces of text beside a formula were compared. */
  texts: number;
  largest: number;
  moved: string[];
}

/** Compare every split formula on the page with the whole one in its place; both are put in by the same script. */
const compare = (page: Page): Promise<Moved> =>
  page.evaluate(() => {
    interface Drawn { what: string; box: number[] }
    const box = ({ left, top, width, height }: DOMRect) => [left, top, width, height];
    const report = { split: 0, oneLine: 0, texts: 0, largest: 0, moved: [] as string[] };
    for (const whole of document.querySelectorAll('.math-whole')) {
      const host = whole.parentElement!;
      if (host.getClientRects().length === 0) continue;
      report.split++;
      let block = host.parentElement!;
      while (getComputedStyle(block).display.startsWith('inline')) block = block.parentElement!;
      const glyphs = (): Drawn[] =>
        [...host.querySelectorAll('math')]
          .filter((math) => !math.closest('.math-whole'))
          .flatMap((math) => [...math.querySelectorAll('mo, mi, mn, mtext, msqrt, mfrac')])
          .map((glyph) => ({ what: glyph.textContent!, box: box(glyph.getBoundingClientRect()) }));
      /** The paragraph's own box, and every line of the text in it: the place, and with the height the baseline. */
      const around = (): Drawn[] => {
        const found: Drawn[] = [{ what: 'the paragraph', box: box(block.getBoundingClientRect()) }];
        const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
          if (node.textContent!.trim() === '' || node.parentElement!.closest('math')) continue;
          const range = document.createRange();
          range.selectNodeContents(node);
          found.push(...[...range.getClientRects()].map((rect) => ({ what: node.textContent!.slice(0, 30), box: box(rect) })));
        }
        return found;
      };
      /**
       * The formula's own box, with the punctuation that belongs to it. A `<math>` box can be narrower than its glyphs
       * in Chromium, so its sides are those of the visible span around it, and of an empty inline block before and
       * after it, which also stands on the baseline and sees a space that nothing follows. The two are taken out again.
       */
      const formulaBox = (): Drawn[] => {
        const probes = [0, 1].map(() => {
          const probe = document.createElement('span');
          probe.style.display = 'inline-block';
          return probe;
        });
        host.before(probes[0]!);
        host.after(probes[1]!);
        const [start, end] = probes.map((probe) => probe.getBoundingClientRect());
        const span = host.getBoundingClientRect();
        const maths = [...host.querySelectorAll('math')].filter((math) => !math.closest('.math-whole')).map((math) => math.getBoundingClientRect());
        probes.forEach((probe) => probe.remove());
        return [
          { what: "the formula's sides", box: [span.left, span.right, start!.left, end!.left] },
          { what: "the formula's top, bottom and baseline", box: [span.top, span.bottom, Math.min(...maths.map((m) => m.top)), Math.max(...maths.map((m) => m.bottom)), start!.bottom, end!.bottom] },
        ];
      };
      const pieces = host.innerHTML;
      const tail = [...(host.querySelector('.math-tail')?.childNodes ?? [])].filter((n) => n.nodeType === 3).map((n) => n.textContent!);
      host.innerHTML = pieces;
      const lines = [...host.querySelectorAll('[aria-hidden] math')].map((math) => math.getBoundingClientRect());
      const stays = lines.every((line, i) => i === 0 || line.left >= lines[i - 1]!.right - 1);
      const now = [...formulaBox(), ...glyphs(), ...around()];
      host.innerHTML = host.querySelector('.math-whole')!.innerHTML;
      host.append(...tail);
      const text = around();
      const before = [...formulaBox(), ...glyphs(), ...text];
      host.innerHTML = pieces;
      if (!stays) continue;
      report.oneLine++;
      report.texts += text.length - 1;
      const tex = host.querySelector('annotation')!.textContent!;
      if (now.length !== before.length || now.some((g, i) => g.what !== before[i]!.what)) {
        report.moved.push(`other glyphs or lines: ${tex}`);
        continue;
      }
      now.forEach((g, i) => {
        const most = Math.max(...g.box.map((v, k) => Math.abs(v - before[i]!.box[k]!)));
        report.largest = Math.max(report.largest, most);
        if (most > 1) report.moved.push(`${most.toFixed(2)} px: ${g.what} in ${tex}`);
      });
    }
    return report;
  });

function expectSame(what: string, all: Moved[], least: number): void {
  const sum = (key: 'split' | 'oneLine' | 'texts') => all.reduce((total, one) => total + one[key], 0);
  const largest = Math.max(...all.map((one) => one.largest));
  console.log(`${what}: ${sum('split')} split formulas, ${sum('oneLine')} on one line with ${sum('texts')} lines of text beside them, moved by at most ${largest.toFixed(2)} px`);
  expect(sum('split')).toBeGreaterThan(least);
  expect(sum('oneLine')).toBeGreaterThan(sum('split') / 2);
  expect(all.flatMap((one) => one.moved)).toEqual([]);
}

test.describe('without script', () => {
  test.use({ javaScriptEnabled: false, viewport: { width: 1280, height: 900 } });

  test('on a wide line nothing moves: every page of the aio books, with its answers', async ({ page }) => {
    test.setTimeout(240_000);
    const found: Moved[] = [];
    const pages = [...pagesIn('/aio-ml/'), ...pagesIn('/aio-dl/')];
    let inAnswers = 0;
    for (const path of pages) {
      await visit(page, path);
      await openEverything(page, path);
      inAnswers += await page.locator('.answer-body .math-whole').count();
      found.push(await compare(page));
    }
    expectSame(`${pages.length} pages at 1280 px, ${inAnswers} of the formulas in answers`, found, 600);
    expect(inAnswers).toBeGreaterThan(0);
  });

  test('a screen reader and a copy get each formula once', async ({ page }) => {
    for (const path of [MANY, `${MANY}practice/`, LABEL]) {
      await visit(page, path);
      await openEverything(page, path);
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
      // The unsplit rendering in the place of every split formula, as the page had it before.
      await page.evaluate(() => {
        for (const whole of document.querySelectorAll('.math-whole')) {
          const host = whole.parentElement!;
          const tail = [...(host.querySelector('.math-tail')?.childNodes ?? [])].filter((n) => n.nodeType === 3).map((n) => n.textContent!);
          host.replaceChildren(...whole.childNodes);
          host.after(...tail);
        }
      });
      expect(await page.locator('.math-whole').count()).toBe(0);
      expect(tree).toContain('- math');
      expect(tree).toBe(await read());
      expect(text).toBe(await copied());
    }
  });
});

test('on a wide line nothing moves in a card, front or back', async ({ page }) => {
  test.setTimeout(240_000);
  await page.setViewportSize({ width: 1280, height: 900 });
  const found: Moved[] = [];
  for (const book of ['aio-ml', 'aio-dl']) {
    await eachCard(page, book, async () => {
      found.push(await compare(page));
    });
  }
  expectSame(`${found.length} sides of cards at 1280 px`, found, 4);
});

test('the hidden formulas of a slide that scrolls stay in the slide', async ({ page }) => {
  test.setTimeout(240_000);
  await page.setViewportSize({ width: 360, height: 640 });
  let slides = 0;
  for (const deck of ['/aio-dl/B2-022-probabilistic-latent-models/slides/', `${MANY}slides/`]) {
    await visit(page, deck);
    await expect(page.locator('.deck.is-live')).toBeAttached();
    const numbers = await page.locator('.slide').evaluateAll((all) => all.flatMap((slide, i) => (slide.querySelector('.math-whole') ? [i + 1] : [])));
    for (const n of numbers) {
      await page.evaluate((hash) => (location.hash = hash), `#${n}`);
      await expect(page.locator('.slide').nth(n - 1)).toBeVisible();
      const [now, without] = await page.evaluate(() => {
        const height = () => document.documentElement.scrollHeight;
        const wholes = document.querySelectorAll<HTMLElement>('.math-whole');
        const shown = height();
        wholes.forEach((whole) => (whole.hidden = true));
        const bare = height();
        wholes.forEach((whole) => (whole.hidden = false));
        return [shown, bare];
      });
      expect(now, `${deck}#${n}: the height of the document`).toBe(without);
      slides++;
    }
  }
  expect(slides).toBeGreaterThan(20);
});

test('axe finds nothing on a page with many split formulas at phone width', async ({ page }) => {
  test.setTimeout(240_000);
  await page.setViewportSize({ width: 360, height: 740 });
  await visit(page, MANY);
  await openEverything(page, MANY);
  expect(await page.locator('.math-whole').count()).toBeGreaterThan(20);
  expect((await new AxeBuilder({ page }).withTags(WCAG_AA).analyze()).violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' ')}`)).toEqual([]);
});
