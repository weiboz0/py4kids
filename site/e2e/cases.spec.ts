/**
 * The multi-case Check in a real browser (plan cases-001 Phase F.3, design 015 D2-D3), on unit 3's
 * *Medal Ladder*: the locked Given panel and an editor that holds only the body, 10/10 for a
 * correct ladder and 1/10 for `print("Gold")`, a redefined `score` reported and not scored, a
 * timed-out case that leaves the other nine scored, and a stopped Check that records fewer than
 * 10 case results (never scored).
 *
 * It needs unit 3's real case set (Phase E). Until the exported bundle carries *Medal Ladder* with
 * cases, every test here is skipped.
 */
import { expect, test } from '@playwright/test';
import { allItems, type Found } from './helpers/content';
import { caseRows, check, open, setCode } from './helpers/practice';
import { stores } from './helpers/site';

test.describe.configure({ mode: 'parallel' });

function medalLadder(): Found | null {
  return (
    allItems().find(
      (f) => f.book === 'python-concepts' && /medal ladder/i.test(f.item.title) && (f.item.cases?.length ?? 0) > 0 && f.item.given !== undefined,
    ) ?? null
  );
}

/** The reference ladder: the odd item's shipped answer, without its given line and its asserts. */
function referenceBody(found: Found): string {
  const fence = /```(?:python)?\n([\s\S]*?)```/.exec(found.item.answer_md ?? '');
  if (!fence) throw new Error(`no answer code for ${found.item.key}`);
  const names = found.item.given!.names;
  return fence[1]!
    .split('\n')
    .filter((line) => !names.some((n) => new RegExp(`^${n}\\s*=(?!=)`).test(line)) && !/^assert\b/.test(line))
    .join('\n');
}

const found = medalLadder();

test.describe('Medal Ladder (unit 3, Exercise 5): ten test cases', () => {
  test.skip(found === null, 'needs unit 3\'s case set (cases-001 Phase E)');

  test('the Given panel is locked and labelled, and the editor holds only the body', async ({ page }) => {
    const item = await open(page, found!);
    const given = item.locator('[data-given-block]');
    await expect(given).toBeVisible();
    await expect(given).toHaveText(found!.item.given!.block.trimEnd());
    await expect(given).toHaveAttribute('tabindex', '0');
    const labelId = await given.getAttribute('aria-labelledby');
    await expect(page.locator(`#${labelId}`)).toContainText('Given');
    expect(await given.evaluate((el) => el.closest('[contenteditable], textarea'))).toBeNull();
    await item.locator('[data-work][data-editor-ready]').waitFor();
    await expect(item.locator('.cm-content')).not.toContainText(/score\s*=\s*95/);
    await expect(item.locator('.how-checked')).toContainText('10 cases');
  });

  test('a correct ladder scores 10/10 and print("Gold") 1/10, one row per case', async ({ page }) => {
    const item = await open(page, found!);
    await setCode(page, item, referenceBody(found!));
    expect(await check(item)).toBe('10/10 cases passed (100%).');
    const rows = await caseRows(item);
    expect(rows).toHaveLength(10);
    for (const row of rows) expect(row).toMatch(/^Case \d+: score = -?\d+ — ✓$/);

    await setCode(page, item, 'print("Gold")\n');
    expect(await check(item)).toBe('1/10 cases passed (10%).');
    const after = await caseRows(item);
    expect(after.filter((r) => r.endsWith('✓'))).toHaveLength(1);
    expect(after.filter((r) => r.includes('✗ — your code printed: Gold'))).toHaveLength(9);
  });

  test('re-assigning score is reported, not scored', async ({ page }) => {
    const item = await open(page, found!);
    const before = (await stores(page)).events?.length ?? 0;
    await setCode(page, item, `score = 95\n${referenceBody(found!)}`);
    expect(await check(item)).toContain('sets `score` itself');
    expect((await stores(page)).events?.length ?? 0).toBe(before);
  });

  test('a timed-out case fails alone; the other nine are scored', async ({ page }) => {
    test.setTimeout(180_000);
    const item = await open(page, found!);
    const second = found!.item.cases!.find((c) => c.n === 2)!.given!.score!;
    await setCode(page, item, `if score == ${second}:\n    while True:\n        pass\n${referenceBody(found!)}`);
    expect(await check(item, 170_000)).toBe('9/10 cases passed (90%).');
    const rows = await caseRows(item);
    expect(rows[1]).toMatch(/^Case 2: .* — ✗ — your code ran out of time$/);
  });

  test('Stop records no score: the event has fewer than 10 case results', async ({ page }) => {
    test.setTimeout(180_000);
    const item = await open(page, found!);
    await setCode(page, item, `import time\ntime.sleep(2)\n${referenceBody(found!)}`);
    await item.locator('[data-check-item]').click();
    await expect(item.locator('[data-result] .case-pass').first()).toBeVisible({ timeout: 120_000 });
    await item.locator('[data-stop]').click();
    await expect(item.locator('[data-check-item]')).toBeEnabled({ timeout: 60_000 });
    await expect(item.locator('[data-result] .check-status')).toContainText('does not count toward your score');
    const events = ((await stores(page)).events ?? []).filter((e) => e.item_key === found!.item.key);
    const last = events.at(-1) as { detail?: { cases?: unknown[] } } | undefined;
    expect(last?.detail?.cases?.length ?? 0).toBeLessThan(10);
  });
});
