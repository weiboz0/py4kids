/**
 * Question variants in a real browser (plan variants-001 Part 2, design 017 §3): "Try other
 * values" works an item's other test cases one at a time, as practice that never scores.
 *
 * Items (picked from the exported bundles by key): python-concepts *Medal Ladder* (given values),
 * *Supply Label* (given values, an authored Given block that differs from case 1's `givenBlock`),
 * *Fix the Call Before Define* (an expression exercise that keeps its sample print; odd, with a
 * real answer), *Repair the Last Number* (`observe: i`), the turtle Try-it *Step Up* (reading
 * view), ACSL's *Letter at a Position* (stdin, "Run on the sample") and the ACSL program Try-it
 * u00t01 in its reading-view panel.
 *
 * - controls: present on those, absent on an ACSL checkpoint question, a typed exercise without variants and a
 *   usaco-bronze fixtures exercise; full panels; the editor untouched; Back and the wrap restore
 *   case 1 exactly (Given block, Run label, the ACSL sample note on the next Run);
 * - behaviour: Run and "Check these values" on a variant for each form; redefinition;
 * - scoring: 1/N from a variant, back to case 1; the positive control (a full Check moves things);
 * - practice only: raw progress records, itemProgress, the unit state, the pager glyph and live
 *   region, the strip, the map, the TOC score and fixed-time exports unchanged; no check events;
 *   an export/import round-trip carries no variant history;
 * - Stop: the first projection fetch, a variant Run (restart note), a file fetch, a delayed hash,
 *   and full Check's existing messages;
 * - the feedback line (reload before any fetch; a new revision resets it); busy and clearing;
 *   files (a preloaded case file; an unmounted marker); the D5 leak test; axe light and dark.
 *
 * Delays: a fetch is held with `page.route` until the test releases it. The hash comparison
 * (`casePasses` -> `caseHash` -> `crypto.subtle.digest`) has no network seam, so an init script
 * wraps `SubtleCrypto.prototype.digest`: while `window.__digestGate` is a promise, each digest's
 * result waits for it (`__digestHeld` counts the held calls). And to see what reached Python, an
 * init script in the runner's own frame (Playwright runs init scripts in every frame) records each
 * `run` request it receives (`__variantRuns`: its case number and session).
 */
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type BrowserContext, type Locator, type Page, type Route } from '@playwright/test';
import { caseRowText, givenBlock, redefinesMessage, type CasesCheck, type ClientCheck, type ClientTestCase } from '../src/lib/check-model';
import { itemProgress, type ScoreEvent } from '../src/lib/mastery-score';
import { caseHash, frameObservation, normalise } from '../src/lib/normalise';
import { buildExport } from '../src/lib/progress-io';
import type { StoreRecords } from '../src/lib/progress';
import { panelText, valuesLabel } from '../src/lib/variants';
import { allItems, cpython, REPO, type Found } from './helpers/content';
import { RUNNER_URL } from './helpers/env';
import { caseRows, check, open, patchCheck, section, setCode } from './helpers/practice';
import { stores } from './helpers/site';

test.describe.configure({ mode: 'parallel' });

// ---------------------------------------------------------------------------------------------
// The items

const everything = allItems({ tryits: true });
function byKey(key: string): Found {
  const f = everything.find((x) => x.item.key === key);
  if (!f) throw new Error(`no item ${key}`);
  return f;
}

const MEDAL = byKey('python-concepts/unit-03-decisions/exercises/u03e015');
const SUPPLY = byKey('python-concepts/unit-01-output-and-variables/exercises/19acbe8610b6');
const CALL = byKey('python-concepts/unit-07-functions/exercises/u07e19a');
const REPAIR = byKey('python-concepts/unit-04-loops-and-counting/exercises/u04e006');
const STEP = byKey('python-concepts/unit-06-turtle-geometry/lesson/u06t02');
const ACSL = byKey('acsl/unit-00-acsl-foundations/exercises/8a4028a4');
const ACSL_TRYIT = byKey('acsl/unit-00-acsl-foundations/lesson/u00t01');

const N = (f: Found) => f.item.cases!.length;
/** Case `n` as the client projection holds it: its givens in the starter's order (as `givenBlock` writes them). */
const caseOf = (f: Found, n: number): ClientTestCase => {
  const c = f.item.cases!.find((x) => x.n === n)!;
  const names = f.item.given?.names;
  if (c.given === undefined || names === undefined) return { ...c } as ClientTestCase;
  return { ...c, given: Object.fromEntries(names.map((name) => [name, c.given![name]!])) } as ClientTestCase;
};

const LADDER = [
  'if score >= 90:',
  '    line_1 = "Gold"',
  'elif score >= 80:',
  '    line_1 = "Silver"',
  'elif score >= 70:',
  '    line_1 = "Bronze"',
  'else:',
  '    line_1 = "Practice round"',
  'print(line_1)',
  '',
].join('\n');
const medalOf = (score: number) => (score >= 90 ? 'Gold' : score >= 80 ? 'Silver' : score >= 70 ? 'Bronze' : 'Practice round');
const TRIPLE = 'def triple(n):\n    return 3 * n\n\nprint(triple(4))\n';
const REPAIRED = 'i = 0\nwhile i <= last:\n    print(i)\n    i = i + 1\n';
const STEP_UP = 'import turtle\nturtle.forward(run)\nturtle.left(90)\nturtle.forward(rise)\nturtle.right(90)\nturtle.forward(run)\nturtle.done()\n';
/** Step Up with the turns swapped: the same (empty) stdout, other lines. */
const STEP_DOWN = 'import turtle\nturtle.forward(run)\nturtle.right(90)\nturtle.forward(rise)\nturtle.left(90)\nturtle.forward(run)\nturtle.done()\n';
/** Swallows the interrupt, so stopping it costs a worker restart. */
const SWALLOW = 'while True:\n    try:\n        while True:\n            pass\n    except KeyboardInterrupt:\n        pass\n';

/** ACSL: the reference solver (read from the repository; the test is its only reader). */
const acslSolver = readFileSync(join(REPO, 'acsl', 'units', ACSL.entry, 'assets', `ex${ACSL.item.number}.py`), 'utf-8');

/** A Try-it's reference solution: the `stdin-case` code cell after its heading in lesson-solutions.ipynb. */
function tryitSolution(f: Found): string {
  const nb = JSON.parse(readFileSync(join(REPO, f.book, 'units', f.entry, 'lesson-solutions.ipynb'), 'utf-8')) as {
    cells: { cell_type: string; source: string | string[]; metadata?: { tryit?: string } }[];
  };
  const id = f.item.key.split('/').at(-1);
  const at = nb.cells.findIndex((c) => c.cell_type === 'markdown' && c.metadata?.tryit === id);
  const cell = nb.cells.slice(at + 1).find((c) => c.cell_type === 'code')!;
  return Array.isArray(cell.source) ? cell.source.join('') : cell.source;
}
const acslTryitSolution = tryitSolution(ACSL_TRYIT);

