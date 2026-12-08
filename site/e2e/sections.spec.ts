/**
 * Concept-first lesson pages (plan site-ux-001 G.3; design 015 D7, D8): one sampled lesson per
 * site book shows its opening, bands and cards (python-concepts unit 3 also its chips and step
 * badges); the on-page contents list every band and titled card, their anchors resolve, scrolling
 * marks the card in view and bands collapse; at 360 px the "Contents" disclosure opens with no
 * horizontal scroll; the practice pager's list is the left column at >= 1100 px and a disclosure
 * below, its indicator appearing after a Check and surviving a reload; axe in both themes and the
 * CSP. The expected structure comes from the exported bundles through the page's own rules
 * (src/lib/sections.ts).
 */
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Page, type Route } from '@playwright/test';
import type { ClientCheck } from '../src/lib/check-model';
import { answerHash, type NormaliseOptions } from '../src/lib/normalise';
import { lessonTree, stepLabels, tocOf, type LessonTree } from '../src/lib/sections';
import { lessonBlocks } from '../src/lib/lesson-blocks';
import type { BookFile, EntryFile } from '../src/lib/types';
import { allItems, CONTENT, isAioBook, type Found } from './helpers/content';
import { watchCsp } from './helpers/csp';
import { setCode } from './helpers/practice';

test.describe.configure({ mode: 'parallel' });

const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

/** One sampled lesson per site book. */
const SAMPLES: Record<string, string> = {
  'python-projects': 'unit-03-turtle-art-studio',
  'python-concepts': 'unit-03-decisions',
  'usaco-bronze': 'unit-01-reading-the-input',
  acsl: 'unit-02-recursive-functions',
  'aio-ml': '06-C1-ml-fundamentals',
  'aio-dl': 'B2-019-attention-transformers',
};

const entryOf = (book: string, entry: string): EntryFile =>
  JSON.parse(readFileSync(join(CONTENT, book, 'entries', `${entry}.json`), 'utf-8')) as EntryFile;
const bookOf = (book: string): BookFile => JSON.parse(readFileSync(join(CONTENT, book, 'book.json'), 'utf-8')) as BookFile;
const treeOf = (book: string, entry: string): LessonTree =>
  lessonTree(entryOf(book, entry).lesson, isAioBook(book) ? 'aio' : 'py4kids');

const CONCEPTS = 'python-concepts';
const U03 = SAMPLES[CONCEPTS]!;
const U03_PAGE = `/${CONCEPTS}/${U03}/`;

const toc = (page: Page) => page.locator('nav[aria-label="On this page"]');
const tocLinks = (page: Page) => toc(page).locator('a[data-toc-link]');

async function ready(page: Page): Promise<void> {
  await page.locator('[data-lesson-toc][data-toc-ready]').waitFor({ state: 'attached' });
}

// ---------------------------------------------------------------------------------------------
// Sections

for (const [book, entry] of Object.entries(SAMPLES)) {
  test(`${book}: the sampled lesson shows its opening, bands and cards`, async ({ page }) => {
    const tree = treeOf(book, entry);
    expect(tree.flat).toBe(false);
    await page.goto(`/${book}/${entry}/`);
    const article = page.locator('article.lesson');
    await expect(article.locator(':scope > section.lesson-opening')).toHaveCount(tree.opening.length > 0 ? 1 : 0);
    await expect(article.locator(':scope > section.lesson-band')).toHaveCount(tree.bands.length);
    const cards = tree.bands.flatMap((b) => b.cards);
    await expect(article.locator('section.lesson-band > section.concept-card')).toHaveCount(cards.length);
    if (isAioBook(book)) {
      await expect(article.locator('section.lesson-band h2.lesson-part-title')).toHaveText(tree.bands.map((b) => b.title));
    } else {
      // A py4kids band opens with its own heading block.
      const first = tree.bands[0]!;
      await expect(page.locator(`section.lesson-band#${first.id} > .band-header h2`).first()).toBeVisible();
    }
    // A titled card opens with its heading (python-projects' coarse lessons may have none:
    // their bands hold one untitled card each, design 015 D7).
    const titled = cards.find((c) => c.title !== null);
    if (titled) await expect(page.locator(`section.concept-card#${titled.id}`)).toContainText(titled.title!);
    else await expect(page.locator(`section.concept-card.is-implicit#${cards[0]!.id}`)).toBeVisible();
    // Every lesson block renders exactly once.
    const keys = lessonBlocks(entryOf(book, entry).lesson).map((b) => b.key);
    expect(await article.locator('[data-key]').evaluateAll((els) => els.map((el) => el.getAttribute('data-key')))).toEqual(keys);
  });
}

