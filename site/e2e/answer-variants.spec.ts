/**
 * Short-answer variants in a real browser (plan sav-001 Part 5, design 018 D5-D6 and §3): "Try
 * other values" replaces a short answer's question by a generated one, as practice that never
 * scores. Plan sav-002 Part 3 adds the statements with a command fence, a table and named choices,
 * plan sav-003 Part 3 those with operators, a machine's table and a netlist,
 * plan sav-004 Part 3 one with an assembly program, plan sav-005 Part 3 a definition by cases,
 * plan sav-006 Part 3 a LISP program, whose lines are highlighted, plan sav-007 Part 3 programs in
 * ACSL pseudocode and in Python, with their input, plan sav-008 Part 3 a signed input of two names
 * and a word, and plan sav-009 Part 3 an input of several lines.
 *
 * Items (picked from the exported ACSL bundle by key): *Round and Round* (e-012, one line of code),
 * *Which Is Largest?* (e-052, a list), *How Much Green?* (e-054, bold text and a colour), the Try-it
 * *A Hex Card* (u01t01, two copies of one value, in the reading view) and *Binary to Decimal*
 * (e-040), an odd exercise whose real answer is locked. Each question's answer is worked out here
 * from its own statement: the bundle holds only hashes. *Popped and Pushed* (Unit 09 e-018, a
 * `text` fence), *Read the Matrix* (Unit 12 e-026, a table) and *One Stroke* (Unit 12 e-008, `YES`
 * or `NO`) are answered from what the page shows, and so are *Sixteen Rows* of Unit 08 (e-042, a
 * Boolean expression), *Counting Accepted Strings* (Unit 11 c9c144dc, an FSA) and *Sixteen Rows* of Unit 13
 * (e-026, a netlist), *Odd Squares* (Unit 15 987a91ab, a program), *Odd, Even and Threes* (Unit 02
 * 0ff04372, a recursive definition), *Four Shortcuts* (Unit 07 1c562367, LISP), *The Best Remainder*
 * (Unit 06 5435da91, pseudocode with its input in a code span), *Digits Backwards* (Unit 06 9b7f57ab,
 * Python with an Input block), *One Pass of Swaps* (Unit 10 b59b6dc0, a Python list), *Nested Decisions*
 * (Unit 03 0c40ee09, two signed numbers in code spans), *Front or Back* (Unit 14 8724e18e, a word in
 * an Input block) and *Trace the Sentinel Loop* (Unit 00 cb202366, an Input block of five lines).
 *
 * - the controls: present on those, absent on a checkpoint question and on a short answer left out (exempt);
 * - the switch: the whole statement, the label, Back, the wrap, and variant 1 exactly as it was;
 * - checking by click and by keyboard; the box and the verdict cleared by every switch;
 * - locks: the first fetch, a pending check; failures: an error, a missing file, another version;
 * - practice only: stores, exports, events, glyph and contents unchanged; no answer request; the
 *   answer slot and the "also check" list hidden; the authored Check as before;
 * - the feedback line; axe in light and dark; no sideways page scroll at phone width.
 *
 * Offline use is in e2e-pwa/answer-variants.spec.ts.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator, type Page, type Route } from '@playwright/test';
import { buildExport } from '../src/lib/progress-io';
import type { StoreRecords } from '../src/lib/progress';
import { valuesLabel, type VariantsFile } from '../src/lib/variants';
import { allValues, answerFrom, answerTo, exportedText, valuesIn, variantItem, versions, wrongFor } from './helpers/answer-variants';
import { allItems, type Found } from './helpers/content';
import { open, section } from './helpers/practice';
import { stores } from './helpers/site';

test.describe.configure({ mode: 'parallel' });

const CODE = variantItem('unit-05-bit-string-flicking/exercises/e-012');
const LIST = variantItem('unit-01-computer-number-systems/exercises/e-052');
const COLOUR = variantItem('unit-01-computer-number-systems/exercises/e-054');
const ODD = variantItem('unit-01-computer-number-systems/exercises/e-040');
const TRYIT = variantItem('unit-01-computer-number-systems/lesson/u01t01');
const FENCE = variantItem('unit-09-data-structures/exercises/e-018');
const TABLE = variantItem('unit-12-graph-theory/exercises/e-026');
const CHOICES = variantItem('unit-12-graph-theory/exercises/e-008');
const OPERATORS = variantItem('unit-08-boolean-algebra/exercises/e-042');
const MACHINE = variantItem('unit-11-fsas-regular-expressions/exercises/c9c144dc');
const NETLIST = variantItem('unit-13-digital-electronics/exercises/e-026');
const PROGRAM = variantItem('unit-15-assembly-language/exercises/987a91ab');
const CASES = variantItem('unit-02-recursive-functions/exercises/0ff04372');
const LISP = variantItem('unit-07-lisp/exercises/1c562367');
const PSEUDOCODE = variantItem('unit-06-wdtpd-looping/exercises/5435da91');
const PYTHON = variantItem('unit-06-wdtpd-looping/exercises/9b7f57ab');
const ARRAY = variantItem('unit-10-wdtpd-arrays/exercises/b59b6dc0');
const SIGNED = variantItem('unit-03-wdtpd-branching/exercises/0c40ee09');
const WORD = variantItem('unit-14-wdtpd-strings/exercises/8724e18e');
const LINES = variantItem('unit-00-acsl-foundations/exercises/cb202366');

/** The item in a test's name: two of them are called *Sixteen Rows*. */
const named = (f: Found) => `${f.item.title}, ${f.entry.slice(0, 7)}`;