/** Each case's expected stdout: `code` under CPython on the case's stdin (as the runner serialises it). */
function cpythonOutputs(f: Found, code: string): string[] {
  const inputs = f.item.cases!.map((c) => panelText(c as ClientTestCase, 'stdin'));
  const script = [
    'import json, subprocess, sys',
    `code = ${JSON.stringify(code)}`,
    `cases = json.loads(${JSON.stringify(JSON.stringify(inputs))})`,
    'print(json.dumps([subprocess.run([sys.executable, "-c", code], input=c, capture_output=True, text=True, check=True).stdout for c in cases]))',
  ].join('\n');
  return JSON.parse(cpython(script)) as string[];
}

// ---------------------------------------------------------------------------------------------
// Driving an item

const values = (item: Locator) => item.locator('[data-variant-values]');
const nextBtn = (item: Locator) => item.locator('[data-variant-next]');
const backBtn = (item: Locator) => item.locator('[data-variant-back]');
const checkBtn = (item: Locator) => item.locator('[data-variant-check]');
const runBtn = (item: Locator) => item.locator('[data-run-item]');
const feedback = (item: Locator) => item.locator('[data-variant-feedback]');
const result = (item: Locator) => item.locator('[data-result]');
const textOf = (loc: Locator) => loc.evaluate((el) => el.textContent ?? '');

/** Open an item: its practice page, or (a Try-it) its reading view at its panel. */
async function openItem(page: Page, f: Found): Promise<Locator> {
  if (f.item.kind !== 'try-it') return open(page, f);
  await page.goto(`/${f.book}/${f.entry}/`);
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  const item = page.locator(`[data-kind="try-it"] section.practice-item[data-item-key="${f.item.key}"]`);
  await item.scrollIntoViewIfNeeded();
  return item;
}

/** Press "Try other values" until case `n` is shown. */
async function goTo(item: Locator, f: Found, n: number): Promise<void> {
  const label = valuesLabel(n, N(f));
  for (let i = 0; i <= N(f) && (await textOf(values(item))) !== label; i++) {
    const before = await textOf(values(item));
    await nextBtn(item).click();
    await expect(values(item)).not.toHaveText(before, { timeout: 30_000 });
    await expect(nextBtn(item)).toBeEnabled();
  }
  await expect(values(item)).toHaveText(label);
}

/** What the result region shows: a text block as "label: text", a drawing as "figure", else its text. */
const resultParts = (item: Locator) =>
  result(item).evaluate((r) =>
    [...r.children].map((c) =>
      c.classList.contains('io') ? `${c.querySelector('.io-label')?.textContent ?? ''}: ${c.querySelector('code')?.textContent ?? ''}` : c.tagName === 'FIGURE' ? 'figure' : (c.textContent ?? ''),
    ),
  );

/** Press Run (or "Check these values") and wait until the item is idle again. */
async function press(button: Locator, timeout = 120_000): Promise<void> {
  const item = button.locator('xpath=ancestor::section[contains(@class, "practice-item")]');
  await button.click();
  await expect(runBtn(item)).toBeEnabled({ timeout });
  await expect(item.locator('[data-stop]')).toBeHidden();
}

async function variantRun(page: Page, item: Locator, code: string): Promise<string[]> {
  await setCode(page, item, code);
  await press(runBtn(item));
  return resultParts(item);
}

/** "Check these values": the row's own text (its first text node, as `caseRows`). */
async function variantCheck(page: Page, item: Locator, code: string): Promise<string> {
  await setCode(page, item, code);
  await press(checkBtn(item));
  const rows = await caseRows(item);
  if (rows.length === 0) return (await textOf(result(item))).trim();
  expect(rows).toHaveLength(1);
  return rows[0]!;
}

const editorText = (item: Locator) => item.locator('.cm-content').innerText();
const storedVariants = (page: Page, book: string) => page.evaluate((k) => localStorage.getItem(k), `py4kids-variants:${book}`);

/** Records, in the runner's own frame, every `run` request it receives (its case number and session). */
async function watchRuns(context: BrowserContext): Promise<void> {
  await context.addInitScript((origin: string) => {
    if (location.origin !== origin) return;
    const w = window as unknown as { __variantRuns: { n: number | null; session: string }[] };
    w.__variantRuns = [];
    window.addEventListener(
      'message',
      (event: MessageEvent) => {
        const d = event.data as { type?: string; session?: string; case?: { n?: number } } | null;
        if (d && d.type === 'run') w.__variantRuns.push({ n: d.case?.n ?? null, session: d.session ?? '' });
      },
      true,
    );
  }, RUNNER_URL);
}

async function runsSeen(page: Page): Promise<{ n: number | null; session: string }[]> {
  const frame = page.frames().find((f) => f.url().startsWith(`${RUNNER_URL}/`));
  if (!frame) return [];
  return frame.evaluate(() => (window as unknown as { __variantRuns?: { n: number | null; session: string }[] }).__variantRuns ?? []);
}

/**
 * Presses `start`, then Stop once that run is in a booted worker. Each case run takes the runner's
 * prewarmed spare worker, and the next spare boots after it; a Stop that reaches the runner while a
 * worker is still booting is not delivered to Python (the runner's own behaviour, unchanged here).
 * So, after the caller's warm-up run has booted Python, give the next spare time to boot, press,
 * wait until the runner has the `run` request, then stop well inside the 5 s budget.
 * Needs `watchRuns` before the page loaded.
 */
async function stopOnceDispatched(page: Page, item: Locator, start: Locator): Promise<void> {
  await page.waitForTimeout(10_000);
  const before = (await runsSeen(page)).length;
  await start.click();
  await expect.poll(async () => (await runsSeen(page)).length, { timeout: 60_000 }).toBe(before + 1);
  await page.waitForTimeout(1000);
  await item.locator('[data-stop]').click();
}

/** Holds matching requests until `release()` (each request once, while `hold` is on). */
async function gate(page: Page, pattern: string, rewrite?: (route: Route) => Promise<void>): Promise<{ held: () => number; release: () => void; off: () => void }> {
  let release!: () => void;
  let gateOpen = new Promise<void>((r) => (release = r));
  let held = 0;
  let on = true;
  await page.route(pattern, async (route) => {
    if (on) {
      held++;
      await gateOpen;
    }
    if (rewrite) await rewrite(route);
    else await route.fallback();
  });
  return {
    held: () => held,
    release: () => {
      release();
      gateOpen = Promise.resolve();
    },
    off: () => {
      on = false;
    },
  };
}

/** The hash a case gets so that a program printing `stdout` (no observed value) passes it. */
async function passingHash(f: Found, check: CasesCheck, n: number, stdout: string): Promise<string> {
  return caseHash(f.item.key, n, frameObservation(normalise(stdout, check.format), false, null));
}

// ---------------------------------------------------------------------------------------------
// Controls and exclusions

