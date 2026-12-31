/**
 * The aio books on the built site (plan aio-003 Phase F.8), against the REAL exported bundles of
 * aio-ml and aio-dl (their code running is aio-runs.spec.ts's):
 * - an aio-ml lesson reads as titled parts, its code with Run where it runs;
 * - the slides step across a part boundary (each part opens with its title slide), and a reload
 *   resumes on the same slide, as does the book page's Continue link;
 * - a Set A multiple-choice item checks a typed letter (wrong, then right) and shows its answer
 *   after the attempt;
 * - a Set A self-check item unlocks its answer on its checklist alone (there is no Run);
 * - a Set B item never offers an answer (no slot, no answer file);
 * - an aio-dl torch block shows its output (and an output image shows where a block has one), with
 *   no Run button;
 * - a review page's "Self-quiz answers" stay collapsed until opened;
 * - r1-001 (one day) and r2-001 (two days) show their points, grouped by day, with no answer;
 * - the notation page, linked from the book page.
 * Items and blocks are picked from site/content at test time (helpers/content.ts).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Locator, type Page } from '@playwright/test';
import { allItems, CONTENT, type Found } from './helpers/content';
import { open } from './helpers/practice';
import { AIO_BOOKS, stores } from './helpers/site';
import { answerHash, type NormaliseOptions } from '../src/lib/normalise';
import { lessonParts } from '../src/lib/lesson-blocks';
import type { Block, EntryFile } from '../src/lib/types';

const MOCKTEST_LINE = 'Data files and solutions are not provided online.';

const entryOf = (book: string, entry: string): EntryFile =>
  JSON.parse(readFileSync(join(CONTENT, book, 'entries', `${entry}.json`), 'utf-8')) as EntryFile;

const bookEntries = (book: string): EntryFile[] =>
  (JSON.parse(readFileSync(join(CONTENT, book, 'book.json'), 'utf-8')) as { entries: { id: string }[] }).entries.map((r) => entryOf(book, r.id));

const aioItems = (book: string): Found[] => allItems({ aio: true }).filter((f) => f.book === book);

const pick = (book: string, what: string, pred: (f: Found) => boolean): Found => {
  const found = aioItems(book).find(pred);
  if (!found) throw new Error(`${book}: no ${what}`);
  return found;
};

/** The item's label as the practice page shows it: "Set B · proof · core". */
const practiceLabel = (f: Found) => `Set ${f.item.set} · ${f.item.type} · ${f.item.difficulty}`;

const answerUrl = (f: Found) => `${f.page}answer/${f.anchor}.json`;

async function tickAll(item: Locator): Promise<number> {
  const boxes = item.locator('fieldset:is([data-self-check], [data-also-check]) input[type="checkbox"]');
  const count = await boxes.count();
  expect(count).toBeGreaterThan(0);
  for (let i = 0; i < count; i++) {
    const box = boxes.nth(i);
    await box.scrollIntoViewIfNeeded();
    await item.page().locator(`label[for="${await box.getAttribute('id')}"]`).click();
    await expect(box).toBeChecked();
  }
  return count;
}

async function noRun(page: Page): Promise<void> {
  await expect(page.locator('[data-lesson-run], [data-run-item], [data-check-item]')).toHaveCount(0);
}

test('an aio-ml lesson reads as titled parts, its code shown with Run', async ({ page }) => {
  const book = 'aio-ml';
  const unit = AIO_BOOKS[book]!.lesson;
  const parts = lessonParts(entryOf(book, unit).lesson);
  expect(parts.length).toBeGreaterThan(1);
  await page.goto(`/${book}/`);
  await page.locator(`a.contents-title[href="/${book}/${unit}/"]`).click();
  await expect(page).toHaveURL(`/${book}/${unit}/`);
  const headings = page.locator('article.lesson h2.lesson-part-title');
  await expect(headings).toHaveText(parts.map((p) => p.title!));
  await expect(page.locator('[data-read-only]')).toHaveCount(0);
  // The second part's first block follows its heading.
  const second = parts[1]!;
  const firstBlock = page.locator(`article.lesson [data-key="${second.blocks[0]!.key}"]`);
  await firstBlock.scrollIntoViewIfNeeded();
  await expect(firstBlock).toBeVisible();
  // A code block is shown, highlighted, with its Run.
  const code = parts.flatMap((p) => p.blocks).find((b) => b.type === 'code')!;
  const holder = page.locator(`article.lesson [data-key="${code.key}"]`);
  expect(code.runnable).toBe(true);
  await expect(holder).not.toHaveClass(/block-read-only/);
  await expect(holder.locator('pre.shiki')).toBeVisible();
  await expect(holder.locator('[data-lesson-run]')).toBeVisible();
  await expect(page.locator('article.lesson')).toHaveAttribute('data-runner-packages', 'matplotlib,numpy');
});