const RELOAD_NOTE = 'Reload the page to try other values.';
const FETCH_ERROR = 'Something went wrong while loading the other values. Try again, or reload the page.';
const EXAMPLE = 'Values: the worked example (case 1)';

// ---------------------------------------------------------------------------------------------
// Driving an item

const statement = (item: Locator) => item.locator('.statement');
const values = (item: Locator) => item.locator('[data-variant-values]');
const nextBtn = (item: Locator) => item.locator('[data-variant-next]');
const backBtn = (item: Locator) => item.locator('[data-variant-back]');
const variantBtn = (item: Locator) => item.locator('[data-variant-check]');
const ownBtn = (item: Locator) => item.locator('[data-answer-check]');
const box = (item: Locator) => item.locator('textarea[data-answer]');
const result = (item: Locator) => item.locator('[data-result]');
const verdict = (item: Locator) => result(item).locator('.verdict');
const feedback = (item: Locator) => item.locator('[data-variant-feedback]');
const slot = (item: Locator) => item.locator('[data-answer-slot]');

/** Open an item: its practice page, or (a Try-it) its reading view at its panel. */
async function openItem(page: Page, f: Found): Promise<Locator> {
  if (f.item.kind !== 'try-it') return open(page, f);
  await page.goto(`/${f.book}/${f.entry}/`);
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  const item = page.locator(`[data-kind="try-it"] section.practice-item[data-item-key="${f.item.key}"]`);
  await item.scrollIntoViewIfNeeded();
  return item;
}

/** Press "Try other values" until version `n` is shown. */
async function goTo(item: Locator, f: Found, n: number): Promise<void> {
  const label = valuesLabel(n, versions(f));
  for (let i = 0; i <= versions(f) && (await values(item).textContent()) !== label; i++) {
    const before = (await values(item).textContent())!;
    await nextBtn(item).click();
    await expect(values(item)).not.toHaveText(before);
    await expect(nextBtn(item)).toBeEnabled();
  }
  await expect(values(item)).toHaveText(label);
}

/** Type an answer, press the visible submit button, and read the verdict. */
async function submit(item: Locator, typed: string): Promise<string> {
  await box(item).fill(typed);
  const button = item.locator('[data-answer-form] button[type="submit"]:not([hidden])');
  await button.click();
  await expect(button).toBeEnabled();
  return (await verdict(item).textContent()) ?? '';
}

const flat = (text: string) => text.replace(/\s+/g, ' ').trim();
const shown = async (item: Locator) => flat(await statement(item).innerText());

const VARIANTS = '**/practice/variants/*.json';

/** Holds matching requests until `release()`. */
async function gate(page: Page, pattern: string): Promise<{ held: () => number; release: () => void }> {
  let release!: () => void;
  const opened = new Promise<void>((r) => (release = r));
  let held = 0;
  await page.route(pattern, async (route) => {
    held++;
    await opened;
    await route.fallback();
  });
  return { held: () => held, release };
}

/** Records the page's check events in `window.__checks`. */
const watchChecks = (page: Page) =>
  page.evaluate(() => {
    const w = window as unknown as { __checks: string[] };
    w.__checks = [];
    for (const name of ['py4kids:check-start', 'py4kids:check', 'py4kids:checklist']) window.addEventListener(name, () => w.__checks.push(name), true);
  });
const checksSeen = (page: Page) => page.evaluate(() => (window as unknown as { __checks: string[] }).__checks);

/** The item's events and attempts in the store. */
async function recorded(page: Page, f: Found): Promise<{ events: Record<string, unknown>[]; attempts: Record<string, unknown>[] }> {
  const all = await stores(page);
  const mine = (rows: Record<string, unknown>[] | undefined) => (rows ?? []).filter((r) => r.item_key === f.item.key);
  return { events: mine(all.events), attempts: mine(all.attempts) };
}
const NOTHING = { events: [], attempts: [] };

// ---------------------------------------------------------------------------------------------
// The controls and the switch