test.describe('controls', () => {
  test('present on case exercises and Try-its; absent on a checkpoint question, a typed exercise and a fixtures exercise', async ({ page }) => {
    for (const f of [MEDAL, CALL, REPAIR, STEP, ACSL, ACSL_TRYIT]) {
      const item = await openItem(page, f);
      await expect(nextBtn(item), f.item.key).toBeVisible();
      await expect(nextBtn(item)).toHaveText('Try other values');
      // Case 1: the variant actions are hidden (full Check covers case 1).
      await expect(checkBtn(item)).toBeHidden();
      await expect(backBtn(item)).toBeHidden();
      await expect(values(item)).toHaveText('Values: the worked example (case 1)');
      await expect(values(item)).toHaveAttribute('aria-live', 'polite');
      if (f === CALL || f === ACSL || f === ACSL_TRYIT) await expect(item.locator('[data-variant-panel]')).toBeHidden();
    }
    const checkpoint = everything.find((f) => f.book === 'acsl' && f.item.kind === 'checkpoint' && f.item.cases !== undefined)!;
    // A short answer with generated variants has its own controls (plan sav-001; e2e/answer-variants.spec.ts).
    // Since plan sav-009 every typed Try-it has them, so the typed item here is an exempt exercise.
    const typed = everything.find((f) => f.book === 'acsl' && f.item.kind === 'unit' && f.item.check.kind === 'answer' && f.item.variants === undefined)!;
    const fixtures = everything.find((f) => f.book === 'usaco-bronze' && f.item.kind === 'unit' && f.item.check.kind === 'fixtures')!;
    for (const f of [checkpoint, typed, fixtures]) {
      const item = await openItem(page, f);
      await expect(item, f.item.key).toBeAttached();
      await expect(item.locator('[data-variant-next], [data-variant-check], [data-variant-back], [data-variant-values], [data-variant-feedback]')).toHaveCount(0);
    }
    // The fixtures exercise keeps its own label.
    await expect(runBtn(section(page, fixtures))).toHaveText('Run on the sample');
  });

  test('each selection shows the case\'s full Given block and leaves the editor alone; the wrap restores the authored block', async ({ page }) => {
    for (const f of [MEDAL, SUPPLY]) {
      const item = await open(page, f);
      await setCode(page, item, '# my own work\nprint("kept")\n');
      const code = await editorText(item);
      const given = item.locator('[data-given-block] code');
      const authored = f.item.given!.block;
      expect(await textOf(given)).toBe(authored);
      for (let n = 2; n <= N(f); n++) {
        await goTo(item, f, n);
        expect(await textOf(given), `${f.item.title} case ${n}`).toBe(givenBlock(caseOf(f, n).given!));
        await expect(runBtn(item)).toHaveText(`Run on case ${n}`);
        await expect(checkBtn(item)).toBeVisible();
        await expect(backBtn(item)).toBeVisible();
        expect(await editorText(item)).toBe(code);
      }
      // From N, the next press wraps to the worked example: exactly as the page first showed it.
      await nextBtn(item).click();
      await expect(values(item)).toHaveText('Values: the worked example (case 1)');
      expect(await textOf(given)).toBe(authored);
      await expect(runBtn(item)).toHaveText('Run');
      await expect(checkBtn(item)).toBeHidden();
      await expect(backBtn(item)).toBeHidden();
      expect(await editorText(item)).toBe(code);
    }
    // Supply Label's authored block is not case 1's givenBlock (quotes), so the restore is the authored text.
    expect(SUPPLY.item.given!.block).not.toBe(givenBlock(caseOf(SUPPLY, 1).given!));
  });

  test('ACSL: the Input panel shows each case\'s lines in full; Back and the wrap restore case 1 and its sample note', async ({ page }) => {
    test.setTimeout(240_000);
    const expected = cpythonOutputs(ACSL, acslSolver);
    const item = await open(page, ACSL);
    await expect(runBtn(item)).toHaveText('Run on the sample');
    await setCode(page, item, acslSolver);
    await press(runBtn(item));
    const first = await resultParts(item);
    expect(first).toEqual(['Ran on the sample input.', `Output: ${expected[0]}`]);

    const panel = item.locator('[data-variant-panel]');
    await goTo(item, ACSL, 3);
    await expect(result(item)).toBeEmpty();
    await expect(panel).toBeVisible();
    await expect(panel.locator('.given-label')).toContainText('Input');
    expect(await textOf(panel.locator('[data-variant-text] code'))).toBe(panelText(caseOf(ACSL, 3), 'stdin'));
    await expect(runBtn(item)).toHaveText('Run on case 3');
    expect(await variantRun(page, item, acslSolver)).toEqual(['Case 3:', `Output: ${expected[2]}`]);

    // Back, straight from a variant with a result shown.
    await backBtn(item).click();
    await expect(result(item)).toBeEmpty();
    await expect(values(item)).toHaveText('Values: the worked example (case 1)');
    await expect(panel).toBeHidden();
    await expect(runBtn(item)).toHaveText('Run on the sample');
    await expect(backBtn(item)).toBeHidden();
    await expect(nextBtn(item)).toBeFocused();
    await press(runBtn(item));
    expect(await resultParts(item)).toEqual(first);

    // A full cycle through N back to case 1 does the same.
    for (let n = 2; n <= N(ACSL); n++) {
      await goTo(item, ACSL, n);
      expect(await textOf(panel.locator('[data-variant-text] code')), `case ${n}`).toBe(panelText(caseOf(ACSL, n), 'stdin'));
    }
    await nextBtn(item).click();
    await expect(values(item)).toHaveText('Values: the worked example (case 1)');
    await expect(panel).toBeHidden();
    await expect(runBtn(item)).toHaveText('Run on the sample');
    await press(runBtn(item));
    expect(await resultParts(item)).toEqual(first);
  });
});

// ---------------------------------------------------------------------------------------------
// Behaviour on a variant

