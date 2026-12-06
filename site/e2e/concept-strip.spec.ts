/**
 * Concept progress in the browser (plan site-ux-001 Phase F; G.3 "strip" and "map"), each test in
 * a fresh context (an empty progress store):
 * - the strip under python-concepts unit 3's title lists every concept the unit introduces;
 * - a card review on the deck page moves unit 3's strip and the book page's map, and both survive
 *   a reload;
 * - the map lists a concept with no attributed card as "no practice yet";
 * - a fresh device's unit and book pages request no `/<book>/mastery.json` (the islands' load-time
 *   skip); once the device holds progress for the book, both request it;
 * - axe passes on the strip and the opened map, in both colour schemes.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import { watchCsp } from './helpers/csp';
import { CONTENT } from './helpers/content';
import { DIST } from './helpers/env';
import { settle, stores } from './helpers/site';
import { cardsByConcept, itemsByConcept, type MasteryProjection } from '../src/lib/mastery-score';
import type { EntryFile } from '../src/lib/types';

const BOOK = 'python-concepts';
const UNIT = 'unit-03-decisions';
const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

const projection = (book: string) => JSON.parse(readFileSync(join(DIST, book, 'mastery.json'), 'utf-8')) as MasteryProjection;
const entryFile = (book: string, entry: string) =>
  JSON.parse(readFileSync(join(CONTENT, book, 'entries', `${entry}.json`), 'utf-8')) as EntryFile;

const strip = (page: Page) => page.locator('[data-concept-strip]');
const stripRow = (page: Page, id: string) => strip(page).locator(`[data-strip-concept="${id}"]`);
const mapRow = (page: Page, id: string) => page.locator(`[data-mastery] [data-concept="${id}"]`);

async function openUnit(page: Page): Promise<void> {
  await page.goto(`/${BOOK}/${UNIT}/`);
  await expect(page.locator('[data-concept-strip][data-ready]')).toBeAttached();
}

async function openMap(page: Page, book = BOOK): Promise<void> {
  await page.goto(`/${book}/`);
  await expect(page.locator('[data-mastery][data-ready]')).toBeAttached();
  await page.locator('[data-mastery-details]').evaluate((d) => ((d as HTMLDetailsElement).open = true));
}

/** Answer the deck's first card of unit 3; returns the reviewed card's key. */
async function reviewOneUnitCard(page: Page): Promise<string> {
  await page.goto(`/${BOOK}/cards/`);
  await settle(page);
  await page.locator('[data-deck-unit]').selectOption(UNIT);
  const card = page.locator('[data-deck-card] article.card');
  await expect(card).toBeVisible();
  if ((await card.locator('.card-typed input').count()) > 0) {
    await card.locator('.card-typed input').fill('0');
    await card.locator('.card-typed button[type="submit"]').click();
  } else if ((await card.locator('.card-option').count()) > 0) {
    await card.locator('.card-option').first().click();
  } else {
    await card.getByRole('button', { name: /Show the (output|meaning)/ }).click();
    await card.getByRole('button', { name: 'Got it' }).click();
  }
  await expect(card.getByRole('button', { name: 'Next card' })).toBeVisible();
  await expect.poll(async () => ((await stores(page)).cards ?? []).length).toBe(1);
  return ((await stores(page)).cards![0]!.key as string);
}

test('the strip under unit 3’s title lists every concept the unit introduces', async ({ page, context }) => {
  const csp = await watchCsp(context);
  const concepts = entryFile(BOOK, UNIT).entry.concepts!;
  expect(concepts.introduces.length).toBeGreaterThan(0);
  await openUnit(page);
  // Directly under the title.
  await expect(page.locator('h1.entry-title + [data-concept-strip], h1.entry-title ~ [data-concept-strip]').first()).toBeVisible();
  const introduced = await strip(page).locator('[data-strip-role="introduces"]').evaluateAll((rows) =>
    rows.map((r) => (r as HTMLElement).dataset.stripConcept),
  );
  expect(introduced).toEqual(concepts.introduces);
  const practised = await strip(page).locator('[data-strip-role="practices"]').count();
  expect(practised).toBe(concepts.practices.filter((id) => !concepts.introduces.includes(id)).length);
  // A fresh device: each row is "not started" or "no practice yet", never a bare 0% bar.
  for (const text of await strip(page).locator('[data-strip-text]').allTextContents()) {
    expect(['not started', 'no practice yet']).toContain(text);
  }
  await expect(strip(page).locator('progress:visible')).toHaveCount(0);
  // Each introduced concept links to where it is taught; a same-page link resolves to a section.
  for (const link of await strip(page).locator('[data-strip-role="introduces"] a.strip-link').all()) {
    const href = (await link.getAttribute('href'))!;
    const url = new URL(href, page.url());
    if (url.pathname === `/${BOOK}/${UNIT}/` && url.hash) await expect(page.locator(url.hash)).toBeAttached();
  }
  expect(csp.violations).toEqual([]);
});