test('the slides step across a part boundary, and a reload resumes on the same slide', async ({ page }) => {
  const book = 'aio-ml';
  const unit = AIO_BOOKS[book]!.lesson;
  const parts = lessonParts(entryOf(book, unit).lesson);
  await page.goto(`/${book}/${unit}/slides/`);
  await expect(page.locator('.deck[data-deck]')).toHaveClass(/is-live/);
  const titleSlides = await page.locator('li.slide').evaluateAll((slides) =>
    slides.map((s, i) => (s.querySelector('.slide-part-title') ? i + 1 : 0)).filter((n) => n > 0),
  );
  // One title slide per part, the first slide first.
  expect(titleSlides.length).toBe(parts.filter((p) => p.blocks.length > 0).length);
  expect(titleSlides[0]).toBe(1);
  const boundary = titleSlides[1]!;
  const visible = page.locator('li.slide:not([hidden])');
  await page.goto(`/${book}/${unit}/slides/#${boundary - 1}`);
  await expect(page).toHaveURL(new RegExp(`#${boundary - 1}$`));
  // The last slide of part 1 holds no part title.
  await expect(visible.locator('.slide-part-title')).toHaveCount(0);
  await page.keyboard.press('ArrowRight');
  await expect(page).toHaveURL(new RegExp(`#${boundary}$`));
  await expect(visible.locator('.slide-part-title')).toHaveText(parts[1]!.title!);
  await page.keyboard.press('ArrowRight');
  await expect(page).toHaveURL(new RegExp(`#${boundary + 1}$`));
  await expect(visible.locator('.slide-part-title')).toHaveCount(0);

  // The position is stored; a reload shows the same slide, and the book page's Continue link leads back.
  const href = `/${book}/${unit}/slides/#${boundary + 1}`;
  await expect.poll(async () => (await stores(page)).resume?.find((r) => r.book === book)?.href).toBe(href);
  await page.reload();
  await expect(page.locator('.deck[data-deck]')).toHaveClass(/is-live/);
  await expect(page).toHaveURL(new RegExp(`#${boundary + 1}$`));
  await expect(page.locator('[data-deck-current]')).toHaveText(String(boundary + 1));
  await page.goto(`/${book}/`);
  const resume = page.locator(`[data-resume-book="${book}"]`);
  await expect(resume).toBeVisible();
  await expect(resume.locator('a')).toHaveAttribute('href', href);
});

test('a Set A multiple-choice item: a wrong letter, then the right one, and its answer after the attempt', async ({ page }) => {
  const found = pick('aio-ml', 'Set A MC item', (f) => f.item.kind === 'practice' && f.item.set === 'A' && f.item.check.kind === 'answer' && f.item.answer_visibility === 'after-attempt');
  const check = found.item.check as { hash: string; answer_format: NormaliseOptions };
  let right = '';
  for (const letter of ['A', 'B', 'C', 'D', 'E']) {
    if ((await answerHash(found.item.key, letter, check.answer_format)) === check.hash) right = letter;
  }
  expect(right, `${found.item.key}: its key is one letter A–E`).not.toBe('');
  const wrong = ['A', 'B', 'C', 'D', 'E'].find((l) => l !== right)!;

  const item = await open(page, found);
  await expect(item.locator('[data-practice-label]')).toHaveText(practiceLabel(found));
  // Nothing here is code to run, so there is nothing to say about running it.
  await expect(item.locator('[data-read-only], [data-run-item], [data-check-item]')).toHaveCount(0);
  const slot = item.locator('[data-answer-slot]');
  await expect(slot).toBeHidden();
  const field = item.locator('textarea[data-answer]');
  const submit = item.locator('form[data-answer-form] button[type="submit"]:not([hidden])');
  await field.fill(wrong.toLowerCase());
  await submit.click();
  await expect(item.locator('[data-result] .verdict')).toHaveText(/^Not yet/);
  // The attempt unlocks the answer.
  await expect(slot).toBeVisible();
  await expect(slot.locator('.answer-heading')).toHaveText('Answer');
  await field.fill(right);
  await submit.click();
  await expect(item.locator('[data-result] .verdict')).toHaveText('Correct.');
  const events = (await stores(page)).events!.filter((e) => e.item_key === found.item.key);
  expect(events.map((e) => `${e.kind} ${e.result}`)).toEqual(expect.arrayContaining(['exercise fail', 'exercise pass']));
});

