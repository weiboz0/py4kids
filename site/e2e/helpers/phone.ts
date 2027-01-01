/** The pages and cards with formulas, and what is too wide on a phone (plan aio-014 Phase C). */
import { expect, type Page } from '@playwright/test';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { DeckConceptCard, DeckProjection } from '../../src/lib/cards';
import type { ClientAnswer } from '../../src/lib/check-model';
import { DIST } from './env';

const MATHS = '<math';

/** The pages below a folder of the build. */
export const pagesIn = (path: string): string[] =>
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

/** Go to a page of the build: it is served, and it is the one meant. The titles of the pages all differ. */
export async function visit(page: Page, path: string): Promise<void> {
  const title = /<title>([^<]*)<\/title>/.exec(readFileSync(join(DIST, path, 'index.html'), 'utf-8'))![1]!;
  const response = await page.goto(path);
  expect(response?.status(), path).toBe(200);
  expect(new URL(page.url()).pathname, path).toBe(path);
  // As the browser decodes it; without script the page can still be read from here.
  expect(await page.evaluate((html) => new DOMParser().parseFromString(html, 'text/html').title === document.title, `<title>${title}</title>`), `the title of ${path}`).toBe(true);
}

/** Open every `<details>`, and put every answer with a formula in its place; how many answers there are. */
export async function openEverything(page: Page, path: string): Promise<number> {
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
  return placed;
}

/** The cards of a book whose definition has a formula. */
export function mathCards(book: string): { deck: DeckProjection; cards: DeckConceptCard[] } | null {
  const file = join(DIST, book, 'cards', 'deck.json');
  if (!existsSync(file)) return null;
  const deck = JSON.parse(readFileSync(file, 'utf-8')) as DeckProjection;
  const cards = deck.cards.filter((card): card is DeckConceptCard => card.kind === 'concept' && card.definition_html.includes(MATHS));
  return cards.length > 0 ? { deck, cards } : null;
}

/** Show each of these cards in the real deck, its definition on the front (`choice`) and on the back (`flip`). */
export async function eachCard(page: Page, book: string, look: (where: string, card: DeckConceptCard) => Promise<void>): Promise<number> {
  const { deck, cards } = mathCards(book)!;
  let shown: DeckProjection = deck;
  let seen = 0;
  await page.route(`**/${book}/cards/deck.json`, (route) => route.fulfill({ json: shown }));
  for (const card of cards) {
    for (const mode of ['choice', 'flip'] as const) {
      const options = card.options.length > 0 ? card.options : [card.term, 'Another term'];
      shown = { ...deck, cards: [{ ...card, mode, options: mode === 'choice' ? options : [] }] };
      await visit(page, `/${book}/cards/`);
      if (mode === 'flip') {
        await expect(page.locator('.card-term')).toHaveText(card.term);
        await page.getByRole('button', { name: 'Show the meaning' }).click();
      }
      // The definition of this card, and not of another.
      const drawn = page.locator('.card-definition');
      await expect(drawn).toHaveCount(1);
      expect(
        await drawn.evaluate((el, html) => {
          const wanted = document.createElement('blockquote');
          wanted.innerHTML = html;
          return el.innerHTML === wanted.innerHTML;
        }, card.definition_html),
        card.key,
      ).toBe(true);
      await look(`${card.key} (${mode})`, card);
      seen++;
    }
  }
  return seen;
}

export interface PhoneWidth {
  /** How far the page is wider than the screen, in px. */
  over: number;
  /** The formulas that stick out of the box of their line: how far, and their TeX. */
  out: string[];
  /** How many formulas were measured in `within`: a piece, or a formula that stays whole, counts as one. */
  formulas: number;
}

/**
 * Everything is measured by what is drawn: a `<math>` box can be narrower than its glyphs. The hidden whole of
 * a split formula is no part of the page for the eye, and tables and display formulas scroll in their own box.
 */
export const phoneWidth = (page: Page, within = 'body'): Promise<PhoneWidth> =>
  page.evaluate((scope) => {
    const root = document.documentElement;
    const out: string[] = [];
    let formulas = 0;
    for (const math of document.querySelectorAll(`${scope} .katex math:not([display="block"])`)) {
      if (math.closest('.math-whole, .table-wrap') || math.getClientRects().length === 0) continue;
      formulas++;
      let right = -Infinity;
      for (const glyph of math.querySelectorAll('mo, mi, mn, mtext, msqrt')) {
        if (glyph.textContent!.replace(/[\s\u2061]/g, '') !== '') right = Math.max(right, glyph.getBoundingClientRect().right);
      }
      let box = math.parentElement!;
      while (getComputedStyle(box).display.startsWith('inline')) box = box.parentElement!;
      const style = getComputedStyle(box);
      const edge = box.getBoundingClientRect().right - parseFloat(style.paddingRight) - parseFloat(style.borderRightWidth);
      if (right > edge + 1) {
        const tex = math.closest('.katex')!.querySelector('annotation')?.textContent ?? '';
        out.push(`${Math.round(right - edge)} px: ${math.textContent!.slice(0, 40)} of ${tex}`);
      }
    }
    return { over: root.scrollWidth - root.clientWidth, out, formulas };
  }, within);