test.describe('behaviour', () => {
  test('given values (Medal Ladder): Run shows case 4\'s output; the check passes the ladder and fails the starter; a hard-coded given is reported and stores nothing', async ({ page }) => {
    test.setTimeout(240_000);
    const item = await open(page, MEDAL);
    const starter = MEDAL.item.given!.body;
    await goTo(item, MEDAL, 4);
    const score = Number(caseOf(MEDAL, 4).given!.score);
    const label = `score = ${score}`;
    expect(await variantRun(page, item, LADDER)).toEqual(['Case 4:', `Output: ${medalOf(score)}\n`]);
    expect(await variantCheck(page, item, LADDER)).toBe(`Case 4: ${label} — ✓`);
    await expect(result(item).locator('.case-pass')).toHaveCount(1);
    await expect(feedback(item)).toHaveText(`passed 1 of ${N(MEDAL) - 1} variants`);
    expect(await variantCheck(page, item, starter)).toBe(`Case 4: ${label} — ✗ — your code printed: (nothing)`);

    const stored = await storedVariants(page, 'python-concepts');
    const message = redefinesMessage(['score']);
    expect(await variantRun(page, item, `score = 95\n${LADDER}`)).toEqual([message]);
    expect(await variantCheck(page, item, `score = 95\n${LADDER}`)).toBe(message);
    expect(await storedVariants(page, 'python-concepts')).toBe(stored);
    await expect(feedback(item)).toHaveText(`passed 1 of ${N(MEDAL) - 1} variants`);
    // A redefinition on case 5 stores nothing either.
    await goTo(item, MEDAL, 5);
    expect(await variantCheck(page, item, `score = 95\n${LADDER}`)).toBe(message);
    expect(await storedVariants(page, 'python-concepts')).toBe(stored);
  });

  test('an expression exercise (Fix the Call Before Define): its sample print under "Your code printed", apart from the call', async ({ page }) => {
    test.setTimeout(240_000);
    const item = await open(page, CALL);
    await goTo(item, CALL, 2);
    const c = caseOf(CALL, 2);
    const panel = item.locator('[data-variant-panel]');
    await expect(panel).toBeVisible();
    await expect(panel.locator('.given-label')).toContainText('Called with');
    expect(await textOf(panel.locator('[data-variant-text] code'))).toBe(panelText(c, 'expr'));
    await expect(item.locator('[data-given-block]')).toHaveCount(0);
    const value = String(3 * Number(/triple\((\d+)\)/.exec(c.expr!)![1]));
    expect(await variantRun(page, item, TRIPLE)).toEqual(['Your code printed: 12\n', 'Case 2:', `Value: ${c.expr} → ${value}`]);
    expect(await variantCheck(page, item, TRIPLE)).toBe(`Case 2: ${c.expr} — ✓`);
    expect(await resultParts(item)).toContain('Your own output: 12\n');
    expect(await variantCheck(page, item, CALL.item.starter ?? '')).toBe(`Case 2: ${c.expr} — ✗ — your code stopped with an error`);
    await backBtn(item).click();
    await expect(panel).toBeHidden();
  });

  test('an observe: exercise (Repair the Last Number): Run shows "i was …"', async ({ page }) => {
    test.setTimeout(240_000);
    const item = await open(page, REPAIR);
    await goTo(item, REPAIR, 2);
    const last = Number(caseOf(REPAIR, 2).given!.last);
    const printed = Array.from({ length: last + 1 }, (_, i) => `${i}\n`).join('');
    expect(await variantRun(page, item, REPAIRED)).toEqual(['Case 2:', `Output: ${printed}`, `Value: i was ${last + 1}`]);
    expect(await variantCheck(page, item, REPAIRED)).toBe(`Case 2: last = ${last} — ✓`);
    const broken = REPAIR.item.given!.body;
    const before = Array.from({ length: last }, (_, i) => String(i)).join(' / ') || '(nothing)';
    expect(await variantCheck(page, item, broken)).toBe(`Case 2: last = ${last} — ✗ — your code printed: ${before}; i was ${last}`);
  });

  test('a turtle Try-it (Step Up, reading view): Run draws case 2; wrong geometry with the same stdout fails', async ({ page }) => {
    test.setTimeout(240_000);
    const item = await openItem(page, STEP);
    await goTo(item, STEP, 2);
    const c = caseOf(STEP, 2);
    expect(await textOf(item.locator('[data-given-block] code'))).toBe(givenBlock(c.given!));
    const parts = await variantRun(page, item, STEP_UP);
    expect(parts[0]).toBe('Case 2:');
    expect(parts).toContain('figure');
    await expect(result(item).locator('figure.turtle svg')).toHaveCount(1);
    const label = Object.entries(c.given!).map(([k, v]) => `${k} = ${v}`).join(', ');
    expect(await variantCheck(page, item, STEP_UP)).toBe(`Case 2: ${label} — ✓`);
    const wrong = await variantCheck(page, item, STEP_DOWN);
    expect(wrong.startsWith(`Case 2: ${label} — ✗ — your code printed: (nothing); turtle_segments() was `)).toBe(true);
    expect(await variantCheck(page, item, STEP.item.given!.body)).toMatch(new RegExp(`^Case 2: ${label} — ✗`));
  });

  test('ACSL stdin exercise and the ACSL reading-view Try-it panel: Run and check a variant', async ({ page }) => {
    test.setTimeout(300_000);
    const expected = cpythonOutputs(ACSL, acslSolver);
    const item = await open(page, ACSL);
    await goTo(item, ACSL, 4);
    expect(await variantRun(page, item, acslSolver)).toEqual(['Case 4:', `Output: ${expected[3]}`]);
    const row = await variantCheck(page, item, acslSolver);
    expect(row).toMatch(/^Case 4: input: .* — ✓$/);
    expect(await variantCheck(page, item, ACSL.item.starter ?? '')).toMatch(/^Case 4: input: .* — ✗ — your code printed: \(nothing\)$/);
    await expect(feedback(item)).toHaveText(`passed 1 of ${N(ACSL) - 1} variants`);

    const tryitExpected = cpythonOutputs(ACSL_TRYIT, acslTryitSolution);
    const panel = await openItem(page, ACSL_TRYIT);
    await expect(panel.locator('xpath=..')).toHaveAttribute('data-kind', 'try-it');
    await goTo(panel, ACSL_TRYIT, 3);
    expect(await textOf(panel.locator('[data-variant-text] code'))).toBe(panelText(caseOf(ACSL_TRYIT, 3), 'stdin'));
    expect(await variantRun(page, panel, acslTryitSolution)).toEqual(['Case 3:', `Output: ${tryitExpected[2]}`]);
    expect(await variantCheck(page, panel, acslTryitSolution)).toMatch(/^Case 3: input: .* — ✓$/);
    await expect(feedback(panel)).toHaveText(`passed 1 of ${N(ACSL_TRYIT) - 1} variants`);
  });
});

// ---------------------------------------------------------------------------------------------
// Scoring

test('a program passing only the selected case scores 1/N on full Check, which returns to case 1 first; the next Run uses case 1', async ({ page }) => {
  test.setTimeout(240_000);
  const item = await open(page, MEDAL);
  await goTo(item, MEDAL, 4);
  const score = Number(caseOf(MEDAL, 4).given!.score);
  const only = `if score == ${score}:\n    print("${medalOf(score)}")\n`;
  expect(await variantCheck(page, item, only)).toBe(`Case 4: score = ${score} — ✓`);
  expect(await check(item)).toBe(`1/${N(MEDAL)} cases passed (10%).`);
  const rows = await caseRows(item);
  expect(rows).toHaveLength(N(MEDAL));
  expect(rows.filter((r) => r.endsWith('✓'))).toEqual([`Case 4: score = ${score} — ✓`]);
  await expect(values(item)).toHaveText('Values: the worked example (case 1)');
  expect(await textOf(item.locator('[data-given-block] code'))).toBe(MEDAL.item.given!.block);
  await expect(runBtn(item)).toHaveText('Run');
  await expect(checkBtn(item)).toBeHidden();
  await setCode(page, item, 'print(score)\n');
  await press(runBtn(item));
  expect(await resultParts(item)).toEqual([`Output: ${caseOf(MEDAL, 1).given!.score}\n`]);
});

// ---------------------------------------------------------------------------------------------
// Practice only

interface Snapshot {
  events: string[];
  attempts: string[];
  medal: unknown;
  step: unknown;
  glyph: { state: string | null; text: string };
  live: string;
  strips: Record<string, unknown>;
  toc: unknown;
  map: string[];
  exports: { plain: string; code: string };
}

const FIXED = new Date('2026-12-01T12:00:00.000Z');

/**
 * The progress export of the store, at a fixed time, without and with code. Visiting a lesson page
 * moves the resume position (`scripts/progress-page.ts`), which a snapshot's own page visits do, so
 * the resume records are taken without their `updated_at`; a variant never writes one.
 */