test('controls: on each shape of short answer and on a Try-it; none on a checkpoint question or an exempt short answer', async ({ page }) => {
  for (const f of [CODE, LIST, COLOUR, ODD, TRYIT, FENCE, TABLE, CHOICES, OPERATORS, MACHINE, NETLIST, PROGRAM, CASES, LISP, PSEUDOCODE, PYTHON, ARRAY, SIGNED, WORD, LINES]) {
    const item = await openItem(page, f);
    await expect(values(item), f.item.key).toHaveText(EXAMPLE);
    await expect(values(item)).toHaveAttribute('aria-live', 'polite');
    await expect(nextBtn(item)).toHaveText('Try other values');
    await expect(nextBtn(item)).toBeVisible();
    await expect(ownBtn(item)).toHaveText('Check');
    await expect(ownBtn(item)).toBeVisible();
    // Variant 1: only the item's own Check submits.
    await expect(variantBtn(item)).toBeHidden();
    await expect(backBtn(item)).toBeHidden();
    await expect(feedback(item)).toHaveText(`passed 0 of ${versions(f) - 1} variants`);
  }
  const acsl = allItems().filter((f) => f.book === 'acsl' && f.item.check.kind === 'answer');
  const checkpoint = acsl.find((f) => f.item.kind === 'checkpoint')!;
  const exempt = acsl.find((f) => f.item.kind === 'unit' && f.item.variants === undefined)!;
  for (const f of [checkpoint, exempt]) {
    const item = await openItem(page, f);
    await expect(item.locator('[data-answer-form]'), f.item.key).toBeAttached();
    await expect(item.locator('[data-variant-next], [data-variant-check], [data-variant-back], [data-variant-values], [data-variant-feedback]')).toHaveCount(0);
    await expect(item.locator('[data-answer-form] button')).toHaveText(['Check']);
    for (const name of ['data-variants-href', 'data-variant-version', 'data-variant-total']) expect(await item.getAttribute(name)).toBeNull();
  }
});

for (const f of [CODE, LIST, COLOUR, TRYIT, FENCE, TABLE, CHOICES, OPERATORS, MACHINE, NETLIST, PROGRAM, CASES, LISP, PSEUDOCODE, PYTHON, ARRAY, SIGNED, WORD, LINES]) {
  test(`the switch replaces the whole statement and the wrap restores it: ${named(f)}`, async ({ page }) => {
    const item = await openItem(page, f);
    const authored = await statement(item).innerHTML();
    // Mark the authored nodes, to tell them from a re-rendered copy.
    await statement(item).evaluate((s) => ((s.firstElementChild as HTMLElement & { authored?: boolean }).authored = true));
    const example = valuesIn(f, 1);
    for (const row of f.item.variants!) {
      await nextBtn(item).click();
      await expect(values(item)).toHaveText(`Values: case ${row.n} of ${versions(f)}`);
      const text = await shown(item);
      // No value of the example is left (u01t01 shows its value twice), and every new one is there.
      for (const v of valuesIn(f, row.n)) expect(text, `variant ${row.n}`).toContain(v);
      for (const v of example.filter((x) => !valuesIn(f, row.n).includes(x))) expect(text, `variant ${row.n}: stale ${v}`).not.toContain(v);
      await expect(item).toHaveAttribute('data-on-variant', '');
      await expect(ownBtn(item)).toBeHidden();
      await expect(variantBtn(item)).toBeVisible();
      await expect(variantBtn(item)).toHaveText('Check these values');
      await expect(backBtn(item)).toBeVisible();
      await expect(nextBtn(item)).toBeFocused();
    }
    const isAuthored = async () => {
      await expect(values(item)).toHaveText(EXAMPLE);
      expect(await statement(item).innerHTML()).toBe(authored);
      expect(await statement(item).evaluate((s) => (s.firstElementChild as HTMLElement & { authored?: boolean }).authored)).toBe(true);
      expect(await item.getAttribute('data-on-variant')).toBeNull();
      await expect(ownBtn(item)).toBeVisible();
      await expect(variantBtn(item)).toBeHidden();
      await expect(backBtn(item)).toBeHidden();
    };
    // From K, the next press wraps to the worked example; Back goes there from anywhere.
    await nextBtn(item).click();
    await isAuthored();
    await goTo(item, f, 3);
    await backBtn(item).click();
    await isAuthored();
    await expect(nextBtn(item)).toBeFocused();
  });
}

test('a list stays a list: Which Is Largest? keeps its three bullets in their own context', async ({ page }) => {
  const item = await openItem(page, LIST);
  await goTo(item, LIST, 2);
  await expect(statement(item).locator('ul > li')).toHaveText(valuesIn(LIST, 2));
  await expect(statement(item).locator('p')).toHaveCount(2);
});

/**
 * The whole statement as the browser lays it out, in the export's convention: a table's cells are
 * separated by a space (the browser's tab), and blocks by one line break (the browser leaves a blank
 * line between two).
 */
const wholeText = async (item: Locator) => (await statement(item).innerText()).replaceAll('\t', ' ').replace(/\n{2,}/g, '\n').trim();

