/**
 * No page is wider than a phone, and no formula sticks out of its line (plan aio-014 Phase C): every page of the
 * six books at 360 and 390 px, in its reading form: without script, so that the practice pages show every item
 * and the slides are a list, with every `<details>` open and every answer that has a formula in its place.
 * The cards are drawn by a script: every definition with a formula is put into the real card, front and back.
 *
 * If a formula fails here, it cannot be broken (`src/lib/math-split.ts`): rewrite it, or make it a display formula.
 */
import { expect, test, type Page } from '@playwright/test';
import { eachCard, mathCards, openEverything, pagesIn, phoneWidth, visit } from './helpers/phone';

const WIDTHS = [360, 390];
/** The books, and the least number of formulas and pieces, of answers and of cards that must be measured. */
const BOOKS: Record<string, { formulas: number; answers: number; cards: number }> = {
  'python-projects': { formulas: 0, answers: 0, cards: 0 },
  'python-concepts': { formulas: 0, answers: 0, cards: 0 },
  'usaco-bronze': { formulas: 0, answers: 0, cards: 0 },
  acsl: { formulas: 5, answers: 0, cards: 0 },
  'aio-ml': { formulas: 12_000, answers: 40, cards: 40 },
  'aio-dl': { formulas: 5_000, answers: 10, cards: 8 },
};

/** Measure at each width; the formulas in `within`, which must be the same ones at each. */
async function expectNarrow(page: Page, where: string, problems: string[], within?: string): Promise<number> {
  const counts: number[] = [];
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 740 });
    const found = await phoneWidth(page, within);
    if (found.over > 0) problems.push(`${where} at ${width}: the page is ${found.over} px too wide`);
    problems.push(...found.out.map((text) => `${where} at ${width}: ${text}`));
    counts.push(found.formulas);
  }
  expect(new Set(counts).size, `${where}: formulas at each width: ${counts.join(', ')}`).toBe(1);
  return counts[0]!;
}

for (const [book, least] of Object.entries(BOOKS)) {
  test.describe(book, () => {
    test.use({ javaScriptEnabled: false });
    test(`${book}: every page fits`, async ({ page }) => {
      test.setTimeout(240_000);
      const pages = pagesIn(`/${book}/`);
      const problems: string[] = [];
      let answers = 0;
      let formulas = 0;
      for (const path of pages) {
        await visit(page, path);
        answers += await openEverything(page, path);
        formulas += await expectNarrow(page, path, problems);
      }
      console.log(`${book}: ${pages.length} pages, ${formulas} formulas and pieces, ${answers} answers`);
      expect(pages.length).toBeGreaterThan(25);
      expect(formulas).toBeGreaterThanOrEqual(least.formulas);
      expect(answers).toBeGreaterThanOrEqual(least.answers);
      expect(problems).toEqual([]);
    });
  });

  const cards = mathCards(book)?.cards.length ?? 0;
  test(`${book}: ${least.cards} or more cards have a formula`, () => {
    if (least.cards === 0) expect(cards, 'add this book to the card test').toBe(0);
    else expect(cards).toBeGreaterThanOrEqual(least.cards);
  });
  if (cards === 0) continue;

  test(`${book}: every card with a formula fits, front and back`, async ({ page }) => {
    test.setTimeout(240_000);
    const problems: string[] = [];
    let formulas = 0;
    const seen = await eachCard(page, book, async (where) => {
      const inside = await expectNarrow(page, where, problems, '.card-definition');
      expect(inside, `${where}: formulas in the definition`).toBeGreaterThan(0);
      formulas += inside;
    });
    console.log(`${book}: ${cards} cards with a formula, ${formulas} formulas and pieces on both sides`);
    expect(seen).toBe(2 * cards);
    expect(problems).toEqual([]);
  });
}