async function exportsOf(page: Page): Promise<{ plain: string; code: string }> {
  const all = await stores(page);
  const resume = (all.resume ?? []).map(({ updated_at: _, ...r }) => r);
  const records = { events: all.events ?? [], attempts: all.attempts ?? [], cards: all.cards ?? [], resume } as unknown as StoreRecords;
  const text = (attempts: boolean) => `${JSON.stringify(buildExport(records, { attempts }, FIXED), null, 1)}\n`;
  return { plain: text(false), code: text(true) };
}

/** Everything a variant must not move, read from the store and the pages that show it. */
async function snapshot(page: Page): Promise<Snapshot> {
  const all = await stores(page);
  const events = (all.events ?? []) as unknown as (ScoreEvent & { item_key: string; timestamp: string })[];
  const progressOf = async (f: Found, revision: string) =>
    itemProgress(
      events.filter((e) => e.item_key === f.item.key).sort((a, b) => a.timestamp.localeCompare(b.timestamp)),
      { revision, scoring: 'cases', cases: N(f) },
    );
  await page.goto(`${MEDAL.page}#${MEDAL.anchor}`);
  await page.locator('[data-practice-layout][data-statuses-ready]').waitFor({ state: 'attached' });
  const medalRevision = (await section(page, MEDAL).getAttribute('data-revision'))!;
  const status = page.locator(`a[data-jump="${MEDAL.anchor}"] [data-jump-status]`);
  const glyph = { state: await status.getAttribute('data-state'), text: (await status.textContent()) ?? '' };
  const live = (await page.locator('[data-pager-live]').textContent()) ?? '';
  const strips: Record<string, unknown> = {};
  let stepRevision = '';
  let toc: unknown = null;
  for (const f of [MEDAL, STEP]) {
    await page.goto(`/${f.book}/${f.entry}/`);
    await page.locator('[data-concept-strip][data-ready]').waitFor({ state: 'attached' });
    const unit = page.locator('[data-unit-status]');
    strips[f.entry] = {
      rows: await page.locator('[data-concept-strip] [data-strip-concept]').evaluateAll((rows) => rows.map((r) => `${r.getAttribute('data-strip-concept')} ${r.getAttribute('data-state')} ${r.textContent?.replace(/\s+/g, ' ').trim()}`)),
      unit: `${await unit.getAttribute('data-state')} ${(await unit.isHidden()) ? 'hidden' : ''} ${(await unit.textContent()) ?? ''}`,
    };
    if (f === STEP) {
      stepRevision = (await section(page, STEP).getAttribute('data-revision'))!;
      await page.locator('[data-lesson-toc][data-toc-scores-ready]').waitFor({ state: 'attached' });
      toc = await page.locator('a[data-toc-tryit]').evaluateAll((links) =>
        links.map((a) => `${a.getAttribute('data-toc-tryit')} ${a.getAttribute('data-state')} ${a.querySelector('[data-toc-score]')?.textContent ?? ''}`),
      );
    }
  }
  await page.goto(`/${MEDAL.book}/`);
  await page.locator('[data-mastery][data-ready]').waitFor({ state: 'attached' });
  const map = await page.locator('[data-mastery] [data-concept] [data-mastery-pct]').allTextContents();
  return {
    events: (all.events ?? []).map((e) => JSON.stringify(e)).sort(),
    attempts: (all.attempts ?? []).map((a) => JSON.stringify(a)).sort(),
    medal: await progressOf(MEDAL, medalRevision),
    step: await progressOf(STEP, stepRevision),
    glyph,
    live,
    strips,
    toc,
    map,
    exports: await exportsOf(page),
  };
}

/**
 * Records check events, and any change to the pager's glyph and live region (practice page) or the
 * TOC's Try-it scores (reading view), on the open page.
 */
async function watchPage(page: Page, f: Found | null): Promise<void> {
  await page.evaluate((anchor) => {
    const w = window as unknown as { __watched: string[] };
    w.__watched = [];
    for (const name of ['py4kids:check-start', 'py4kids:check']) document.addEventListener(name, () => w.__watched.push(name));
    const observer = new MutationObserver((records) => {
      for (const r of records) w.__watched.push(`mutation ${r.type} ${r.attributeName ?? ''} ${(r.target as Element).outerHTML?.slice(0, 80) ?? r.target.textContent}`);
    });
    const all = { subtree: true, childList: true, characterData: true, attributes: true };
    const live = document.querySelector('[data-pager-live]');
    if (live) observer.observe(live, all);
    const glyph = anchor ? document.querySelector(`a[data-jump="${anchor}"] [data-jump-status]`) : null;
    if (glyph) observer.observe(glyph, all);
    for (const link of document.querySelectorAll('a[data-toc-tryit]')) {
      observer.observe(link, { attributes: true, attributeFilter: ['data-state'] });
      const score = link.querySelector('[data-toc-score]');
      if (score) observer.observe(score, all);
    }
  }, f?.anchor ?? null);
}
const watched = (page: Page) => page.evaluate(() => (window as unknown as { __watched: string[] }).__watched);

