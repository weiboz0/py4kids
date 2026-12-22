/**
 * ACSL's in-class Try-its in a real browser (plan acsl-tryit-001 Phase C, "Playwright"), each in its
 * unit's reading view (`/acsl/<unit>/`), keyed by selector (`[data-kind="try-it"]`):
 *
 * - every program Try-it (a `stdin-cases` item, line-exact) scores N/N with its reference solution
 *   and lower with its starter alone;
 * - each program Try-it rejects an output that differs from the expected one only by an extra
 *   leading space on its first line (the line-exact rule: ` 7` is not `7`), and the exact output passes;
 * - a program Try-it's panel shows its public sample (case 1), and before a Check neither the page
 *   nor the check projection holds a hidden case's expected output;
 * - every `answer` Try-it shows a typed box and no "Starter (read-only)" block, accepts its answer
 *   and rejects a wrong one, and its answer is not in the page before a Check;
 * - the concept strip and the mastery map move after a Try-it pass;
 * - axe on an ACSL lesson with Try-its, in both themes.
 *
 * The reference solutions and answers are read from the repository's `lesson-solutions.ipynb` at
 * test time (the `stdin-case` code cell after the `tryit: <id>` heading, or that heading's
 * `**Answer:** `…`` line): the test is their only reader, never the page.
 */
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Locator, type Page } from '@playwright/test';
import { CASE_KEYS, CASES_CHECK_KEYS } from '../src/lib/check-model';
import { allItems, cpython, lookupProgram, REPO, type Found } from './helpers/content';
import { caseRows, check, setCode } from './helpers/practice';

test.describe.configure({ mode: 'parallel' });

const BOOK = 'acsl';
const tryits = allItems({ tryits: true }).filter((f) => f.book === BOOK && f.item.kind === 'try-it');
const programs = tryits.filter((f) => f.item.check.kind === 'stdin-cases');
const answers = tryits.filter((f) => f.item.check.kind === 'answer');

const tryitId = (f: Found) => f.item.key.split('/').at(-1)!;

interface NbCell {
  cell_type: string;
  source: string | string[];
  metadata?: { tryit?: string; tags?: string[] };
}
const text = (s: string | string[]) => (Array.isArray(s) ? s.join('') : s);

/** The Try-it's solution heading cell and the cells after it, from `lesson-solutions.ipynb`. */
function solutionCells(f: Found): { heading: NbCell; after: NbCell[] } {
  const path = join(REPO, BOOK, 'units', f.entry, 'lesson-solutions.ipynb');
  const nb = JSON.parse(readFileSync(path, 'utf-8')) as { cells: NbCell[] };
  const at = nb.cells.findIndex((c) => c.cell_type === 'markdown' && c.metadata?.tryit === tryitId(f));
  if (at < 0) throw new Error(`no solution heading for ${f.item.key}`);
  return { heading: nb.cells[at]!, after: nb.cells.slice(at + 1) };
}

/** A program Try-it's reference solution: the `stdin-case` code cell after its heading. */
function solution(f: Found): string {
  const cell = solutionCells(f).after.find((c) => c.cell_type === 'code');
  if (!cell || !(cell.metadata?.tags ?? []).includes('stdin-case')) throw new Error(`no stdin-case solution for ${f.item.key}`);
  return text(cell.source);
}