/** The values the page shows, read from the element that holds them. */
const lines = (item: Locator) => statement(item).locator('pre.shiki > code > .line').allTextContents();
const rows = (item: Locator) =>
  statement(item)
    .locator('.table-wrap tbody tr')
    .evaluateAll((all) => all.map((row) => [...row.children].map((cell) => cell.textContent).join(' ')));
const SHAPES: { f: Found; what: string; displayed: (item: Locator) => Promise<string[]> }[] = [
  { f: FENCE, what: 'a command fence', displayed: lines },
  { f: TABLE, what: 'a table', displayed: rows },
  { f: CHOICES, what: 'named choices', displayed: async (item) => (await statement(item).locator('p').first().innerText()).match(/\b[A-E]{2}\b/g) ?? [] },
  // The first code span is `(A,B,C,D)`.
  { f: OPERATORS, what: 'an expression', displayed: (item) => statement(item).locator('code').nth(1).allTextContents() },
  { f: MACHINE, what: 'an FSA', displayed: async (item) => [...(await rows(item)), ...(await statement(item).locator('strong').allTextContents())] },
  { f: NETLIST, what: 'a netlist', displayed: lines },
  // The columns of these two are checked with the whole text.
  { f: PROGRAM, what: 'a program', displayed: async (item) => [await statement(item).locator('p code').innerText(), ...(await lines(item)).map(flat)] },
  { f: CASES, what: 'a definition', displayed: async (item) => [...(await lines(item)).map(flat), await statement(item).locator('p code').first().innerText()] },
  { f: LISP, what: 'a LISP program', displayed: lines },
  { f: PSEUDOCODE, what: 'pseudocode with an input span', displayed: (item) => statement(item).locator('p code').allTextContents() },
  { f: PYTHON, what: 'Python with an Input block', displayed: (item) => statement(item).locator('pre.shiki').nth(1).locator('.line').allTextContents() },
  { f: ARRAY, what: 'a Python list', displayed: async (item) => (await lines(item)).slice(0, 1) },
  { f: SIGNED, what: 'pseudocode with a signed input of two names', displayed: (item) => statement(item).locator('p code').allTextContents() },
  { f: WORD, what: 'Python with a word as its input', displayed: (item) => statement(item).locator('pre.shiki').nth(1).locator('.line').allTextContents() },
  // One value of five lines.
  { f: LINES, what: 'Python with an input of several lines', displayed: async (item) => [(await statement(item).locator('pre.shiki').nth(1).locator('.line').allTextContents()).join(' ')] },
];

for (const { f, what, displayed } of SHAPES) {
  test(`${what}, ${named(f)}: switch, a wrong and a right answer to what is shown, Back`, async ({ page }) => {
    const item = await openItem(page, f);
    const authored = await statement(item).innerHTML();
    const example = await displayed(item);
    expect(example).toEqual(allValues(f, 1));
    const elements = await statement(item).locator('*').count();
    for (const { n } of f.item.variants!) {
      await goTo(item, f, n);
      // All of it, so wrong prose or a wrong table header around the right values fails.
      expect(await wholeText(item), `variant ${n}`).toBe(exportedText(f, n));
      const now = await displayed(item);
      expect(now).toEqual(allValues(f, n));
      expect(now).not.toEqual(example);
      // The same shape: only values changed.
      expect(now).toHaveLength(example.length);
      expect(await statement(item).locator('*').count()).toBe(elements);
      const right = answerFrom(f, now);
      expect(await submit(item, wrongFor(right)), `variant ${n}`).toBe('Not yet');
      expect(await submit(item, right), `variant ${n}`).toBe('✓');
    }
    await backBtn(item).click();
    await expect(values(item)).toHaveText(EXAMPLE);
    expect(await statement(item).innerHTML()).toBe(authored);
    await expect(box(item)).toHaveValue('');
    await expect(result(item)).toBeEmpty();
    expect(await recorded(page, f)).toEqual(NOTHING);
  });
}

// ---------------------------------------------------------------------------------------------
// Checking a variant

for (const f of [CODE, LIST, COLOUR, TRYIT, FENCE, TABLE, CHOICES, OPERATORS, MACHINE, NETLIST, PROGRAM, CASES, LISP, PSEUDOCODE, PYTHON, ARRAY, SIGNED, WORD, LINES]) {
  test(`checking: a wrong and a right answer to every variant, ${named(f)}`, async ({ page }) => {
    const item = await openItem(page, f);
    for (const { n } of f.item.variants!) {
      await goTo(item, f, n);
      // The authored answer, or another variant's, is not this one's.
      const other = [1, ...f.item.variants!.map((v) => v.n)].find((m) => answerTo(f, m) !== answerTo(f, n))!;
      expect(await submit(item, answerTo(f, other)), `variant ${n}`).toBe('Not yet');
      expect(await submit(item, ` ${answerTo(f, n)} `), `variant ${n}`).toBe('✓');
      // The verdict, and nothing else.
      expect(flat((await result(item).textContent())!)).toBe('✓');
      await expect(feedback(item)).toHaveText(`passed ${n - 1} of ${versions(f) - 1} variants`);
    }
  });
}

