/**
 * The header's unit switcher (plan site-ux-002 Phase C): it lists the book's entries and leads to
 * them; the current entry names its summary and is marked `aria-current="page"` on its reading page
 * (a mock test's included) and `"true"` on its practice and review pages; book-level pages read
 * "Units" with no mark and pages outside a book have none; it works with no script and by keyboard;
 * it shares an exclusive group with the book switcher; at 320 px its open panel stays inside the
 * viewport. The expected entries come from the exported bundles.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Page } from '@playwright/test';
import type { BookFile } from '../src/lib/types';
import { CONTENT } from './helpers/content';
import { DIST } from './helpers/env';

test.describe.configure({ mode: 'parallel' });

const bookOf = (book: string): BookFile => JSON.parse(readFileSync(join(CONTENT, book, 'book.json'), 'utf-8')) as BookFile;

const CONCEPTS = 'python-concepts';
const UNIT = 'unit-03-decisions';
const UNIT_PAGE = `/${CONCEPTS}/${UNIT}/`;

const switcher = (page: Page) => page.locator('nav.unit-switcher[aria-label="Units"]');
const summary = (page: Page) => switcher(page).locator('summary');
const marked = (page: Page) => switcher(page).locator('a[aria-current]');

/** Every entry, in syllabus order, as the switcher lists it. */
async function expectAllEntries(page: Page, book: string): Promise<void> {
  const entries = bookOf(book).entries;
  const links = switcher(page).locator('a');
  await expect(links).toHaveText(entries.map((e) => e.title));
  expect(await links.evaluateAll((as) => as.map((a) => a.getAttribute('href')))).toEqual(entries.map((e) => `/${book}/${e.id}/`));
}

test('a unit page: every entry listed; exactly one marked, "page", linking here; the next unit is a click away', async ({ page }) => {
  const entries = bookOf(CONCEPTS).entries;
  const here = entries.findIndex((e) => e.id === UNIT);
  const next = entries.slice(here + 1).find((e) => e.kind === 'unit')!;
  await page.goto(UNIT_PAGE);
  await expect(summary(page)).toHaveText(entries[here]!.title);
  await expectAllEntries(page, CONCEPTS);
  await expect(marked(page)).toHaveCount(1);
  await expect(marked(page)).toHaveAttribute('aria-current', 'page');
  await expect(marked(page)).toHaveAttribute('href', UNIT_PAGE);
  await summary(page).click();
  await switcher(page).getByRole('link', { name: next.title, exact: true }).click();
  await expect(page).toHaveURL(new RegExp(`/${CONCEPTS}/${next.id}/$`));
  await expect(summary(page)).toHaveText(next.title);
  await expect(marked(page)).toHaveAttribute('href', `/${CONCEPTS}/${next.id}/`);
});

test('its practice page: the summary names the unit; the mark is "true" and leads to the reading page', async ({ page }) => {
  const title = bookOf(CONCEPTS).entries.find((e) => e.id === UNIT)!.title;
  await page.goto(`${UNIT_PAGE}practice/`);
  await expect(summary(page)).toHaveText(title);
  await expect(marked(page)).toHaveCount(1);
  await expect(marked(page)).toHaveAttribute('aria-current', 'true');
  await expect(marked(page)).toHaveAttribute('href', UNIT_PAGE);
});

test('aio: a mock test is marked "page" on its own page; a unit "true" on its review page', async ({ page }) => {
  const titles = new Map(bookOf('aio-dl').entries.map((e) => [e.id, e.title]));
  await page.goto('/aio-dl/r2-001/');
  await expectAllEntries(page, 'aio-dl');
  await expect(summary(page)).toHaveText(titles.get('r2-001')!);
  await expect(marked(page)).toHaveCount(1);
  await expect(marked(page)).toHaveAttribute('aria-current', 'page');
  await expect(marked(page)).toHaveAttribute('href', '/aio-dl/r2-001/');
  await page.goto('/aio-dl/B2-019-attention-transformers/review/');
  await expect(summary(page)).toHaveText(titles.get('B2-019-attention-transformers')!);
  await expect(marked(page)).toHaveCount(1);
  await expect(marked(page)).toHaveAttribute('aria-current', 'true');
  await expect(marked(page)).toHaveAttribute('href', '/aio-dl/B2-019-attention-transformers/');
});