/** An `answer` Try-it's canonical answer: the heading's one `**Answer:** `…`` line. */
function answerOf(f: Found): string {
  const found = [...text(solutionCells(f).heading.source).matchAll(/\*\*Answer:\*\* `([^`]*)`/g)];
  if (found.length !== 1) throw new Error(`${f.item.key}: ${found.length} answer lines`);
  return found[0]![1]!;
}

/** Each case's stdin text, as the judge feeds it. */
const inputsOf = (f: Found) => f.item.cases!.map((c) => `${c.stdin!.join('\n')}\n`);

/** Each case's expected output: the reference solution under CPython (the test reads the repo). */
function expectedOutputs(f: Found): string[] {
  const script = [
    'import json, subprocess, sys',
    `code = ${JSON.stringify(solution(f))}`,
    `cases = json.loads(${JSON.stringify(JSON.stringify(inputsOf(f)))})`,
    'print(json.dumps([subprocess.run([sys.executable, "-c", code], input=c, capture_output=True, text=True, check=True).stdout for c in cases]))',
  ].join('\n');
  return JSON.parse(cpython(script)) as string[];
}

/** Open the Try-it's reading view at its panel and return its practice section. */
async function openTryit(page: Page, f: Found): Promise<Locator> {
  await page.goto(`/${f.book}/${f.entry}/`);
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  const item = page.locator(`[data-kind="try-it"] section.practice-item[data-item-key="${f.item.key}"]`);
  await item.scrollIntoViewIfNeeded();
  return item;
}

async function submitAnswer(item: Locator, typed: string): Promise<string> {
  await item.locator('[data-answer]').fill(typed);
  await item.locator('[data-answer-form] button[type="submit"]:not([hidden])').click();
  const verdict = item.locator('[data-result] .verdict');
  await verdict.waitFor();
  return (await verdict.textContent()) ?? '';
}

test('ACSL ships 19 Try-its: 5 program Try-its of 12 line-exact cases and 14 answer Try-its', () => {
  expect(tryits).toHaveLength(19);
  expect(programs.map(tryitId).sort()).toEqual(['u00t01', 'u00t02', 'u00t03', 'u00t04', 'u03t03']);
  expect(answers).toHaveLength(14);
  for (const f of programs) {
    expect(f.item.cases, f.item.key).toHaveLength(12);
    f.item.cases!.forEach((c, i) => expect(c.n, `${f.item.key} case ${i + 1}`).toBe(i + 1));
    expect(f.item.key).toBe(`acsl/${f.entry}/lesson/${tryitId(f)}`);
  }
  for (const f of answers) expect(f.item.starter ?? '', f.item.key).toBe('');
});

// ---------------------------------------------------------------------------------------------
// Program Try-its.

for (const f of programs) {
  test.describe(`the program Try-it ${tryitId(f)} (${f.entry})`, () => {
    test('its reference solution scores N/N in the reading-view panel, and its starter alone does not', async ({ page }) => {
      test.setTimeout(360_000);
      const n = f.item.cases!.length;
      const item = await openTryit(page, f);
      const panel = item.locator('xpath=..');
      await expect(panel).toHaveAttribute('data-kind', 'try-it');
      await expect(panel.locator('> .panel-label')).toHaveText('Try it');
      await expect(item).toHaveAttribute('data-cases', String(n));

      // The starter is what the editor opens with.
      await item.locator('[data-work]').scrollIntoViewIfNeeded();
      await item.locator('[data-work][data-editor-ready]').waitFor();
      const starter = f.item.starter ?? '';
      await setCode(page, item, starter);
      const starterVerdict = await check(item, 150_000);
      expect(starterVerdict).toMatch(new RegExp(`^\\d+/${n} cases passed`));
      expect(starterVerdict).not.toBe(`${n}/${n} cases passed (100%).`);

      await setCode(page, item, solution(f));
      expect(await check(item, 150_000)).toBe(`${n}/${n} cases passed (100%).`);
      expect(await caseRows(item)).toHaveLength(n);
      await expect(item.locator('.how-checked')).toContainText('line by line');
    });

    test('an output with one extra leading space is rejected (line-exact), and the exact output passes', async ({ page }) => {
      test.setTimeout(360_000);
      const n = f.item.cases!.length;
      const inputs = inputsOf(f);
      const expected = expectedOutputs(f);
      for (const out of expected) expect(out.trim().length, `${f.item.key}: a non-empty output`).toBeGreaterThan(0);
      const item = await openTryit(page, f);
      await setCode(page, item, lookupProgram(Object.fromEntries(inputs.map((t, i) => [t, ` ${expected[i]!}`]))));
      expect(await check(item, 150_000)).toBe(`0/${n} cases passed (0%).`);
      await setCode(page, item, lookupProgram(Object.fromEntries(inputs.map((t, i) => [t, expected[i]!]))));
      expect(await check(item, 150_000)).toBe(`${n}/${n} cases passed (100%).`);
    });
  });
}

test('a program Try-it shows its public sample, and no hidden case output is in the page or its projection before a Check', async ({ page }) => {
  test.setTimeout(180_000);
  const problems: string[] = [];
  for (const f of programs) {
    const expected = expectedOutputs(f);
    const item = await openTryit(page, f);
    const statement = ((await item.locator('.statement').textContent()) ?? '').replace(/\s+/g, ' ');
    const flat = (s: string) => s.trim().replace(/\s+/g, ' ');
    // The public sample: case 1's input lines and its expected output.
    for (const line of f.item.cases![0]!.stdin!) if (!statement.includes(flat(line))) problems.push(`${f.item.key}: sample input line ${JSON.stringify(line)} not shown`);
    if (!statement.includes(flat(expected[0]!))) problems.push(`${f.item.key}: sample output not shown`);
    // No hidden output (cases 2-N) in the page, unless that text is also a shown input, the sample,
    // or a fixed output the statement itself names (u00t04's "If there is no way at all, print `NONE`").
    const html = await page.content();
    const shown = [...f.item.cases!.flatMap((c) => c.stdin!), expected[0]!, statement].map(flat).join('\n');
    for (let i = 1; i < expected.length; i++) {
      const out = expected[i]!.trim();
      if (out.length < 4 || shown.includes(flat(out))) continue;
      if (html.includes(out)) problems.push(`${f.item.key}: case ${i + 1}'s expected output ${JSON.stringify(out)} in the page`);
    }
    // The check projection: hashes only.
    const href = (await item.getAttribute('data-check-href'))!;
    const projection = (await (await page.request.get(href)).json()) as Record<string, unknown>;
    if (projection.kind !== 'cases') problems.push(`${f.item.key}: kind ${String(projection.kind)}`);
    for (const key of Object.keys(projection)) if (!(CASES_CHECK_KEYS as readonly string[]).includes(key)) problems.push(`${f.item.key}: ${key}`);
    for (const c of projection.cases as Record<string, unknown>[]) {
      for (const key of Object.keys(c)) if (!(CASE_KEYS as readonly string[]).includes(key)) problems.push(`${f.item.key} case ${String(c.n)}: ${key}`);
    }
    if ((projection.format as { whitespace?: string }).whitespace !== 'lines') problems.push(`${f.item.key}: format not line-exact`);
    const raw = JSON.stringify(projection);
    for (let i = 1; i < expected.length; i++) {
      const out = expected[i]!.trim();
      if (out.length >= 4 && !shown.includes(flat(out)) && raw.includes(out)) problems.push(`${f.item.key}: case ${i + 1}'s output in the projection`);
    }
  }
  expect(problems).toEqual([]);
});

