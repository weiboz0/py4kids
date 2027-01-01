/**
 * The aio books' in-class Try-its for the browser tests (plan aio-007 Phase F). A program is one that another
 * hand wrote below the given code (`tools/aio/tests/independent/`), and a short answer is the worked one of
 * `lesson-solutions.ipynb`: the test is their only reader, never the page.
 */
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Locator, Page } from '@playwright/test';
import { allItems, REPO, type Found } from './content';

export const aioTryits = (): Found[] => allItems({ aio: true, tryits: true }).filter((f) => f.item.kind === 'try-it' && f.item.key.startsWith('aio-'));
export const tryitId = (f: Found): string => f.item.key.split('/').at(-1)!;
export const readingPage = (f: Found): string => `/${f.book}/${f.entry}/`;

/** A right program as a student types it, below the given code: of a Try-it by its id, of a practice item by its label. */
export function program(f: Found): string {
  const id = f.item.kind === 'try-it' ? tryitId(f) : f.item.label;
  const script = [
    'import glob, json, runpy, sys',
    "found = [runpy.run_path(p)['SOLUTIONS'] for p in glob.glob('tools/aio/tests/independent/*.py')]",
    'print(json.dumps(next(one[sys.argv[1]][0][1] for one in found if sys.argv[1] in one)))',
  ].join('\n');
  const done = spawnSync('uv', ['run', '--quiet', 'python', '-c', script, id], { cwd: REPO, encoding: 'utf-8' });
  if (done.status !== 0) throw new Error(`no independent solution of ${id}: ${done.stderr}`);
  return JSON.parse(done.stdout) as string;
}

/** The worked answer of a short-answer Try-it. */
export function answer(f: Found): string {
  const path = join(REPO, f.book, 'units', f.entry, 'lesson-solutions.ipynb');
  const { cells } = JSON.parse(readFileSync(path, 'utf-8')) as { cells: { source: string[]; metadata: { tryit?: string } }[] };
  const found = /\*\*Answer:\*\* `([^`]+)`/.exec(cells.find((c) => c.metadata.tryit === tryitId(f))!.source.join(''));
  if (!found) throw new Error(`no worked answer of ${tryitId(f)}`);
  return found[1]!;
}

/** Open the lesson at a Try-it; its practice section. */
export async function openTryit(page: Page, f: Found): Promise<Locator> {
  await page.goto(readingPage(f));
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  const item = page.locator(`article.lesson [data-kind="try-it"] > section.practice-item[data-item-key="${f.item.key}"]`);
  await item.scrollIntoViewIfNeeded();
  return item;
}

/** Type a short answer and press Check; what the page says. */
export async function giveAnswer(item: Locator, typed: string): Promise<string> {
  const verdict = item.locator('[data-result] .verdict');
  await item.locator('[data-result]').evaluate((el) => el.replaceChildren());
  await item.locator('textarea[data-answer]').fill(typed);
  await item.locator('form[data-answer-form] button[type="submit"]').click();
  await verdict.waitFor();
  return (await verdict.textContent()) ?? '';
}
