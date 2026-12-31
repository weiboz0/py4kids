/**
 * No page is wider than a phone, and no formula sticks out of its line (plan aio-014 Phase C): every page of the
 * six books at 360 and 390 px, in its reading form: without script, so that the practice pages show every item
 * and the slides are a list, with every `<details>` open and every answer that has a formula in its place.
 * The cards are drawn by a script: every definition with a formula is put into the real card, front and back.
 *
 * If a formula fails here, it cannot be broken (`src/lib/math-split.ts`): rewrite it, or make it a display formula.
 */
import { expect, test, type Page } from '@playwright/test';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { DeckProjection } from '../src/lib/cards';
import type { ClientAnswer } from '../src/lib/check-model';
import { DIST } from './helpers/env';
import { phoneWidth } from './helpers/phone';

const WIDTHS = [360, 390];
const BOOKS = ['python-projects', 'python-concepts', 'usaco-bronze', 'acsl', 'aio-ml', 'aio-dl'];
const MATHS = '<math';

/** The pages below a folder of the build. */
const pagesIn = (path: string): string[] =>
  readdirSync(join(DIST, path), { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? pagesIn(`${path}${entry.name}/`) : entry.name === 'index.html' ? [path] : [],
  );

/** The answers with a formula that a practice page fetches, by item key. */
function answersOf(path: string): Record<string, string> {
  const folder = join(DIST, path, 'answer');
  if (!path.endsWith('/practice/') || !existsSync(folder)) return {};
  const answers = readdirSync(folder).map((name) => JSON.parse(readFileSync(join(folder, name), 'utf-8')) as ClientAnswer);
  return Object.fromEntries(answers.filter((a) => a.html.includes(MATHS)).map((a) => [a.key, a.html]));
}

async function expectNarrow(page: Page, where: string, problems: string[]): Promise<number> {
  let formulas = 0;
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 740 });
    const found = await phoneWidth(page);
    if (found.over > 0) problems.push(`${where} at ${width}: the page is ${found.over} px too wide`);
    problems.push(...found.out.map((text) => `${where} at ${width}: ${text}`));
    formulas = found.formulas;
  }
  return formulas;
}

for (const book of BOOKS) {
  const pages = pagesIn(`/${book}/`);

  test.describe(book, () => {
    test.use({ javaScriptEnabled: false });
    test(`${book}: every page fits`, async ({ page }) => {
      test.setTimeout(240_000);
      const problems: string[] = [];
      let answers = 0;
      let formulas = 0;
      for (const path of pages) {
        await page.goto(path);
        const wanted = answersOf(path);
        const placed = await page.evaluate((html) => {
          for (const details of document.querySelectorAll('details')) details.open = true;
          let count = 0;
          for (const [key, answer] of Object.entries(html)) {
            const slot = document.querySelector<HTMLElement>(`section.practice-item[data-item-key="${CSS.escape(key)}"] [data-answer-slot]`);
            if (!slot) continue;
            const body = document.createElement('div');
            body.className = 'answer-body';
            body.innerHTML = answer;
            slot.hidden = false;
            slot.append(body);
            count++;
          }
          return count;
        }, wanted);
        expect(placed, `${path}: the answers with a formula`).toBe(Object.keys(wanted).length);
        answers += placed;
        formulas += await expectNarrow(page, path, problems);
      }
      console.log(`${book}: ${pages.length} pages, ${formulas} formulas and pieces, ${answers} answers`);
      expect(pages.length).toBeGreaterThan(25);
      if (book.startsWith('aio-')) expect(answers).toBeGreaterThan(10);
      expect(problems).toEqual([]);
    });
  });

  const deckFile = join(DIST, book, 'cards', 'deck.json');
  const deck = existsSync(deckFile) ? (JSON.parse(readFileSync(deckFile, 'utf-8')) as DeckProjection) : null;
  const cards = deck?.cards.filter((card) => card.kind === 'concept' && card.definition_html.includes(MATHS)) ?? [];
  if (!deck || cards.length === 0) continue;

  test(`${book}: every card with a formula fits, front and back`, async ({ page }) => {
    test.setTimeout(240_000);
    const problems: string[] = [];
    let seen = 0;
    let shown: DeckProjection = deck;
    await page.route(`**/${book}/cards/deck.json`, (route) => route.fulfill({ json: shown }));
    for (const card of cards) {
      if (card.kind !== 'concept') continue;
      for (const mode of ['choice', 'flip'] as const) {
        const options = card.options.length > 0 ? card.options : [card.term, 'Another term'];
        shown = { ...deck, cards: [{ ...card, mode, options: mode === 'choice' ? options : [] }] };
        await page.goto(`/${book}/cards/`);
        if (mode === 'flip') await page.getByRole('button', { name: 'Show the meaning' }).click();
        await expect(page.locator('.card-definition .katex').first()).toBeAttached();
        if ((await expectNarrow(page, `${card.key} (${mode})`, problems)) > 0) seen++;
      }
    }
    console.log(`${book}: ${cards.length} cards with a formula`);
    expect(seen).toBe(2 * cards.length);
    expect(problems).toEqual([]);
  });
}