test('a Set A self-check item unlocks its answer on its checklist alone (no Run)', async ({ page }) => {
  const found = pick('aio-ml', 'Set A read-only self-check item with an answer', (f) =>
    f.item.runnable === false && f.item.kind === 'practice' && f.item.set === 'A' && f.item.check.kind === 'self-check' && f.item.answer_visibility === 'after-attempt');
  const item = await open(page, found);
  await expect(item).toHaveAttribute('data-unlock', 'checklist');
  await expect(item.locator('[data-practice-label]')).toHaveText(practiceLabel(found));
  await expect(item.locator('[data-run-item], [data-check-item]')).toHaveCount(0);
  if (found.item.starter.trim() !== '') await expect(item.locator('textarea[data-scratch]')).toHaveValue(found.item.starter);
  const slot = item.locator('[data-answer-slot]');
  await expect(slot).toBeHidden();
  const count = await tickAll(item);
  await expect(slot).toBeVisible();
  await expect(slot.locator('.answer-body')).not.toBeEmpty();
  // The ticks are saved; a reload restores them and the answer opens again.
  await expect
    .poll(async () => (await stores(page)).events!.filter((e) => e.item_key === found.item.key && e.kind === 'self-check').length)
    .toBeGreaterThanOrEqual(count);
  const again = await open(page, found);
  await expect(again.locator('[data-answer-slot]')).toBeVisible();
});

test('a Set B item never offers an answer', async ({ page, request }) => {
  const found = pick('aio-ml', 'Set B item', (f) => f.item.kind === 'practice' && f.item.set === 'B');
  expect(found.item.answer_visibility).toBe('none');
  const item = await open(page, found);
  await expect(item.locator('[data-practice-label]')).toHaveText(practiceLabel(found));
  await expect(item).not.toHaveAttribute('data-answer-href');
  await expect(item.locator('[data-answer-slot]')).toHaveCount(0);
  await tickAll(item);
  await expect(item.locator('[data-answer-slot], .answer-heading')).toHaveCount(0);
  expect((await request.get(answerUrl(found))).status()).toBe(404);
});