test('by keyboard: Tab to "Check these values", Enter; focus stays on the pressed button; Enter in the box is a new line', async ({ page }) => {
  const item = await openItem(page, CODE);
  await nextBtn(item).focus();
  await page.keyboard.press('Enter');
  await expect(values(item)).toHaveText(valuesLabel(2, versions(CODE)));
  await box(item).focus();
  await page.keyboard.type(answerTo(CODE, 2));
  await page.keyboard.press('Enter');
  expect(await box(item).inputValue()).toBe(`${answerTo(CODE, 2)}\n`);
  await expect(result(item)).toBeEmpty();
  // From the box: "Try other values", then "Check these values" (the item's own Check is hidden).
  await page.keyboard.press('Tab');
  await expect(nextBtn(item)).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(variantBtn(item)).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(verdict(item)).toHaveText('✓');
  await expect(variantBtn(item)).toBeFocused();
  await box(item).fill('2');
  await variantBtn(item).focus();
  await page.keyboard.press('Space');
  await expect(verdict(item)).toHaveText('Not yet');
  expect(await recorded(page, CODE)).toEqual(NOTHING);
});

test('an empty answer is asked for; every switch clears the box and the verdict', async ({ page }) => {
  const item = await openItem(page, COLOUR);
  // Typed before the first switch.
  await box(item).fill('left over');
  await nextBtn(item).click();
  await expect(values(item)).toHaveText(valuesLabel(2, versions(COLOUR)));
  await expect(box(item)).toHaveValue('');
  await variantBtn(item).click();
  await expect(result(item)).toHaveText('Type your answer first.');
  for (const leave of [nextBtn(item), backBtn(item)]) {
    await goTo(item, COLOUR, 3);
    expect(await submit(item, answerTo(COLOUR, 3))).toBe('✓');
    await leave.click();
    await expect(result(item)).toBeEmpty();
    await expect(box(item)).toHaveValue('');
  }
});

// ---------------------------------------------------------------------------------------------
// Locks and failures

/** Submits the form as a script or an assistive tool could, past the disabled buttons. */
const forceSubmit = (item: Locator) => item.locator('[data-answer-form]').evaluate((f: HTMLFormElement) => f.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true })));

test('the first fetch locks switching and submission; nothing is recorded', async ({ page }) => {
  const held = await gate(page, VARIANTS);
  const item = await openItem(page, CODE);
  await watchChecks(page);
  await box(item).fill(answerTo(CODE, 1));
  await nextBtn(item).click();
  await expect.poll(held.held).toBe(1);
  for (const b of [ownBtn(item), nextBtn(item), variantBtn(item), backBtn(item)]) await expect(b).toBeDisabled();
  await forceSubmit(item);
  await expect(values(item)).toHaveText(EXAMPLE);
  await expect(result(item)).toBeEmpty();
  held.release();
  await expect(values(item)).toHaveText(valuesLabel(2, versions(CODE)));
  for (const b of [nextBtn(item), variantBtn(item), backBtn(item)]) await expect(b).toBeEnabled();
  // The pressed button lost the focus while it was disabled, and has it back.
  await expect(nextBtn(item)).toBeFocused();
  expect(held.held()).toBe(1);
  expect(await checksSeen(page)).toEqual([]);
  expect(await recorded(page, CODE)).toEqual(NOTHING);
});

test('a pending check locks the switch: the verdict belongs to the version it was typed for', async ({ page }) => {
  // The hash comparison has no network seam: hold `SubtleCrypto.digest` (as e2e/variants.spec.ts).
  await page.addInitScript(() => {
    const w = window as unknown as { __gate: Promise<void> | null; __held: number };
    w.__gate = null;
    w.__held = 0;
    const digest = SubtleCrypto.prototype.digest;
    SubtleCrypto.prototype.digest = async function (this: SubtleCrypto, ...args: Parameters<SubtleCrypto['digest']>) {
      if (w.__gate !== null) {
        w.__held++;
        await w.__gate;
      }
      return digest.apply(this, args);
    } as SubtleCrypto['digest'];
  });
  const item = await openItem(page, CODE);
  await goTo(item, CODE, 2);
  await box(item).fill(answerTo(CODE, 2));
  await page.evaluate(() => {
    const w = window as unknown as { __gate: Promise<void> | null; __release: () => void };
    w.__gate = new Promise<void>((r) => (w.__release = r));
  });
  await variantBtn(item).click();
  await expect.poll(() => page.evaluate(() => (window as unknown as { __held: number }).__held)).toBe(1);
  for (const b of [nextBtn(item), backBtn(item), variantBtn(item)]) await expect(b).toBeDisabled();
  await forceSubmit(item);
  await page.evaluate(() => (window as unknown as { __release: () => void }).__release());
  await expect(verdict(item)).toHaveText('✓');
  await expect(values(item)).toHaveText(valuesLabel(2, versions(CODE)));
  await expect(variantBtn(item)).toBeFocused();
  expect(await page.evaluate(() => (window as unknown as { __held: number }).__held)).toBe(1);

  // The authored Check, its projection held: the switch waits for it too.
  await backBtn(item).click();
  const held = await gate(page, `**${CODE.page}check/*.json`);
  await box(item).fill('0');
  await ownBtn(item).click();
  await expect.poll(held.held).toBe(1);
  await expect(nextBtn(item)).toBeDisabled();
  held.release();
  await expect(verdict(item)).toHaveText('Not yet: that is not the expected answer.');
  await expect(nextBtn(item)).toBeEnabled();
});