test('a card review moves unit 3’s strip and the book map, and both survive a reload', async ({ page }) => {
  const proj = projection(BOOK);
  const unitCards = proj.units[UNIT]!;
  await openUnit(page);
  await expect(strip(page).locator('[data-state="percent"]')).toHaveCount(0);
  const key = await reviewOneUnitCard(page);
  const moved = Object.entries(unitCards).filter(([, keys]) => keys.includes(key)).map(([id]) => id);
  expect(moved.length, `card ${key} is attributed to a strip concept`).toBeGreaterThan(0);
  const id = moved[0]!;

  // Before the review this row was "not started" (fresh store); now it shows a percentage.
  await openUnit(page);
  await expect(stripRow(page, id).locator('[data-strip-text]')).toHaveText(/^\d+%$/);
  await expect(stripRow(page, id).locator('progress[data-strip-bar]')).toBeVisible();
  await expect(stripRow(page, id)).toHaveAttribute('data-state', 'percent');
  await page.reload();
  await expect(page.locator('[data-concept-strip][data-ready]')).toBeAttached();
  await expect(stripRow(page, id).locator('[data-strip-text]')).toHaveText(/^\d+%$/);

  await openMap(page);
  await expect(page.locator('[data-mastery-details]')).toHaveAttribute('open');
  await expect(mapRow(page, id).locator('[data-mastery-pct]')).toHaveText(/^\d+%$/);
  await expect(mapRow(page, id).locator('progress[data-mastery-bar]')).toBeVisible();
  await page.reload();
  await expect(page.locator('[data-mastery][data-ready]')).toBeAttached();
  await expect(mapRow(page, id).locator('[data-mastery-pct]')).toHaveText(/^\d+%$/);
});

test('a fresh device requests no mastery.json on the unit and book pages; after a review both do', async ({ page }) => {
  const requested: string[] = [];
  page.on('request', (request) => {
    if (new URL(request.url()).pathname === `/${BOOK}/mastery.json`) requested.push(page.url());
  });
  const visitBoth = async () => {
    requested.length = 0;
    await openUnit(page);
    await page.goto(`/${BOOK}/`);
    await expect(page.locator('[data-mastery][data-ready]')).toBeAttached();
  };
  await visitBoth();
  expect(requested, 'fresh device: the build-time rows stand').toEqual([]);
  // The build-time rows carry their state already.
  await expect(page.locator('[data-mastery] [data-concept]:not([data-state])')).toHaveCount(0);

  await reviewOneUnitCard(page);
  await visitBoth();
  expect(requested.map((url) => new URL(url).pathname)).toEqual([`/${BOOK}/${UNIT}/`, `/${BOOK}/`]);
});

test('the map lists a concept with no attributed evidence as "no practice yet"', async ({ page }) => {
  // python-concepts first; a contest book's qualified python-projects concepts have no card there.
  const pick = [BOOK, 'usaco-bronze', 'acsl']
    .map((book) => {
      // Nothing attributed: no card and (plan cases-001 D.5) no item.
      const byConcept = cardsByConcept(projection(book));
      const byItem = itemsByConcept(projection(book));
      return { book, id: projection(book).concepts.find((c) => (byConcept.get(c) ?? []).length === 0 && (byItem.get(c) ?? []).length === 0) };
    })
    .find((p) => p.id !== undefined);
  expect(pick, 'a concept with no attributed card').toBeDefined();
  await openMap(page, pick!.book);
  const row = mapRow(page, pick!.id!);
  await expect(row).toBeVisible();
  await expect(row.locator('[data-mastery-pct]')).toHaveText('no practice yet');
  await expect(row.locator('progress')).toBeHidden();
});

test('every concept of the registry is on the map', async ({ page }) => {
  const proj = projection(BOOK);
  await openMap(page);
  const listed = await page.locator('[data-mastery] [data-concept]').evaluateAll((rows) => rows.map((r) => (r as HTMLElement).dataset.concept));
  expect(new Set(listed)).toEqual(new Set(proj.concepts));
});

for (const scheme of ['light', 'dark'] as const) {
  test(`axe on the strip and the map, ${scheme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme });
    await reviewOneUnitCard(page); // so both show a filled bar as well as the empty states
    for (const [open, selector] of [
      [openUnit, '[data-concept-strip]'],
      [openMap, '[data-mastery]'],
    ] as const) {
      await open(page);
      const results = await new AxeBuilder({ page }).include(selector).withTags(WCAG_AA).analyze();
      const describe = (v: (typeof results.violations)[number]) =>
        `${v.impact} ${v.id}: ${v.help} — ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`;
      expect(results.violations.map(describe), selector).toEqual([]);
      expect(results.passes.length).toBeGreaterThan(0);
    }
  });
}