// ---------------------------------------------------------------------------------------------
// Short-answer Try-its.

for (const f of answers) {
  test(`the answer Try-it ${tryitId(f)} (${f.entry}): a typed box, no starter block; its answer passes, a wrong one fails`, async ({ page }) => {
    const answer = answerOf(f);
    const item = await openTryit(page, f);
    const panel = item.locator('xpath=..');
    await expect(panel).toHaveAttribute('data-kind', 'try-it');
    await expect(item).toHaveAttribute('data-check-kind', 'answer');
    await expect(item.locator('[data-answer-form] [data-answer]')).toBeVisible();
    await expect(item.locator('.starter')).toHaveCount(0);
    await expect(item.getByText('Starter (read-only)')).toHaveCount(0);
    await expect(item.locator('[data-work]')).toHaveCount(0);
    // The answer is not in the panel before a Check (a one- or two-character answer may occur by chance).
    if (answer.length >= 3) expect(((await item.textContent()) ?? '').includes(answer), `${f.item.key}: the answer in its panel`).toBe(false);

    expect(await submitAnswer(item, `${answer}9zq`)).not.toBe('Correct.');
    expect(await submitAnswer(item, answer)).toBe('Correct.');
  });
}

// ---------------------------------------------------------------------------------------------
// The concept strip and the mastery map move after a Try-it pass.