test('practice only: variant work moves no progress, score, status, map, TOC or export, and fires no check event', async ({ page }) => {
  test.setTimeout(900_000);
  await watchRuns(page.context());
  await page.goto('/');
  const before = await snapshot(page);
  expect(before.events).toEqual([]);

  // Medal Ladder (practice page, with the pager): pass, fail, redefinition, Stop, timeout; Runs too.
  let item = await open(page, MEDAL);
  await page.locator('[data-practice-layout][data-statuses-ready]').waitFor({ state: 'attached' });
  await watchPage(page, MEDAL);
  await goTo(item, MEDAL, 4);
  await variantRun(page, item, LADDER);
  expect(await variantCheck(page, item, LADDER)).toMatch(/— ✓$/);
  expect(await variantCheck(page, item, 'print("nope")\n')).toMatch(/— ✗ — your code printed: nope$/);
  await variantRun(page, item, `score = 1\n${LADDER}`);
  expect(await variantCheck(page, item, `score = 1\n${LADDER}`)).toBe(redefinesMessage(['score']));
  await setCode(page, item, 'import time\ntime.sleep(20)\n');
  await stopOnceDispatched(page, item, checkBtn(item));
  await expect(runBtn(item)).toBeEnabled({ timeout: 60_000 });
  expect((await caseRows(item))[0]).toBe('Case 4: stopped');
  expect(await variantCheck(page, item, 'while True:\n    pass\n')).toBe(`Case 4: score = ${caseOf(MEDAL, 4).given!.score} — ✗ — your code ran out of time`);
  await variantRun(page, item, 'while True:\n    pass\n');
  expect(await watched(page)).toEqual([]);

  // Step Up (a reading-view Try-it, with the TOC score): pass and fail.
  item = await openItem(page, STEP);
  await page.locator('[data-lesson-toc][data-toc-scores-ready]').waitFor({ state: 'attached' });
  await watchPage(page, null);
  await goTo(item, STEP, 3);
  await variantRun(page, item, STEP_UP);
  expect(await variantCheck(page, item, STEP_UP)).toMatch(/— ✓$/);
  expect(await variantCheck(page, item, STEP_DOWN)).toMatch(/— ✗/);
  expect(await watched(page)).toEqual([]);

  const after = await snapshot(page);
  expect(after).toEqual(before);
  // The only memory is the on-device feedback line.
  expect(JSON.parse((await storedVariants(page, 'python-concepts'))!)).toEqual({
    [MEDAL.item.key]: { revision: expect.stringMatching(/^sha256:[0-9a-f]{64}$/), passed: [4] },
    [STEP.item.key]: { revision: expect.stringMatching(/^sha256:[0-9a-f]{64}$/), passed: [3] },
  });

  // Positive control: a full Check moves the best score, the pager, the strip and the map.
  item = await open(page, MEDAL);
  await setCode(page, item, LADDER);
  expect(await check(item)).toBe(`${N(MEDAL)}/${N(MEDAL)} cases passed (100%).`);
  await expect(page.locator(`a[data-jump="${MEDAL.anchor}"] [data-jump-status]`)).toHaveAttribute('data-state', 'passed');
  const passed = await snapshot(page);
  expect((passed.medal as { best: number }).best).toBe(1);
  expect((before.medal as { best: number }).best).toBe(0);
  expect(passed.glyph).not.toEqual(before.glyph);
  expect(passed.strips[MEDAL.entry]).not.toEqual(before.strips[MEDAL.entry]);
  expect(passed.map).not.toEqual(before.map);
  expect(passed.events).toHaveLength(1);
  expect(passed.exports.code).not.toBe(before.exports.code);

  // Variant work over that history (with code in the store) still moves nothing.
  item = await open(page, MEDAL);
  await goTo(item, MEDAL, 6);
  expect(await variantCheck(page, item, LADDER)).toMatch(/— ✓$/);
  expect(await variantCheck(page, item, 'print("nope")\n')).toMatch(/— ✗/);
  const again = await snapshot(page);
  expect(again).toEqual(passed);

  // An export/import round-trip carries no variant history.
  const file = again.exports.code;
  expect(file).not.toMatch(/variant/i);
  await page.goto('/');
  await page.evaluate(
    () =>
      new Promise<void>((resolve, reject) => {
        localStorage.clear();
        const req = indexedDB.deleteDatabase('py4kids');
        req.onsuccess = () => resolve();
        req.onerror = () => reject(req.error);
        req.onblocked = () => reject(new Error('blocked'));
      }),
  );
  await page.goto('/');
  await page.getByLabel('Import progress from a file').setInputFiles({ name: 'p.json', mimeType: 'application/json', buffer: Buffer.from(file) });
  await expect(page.locator('[data-transfer-status]')).toHaveAttribute('data-state', 'ok');
  expect(await page.evaluate(() => Object.keys(localStorage).filter((k) => k.startsWith('py4kids-variants:')))).toEqual([]);
  const restored = await snapshot(page);
  expect(restored.exports).toEqual(again.exports);
  item = await open(page, MEDAL);
  await expect(feedback(item)).toHaveText(`passed 0 of ${N(MEDAL) - 1} variants`);
});

// ---------------------------------------------------------------------------------------------
// Stop

test.describe('Stop', () => {
  test('during the first, delayed projection fetch: the selection stays on case 1 and the item is idle afterwards', async ({ page }) => {
    const held = await gate(page, `**${MEDAL.page}check/*.json`);
    const item = await open(page, MEDAL);
    await nextBtn(item).click();
    await expect.poll(held.held).toBe(1);
    // Busy while fetching: every action waits, Stop is offered.
    for (const b of [runBtn(item), item.locator('[data-check-item]'), nextBtn(item), backBtn(item), checkBtn(item)]) await expect(b).toBeDisabled();
    await item.locator('[data-stop]').click();
    held.release();
    await expect(runBtn(item)).toBeEnabled();
    await expect(item.locator('[data-stop]')).toBeHidden();
    await expect(values(item)).toHaveText('Values: the worked example (case 1)');
    await expect(runBtn(item)).toHaveText('Run');
    await expect(checkBtn(item)).toBeHidden();
    // The next press goes on (the projection is loaded now).
    await nextBtn(item).click();
    await expect(values(item)).toHaveText(valuesLabel(2, N(MEDAL)));
  });

  test('during a variant Run: "Case n: stopped" with the restart note', async ({ page }) => {
    test.setTimeout(240_000);
    await watchRuns(page.context());
    const item = await open(page, MEDAL);
    await goTo(item, MEDAL, 4);
    await variantRun(page, item, 'print("warm")\n');
    await setCode(page, item, SWALLOW);
    await stopOnceDispatched(page, item, runBtn(item));
    await expect(runBtn(item)).toBeEnabled({ timeout: 60_000 });
    const parts = await resultParts(item);
    expect(parts[0]).toBe('Case 4: stopped');
    expect(parts).toContain('Stopped.');
    expect(parts.some((p) => /^Python had to restart to stop your program \(about \d+ s\)\.$/.test(p))).toBe(true);
  });

  test('during a delayed file fetch: no run starts, "Case n: stopped"', async ({ page }) => {
    test.setTimeout(240_000);
    await watchRuns(page.context());
    const FILE = `${MEDAL.page}check/variants-test-note.txt`;
    await patchCheck(page, MEDAL, (c) => ({ ...c, files: [{ path: 'note.txt', url: FILE }] }) as ClientCheck);
    const held = await gate(page, `**${FILE}`, (route) => route.fulfill({ status: 200, contentType: 'text/plain', body: 'note\n' }));
    held.release();
    const item = await open(page, MEDAL);
    await goTo(item, MEDAL, 3);
    // Boot Python first, so the only thing in flight below is the file fetch.
    await variantRun(page, item, 'print(open("note.txt").read(), end="")\n');
    expect(await resultParts(item)).toEqual(['Case 3:', 'Output: note\n']);
    const runs = (await runsSeen(page)).length;
    expect(runs).toBeGreaterThan(0);

    for (const action of [runBtn(item), checkBtn(item)]) {
      const hold = await gate(page, `**${FILE}`, (route) => route.fulfill({ status: 200, contentType: 'text/plain', body: 'note\n' }));
      await action.click();
      await expect.poll(hold.held).toBe(1);
      await item.locator('[data-stop]').click();
      hold.release();
      await expect(runBtn(item)).toBeEnabled();
      await expect(result(item)).toHaveText('Case 3: stopped');
      expect((await runsSeen(page)).length).toBe(runs);
      await page.unroute(`**${FILE}`);
    }
  });

  test('during a delayed hash comparison: the row says stopped and the store is unchanged', async ({ page }) => {
    test.setTimeout(240_000);
    await page.addInitScript(() => {
      const w = window as unknown as { __digestGate: Promise<void> | null; __digestHeld: number };
      w.__digestGate = null;
      w.__digestHeld = 0;
      const digest = SubtleCrypto.prototype.digest;
      SubtleCrypto.prototype.digest = function (this: SubtleCrypto, ...args: Parameters<SubtleCrypto['digest']>) {
        const out = digest.apply(this, args);
        const held = w.__digestGate;
        if (held === null) return out;
        w.__digestHeld++;
        return held.then(() => out);
      } as SubtleCrypto['digest'];
    });
    const item = await open(page, MEDAL);
    await goTo(item, MEDAL, 4);
    await variantRun(page, item, LADDER);
    const stored = await storedVariants(page, 'python-concepts');
    await setCode(page, item, LADDER);
    await page.evaluate(() => {
      const w = window as unknown as { __digestGate: Promise<void> | null; __release: () => void };
      w.__digestGate = new Promise<void>((r) => (w.__release = r));
    });
    await checkBtn(item).click();
    await expect.poll(() => page.evaluate(() => (window as unknown as { __digestHeld: number }).__digestHeld), { timeout: 60_000 }).toBeGreaterThan(0);
    await item.locator('[data-stop]').click();
    await page.evaluate(() => {
      const w = window as unknown as { __digestGate: Promise<void> | null; __release: () => void };
      w.__digestGate = null;
      w.__release();
    });
    await expect(runBtn(item)).toBeEnabled();
    expect(await caseRows(item)).toEqual(['Case 4: stopped']);
    await expect(result(item)).not.toContainText('✓');
    expect(await storedVariants(page, 'python-concepts')).toBe(stored);
    await expect(feedback(item)).toHaveText(`passed 0 of ${N(MEDAL) - 1} variants`);
  });

  test('full Check keeps its existing messages: stopped before any case, and interrupted while running', async ({ page }) => {
    test.setTimeout(240_000);
    await watchRuns(page.context());
    // The projection held during a full Check, then Stop: no case runs.
    const held = await gate(page, `**${MEDAL.page}check/*.json`);
    const item = await open(page, MEDAL);
    await setCode(page, item, LADDER);
    await item.locator('[data-check-item]').click();
    await expect.poll(held.held).toBe(1);
    await item.locator('[data-stop]').click();
    held.release();
    await expect(item.locator('[data-check-item]')).toBeEnabled({ timeout: 60_000 });
    const notRun = (from: number) => Array.from({ length: N(MEDAL) - from + 1 }, (_, i) => `Case ${i + from}: not run (stopped)`);
    const status = `${N(MEDAL)} not run (stopped). A stopped Check does not count toward your score.`;
    expect(await caseRows(item)).toEqual(notRun(1));
    await expect(result(item).locator('.check-status')).toHaveText(status);
    expect((await runsSeen(page)).filter((r) => r.n !== null)).toEqual([]);

    // Interrupted while running case 1 (a Run first boots Python).
    await variantRun(page, item, 'print("warm")\n');
    await setCode(page, item, `import time\ntime.sleep(30)\n${LADDER}`);
    await stopOnceDispatched(page, item, item.locator('[data-check-item]'));
    await expect(item.locator('[data-check-item]')).toBeEnabled({ timeout: 60_000 });
    expect(await caseRows(item)).toEqual(['Case 1: stopped', ...notRun(2)]);
    await expect(result(item).locator('.check-status')).toHaveText(status);
  });
});