test('an aio-dl torch block shows its output with no Run button, and an output image shows where a block has one', async ({ page }) => {
  let torch: { entry: string; block: Block } | null = null;
  for (const entry of bookEntries('aio-dl')) {
    const block = lessonParts(entry.lesson).flatMap((p) => p.blocks).find((b) => b.type === 'code' && b.runnable === false && /\btorch\b/.test(b.code ?? '') && (b.output ?? '').trim() !== '');
    if (block) {
      torch = { entry: entry.entry.id, block };
      break;
    }
  }
  expect(torch, 'an aio-dl torch block with an output').not.toBeNull();
  await page.goto(`/aio-dl/${torch!.entry}/`);
  const holder = page.locator(`article.lesson [data-key="${torch!.block.key}"]`);
  await holder.scrollIntoViewIfNeeded();
  await expect(holder).toHaveClass(/block-read-only/);
  await expect(holder.locator('[data-lesson-run]')).toHaveCount(0);
  const firstLine = torch!.block.output!.split('\n').find((l) => l.trim() !== '')!.trim();
  await expect(holder.locator('.io-output')).toContainText(firstLine);

  let pictured: { book: string; entry: string; block: Block } | null = null;
  for (const book of Object.keys(AIO_BOOKS)) {
    for (const entry of bookEntries(book)) {
      const block = lessonParts(entry.lesson).flatMap((p) => p.blocks).find((b) => (b.images ?? []).length > 0);
      if (block) {
        pictured = { book, entry: entry.entry.id, block };
        break;
      }
    }
    if (pictured) break;
  }
  expect(pictured, 'an aio block with an output image').not.toBeNull();
  await page.goto(`/${pictured!.book}/${pictured!.entry}/`);
  const img = page.locator(`article.lesson [data-key="${pictured!.block.key}"] img.output-image`).first();
  await img.scrollIntoViewIfNeeded();
  await expect(img).toHaveAttribute('alt', 'Output of the code above');
  await expect(img).toHaveAttribute('loading', 'lazy');
  await expect.poll(() => img.evaluate((el) => (el as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
});

test('a review page keeps its "Self-quiz answers" collapsed until opened', async ({ page }) => {
  let target: { book: string; entry: string; block: Block } | null = null;
  for (const book of Object.keys(AIO_BOOKS)) {
    for (const entry of bookEntries(book)) {
      const block = entry.review?.blocks.find((b) => b.type === 'answer-reveal' && (b.summary ?? '').startsWith('Self-quiz answers'));
      if (block) {
        target = { book, entry: entry.entry.id, block };
        break;
      }
    }
    if (target) break;
  }
  expect(target, 'a review with "Self-quiz answers"').not.toBeNull();
  const { book, entry, block } = target!;
  await page.goto(`/${book}/${entry}/`);
  await page.locator('[data-review-link]').first().click();
  await expect(page).toHaveURL(`/${book}/${entry}/review/`);
  const reveal = page.locator(`details.block-answer-reveal[data-key="${block.key}"]`);
  await reveal.scrollIntoViewIfNeeded();
  await expect(reveal.locator('summary')).toHaveText(block.summary!);
  await expect(reveal).not.toHaveAttribute('open');
  await expect(reveal.locator('.reveal-body')).toBeHidden();
  await reveal.locator('summary').click();
  await expect(reveal).toHaveAttribute('open');
  await expect(reveal.locator('.reveal-body')).toBeVisible();
});

for (const [book, test_] of [['aio-ml', 'r1-001'], ['aio-dl', 'r2-001']] as const) {
  test(`mock test ${test_}: points, grouped by day, attemptable as self-check, with no answer`, async ({ page, request }) => {
    const data = entryOf(book, test_);
    const info = data.mocktest!;
    await page.goto(`/${book}/`);
    await page.locator(`a.contents-title[href="/${book}/${test_}/"]`).click();
    await expect(page).toHaveURL(`/${book}/${test_}/`);
    await expect(page.locator('[data-mocktest-total]')).toHaveText(`${info.total_points} points`);
    await expect(page.locator('[data-mocktest-note]')).toHaveText(MOCKTEST_LINE);
    const days = page.locator('section.mocktest-day');
    if (info.days.length === 1) {
      await expect(days).toHaveCount(1);
      await expect(days.locator(':scope > h2')).toHaveText('Problems');
      await expect(page.locator('section.mocktest-day > h2', { hasText: /^Day / })).toHaveCount(0);
    } else {
      await expect(days.locator(':scope > h2')).toHaveText(info.days.map((d) => `Day ${d.day} (${d.duration_minutes} minutes)`));
      for (const d of info.days) {
        const keys = data.items.filter((i) => i.day === d.day).map((i) => i.key);
        expect(keys.length, `day ${d.day} has problems`).toBeGreaterThan(0);
        await expect(page.locator(`section.mocktest-day[data-mocktest-day="${d.day}"] section.practice-item`)).toHaveCount(keys.length);
      }
    }
    const items = page.locator('section.practice-item');
    await expect(items).toHaveCount(data.items.length);
    for (const [i, item] of data.items.entries()) {
      const section = page.locator(`section.practice-item[data-item-key="${item.key}"]`);
      await expect(section.locator('[data-points]')).toHaveText(`${item.points} point${item.points === 1 ? '' : 's'}`);
      await expect(section).toHaveAttribute('data-check-kind', 'self-check');
      if (i === 0) {
        // Attemptable: its checklist ticks (and saves), and still no answer appears.
        await tickAll(section);
        await expect.poll(async () => (await stores(page)).events!.some((e) => e.item_key === item.key && e.kind === 'self-check')).toBe(true);
      }
    }
    await expect(page.locator('[data-answer-slot], .answer-heading, [data-answer-href]')).toHaveCount(0);
    await noRun(page);
    // No answer file exists for any problem.
    for (const found of aioItems(book).filter((f) => f.entry === test_)) {
      expect((await request.get(answerUrl(found))).status(), found.item.key).toBe(404);
    }
  });
}

test('the notation page, linked from the book page', async ({ page }) => {
  for (const book of Object.keys(AIO_BOOKS)) {
    const notation = (JSON.parse(readFileSync(join(CONTENT, book, 'book.json'), 'utf-8')) as { notation_md?: string }).notation_md ?? '';
    expect(notation.trim(), `${book} has a notation page`).not.toBe('');
    await page.goto(`/${book}/`);
    await page.locator('.book-tools a', { hasText: 'Notation' }).click();
    await expect(page).toHaveURL(`/${book}/notation/`);
    await expect(page.locator('article[data-notation] h1').first()).toBeVisible();
    expect(await page.locator('article[data-notation] math').count()).toBeGreaterThan(0);
  }
});
