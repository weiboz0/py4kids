/**
 * The code editor and the keyboard (plan fixes-001): a program wider or taller than the editor
 * makes a scrolling box that axe accepts, Tab enters the editor once, and Escape, then Tab,
 * leaves it.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator } from '@playwright/test';
import { findItem } from './helpers/content';
import { open, setCode } from './helpers/practice';

const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const found = findItem((f) => f.book === 'python-concepts' && f.item.check.kind === 'expected-output', 'an item with a code editor');

/** The editor is CodeMirror, not the plain textarea it falls back to. */
const mounted = (item: Locator) => expect(item.locator('[data-editor="codemirror"]')).toBeAttached();
/** Whether the keyboard focus is in the item's editor. */
const focused = (item: Locator) =>
  item.locator('[data-editor="codemirror"]').evaluate((host) => host.shadowRoot!.activeElement?.classList.contains('cm-content') ?? false);

for (const [shape, code] of [
  ['wide', `print("${'wide '.repeat(200)}")`],
  ['tall', 'print("tall")\n'.repeat(120)],
] as const) {
  test(`axe on a program that is too ${shape} for the editor`, async ({ page }) => {
    const item = await open(page, found);
    await setCode(page, item, code);
    await mounted(item);
    const overflows = await item
      .locator('.cm-scroller')
      .evaluate((el, s) => (s === 'wide' ? el.scrollWidth > el.clientWidth : el.scrollHeight > el.clientHeight), shape);
    expect(overflows).toBe(true);
    const results = await new AxeBuilder({ page }).withTags(WCAG_AA).analyze();
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(' | ')}`)).toEqual([]);
  });
}

test('Tab enters the editor once; Escape, then Tab, leaves it', async ({ page }) => {
  const item = await open(page, found);
  await setCode(page, item, 'print("x")');
  await mounted(item);
  await page.keyboard.press('Escape');
  await page.keyboard.press('Tab');
  expect(await focused(item)).toBe(false);
  await page.keyboard.press('Shift+Tab');
  expect(await focused(item)).toBe(true);
  // One stop, not two: the next Shift+Tab is already outside the editor.
  await page.keyboard.press('Escape');
  await page.keyboard.press('Shift+Tab');
  expect(await focused(item)).toBe(false);
  await page.keyboard.press('Tab');
  expect(await focused(item)).toBe(true);
  // The same forwards: one Tab entered, and after Escape the next Tab is outside.
  await page.keyboard.press('Escape');
  await page.keyboard.press('Tab');
  expect(await focused(item)).toBe(false);
});