// ---------------------------------------------------------------------------------------------
// The feedback line

test('the feedback line: a pass on case 4 counts, survives a reload before any fetch, and a new revision resets it', async ({ page }) => {
  test.setTimeout(240_000);
  const item = await open(page, MEDAL);
  const total = N(MEDAL) - 1;
  await expect(feedback(item)).toHaveText(`passed 0 of ${total} variants`);
  await goTo(item, MEDAL, 4);
  expect(await variantCheck(page, item, LADDER)).toMatch(/— ✓$/);
  await expect(feedback(item)).toHaveText(`passed 1 of ${total} variants`);

  const fetched: string[] = [];
  page.on('request', (r) => {
    if (r.url().includes('/check/')) fetched.push(r.url());
  });
  await page.reload();
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  await expect(feedback(section(page, MEDAL))).toHaveText(`passed 1 of ${total} variants`);
  expect(fetched).toEqual([]);

  // A routed projection with a new, well-formed revision.
  const served = (await section(page, MEDAL).getAttribute('data-revision'))!;
  const revision = `sha256:${'d'.repeat(64)}`;
  expect(revision).not.toBe(served);
  await patchCheck(page, MEDAL, (c) => ({ ...c, revision }) as ClientCheck);
  await page.reload();
  const again = section(page, MEDAL);
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  await expect(feedback(again)).toHaveText(`passed 1 of ${total} variants`);
  await nextBtn(again).click();
  await expect(values(again)).toHaveText(valuesLabel(2, N(MEDAL)));
  await expect(feedback(again)).toHaveText(`passed 0 of ${total} variants`);
});

// ---------------------------------------------------------------------------------------------
// Busy and results

test('busy and results: the buttons are disabled during a delayed fetch and a run; switching clears a result', async ({ page }) => {
  test.setTimeout(240_000);
  const held = await gate(page, `**${MEDAL.page}check/*.json`);
  const item = await open(page, MEDAL);
  const all = () => [runBtn(item), item.locator('[data-check-item]'), nextBtn(item), backBtn(item), checkBtn(item)];
  await nextBtn(item).click();
  await expect.poll(held.held).toBe(1);
  for (const b of all()) await expect(b).toBeDisabled();
  held.release();
  await expect(values(item)).toHaveText(valuesLabel(2, N(MEDAL)));
  for (const b of all()) await expect(b).toBeEnabled();

  await setCode(page, item, 'import time\ntime.sleep(4)\nprint("done")\n');
  await runBtn(item).click();
  for (const b of all()) await expect(b).toBeDisabled();
  await expect(runBtn(item)).toBeEnabled({ timeout: 120_000 });
  expect(await resultParts(item)).toEqual(['Case 2:', 'Output: done\n']);
  await nextBtn(item).click();
  await expect(values(item)).toHaveText(valuesLabel(3, N(MEDAL)));
  await expect(result(item)).toBeEmpty();
  await setCode(page, item, 'print("x")\n');
  await press(checkBtn(item));
  await expect(result(item).locator('.case-list')).toHaveCount(1);
  await nextBtn(item).click();
  await expect(values(item)).toHaveText(valuesLabel(4, N(MEDAL)));
  await expect(result(item)).toBeEmpty();
});

// ---------------------------------------------------------------------------------------------
// Files

test('files: a preloaded case file is read by both variant actions; an unmounted marker is never seen again', async ({ page }) => {
  test.setTimeout(240_000);
  const NOTE = 'hello from case 2\n';
  await patchCheck(page, MEDAL, async (raw) => {
    const c = raw as CasesCheck;
    const cases = await Promise.all(
      c.cases.map(async (x) => {
        if (x.n === 2) return { ...x, files: { 'note.txt': NOTE }, hash: await passingHash(MEDAL, c, 2, NOTE) };
        if (x.n === 3) return { ...x, hash: await passingHash(MEDAL, c, 3, 'clean\n') };
        return x;
      }),
    );
    return { ...c, cases };
  });
  const item = await open(page, MEDAL);
  await goTo(item, MEDAL, 2);
  const read = 'print(open("note.txt").read(), end="")\n';
  expect(await variantRun(page, item, read)).toEqual(['Case 2:', `Output: ${NOTE}`]);
  expect(await variantCheck(page, item, read)).toBe(`Case 2: score = ${caseOf(MEDAL, 2).given!.score} — ✓`);

  await goTo(item, MEDAL, 3);
  const marker = 'import os\nprint("seen" if os.path.exists("marker.txt") else "clean")\nwith open("marker.txt", "w") as f:\n    f.write("x")\n';
  expect(await variantRun(page, item, marker)).toEqual(['Case 3:', 'Output: clean\n']);
  expect(await variantRun(page, item, marker)).toEqual(['Case 3:', 'Output: clean\n']);
  expect(await variantCheck(page, item, marker)).toBe(`Case 3: score = ${caseOf(MEDAL, 3).given!.score} — ✓`);
  // The case file belongs to case 2 alone.
  expect(await variantRun(page, item, 'import os\nprint(os.path.exists("note.txt"))\n')).toEqual(['Case 3:', 'Output: False\n']);
});

