/**
 * In-class Try-its in a real browser (plan tryit-001 Phase C.5; design 015 D4, D5, D7, D8), on
 * python-concepts' three pilots, keyed by selector (`[data-kind="try-it"]`):
 * - **unit 3:** a Try-it runs and checks inline in the reading view (10/10 for the reference
 *   solution, lower for a hard-coded answer); the unit strip moves; the contents show its best
 *   score; the book map's link resolves to its panel; the practice page does not list it;
 * - **unit 1:** the stdin `input` Try-it scores 10/10 with a correct `input()` program;
 * - **unit 6:** a turtle Try-it scores 10/10 with a correct drawing and lower with a wrong side;
 * - each 10/10 with the reference solution is the browser/export parity of its form (the export
 *   computed every case's hash from that same solution under CPython);
 * - axe on a lesson with a Try-it, in both themes, and no horizontal scroll at 360 px;
 * - **units 1, 2 and 4 (plan tryit-002 Phase D.3):** one case-backed Try-it per unit, in the
 *   reading view, scores 10/10 with its reference solution and lower with a wrong answer: on units 1
 *   and 2 a hard-coded answer (case 1's output); on unit 4 a loop that never stops (the reference
 *   without its loop's step), whose timed-out cases score below 10/10;
 * - **units 5–9 (plan tryit-003 Phase D.3):** one case-backed Try-it in each of units 5, 7, 8 and 9
 *   scores 10/10 with its reference and lower with a wrong answer (unit 8: without
 *   `random.seed(seed)`); unit 6's `turtle-basics` Try-it scores 10/10 with a correct drawing and
 *   lower with a wrong pen size or colour;
 * - **units 10–13 (plan tryit-004 Phase D.3):** one case-backed Try-it in each of units 10–13
 *   scores 10/10 with its reference and lower with a wrong answer: on units 10 and 11 a function
 *   that always returns case 1's value; on unit 12 a function that writes to the wrong path, and
 *   one that appends instead of replacing; on unit 13 a method that compares with `>` for `>=`.
 *
 * The Try-its arrive with plan tryit-001 Phase E (the pilot content). Until the exported bundle
 * carries them, each group is skipped. The reference solutions are read from the repo's
 * `lesson-solutions.ipynb` (and a turtle Try-it's `assets/solutions_tryit_<id>.py`) at test time:
 * the test is their only reader, never the page.
 */
import AxeBuilder from '@axe-core/playwright';
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Locator, type Page } from '@playwright/test';
import { allItems, REPO, type Found } from './helpers/content';
import { caseRows, check, setCode } from './helpers/practice';
import { stores } from './helpers/site';

test.describe.configure({ mode: 'parallel' });

const BOOK = 'python-concepts';
const tryits = (unit: string): Found[] =>
  allItems({ tryits: true }).filter((f) => f.book === BOOK && f.entry.startsWith(unit) && f.item.kind === 'try-it' && (f.item.cases?.length ?? 0) > 0);

const isTurtle = (f: Found) => (f.item.cases ?? []).some((c) => c.observe?.includes('turtle_segments'));
const isStdin = (f: Found) => (f.item.cases ?? []).some((c) => c.stdin !== undefined);

/** Unit 3's Try-it for the inline run: a given-values one (a hard-coded answer is meaningful), else any. */
const unit3 = tryits('unit-03').sort((a, b) => Number(b.item.given !== undefined) - Number(a.item.given !== undefined))[0] ?? null;
const unit1 = tryits('unit-01').find(isStdin) ?? null;
// tryit-001's unit-6 pilot (u06t01, turtle-drawing): plan tryit-003 adds turtle Try-its earlier in the unit.
const unit6 = tryits('unit-06').find((f) => isTurtle(f) && f.item.key.endsWith('/u06t01')) ?? null;

const tryitId = (f: Found) => f.item.key.split('/').at(-1)!;
const unitDir = (f: Found) => join(REPO, BOOK, 'units', f.entry);

interface NbCell {
  cell_type: string;
  source: string | string[];
  metadata?: { tryit?: string };
}
const text = (s: string | string[]) => (Array.isArray(s) ? s.join('') : s);