for (const [what, fail] of [
  ['a server error', (r: Route) => r.fulfill({ status: 503, body: 'down' })],
  ['no network', (r: Route) => r.abort()],
] as const) {
  test(`a failed fetch (${what}) keeps the question and the typed answer, and the next press tries again`, async ({ page }) => {
    await page.route(VARIANTS, fail);
    const item = await openItem(page, CODE);
    await box(item).fill('0101');
    await nextBtn(item).click();
    await expect(result(item)).toHaveText(FETCH_ERROR);
    await expect(values(item)).toHaveText(EXAMPLE);
    await expect(box(item)).toHaveValue('0101');
    await expect(ownBtn(item)).toBeVisible();
    await page.unroute(VARIANTS);
    await nextBtn(item).click();
    await expect(values(item)).toHaveText(valuesLabel(2, versions(CODE)));
    await expect(result(item)).toBeEmpty();
  });
}

for (const [what, answer] of [
  ['a 404', (r: Route) => r.fulfill({ status: 404, contentType: 'text/plain', body: 'not found\n' })],
  // Cloudflare Pages answers a missing path with the home page when the site has no 404.html.
  ['the home page in its place', (r: Route) => r.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: '<!doctype html><title>Home</title>' })],
  [
    'another version',
    async (r: Route) => {
      const response = await r.fetch();
      await r.fulfill({ response, json: { ...((await response.json()) as VariantsFile), version: 'f'.repeat(64) } });
    },
  ],
] as const) {
  test(`a variants file that is not this page's (${what}) shows the reload note, keeps variant 1 and records nothing`, async ({ page }) => {
    await page.route(VARIANTS, answer);
    const item = await openItem(page, CODE);
    await watchChecks(page);
    const authored = await statement(item).innerHTML();
    await nextBtn(item).click();
    await expect(result(item)).toHaveText(RELOAD_NOTE);
    await expect(values(item)).toHaveText(EXAMPLE);
    expect(await statement(item).innerHTML()).toBe(authored);
    await expect(ownBtn(item)).toBeVisible();
    await expect(variantBtn(item)).toBeHidden();
    expect(await checksSeen(page)).toEqual([]);
    expect(await recorded(page, CODE)).toEqual(NOTHING);
    // The authored question still works.
    expect(await submit(item, answerTo(CODE, 1))).toBe('Correct.');
  });
}

// ---------------------------------------------------------------------------------------------
// Practice only

const FIXED = new Date('2026-12-01T12:00:00.000Z');

/** Everything a variant must not move: the store, the exports, the pager's glyph and the contents' Try-it state. */
async function snapshot(page: Page): Promise<Record<string, unknown>> {
  await page.goto(`${CODE.page}#${CODE.anchor}`);
  await page.locator('[data-practice-layout][data-statuses-ready]').waitFor({ state: 'attached' });
  const status = page.locator(`a[data-jump="${CODE.anchor}"] [data-jump-status]`);
  const glyph = `${await status.getAttribute('data-state')} ${await status.textContent()}`;
  await page.goto(`/${TRYIT.book}/${TRYIT.entry}/`);
  await page.locator('[data-lesson-toc][data-toc-scores-ready]').waitFor({ state: 'attached' });
  const link = page.locator(`a[data-toc-tryit="${TRYIT.item.key}"]`);
  const toc = `${await link.getAttribute('data-state')} ${flat((await link.textContent())!)}`;
  await page.locator('[data-concept-strip][data-ready]').waitFor({ state: 'attached' });
  const strip = await page.locator('[data-concept-strip]').innerText();
  await page.goto(`/${CODE.book}/`);
  await page.locator('[data-mastery][data-ready]').waitFor({ state: 'attached' });
  const map = await page.locator('[data-mastery] [data-mastery-pct]').allTextContents();
  const all = await stores(page);
  // Visiting a page moves the resume position; a variant never does.
  const resume = (all.resume ?? []).map(({ updated_at: _, ...r }) => r);
  const records = { events: all.events ?? [], attempts: all.attempts ?? [], cards: all.cards ?? [], resume } as unknown as StoreRecords;
  const file = (attempts: boolean) => JSON.stringify(buildExport(records, { attempts }, FIXED));
  return { events: all.events, attempts: all.attempts, glyph, toc, strip, map, plain: file(false), full: file(true) };
}