test('python-concepts unit 3: concept chips with registry names, and step badges', async ({ page }) => {
  const tree = treeOf(CONCEPTS, U03);
  const names = new Map(bookOf(CONCEPTS).concepts.map((c) => [c.id, c.name]));
  const marked = tree.bands.flatMap((b) => b.cards).filter((c) => c.teaches.length > 0);
  expect(marked.length).toBeGreaterThan(0);
  await page.goto(U03_PAGE);
  for (const card of marked) {
    const section = page.locator(`section.concept-card.is-concept#${card.id}`);
    await expect(section.locator('.card-label')).toHaveText('Concept');
    await expect(section.locator('.concept-chip')).toHaveText(card.teaches.map((id) => names.get(id)!));
  }
  const steps = lessonBlocks(entryOf(CONCEPTS, U03).lesson).flatMap(stepLabels);
  expect(steps.length).toBeGreaterThan(0);
  await expect(page.locator('article.lesson .step-badge')).toHaveText(steps);
  // A step badge is a real element with its connector, not bold text.
  await expect(page.locator('article.lesson p.step').first()).toHaveCSS('border-left-style', 'solid');
});

// ---------------------------------------------------------------------------------------------
// The on-page contents

test('the contents list every band and titled card; every anchor resolves; it sits on the left', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  const expected = tocOf(treeOf(CONCEPTS, U03))!;
  const ids = expected.bands.flatMap((b) => [b.id, ...b.cards.map((c) => c.id)]);
  await page.goto(U03_PAGE);
  await ready(page);
  await expect(tocLinks(page)).toHaveCount(ids.length);
  expect(await tocLinks(page).evaluateAll((as) => as.map((a) => a.getAttribute('href')))).toEqual(ids.map((id) => `#${id}`));
  for (const id of ids) await expect(page.locator(`[id="${id}"]`)).toHaveCount(1);
  // Left of the article, sticky.
  const [navBox, articleBox] = [await toc(page).boundingBox(), await page.locator('article.lesson').boundingBox()];
  expect(navBox!.x + navBox!.width).toBeLessThanOrEqual(articleBox!.x);
  expect(await toc(page).evaluate((el) => getComputedStyle(el).position)).toBe('sticky');
  await expect(page.locator('[data-toc-disclosure]')).toBeHidden();
  // Following a link lands on its card.
  const card = expected.bands[1]!.cards[0] ?? expected.bands[0]!.cards[0]!;
  const band = expected.bands.find((b) => b.cards.includes(card))!;
  const toggle = toc(page).locator('.toc-band', { has: page.locator(`a[data-toc-link="${band.id}"]`) }).locator('[data-toc-toggle]');
  if ((await toggle.getAttribute('aria-expanded')) !== 'true') await toggle.click();
  await toc(page).locator(`a[data-toc-link="${card.id}"]`).click();
  await expect(page).toHaveURL(new RegExp(`#${card.id}$`));
  await expect(page.locator(`[id="${card.id}"]`)).toBeInViewport();
});

test('scrolling marks the card in view (aria-current="location") and opens its band', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  const expected = tocOf(treeOf(CONCEPTS, U03))!;
  const cards = expected.bands.flatMap((b) => b.cards.map((c) => ({ band: b.id, card: c.id })));
  expect(cards.length).toBeGreaterThan(3);
  await page.goto(U03_PAGE);
  await ready(page);
  for (const { band, card } of [cards[2]!, cards.at(-1)!, cards[0]!]) {
    await page.locator(`[id="${card}"]`).evaluate((el) => el.scrollIntoView({ block: 'start' }));
    await expect(toc(page).locator(`a[data-toc-link="${card}"]`)).toHaveAttribute('aria-current', 'location');
    await expect(toc(page).locator('a[aria-current]')).toHaveCount(1);
    const toggle = toc(page).locator('.toc-band', { has: page.locator(`a[data-toc-link="${band}"]`) }).locator('[data-toc-toggle]');
    await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  }
});

