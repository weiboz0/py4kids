/** Running aio-ml's code on its own pages (plan aio-005 Phase E), its blocks and items picked from the bundle. */
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, type Locator, type Page } from '@playwright/test';
import { lessonParts, type LessonPart } from '../../src/lib/lesson-blocks';
import type { Block, EntryFile } from '../../src/lib/types';
import { allItems, CONTENT, type Found } from './content';
import { open, setCode } from './practice';

export interface AioBlock {
  book: string;
  entry: string;
  /** The part's place in the lesson. */
  part: number;
  block: Block;
}

const entries = (book: string): EntryFile[] => {
  const dir = join(CONTENT, book, 'entries');
  return readdirSync(dir).sort().map((f) => JSON.parse(readFileSync(join(dir, f), 'utf-8')) as EntryFile);
};
export const partsOf = (book: string, entry: string): LessonPart[] => lessonParts(entries(book).find((e) => e.entry.id === entry)!.lesson);

/** The first code block of `book` for which `pred` holds (`entry`: only of units with that prefix). */
export function aioBlock(what: string, pred: (b: Block, part: number) => boolean, entry = '', book = 'aio-ml'): AioBlock {
  for (const e of entries(book)) {
    if (!e.entry.id.startsWith(entry)) continue;
    for (const [part, { blocks }] of lessonParts(e.lesson).entries()) {
      const block = blocks.find((b) => b.type === 'code' && pred(b, part));
      if (block) return { book, entry: e.entry.id, part, block };
    }
  }
  throw new Error(`${book}: no block: ${what}`);
}

export const NUMPY = aioRunnable('a numpy block', (b) => b.packages!.join() === 'numpy' && b.prelude.length > 0 && /^\S.*\n?$/.test(b.output ?? ''), '01-F1');
export const FIT = aioRunnable('a scikit-learn fit', (b) => /\.fit\(/.test(b.code!) && b.packages!.includes('scikit-learn'), '19-C12');
export const PLOT = aioRunnable('a plot', (b) => (b.images ?? []).length === 1);

function aioRunnable(what: string, pred: (b: Block) => boolean, entry = ''): () => AioBlock {
  return () => aioBlock(what, (b) => b.runnable === true && pred(b), entry);
}

/** The practice item that reads its unit's data file. */
export const fileItem = (): Found => {
  const found = allItems({ aio: true }).find((f) => f.item.label === 'C4-p05');
  if (!found) throw new Error('no item C4-p05');
  return found;
};

export const holderOf = (page: Page, b: AioBlock): Locator => page.locator(`article.lesson [data-key="${b.block.key}"]`);
export const outputOf = (holder: Locator) => holder.locator('[data-run-output]');

/** Press Run on a block of the open lesson and wait until its run has ended; returns its output region. */
export async function runBlock(page: Page, b: AioBlock, timeout = 90_000): Promise<Locator> {
  const holder = holderOf(page, b);
  await holder.scrollIntoViewIfNeeded();
  const button = holder.locator('[data-lesson-run]');
  // (The click itself disables it, and a warm run is over before that could be seen.)
  await button.click();
  await expect(button).toBeEnabled({ timeout });
  return outputOf(holder);
}

/** Open the lesson of `b`, run it, and expect no error: its output region. */
export async function openAndRun(page: Page, b: AioBlock): Promise<Locator> {
  await page.goto(`/${b.book}/${b.entry}/`);
  const out = await runBlock(page, b);
  await expect(out.locator('.io-error, .runner-unavailable'), await out.innerText()).toHaveCount(0);
  return out;
}

/** Are a plot's pixels there (more than one colour on its canvas)? */
export const drawn = (canvas: Locator) =>
  canvas.evaluate((c: HTMLCanvasElement) => {
    const { data } = c.getContext('2d')!.getImageData(0, 0, c.width, c.height);
    const colours = new Set<number>();
    for (let i = 0; i < data.length && colours.size < 3; i += 4) colours.add((data[i]! << 16) | (data[i + 1]! << 8) | data[i + 2]!);
    return colours.size > 1;
  });

/** Run `code` in an item's editor; its result region, once the run has ended. */
export async function runInItem(page: Page, found: Found, code: string): Promise<Locator> {
  const item = await open(page, found);
  await setCode(page, item, code);
  const button = item.locator('[data-run-item]');
  await button.click();
  await expect(button).toBeEnabled({ timeout: 90_000 });
  return item.locator('[data-result]');
}

/**
 * On aio-ml's own pages: a numpy block, a scikit-learn fit, a plot and a practice item that reads its
 * data file (plan aio-005 Phase F). Online or offline.
 */
export async function aioCodeRuns(page: Page): Promise<void> {
  const numpy = NUMPY();
  await expect((await openAndRun(page, numpy)).locator('.io-output code')).toHaveText(numpy.block.output!.trimEnd());
  await openAndRun(page, FIT());
  const plots = (await openAndRun(page, PLOT())).locator('canvas.run-plot');
  await expect(plots).toHaveCount(1);
  await expect.poll(() => drawn(plots)).toBe(true);
  const result = await runInItem(page, fileItem(), 'import pandas as pd\nprint(len(pd.read_csv("data/beans.csv")))\n');
  await expect(result.locator('.io-output code')).toHaveText('90');
}