// ---------------------------------------------------------------------------------------------
// The leak test (design 017 D5)

test('leak (D5): a planted reference output never reaches the page; a pass shows only the permitted text; no answer request', async ({ browser }) => {
  test.setTimeout(360_000);
  const context = await browser.newContext();
  const page = await context.newPage();
  const n = 4;
  const sentinel = `zqvariantleak${Date.now().toString(36)}x${Math.random().toString(36).slice(2, 10)}`.replace(/[^a-z0-9]/g, '');
  expect(sentinel).toMatch(/^[a-z0-9]+$/);
  const f = SUPPLY;
  expect(f.item.answer_visibility).toBe('none');
  expect(f.item.cases!.every((c) => c.observe === undefined && c.expr === undefined && c.given !== undefined)).toBe(true);

  // 1. The routed projection: case n's hash is the sentinel's (framed as passingProjection frames it), and a test revision.
  const revision = `sha256:${'e'.repeat(64)}`;
  let served: CasesCheck | null = null;
  let routed: CasesCheck | null = null;
  await page.route(`**${f.page}check/*.json`, async (route) => {
    const response = await route.fetch();
    const check = (await response.json()) as CasesCheck;
    if (check.key !== f.item.key) return route.fulfill({ response });
    served = check;
    const framed = frameObservation(normalise(`${sentinel}\n`, check.format), false, null);
    const hash = await caseHash(check.key, n, framed);
    routed = { ...check, revision, cases: check.cases.map((c) => (c.n === n ? { ...c, hash } : c)) };
    await route.fulfill({ response, json: routed });
  });
  const requests: string[] = [];
  const bodies: Promise<Buffer>[] = [];
  context.on('request', (r) => requests.push(r.url()));
  context.on('response', (r) => bodies.push(r.body().catch(() => Buffer.alloc(0))));

  /** The sentinel anywhere in the page: text, attributes, form values, shadow roots, storage. */
  const pageHas = () =>
    page.evaluate((s) => {
      const scan = (root: Document | ShadowRoot): boolean => {
        for (const el of root.querySelectorAll('*')) {
          for (const a of el.attributes) if (a.value.includes(s)) return true;
          const value = (el as HTMLInputElement).value;
          if (typeof value === 'string' && value.includes(s)) return true;
          if (el.shadowRoot && scan(el.shadowRoot)) return true;
        }
        const text = root instanceof Document ? root.documentElement.textContent : root.textContent;
        return (text ?? '').includes(s);
      };
      const stored = [...Object.values(localStorage), ...Object.values(sessionStorage)].join('\n');
      return scan(document) || stored.includes(s);
    }, sentinel);
  const bodiesHave = async () => (await Promise.all(bodies)).some((b) => b.includes(sentinel));

  const item = await open(page, f);
  expect(await pageHas()).toBe(false);

  // 2. Switch to case n, Run the starter and fail its check: the sentinel is nowhere.
  await goTo(item, f, n);
  expect(served).not.toBeNull();
  // The routed body differs from the served one only in case n's hash and the revision.
  const s = served! as CasesCheck;
  const r = routed! as CasesCheck;
  expect(r.revision).not.toBe(s.revision);
  expect(s.revision).toMatch(/^sha256:[0-9a-f]{64}$/);
  expect(r.cases.find((c) => c.n === n)!.hash).not.toBe(s.cases.find((c) => c.n === n)!.hash);
  expect({ ...r, revision: s.revision, cases: r.cases.map((c) => (c.n === n ? { ...c, hash: s.cases.find((x) => x.n === n)!.hash } : c)) }).toEqual(s);

  const starter = f.item.given!.body;
  const c = r.cases.find((x) => x.n === n)!;
  await variantRun(page, item, starter);
  expect(await variantCheck(page, item, starter)).toBe(caseRowText(c, false, { status: 'ok', stdout: '', observation: { stdout: '', observed: false } }));
  expect(await pageHas()).toBe(false);
  expect(await bodiesHave()).toBe(false);

  // 3. A program printing the sentinel passes: exactly the row; a Run shows exactly its own output.
  const program = `print("${sentinel}")\n`;
  expect(await variantCheck(page, item, program)).toBe(caseRowText(c, true, { status: 'ok', stdout: '' }));
  expect(await resultParts(item)).toEqual([caseRowText(c, true, { status: 'ok', stdout: '' })]);
  expect(caseRowText(c, true, { status: 'ok', stdout: '' })).toBe(`Case ${n}: ${Object.entries(c.given!).map(([k, v]) => `${k} = ${v}`).join(', ')} — ✓`);
  expect(await variantRun(page, item, program)).toEqual([`Case ${n}:`, `Output: ${sentinel}\n`]);

  // 4. No answer request, here or during variant work on an odd exercise with a real answer.
  const call = await open(page, CALL);
  const answerHref = (await call.getAttribute('data-answer-href'))!;
  expect(answerHref).toMatch(/\/answer\/.+\.json$/);
  await goTo(call, CALL, 3);
  await variantRun(page, call, TRIPLE);
  expect(await variantCheck(page, call, TRIPLE)).toMatch(/— ✓$/);
  expect(await variantCheck(page, call, 'def triple(n):\n    return n\n')).toMatch(/— ✗/);
  await expect(call.locator('[data-answer-slot]')).toBeHidden();
  expect(requests.filter((u) => u.includes('/answer/'))).toEqual([]);
  await context.close();
});

// ---------------------------------------------------------------------------------------------
// axe

const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

for (const scheme of ['light', 'dark'] as const) {
  test.describe(`axe with a variant shown, ${scheme}`, () => {
    test.use({ colorScheme: scheme });
    test('the values label, the panels, a variant result and the feedback line pass WCAG 2.2 AA', async ({ page }) => {
      test.setTimeout(240_000);
      const axe = async () => {
        const results = await new AxeBuilder({ page }).withTags(WCAG_AA).analyze();
        const blocking = results.violations.filter((v) => v.tags.some((t) => WCAG_AA.includes(t)));
        expect(blocking.map((v) => `${v.impact} ${v.id}: ${v.help} (${v.nodes.length})`)).toEqual([]);
      };
      // An expression item: the Called-with panel and a variant Run's blocks.
      const item = await open(page, CALL);
      await goTo(item, CALL, 2);
      await variantRun(page, item, TRIPLE);
      await axe();
      // A given-values item: the Given panel on case 4, a variant check row and the feedback line.
      const medal = await open(page, MEDAL);
      await goTo(medal, MEDAL, 4);
      expect(await variantCheck(page, medal, LADDER)).toMatch(/— ✓$/);
      await expect(feedback(medal)).toBeVisible();
      await axe();
    });
  });
}