test('a band collapses to its cards and opens again', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(U03_PAGE);
  await ready(page);
  const toggle = toc(page).locator('[data-toc-toggle]').first();
  const list = toc(page).locator(`[id="${await toggle.getAttribute('aria-controls')}"]`);
  if ((await toggle.getAttribute('aria-expanded')) === 'true') {
    await toggle.click();
  }
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await expect(list).toBeHidden();
  await toggle.focus();
  await page.keyboard.press('Enter');
  await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  await expect(list).toBeVisible();
});

test('at 360 px the contents are a "Contents" disclosure above the article, with no horizontal scroll', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto(U03_PAGE);
  await ready(page);
  const button = page.locator('[data-toc-disclosure]');
  const list = page.locator('#lesson-toc-list');
  await expect(button).toBeVisible();
  await expect(button).toHaveText('Contents');
  await expect(button).toHaveAttribute('aria-expanded', 'false');
  await expect(list).toBeHidden();
  const [navBox, articleBox] = [await toc(page).boundingBox(), await page.locator('article.lesson').boundingBox()];
  expect(navBox!.y + navBox!.height).toBeLessThanOrEqual(articleBox!.y);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  await button.click();
  await expect(button).toHaveAttribute('aria-expanded', 'true');
  await expect(list).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  const first = tocLinks(page).first();
  const id = (await first.getAttribute('href'))!.slice(1);
  await first.click();
  await expect(page).toHaveURL(new RegExp(`#${id}$`));
  await expect(list).toBeHidden();
  for (const [book, entry] of Object.entries(SAMPLES)) {
    await page.goto(`/${book}/${entry}/`);
    expect(await page.evaluate(() => document.documentElement.scrollWidth), `${book}/${entry}`).toBeLessThanOrEqual(360);
  }
});

test.describe('without JavaScript', () => {
  test.use({ javaScriptEnabled: false });
  test('the full contents show and the sections render', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto(U03_PAGE);
    await expect(page.locator('#lesson-toc-list')).toBeVisible();
    await expect(page.locator('[data-toc-disclosure]')).toBeHidden();
    await expect(page.locator('section.concept-card').first()).toBeVisible();
  });
});

// ---------------------------------------------------------------------------------------------
// The practice pager in the layout

const itemsOf = (book: string, entry: string): Found[] => allItems().filter((f) => f.book === book && f.entry === entry);
const U01 = itemsOf(CONCEPTS, 'unit-01-output-and-variables');
const jump = (page: Page, anchor: string) => page.locator(`a[data-jump="${anchor}"]`);
const status = (page: Page, anchor: string) => jump(page, anchor).locator('[data-jump-status]');
const step = (page: Page, anchor: string) => page.locator(`[data-step][data-anchor="${anchor}"]`);

async function openPractice(page: Page, path: string): Promise<void> {
  if (page.url() !== 'about:blank') await page.goto('about:blank');
  await page.goto(path);
  await page.locator('[data-practice-layout][data-pager-ready][data-statuses-ready]').waitFor({ state: 'attached' });
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
}

/** Serve an expected-output item's check with the hash of `output` (as pager.spec.ts does). */
async function passWith(page: Page, found: Found, output: string): Promise<void> {
  const format = (found.item.check as { answer_format: NormaliseOptions }).answer_format;
  const hash = await answerHash(found.item.key, output, { case: format.case });
  await page.route(`**${found.page}check/${found.anchor}.json`, async (route: Route) => {
    const response = await route.fetch();
    const check = (await response.json()) as ClientCheck;
    await route.fulfill({ response, json: { ...check, hash } });
  });
}