const stripRow = (page: Page, id: string) => page.locator(`[data-concept-strip] [data-strip-concept="${id}"]`);

async function mapPct(page: Page, concept: string) {
  await page.goto(`/${BOOK}/`);
  await page.locator('[data-mastery][data-ready]').waitFor({ state: 'attached' });
  return page.locator(`[data-mastery] [data-concept="${concept}"] [data-mastery-pct]`);
}

for (const [what, pick] of [
  ['a program Try-it', () => programs.find((f) => f.item.concepts.length > 0)!],
  ['an answer Try-it', () => answers.find((f) => f.item.concepts.length > 0)!],
] as const) {
  test(`passing ${what} moves the concept strip and the mastery map`, async ({ page }) => {
    test.setTimeout(240_000);
    const f = pick();
    const concept = f.item.concepts[0]!;
    await page.goto(`/${BOOK}/${f.entry}/`);
    await page.locator('[data-concept-strip][data-ready]').waitFor({ state: 'attached' });
    await expect(stripRow(page, concept)).toHaveCount(1);
    await expect(stripRow(page, concept)).not.toHaveAttribute('data-state', 'percent');
    await expect(await mapPct(page, concept)).not.toHaveText(/^[1-9]\d*%$/);

    const item = await openTryit(page, f);
    if (f.item.check.kind === 'answer') {
      expect(await submitAnswer(item, answerOf(f))).toBe('Correct.');
    } else {
      await setCode(page, item, solution(f));
      const n = f.item.cases!.length;
      expect(await check(item, 150_000)).toBe(`${n}/${n} cases passed (100%).`);
    }
    await page.goto(`/${BOOK}/${f.entry}/`);
    await page.locator('[data-concept-strip][data-ready]').waitFor({ state: 'attached' });
    await expect(stripRow(page, concept)).toHaveAttribute('data-state', 'percent');
    await expect(await mapPct(page, concept)).toHaveText(/^[1-9]\d*%$/);
  });
}

// ---------------------------------------------------------------------------------------------
// axe on an ACSL lesson with Try-its (unit 03: a program Try-it and two answer Try-its).

/** WCAG 2.2 A/AA tags: any violation carrying one fails (as e2e/a11y.spec.ts). */
const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

for (const scheme of ['light', 'dark'] as const) {
  test.describe(`axe on an ACSL lesson with Try-its, ${scheme}`, () => {
    test.use({ colorScheme: scheme });
    test('the lesson, a program Try-it after a Check and an answer Try-it after a wrong answer pass WCAG 2.2 AA', async ({ page }) => {
      test.setTimeout(240_000);
      const f = programs.find((p) => tryitId(p) === 'u03t03')!;
      const typed = answers.find((a) => a.entry === f.entry)!;
      expect(typed, 'an answer Try-it in the same unit').toBeDefined();
      const box = await openTryit(page, typed);
      expect(await submitAnswer(box, 'not it')).not.toBe('Correct.');
      const item = page.locator(`[data-kind="try-it"] section.practice-item[data-item-key="${f.item.key}"]`);
      await item.scrollIntoViewIfNeeded();
      await setCode(page, item, 'print(1)\n');
      await check(item, 150_000);
      await expect(item.locator('[data-result] .case-list > li')).toHaveCount(f.item.cases!.length);
      const results = await new AxeBuilder({ page }).withTags(WCAG_AA).analyze();
      const blocking = results.violations.filter((v) => v.tags.some((t) => WCAG_AA.includes(t)));
      expect(blocking.map((v) => `${v.impact} ${v.id}: ${v.help} (${v.nodes.length}): ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`)).toEqual([]);
    });
  });
}