test('practice only: variant answers move no event, attempt, status, score or export; the authored Check does', async ({ page }) => {
  test.setTimeout(240_000);
  const before = await snapshot(page);
  expect(before.events).toEqual([]);
  for (const f of [CODE, TRYIT]) {
    const item = await openItem(page, f);
    await watchChecks(page);
    for (const n of [2, 3]) {
      await goTo(item, f, n);
      expect(await submit(item, 'no')).toBe('Not yet');
      expect(await submit(item, answerTo(f, n))).toBe('✓');
    }
    await backBtn(item).click();
    expect(await checksSeen(page)).toEqual([]);
  }
  expect(await snapshot(page)).toEqual(before);
  // The only memory is the feedback line's own, under the item's revision joined to the version.
  const kept = JSON.parse((await page.evaluate(() => localStorage.getItem('py4kids-variants:acsl')))!) as Record<string, unknown>;
  const row = { revision: expect.stringMatching(/^sha256:[0-9a-f]{64}\|[0-9a-f]{64}$/), passed: [2, 3] };
  expect(kept).toEqual({ [CODE.item.key]: row, [TRYIT.item.key]: row });

  // The control: variant 1's own Check, after a visit to a variant, records exactly one of each.
  for (const f of [CODE, TRYIT]) {
    const item = await openItem(page, f);
    await goTo(item, f, 2);
    await backBtn(item).click();
    await watchChecks(page);
    expect(await submit(item, answerTo(f, 1))).toBe('Correct.');
    expect(await checksSeen(page)).toEqual(['py4kids:check-start', 'py4kids:check']);
    const { events, attempts } = await recorded(page, f);
    expect(events).toHaveLength(1);
    expect(events[0]).toMatchObject({ kind: 'exercise', result: 'pass', detail: { cases: [{ n: 1, pass: true }] } });
    expect(attempts).toHaveLength(1);
    expect(attempts[0]).toMatchObject({ kind: 'answer', answer: answerTo(f, 1), result: 'pass' });
  }
  const after = await snapshot(page);
  for (const key of ['glyph', 'toc', 'strip', 'map', 'plain', 'full']) expect(after[key], key).not.toEqual(before[key]);
});

test('no answer request: a locked odd exercise stays locked through variants, and its own Check still unlocks it', async ({ page }) => {
  expect(ODD.item.answer_visibility).toBe('after-attempt');
  const requests: string[] = [];
  page.on('request', (r) => {
    if (r.url().includes('/practice/answer/')) requests.push(new URL(r.url()).pathname);
  });
  const item = await openItem(page, ODD);
  const href = (await item.getAttribute('data-answer-href'))!;
  await goTo(item, ODD, 2);
  expect(await submit(item, '0')).toBe('Not yet');
  expect(await submit(item, answerTo(ODD, 2))).toBe('✓');
  await expect(slot(item)).toBeHidden();
  await backBtn(item).click();
  await expect(slot(item)).toBeHidden();
  await expect(slot(item)).toBeEmpty();
  expect(requests).toEqual([]);
  // The authored Check, even a wrong one, unlocks it as before.
  expect(await submit(item, '0')).toBe('Not yet: that is not the expected answer.');
  await expect(slot(item)).toBeVisible();
  expect(requests).toEqual([href]);

  // Already unlocked: hidden on every variant, back with variant 1, never fetched again.
  await nextBtn(item).click();
  await expect(values(item)).toHaveText(valuesLabel(2, versions(ODD)));
  await expect(slot(item)).toBeHidden();
  await nextBtn(item).click();
  await expect(values(item)).toHaveText(valuesLabel(3, versions(ODD)));
  await expect(slot(item)).toBeHidden();
  await backBtn(item).click();
  await expect(slot(item)).toBeVisible();
  await expect(slot(item)).toContainText('Answer');
  expect(requests).toEqual([href]);
});

test('a reveal that lands while a variant is shown stays hidden until variant 1 returns', async ({ page }) => {
  let item = await openItem(page, ODD);
  await submit(item, '0');
  await expect(slot(item)).toBeVisible();
  // On the next visit the stored attempt unlocks the answer at once: hold that request.
  const held = await gate(page, `**${ODD.page}answer/*.json`);
  await page.reload();
  item = section(page, ODD);
  await expect.poll(held.held).toBeGreaterThan(0);
  await goTo(item, ODD, 2);
  held.release();
  await expect(slot(item).locator('.answer-heading')).toBeAttached();
  await expect(slot(item)).toBeHidden();
  await backBtn(item).click();
  await expect(slot(item)).toBeVisible();
});