test('practice: the jump list is the left column at >= 1100 px and a closed disclosure below', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await openPractice(page, U01[0]!.page);
  const nav = page.locator('[data-pager-nav]');
  await expect(page.locator('details[data-pager-list]')).toHaveAttribute('open');
  const [navBox, mainBox] = [await nav.boundingBox(), await page.locator('.practice-main').boundingBox()];
  expect(navBox!.x + navBox!.width).toBeLessThanOrEqual(mainBox!.x);
  // The title sits beside the list, over the item.
  const title = await page.locator('h1.entry-title').boundingBox();
  expect(title!.x).toBeGreaterThanOrEqual(mainBox!.x - 1);
  await page.setViewportSize({ width: 1000, height: 720 });
  await expect(page.locator('details[data-pager-list]')).not.toHaveAttribute('open');
  const [narrowNav, narrowMain] = [await nav.boundingBox(), await page.locator('.practice-main').boundingBox()];
  expect(narrowNav!.y + narrowNav!.height).toBeLessThanOrEqual(narrowMain!.y);
  await page.locator('details[data-pager-list] summary').click();
  await jump(page, U01[3]!.anchor).click();
  await expect(step(page, U01[3]!.anchor)).toBeVisible();
  await expect(page.locator('details[data-pager-list]')).not.toHaveAttribute('open');
});

test('practice: the ✓ indicator appears after a Check, and after a reload', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  const two = U01[1]!;
  await passWith(page, two, 'toc pass\n');
  await openPractice(page, `${two.page}#${two.anchor}`);
  await expect(status(page, two.anchor)).toHaveAttribute('data-state', 'none');
  await setCode(page, step(page, two.anchor), 'print("toc pass")\n');
  await step(page, two.anchor).locator('[data-check-item]').click();
  await expect(step(page, two.anchor).locator('[data-check-item]')).toBeEnabled({ timeout: 90_000 });
  await expect(status(page, two.anchor)).toHaveAttribute('data-state', 'passed');
  await expect(status(page, two.anchor).locator('[aria-hidden="true"]')).toHaveText('✓');
  await page.reload();
  await page.locator('[data-practice-layout][data-statuses-ready]').waitFor({ state: 'attached' });
  await expect(status(page, two.anchor)).toHaveAttribute('data-state', 'passed');
  await expect(status(page, two.anchor).locator('[aria-hidden="true"]')).toHaveText('✓');
});

test('practice: a self-check ticked part way shows •, then ✓, kept after a reload', async ({ page }) => {
  const self = allItems().find((f) => f.item.check.kind === 'self-check' && itemsOf(f.book, f.entry).length > 1)!;
  await openPractice(page, `${self.page}#${self.anchor}`);
  const boxes = step(page, self.anchor).locator('fieldset[data-self-check] input[type="checkbox"]');
  const count = await boxes.count();
  await boxes.nth(0).check();
  if (count > 1) await expect(status(page, self.anchor)).toHaveAttribute('data-state', 'tried');
  for (let i = 1; i < count; i++) await boxes.nth(i).check();
  await expect(status(page, self.anchor)).toHaveAttribute('data-state', 'passed');
  await page.reload();
  await page.locator('[data-practice-layout][data-statuses-ready]').waitFor({ state: 'attached' });
  await expect(status(page, self.anchor)).toHaveAttribute('data-state', 'passed');
});

// ---------------------------------------------------------------------------------------------
// axe and the CSP

for (const scheme of ['light', 'dark'] as const) {
  test(`axe on the sectioned reading view and its contents (${scheme}), wide and phone`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme });
    const check = async (what: string) => {
      const results = await new AxeBuilder({ page }).withTags([...WCAG_AA, 'best-practice']).analyze();
      const blocking = results.violations.filter((v) => v.tags.some((t) => WCAG_AA.includes(t)));
      expect(blocking.map((v) => `${what}: ${v.id} ${v.nodes.map((n) => n.target.join(' ')).join(' | ')}`)).toEqual([]);
    };
    for (const path of [U03_PAGE, `/aio-ml/${SAMPLES['aio-ml']}/`, `/acsl/${SAMPLES.acsl}/`]) {
      await page.setViewportSize({ width: 1280, height: 800 });
      await page.goto(path);
      await ready(page);
      await check(`${path} wide`);
      await page.setViewportSize({ width: 360, height: 740 });
      await page.locator('[data-toc-disclosure]').click();
      await check(`${path} phone, contents open`);
    }
  });
}

test('the sectioned pages raise zero CSP violations', async ({ context, page }) => {
  const csp = await watchCsp(context);
  for (const [book, entry] of Object.entries(SAMPLES)) {
    await page.goto(`/${book}/${entry}/`);
    await ready(page);
  }
  await page.goto(`/${CONCEPTS}/${U03}/slides/`);
  await page.waitForTimeout(300);
  expect(csp.violations).toEqual([]);
  expect(csp.console).toEqual([]);
});