/** The Try-it's reference solution, from `lesson-solutions.ipynb` (a turtle Try-it: its asset). */
function solution(f: Found): string {
  const nb = JSON.parse(readFileSync(join(unitDir(f), 'lesson-solutions.ipynb'), 'utf-8')) as { cells: NbCell[] };
  const at = nb.cells.findIndex((c) => c.cell_type === 'markdown' && c.metadata?.tryit === tryitId(f));
  const cell = nb.cells.slice(at + 1).find((c) => c.cell_type === 'code');
  if (at < 0 || !cell) throw new Error(`no solution for ${f.item.key}`);
  let source = text(cell.source);
  const asset = join(unitDir(f), 'assets', `solutions_tryit_${tryitId(f)}.py`);
  if (/run_path\s*\(/.test(source) && existsSync(asset)) source = readFileSync(asset, 'utf-8');
  return withoutGivens(f, withoutAsserts(source));
}

/**
 * The solution without its top-level `assert` lines: the teacher's self-checks pin case 1's
 * values (`assert message == "Too many books"`), so they would fail every other case.
 */
const withoutAsserts = (source: string) =>
  source
    .split('\n')
    .filter((l) => !/^assert\b/.test(l))
    .join('\n');

/** The code below the Given panel: the solution without its own given lines. */
function withoutGivens(f: Found, source: string): string {
  const given = f.item.given;
  if (!given) return source;
  if (source.startsWith(given.block)) return source.slice(given.block.length);
  const lines = source.split('\n');
  for (const name of given.names) {
    const i = lines.findIndex((l) => new RegExp(`^${name}\\s*=`).test(l));
    if (i >= 0) lines.splice(i, 1);
  }
  return lines.join('\n');
}

/** What the reference prints on case 1 (CPython), as a program that prints it whatever the values. */
function hardCoded(f: Found): string {
  const body = solution(f);
  const program = `${f.item.given?.block ?? ''}${body}`;
  const result = spawnSync('uv', ['run', '--quiet', 'python', '-c', program], { cwd: REPO, encoding: 'utf-8' });
  if (result.status !== 0) throw new Error(`python failed: ${result.stderr}`);
  return `import sys\nsys.stdout.write(${JSON.stringify(result.stdout)})\n`;
}

const TEN = '10/10 cases passed (100%).';

/** Open the Try-it's reading view at its panel and return its practice section. */
async function openTryit(page: Page, f: Found): Promise<Locator> {
  await page.goto(`/${f.book}/${f.entry}/`);
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  const item = page.locator(`[data-kind="try-it"] section.practice-item[data-item-key="${f.item.key}"]`);
  await item.scrollIntoViewIfNeeded();
  return item;
}

test.describe('unit 3: a Try-it in the reading view', () => {
  test.skip(unit3 === null, 'needs unit 3\'s Try-its (plan tryit-001 Phase E)');

  test('it sits in a "Try it" panel inside its concept card, with the Given panel, editor, Run and Check', async ({ page }) => {
    const item = await openTryit(page, unit3!);
    const panel = item.locator('xpath=..');
    await expect(panel).toHaveAttribute('data-kind', 'try-it');
    await expect(panel).toHaveClass(/panel-tryit-panel/);
    await expect(panel.locator('> .panel-label')).toHaveText('Try it');
    expect(await panel.evaluate((el) => el.closest('section.concept-card') !== null)).toBe(true);
    await expect(item.locator('h4')).toHaveText(unit3!.item.label);
    await expect(item.locator('[data-run-item]')).toBeVisible();
    await expect(item.locator('[data-check-item]')).toBeVisible();
    if (unit3!.item.given) await expect(item.locator('[data-given-block]')).toHaveText(unit3!.item.given.block.trimEnd());
    expect(await item.getAttribute('id')).toBe(await panel.getAttribute('data-tryit-anchor'));
  });

  test('the reference scores 10/10 and a hard-coded answer lower; the strip and the contents move', async ({ page }) => {
    const item = await openTryit(page, unit3!);
    await setCode(page, item, solution(unit3!));
    expect(await check(item)).toBe(TEN);
    expect(await caseRows(item)).toHaveLength(10);
    const event = ((await stores(page)).events ?? []).filter((e) => e.item_key === unit3!.item.key).at(-1) as { revision?: string; kind?: string };
    expect(event.kind).toBe('exercise');
    await expect(item).toHaveAttribute('data-revision', event.revision!);

    if (unit3!.item.given) {
      await setCode(page, item, hardCoded(unit3!));
      const verdict = await check(item);
      expect(verdict).toMatch(/^\d+\/10 cases passed/);
      expect(verdict).not.toBe(TEN);
    }

    // The strip under the title: a row of the Try-it's concepts (those the unit's strip shows) moved.
    const moved = page.locator(unit3!.item.concepts.map((c) => `[data-concept-strip] [data-strip-concept="${c}"][data-state="percent"]`).join(', '));
    await expect(moved.first()).toBeAttached();
    // The contents list the Try-it with its best score (D8).
    const score = page.locator(`a[data-toc-tryit="${unit3!.item.key}"] [data-toc-score]`);
    await expect(score).toHaveText('best 100%');
    // A Try-it never makes the unit done on its own: the status is at most in progress.
    await expect(page.locator('[data-unit-status]')).not.toHaveAttribute('data-state', 'not-started');

    // After a reload, still there.
    await page.reload();
    await page.locator('[data-concept-strip][data-ready]').waitFor({ state: 'attached' });
    await expect(moved.first()).toBeAttached();
    await expect(page.locator(`a[data-toc-tryit="${unit3!.item.key}"] [data-toc-score]`)).toHaveText('best 100%');
  });

  test('the book map links the Try-it to its panel', async ({ page }) => {
    await page.goto(`/${BOOK}/`);
    const link = page.locator(`[data-mastery] a[data-mastery-tryit][href^="/${BOOK}/${unit3!.entry}/#"]`).first();
    const href = (await link.getAttribute('href'))!;
    await page.goto(href);
    const target = page.locator(':target');
    await expect(target).toHaveAttribute('data-item-key', /\/lesson\//);
    expect(await target.evaluate((el) => el.parentElement?.getAttribute('data-kind'))).toBe('try-it');
  });

  test('the practice page does not list it, and its count leaves it out', async ({ page }) => {
    await page.goto(`/${BOOK}/${unit3!.entry}/practice/`);
    await expect(page.locator('section.practice-item').first()).toBeAttached();
    await expect(page.locator(`section.practice-item[data-item-key="${unit3!.item.key}"]`)).toHaveCount(0);
    const exercises = allItems({ tryits: true }).filter((f) => f.book === BOOK && f.entry === unit3!.entry && f.item.kind !== 'try-it').length;
    await expect(page.locator('section.practice-item')).toHaveCount(exercises);
  });
});

test.describe('unit 1: the stdin input Try-it', () => {
  test.skip(unit1 === null, 'needs unit 1\'s input Try-it (plan tryit-001 Phase E)');

  test('a correct input() program scores 10/10', async ({ page }) => {
    const item = await openTryit(page, unit1!);
    await setCode(page, item, solution(unit1!));
    expect(await check(item)).toBe(TEN);
  });
});

test.describe('unit 6: a turtle Try-it', () => {
  test.skip(unit6 === null, 'needs a unit-6 turtle Try-it (plan tryit-001 Phase E)');

  test('a correct drawing scores 10/10, and a wrong side lower', async ({ page }) => {
    const item = await openTryit(page, unit6!);
    const right = solution(unit6!);
    await setCode(page, item, right);
    expect(await check(item)).toBe(TEN);
    const wrong = right.replace(/forward\(([^)]*)\)/, 'forward(($1) + 7)');
    expect(wrong).not.toBe(right);
    await setCode(page, item, wrong);
    const verdict = await check(item);
    expect(verdict).toMatch(/^\d+\/10 cases passed/);
    expect(verdict).not.toBe(TEN);
  });
});

/**
 * Plan tryit-002 (units 1, 2 and 4). Unit 1's and unit 2's Try-it: the first case-backed one with
 * given values that tryit-001 did not ship (so not `u01t01`), where a hard-coded answer is meaningful.
 */
const isNew = (f: Found) => !['u01t01'].includes(tryitId(f));
const unit1Given = tryits('unit-01').find((f) => f.item.given !== undefined && isNew(f)) ?? null;
const unit2Given = tryits('unit-02').find((f) => f.item.given !== undefined) ?? null;

/**
 * The reference without its `while` loop's step (`page = page + 1`), so the loop never stops, or
 * null when it has no such step, or its loop prints (a never-ending print would flood the output
 * instead of running out of time quietly).
 */
function neverStops(f: Found): string | null {
  const lines = solution(f).split('\n');
  const at = lines.findIndex((l) => /^\s*while\s+\w+\s*(<=|<|>=|>|!=)/.test(l));
  if (at < 0) return null;
  const name = /^\s*while\s+(\w+)/.exec(lines[at]!)![1]!;
  const indent = (l: string) => l.length - l.trimStart().length;
  let end = at + 1;
  while (end < lines.length && (lines[end]!.trim() === '' || indent(lines[end]!) > indent(lines[at]!))) end++;
  const body = lines.slice(at + 1, end);
  if (body.some((l) => /\bprint\s*\(/.test(l))) return null;
  const step = body.findIndex((l) => new RegExp(`^\\s*${name}\\s*=\\s*${name}\\s*\\+\\s*1\\s*$`).test(l));
  if (step < 0) return null;
  lines.splice(at + 1 + step, 1);
  return lines.join('\n');
}
const unit4Loop =
  tryits('unit-04').find((f) => {
    try {
      return neverStops(f) !== null;
    } catch {
      return false;
    }
  }) ?? null;

for (const [unit, found, plan] of [
  ['unit 1', unit1Given, 'a given-values Try-it beyond u01t01'],
  ['unit 2', unit2Given, 'a given-values Try-it'],
] as const) {
  test.describe(`${unit}: a case-backed Try-it in the reading view (plan tryit-002)`, () => {
    test.skip(found === null, `needs ${unit}'s Try-its: ${plan} (plan tryit-002 Phase A)`);

    test('the reference scores 10/10, and a hard-coded answer lower', async ({ page }) => {
      const item = await openTryit(page, found!);
      await setCode(page, item, solution(found!));
      expect(await check(item)).toBe(TEN);
      expect(await caseRows(item)).toHaveLength(10);
      await setCode(page, item, hardCoded(found!));
      const verdict = await check(item);
      expect(verdict).toMatch(/^\d+\/10 cases passed/);
      expect(verdict).not.toBe(TEN);
    });
  });
}

test.describe('unit 4: a loop Try-it in the reading view (plan tryit-002)', () => {
  test.skip(unit4Loop === null, 'needs a unit-4 while-loop Try-it (plan tryit-002 Phase A)');

  test('the reference scores 10/10, and a loop that never stops scores lower', async ({ page }) => {
    // Every case whose loop runs never ends: each one runs until its budget, then the next starts.
    test.setTimeout(300_000);
    const item = await openTryit(page, unit4Loop!);
    await setCode(page, item, solution(unit4Loop!));
    expect(await check(item)).toBe(TEN);
    const wrong = neverStops(unit4Loop!)!;
    await setCode(page, item, wrong);
    const verdict = await check(item, 280_000);
    expect(verdict).toMatch(/^\d+\/10 cases passed/);
    expect(verdict).not.toBe(TEN);
    const rows = await caseRows(item);
    expect(rows).toHaveLength(10);
    expect(rows.some((r) => /your code ran out of time$/.test(r))).toBe(true);
  });
});

/**
 * Plan tryit-003 (units 5–9), Phase D.3. Units 5 and 7: the first given-values Try-it, where a
 * hard-coded answer (case 1's output) is meaningful. Unit 9: the first expression Try-it, whose
 * wrong answer is a function that always returns case 1's value. Unit 8: the `random-module`
 * Try-it, whose wrong answer leaves out `random.seed(seed)` (the case prelude still seeds
 * `random`, so it runs deterministically, and the varied seeds make it score lower). Unit 6: the
 * `turtle-basics` Try-it (u06t03), with a wrong pen size and a wrong colour.
 */
const isExpr = (f: Found) => (f.item.cases ?? []).some((c) => c.expr !== undefined);
const unit5Given = tryits('unit-05').find((f) => f.item.given !== undefined) ?? null;
const unit7Given = tryits('unit-07').find((f) => f.item.given !== undefined) ?? null;
const unit8Seeded = tryits('unit-08').find((f) => isExpr(f) && /^\s+random\.seed\(seed\)\s*$/m.test(solution(f))) ?? null;
const unit9Expr = tryits('unit-09').find(isExpr) ?? null;
const unit6Basics = tryits('unit-06').find((f) => isTurtle(f) && f.item.key.endsWith('/u06t03')) ?? null;

/** The reference without its function's `random.seed(seed)` line. */
const withoutSeed = (f: Found) =>
  solution(f)
    .split('\n')
    .filter((l) => !/^\s+random\.seed\(seed\)\s*$/.test(l))
    .join('\n');

/**
 * A function of the same name that always returns case 1's value (CPython, the reference run on
 * case 1's expression): right on case 1 at most.
 */
function hardCodedCall(f: Found): string {
  const expr = f.item.cases![0]!.expr!;
  const name = /^\s*(\w+)\s*\(/.exec(expr)![1]!;
  const program = `${solution(f)}\nprint(repr(${expr}))\n`;
  const result = spawnSync('uv', ['run', '--quiet', 'python', '-c', program], { cwd: REPO, encoding: 'utf-8' });
  if (result.status !== 0) throw new Error(`python failed: ${result.stderr}`);
  const value = result.stdout.trimEnd().split('\n').at(-1)!;
  return `def ${name}(*args):\n    return ${value}\n`;
}

for (const [unit, found, plan, wrong, what] of [
  ['unit 5', unit5Given, 'a given-values Try-it', hardCoded, 'a hard-coded answer'],
  ['unit 7', unit7Given, 'a given-values Try-it', hardCoded, 'a hard-coded answer'],
  ['unit 8', unit8Seeded, 'the random-module Try-it', withoutSeed, 'an answer without random.seed(seed)'],
  ['unit 9', unit9Expr, 'an expression Try-it', hardCodedCall, 'a function that always returns case 1\'s value'],
] as const) {
  test.describe(`${unit}: a case-backed Try-it in the reading view (plan tryit-003)`, () => {
    test.skip(found === null, `needs ${unit}'s Try-its: ${plan} (plan tryit-003 Phase A)`);

    test(`the reference scores 10/10, and ${what} lower`, async ({ page }) => {
      const item = await openTryit(page, found!);
      await setCode(page, item, solution(found!));
      expect(await check(item)).toBe(TEN);
      expect(await caseRows(item)).toHaveLength(10);
      const answer = wrong(found!);
      expect(answer).not.toBe(solution(found!));
      await setCode(page, item, answer);
      const verdict = await check(item);
      expect(verdict).toMatch(/^\d+\/10 cases passed/);
      expect(verdict).not.toBe(TEN);
    });
  });
}

test.describe('unit 6: the turtle-basics Try-it (plan tryit-003)', () => {
  test.skip(unit6Basics === null, 'needs unit 6\'s turtle-basics Try-it u06t03 (plan tryit-003 Phase A)');

  test('a correct drawing scores 10/10, and a wrong pen size or colour lower', async ({ page }) => {
    const item = await openTryit(page, unit6Basics!);
    const right = solution(unit6Basics!);
    await setCode(page, item, right);
    expect(await check(item)).toBe(TEN);
    const wrongSize = right.replace(/pensize\(([^)]*)\)/, 'pensize(($1) + 1)');
    const wrongColour = right.replace(/pencolor\(([^)]*)\)/, 'pencolor("chartreuse")');
    for (const wrong of [wrongSize, wrongColour]) {
      expect(wrong).not.toBe(right);
      await setCode(page, item, wrong);
      const verdict = await check(item);
      expect(verdict).toMatch(/^\d+\/10 cases passed/);
      expect(verdict).not.toBe(TEN);
    }
  });
});

/**
 * Plan tryit-004 (units 10–13), Phase D.3. Units 10 and 11: the first expression Try-it (u10t01,
 * u11t01), whose wrong answer is a function that always returns case 1's value. Unit 12: the
 * `file-write` Try-it (u12t01), whose wrong answers write to a fixed wrong path (every case that
 * reads its own path back fails) and open the file in append mode (each case runs in a fresh folder,
 * so only case 6, the same-path double call, keeps the old line). Unit 13: the `methods` Try-it (u13t04), whose
 * `can_afford` compares with `>` (wrong when the coins are exactly the price).
 */
const unit10Expr = tryits('unit-10').find((f) => isExpr(f) && f.item.key.endsWith('/u10t01')) ?? null;
const unit11Expr = tryits('unit-11').find((f) => isExpr(f) && f.item.key.endsWith('/u11t01')) ?? null;
const unit12Write = tryits('unit-12').find((f) => isExpr(f) && f.item.key.endsWith('/u12t01')) ?? null;
const unit13Method = tryits('unit-13').find((f) => isExpr(f) && f.item.key.endsWith('/u13t04')) ?? null;

/** The reference with its one `open(path, "w")` changed by `change` (which must apply). */
function reopened(f: Found, change: string): string {
  const right = solution(f);
  const pattern = /open\(path, "w"\)/;
  if (!pattern.test(right)) throw new Error(`no open(path, "w") in ${f.item.key}`);
  return right.replace(pattern, change);
}
const wrongPath = (f: Found) => reopened(f, 'open("other.txt", "w")');
const appending = (f: Found) => reopened(f, 'open(path, "a")');

/** The reference with its `>=` comparison changed to `>`. */
function strictlyMore(f: Found): string {
  const right = solution(f);
  if (!/coins >= price/.test(right)) throw new Error(`no coins >= price in ${f.item.key}`);
  return right.replace(/coins >= price/, 'coins > price');
}

for (const [unit, found, plan, wrongs, what] of [
  ['unit 10', unit10Expr, 'the three_rounds Try-it u10t01', [hardCodedCall], 'a function that always returns case 1\'s value'],
  ['unit 11', unit11Expr, 'the player_card Try-it u11t01', [hardCodedCall], 'a function that always returns case 1\'s value'],
  ['unit 12', unit12Write, 'the file-write Try-it u12t01', [wrongPath, appending], 'a write to the wrong path or in append mode'],
  ['unit 13', unit13Method, 'the methods Try-it u13t04', [strictlyMore], 'a method comparing with > for >='],
] as const) {
  test.describe(`${unit}: a case-backed Try-it in the reading view (plan tryit-004)`, () => {
    test.skip(found === null, `needs ${unit}'s Try-its: ${plan} (plan tryit-004 Phase A)`);

    test(`the reference scores 10/10, and ${what} lower`, async ({ page }) => {
      const item = await openTryit(page, found!);
      const right = solution(found!);
      await setCode(page, item, right);
      expect(await check(item)).toBe(TEN);
      expect(await caseRows(item)).toHaveLength(10);
      for (const wrong of wrongs) {
        const answer = wrong(found!);
        expect(answer).not.toBe(right);
        await setCode(page, item, answer);
        const verdict = await check(item);
        expect(verdict).toMatch(/^\d+\/10 cases passed/);
        expect(verdict).not.toBe(TEN);
      }
    });
  });
}

/** WCAG 2.2 A/AA tags: any violation carrying one fails (as e2e/a11y.spec.ts). */
const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

for (const scheme of ['light', 'dark'] as const) {
  test.describe(`axe on a lesson with a Try-it, ${scheme}`, () => {
    test.skip(unit3 === null, 'needs unit 3\'s Try-its (plan tryit-001 Phase E)');
    test.use({ colorScheme: scheme });
    test('the panel, its editor and its case rows pass WCAG 2.2 AA', async ({ page }) => {
      const item = await openTryit(page, unit3!);
      await item.locator('[data-work][data-editor-ready]').waitFor();
      await setCode(page, item, 'print(1)\n');
      await check(item);
      const results = await new AxeBuilder({ page }).withTags(WCAG_AA).analyze();
      const blocking = results.violations.filter((v) => v.tags.some((t) => WCAG_AA.includes(t)));
      expect(blocking.map((v) => `${v.impact} ${v.id}: ${v.help} (${v.nodes.length}): ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`)).toEqual([]);
    });
  });
}

test.describe('at phone width', () => {
  test.skip(unit3 === null, 'needs unit 3\'s Try-its (plan tryit-001 Phase E)');
  test('a lesson with a Try-it has no horizontal scroll at 360 px', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 });
    const item = await openTryit(page, unit3!);
    await item.locator('[data-work][data-editor-ready]').waitFor();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
    const box = await item.boundingBox();
    expect(box!.x).toBeGreaterThanOrEqual(0);
    expect(box!.x + box!.width).toBeLessThanOrEqual(360);
  });
});