test('book-level pages read "Units" with no mark; the home page has no unit switcher', async ({ page }) => {
  for (const path of [`/${CONCEPTS}/`, '/acsl/reference/']) {
    await page.goto(path);
    await expect(summary(page), path).toHaveText('Units');
    await expect(marked(page), path).toHaveCount(0);
  }
  await page.goto('/');
  await expect(page.locator('nav.book-switcher')).toHaveCount(1);
  await expect(switcher(page)).toHaveCount(0);
});

test('by keyboard: Tab to the summary, Enter opens it, Tab enters the list', async ({ page }) => {
  await page.goto(UNIT_PAGE);
  await page.locator('nav.book-switcher summary').focus();
  await page.keyboard.press('Tab');
  await expect(summary(page)).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(switcher(page).locator('details')).toHaveAttribute('open', '');
  await page.keyboard.press('Tab');
  await expect(switcher(page).locator('a').first()).toBeFocused();
});

test('one switcher open at a time: opening the unit switcher closes the book switcher', async ({ page }) => {
  await page.goto(UNIT_PAGE);
  const books = page.locator('nav.book-switcher details');
  const units = switcher(page).locator('details');
  await expect(books).toHaveAttribute('name', 'site-switcher');
  await expect(units).toHaveAttribute('name', 'site-switcher');
  await page.locator('nav.book-switcher summary').click();
  await expect(books).toHaveAttribute('open', '');
  await summary(page).click();
  await expect(units).toHaveAttribute('open', '');
  await expect(books).not.toHaveAttribute('open', '');
});

test.describe('with JavaScript disabled', () => {
  test.use({ javaScriptEnabled: false });

  test('it opens and its links work', async ({ page }) => {
    const first = bookOf(CONCEPTS).entries[0]!;
    await page.goto(UNIT_PAGE);
    await summary(page).click();
    await expect(switcher(page).locator('ul')).toBeVisible();
    await switcher(page).getByRole('link', { name: first.title, exact: true }).click();
    await expect(page).toHaveURL(new RegExp(`/${CONCEPTS}/${first.id}/$`));
  });
});

test('at 320 px, on the longest-titled entry of the longest-titled book, the open panel stays in the viewport', async ({ page }) => {
  // The site books: exported and built.
  const books = readdirSync(CONTENT).filter((b) => existsSync(join(DIST, b, 'index.html')));
  const longest = <T,>(xs: T[], title: (x: T) => string): T => xs.reduce((a, b) => (title(b).length > title(a).length ? b : a));
  const book = longest(books, (b) => bookOf(b).book.title);
  const entry = longest(bookOf(book).entries, (e) => e.title);
  const size = { width: 320, height: 640 };
  await page.setViewportSize(size);
  await page.goto(`/${book}/${entry.id}/`);
  await expect(summary(page)).toHaveText(entry.title);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(size.width);
  // The title really truncates here, and the triangle is not clipped: the gap after the title is
  // more than the summary's right padding and border, so the ::after glyph keeps its width.
  const truncated = await summary(page).locator('.switcher-label').evaluate((el) => el.scrollWidth > el.clientWidth);
  expect(truncated).toBe(true);
  const edge = await summary(page).evaluate((el) => {
    const s = getComputedStyle(el);
    return parseFloat(s.paddingRight) + parseFloat(s.borderRightWidth);
  });
  const [label, box] = [await summary(page).locator('.switcher-label').boundingBox(), await summary(page).boundingBox()];
  expect(box!.x + box!.width - (label!.x + label!.width)).toBeGreaterThan(edge + 6);
  await summary(page).click();
  const panel = switcher(page).locator('ul');
  await expect(panel).toBeVisible();
  const p = (await panel.boundingBox())!;
  expect(p.x).toBeGreaterThanOrEqual(0);
  expect(p.x + p.width).toBeLessThanOrEqual(size.width);
  expect(p.y + p.height).toBeLessThanOrEqual(size.height);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(size.width);
  // The book switcher's panel too (its summary truncates the same way).
  await page.locator('nav.book-switcher summary').click();
  const b = (await page.locator('nav.book-switcher ul').boundingBox())!;
  expect(b.x).toBeGreaterThanOrEqual(0);
  expect(b.x + b.width).toBeLessThanOrEqual(size.width);
});