test('the "also check" boxes are hidden and record nothing on a variant, and work on variant 1', async ({ page }) => {
  // No item used here has the list: serve the page with one, as `PracticeItem.astro` writes it.
  const key = CODE.item.key;
  const list =
    `<fieldset class="self-check also-check" data-also-check data-item-key="${key}"><legend>Also check yourself</legend>` +
    `<ul><li><input type="checkbox" id="also-0" data-item-key="${key}" data-requirement="0"><label for="also-0">Work it out by hand first.</label></li></ul></fieldset>`;
  await page.route(`**${CODE.page}`, async (route) => {
    const response = await route.fetch();
    const html = await response.text();
    const at = html.indexOf('<p class="report">', html.indexOf(`data-item-key="${key}"`));
    await route.fulfill({ response, body: html.slice(0, at) + list + html.slice(at) });
  });
  const item = await openItem(page, CODE);
  const fieldset = item.locator('[data-also-check]');
  const tick = item.locator('#also-0');
  await expect(fieldset).toBeVisible();
  await watchChecks(page);
  await goTo(item, CODE, 2);
  await expect(fieldset).toBeHidden();
  await tick.evaluate((b: HTMLInputElement) => b.dispatchEvent(new Event('change', { bubbles: true })));
  await backBtn(item).click();
  await expect(fieldset).toBeVisible();
  // A tick on variant 1 records one event, and it is the only one: the forced change left none.
  await tick.check();
  await expect.poll(async () => (await recorded(page, CODE)).events.length).toBeGreaterThan(0);
  const { events } = await recorded(page, CODE);
  expect(events.map((e) => [e.kind, (e.detail as { checklist: boolean[] }).checklist])).toEqual([['self-check', [true]]]);
  expect(await checksSeen(page)).toEqual(['py4kids:checklist']);
});

// ---------------------------------------------------------------------------------------------
// The feedback line

test('the feedback line survives a reload before any fetch, and a new version starts it again', async ({ page }) => {
  let item = await openItem(page, CODE);
  const total = versions(CODE) - 1;
  await goTo(item, CODE, 4);
  expect(await submit(item, answerTo(CODE, 4))).toBe('✓');
  await expect(feedback(item)).toHaveText(`passed 1 of ${total} variants`);
  const fetched: string[] = [];
  page.on('request', (r) => {
    if (r.url().includes('/practice/variants/')) fetched.push(r.url());
  });
  await page.reload();
  item = section(page, CODE);
  await expect(feedback(item)).toHaveText(`passed 1 of ${total} variants`);
  expect(fetched).toEqual([]);

  // The next build's page: the same item, another version.
  const version = (await item.getAttribute('data-variant-version'))!;
  await page.route(`**${CODE.page}`, async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, body: (await response.text()).replaceAll(version, 'e'.repeat(64)) });
  });
  await page.reload();
  await expect(feedback(section(page, CODE))).toHaveText(`passed 0 of ${total} variants`);
});

// ---------------------------------------------------------------------------------------------
// axe, and phone width

const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

for (const scheme of ['light', 'dark'] as const) {
  test.describe(`axe with a variant shown, ${scheme}`, () => {
    test.use({ colorScheme: scheme });
    for (const f of [LIST, TRYIT, FENCE, TABLE, CHOICES, OPERATORS, MACHINE, NETLIST, PROGRAM, CASES, LISP, PSEUDOCODE, PYTHON, ARRAY, SIGNED, WORD, LINES]) {
      test(`${named(f)} (${f.item.kind === 'try-it' ? 'the reading view' : 'its practice page'}) with each verdict passes WCAG 2.2 AA`, async ({ page }) => {
        const item = await openItem(page, f);
        await goTo(item, f, 2);
        const right = answerTo(f, 2);
        for (const [typed, expected] of [[wrongFor(right), 'Not yet'], [right, '✓']] as const) {
          expect(await submit(item, typed), `${f.item.key} ${typed}`).toBe(expected);
          const results = await new AxeBuilder({ page }).withTags(WCAG_AA).analyze();
          const blocking = results.violations.filter((v) => v.tags.some((t) => WCAG_AA.includes(t)));
          expect(blocking.map((v) => `${v.impact} ${v.id}: ${v.help} (${v.nodes.length})`), `${f.item.key} ${typed}`).toEqual([]);
        }
      });
    }
  });
}

test.describe('at phone width', () => {
  test.use({ viewport: { width: 390, height: 844 } });
  for (const { f, what } of SHAPES) {
    test(`${what}, ${named(f)}: no version makes the page scroll sideways`, async ({ page }) => {
      const item = await openItem(page, f);
      const sideways = () => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(await sideways(), 'variant 1').toBeLessThanOrEqual(0);
      for (const { n } of f.item.variants!) {
        await goTo(item, f, n);
        await submit(item, answerTo(f, n));
        expect(await sideways(), `variant ${n}`).toBeLessThanOrEqual(0);
      }
    });
  }
});
