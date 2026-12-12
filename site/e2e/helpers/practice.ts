/** Driving the practice page's check islands (plan 104 Phases B and D). */
import { expect, type Locator, type Page, type Route } from '@playwright/test';
import type { ClientCheck } from '../../src/lib/check-model';
import { answerHash, caseHash, frameObservation, normalise, type NormaliseOptions } from '../../src/lib/normalise';
import { findItem, type Found } from './content';

export const section = (page: Page, found: Found) => page.locator(`section.practice-item[data-item-key="${found.item.key}"]`);

/** Open the item's practice page at the item (the pager shows one item at a time, plan 106). */
export async function open(page: Page, found: Found): Promise<Locator> {
  await page.goto(`${found.page}#${found.anchor}`);
  await page.locator('body[data-checks-ready]').waitFor({ state: 'attached' });
  const item = section(page, found);
  await item.scrollIntoViewIfNeeded();
  return item;
}

/** Replace the editor's text (CodeMirror, in its shadow root) with `code`. */
export async function setCode(page: Page, item: Locator, code: string): Promise<void> {
  // CodeMirror mounts when the editor comes near the viewport: under a long statement (ACSL's
  // traces) the section's top in view is not enough.
  await item.locator('[data-work]').scrollIntoViewIfNeeded();
  await item.locator('[data-work][data-editor-ready]').waitFor();
  await item.locator('.cm-content').click();
  await page.keyboard.press('ControlOrMeta+a');
  await page.keyboard.press('Delete');
  await page.keyboard.insertText(code);
}

/**
 * Press Check and wait for the verdict. The check island's terminal `py4kids:check` event (plan
 * 106) marks the end, so a check fast enough to re-enable its button before a "disabled" probe
 * could see it is still waited for; then the buttons are back.
 */
export async function check(item: Locator, timeout = 90_000): Promise<string> {
  const page = item.page();
  const key = (await item.getAttribute('data-item-key')) ?? '';
  await page.evaluate((k) => {
    const w = window as unknown as { __py4kidsChecked?: Record<string, boolean> };
    w.__py4kidsChecked ??= {};
    w.__py4kidsChecked[k] = false;
    document.addEventListener('py4kids:check', (event) => {
      if ((event as CustomEvent<{ key: string }>).detail?.key === k) w.__py4kidsChecked![k] = true;
    });
  }, key);
  await item.locator('[data-check-item]').click();
  await page.waitForFunction((k) => (window as unknown as { __py4kidsChecked: Record<string, boolean> }).__py4kidsChecked[k], key, { timeout });
  await expect(item.locator('[data-check-item]')).toBeEnabled({ timeout });
  return (await item.locator('[data-result] .verdict').first().textContent()) ?? '';
}

export const caseRows = (item: Locator) => item.locator('[data-result] .case-list > li').evaluateAll((lis) => lis.map((li) => li.firstChild?.textContent ?? ''));

/** Serve a changed copy of an item's check projection. */
export async function patchCheck(page: Page, found: Found, change: (check: ClientCheck) => Promise<ClientCheck> | ClientCheck): Promise<void> {
  await page.route(`**${found.page}check/*.json`, async (route: Route) => {
    const response = await route.fetch();
    const check = (await response.json()) as ClientCheck;
    if (check.key !== found.item.key) return route.fulfill({ response });
    await route.fulfill({ response, json: await change(check) });
  });
}

/**
 * The item's check projection with its expected answer replaced, so a program printing `output`
 * passes: an expected-output item's hash, or (a multi-case item, plan cases-001) every case's hash
 * of `output` as that case's stdout, with no observed value. Pager and progress tests use it where
 * a pass is needed, whatever the item's check is.
 */
export async function passingProjection(found: Found, check: ClientCheck, output: string): Promise<ClientCheck> {
  if (check.kind === 'cases') {
    const framed = frameObservation(normalise(output, check.format), false, null);
    const cases = await Promise.all(
      check.cases.map(async (c) => {
        if (c.expr !== undefined || c.observe !== undefined) throw new Error(`${found.item.key} case ${c.n} observes a value`);
        return { ...c, hash: await caseHash(check.key, c.n, framed) };
      }),
    );
    return { ...check, cases };
  }
  if (check.kind !== 'expected-output') throw new Error(`${found.item.key} is a ${check.kind} item`);
  const format = (found.item.check as { answer_format: NormaliseOptions }).answer_format;
  return { ...check, hash: await answerHash(found.item.key, output, { case: format.case }) };
}

/**
 * A turtle-checked item. Plan 102 (rule 1) made every real turtle item a self-check, so none is
 * checked automatically; an expected-output item's projection is served with `turtle: true` and the
 * hash of an empty output (a turtle program prints nothing), and the turtle rule runs as for a real one.
 */
export async function turtleItem(page: Page): Promise<Found> {
  const found = findItem(
    (f) => f.item.check.kind === 'expected-output' && !f.item.check.turtle && f.item.files.length === 0,
    'an expected-output item to serve as a turtle item',
  );
  const format = (found.item.check as { answer_format: NormaliseOptions }).answer_format;
  const hash = await answerHash(found.item.key, '', { case: format.case });
  await patchCheck(page, found, (c) => ({ ...c, turtle: true, hash }) as ClientCheck);
  return found;
}
