/**
 * The multi-case Check in a real browser (plan cases-001 Phase F.3, design 015 D2-D3), on unit 3's
 * *Medal Ladder*: the locked Given panel and an editor that holds only the body, 10/10 for a
 * correct ladder and, for `print("Gold")`, exactly the cases that expect Gold, a redefined `score` reported and not scored, a
 * timed-out case that leaves the other nine scored, and a stopped Check that records fewer than
 * 10 case results (never scored).
 *
 * It needs unit 3's real case set (Phase E). Until the exported bundle carries *Medal Ladder* with
 * cases, those tests are skipped.
 *
 * Progress (plan cases-001 Phase D, F.3): after a Check the unit-3 strip, the book map and the
 * practice list move and survive a reload; an imported pass recorded before revisions existed (a
 * 1.0.0 export, no revision: "a pre-cases pass") shows as "passed an earlier version" and is not
 * counted. That test runs on *Medal Ladder* when it has cases, else on another unit-3 item (the
 * rule is the same for every revisionless event).
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { allItems, type Found } from './helpers/content';
import type { Page } from '@playwright/test';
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

/** The reference ladder for *Medal Ladder*'s statement (the body below the Given panel). */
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

/** How many of the item's cases expect `Gold` (score >= 90): what `print("Gold")` must score. */
function goldCases(f: Found): number {
  return (f.item.cases ?? []).filter((c) => Number(c.given?.score) >= 90).length;
}

const verdict = (passed: number) => `${passed}/10 cases passed (${passed * 10}%).`;

const found = medalLadder();

/** The unit-3 item the "earlier version" test uses: Medal Ladder with cases, else any automatic item. */
function unit3Item(): Found | null {
  if (found) return found;
  return (
    allItems().find(
      (f) => f.book === 'python-concepts' && f.entry.startsWith('unit-03') && f.item.check.kind !== 'self-check' && f.item.kind === 'unit',
    ) ?? null
  );
}

const jumpStatus = (page: Page, f: Found) => page.locator(`a[data-jump="${f.anchor}"] [data-jump-status]`);

async function openPractice(page: Page, f: Found): Promise<void> {
  await page.goto('about:blank');
  await page.goto(`${f.page}#${f.anchor}`);
  await page.locator('[data-practice-layout][data-statuses-ready]').waitFor({ state: 'attached' });
}

async function openUnit(page: Page, f: Found): Promise<void> {
  await page.goto(`/${f.book}/${f.entry}/`);
  await page.locator('[data-concept-strip][data-ready]').waitFor({ state: 'attached' });
}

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

  test('a correct ladder scores 10/10 and print("Gold") only its Gold cases, one row per case', async ({ page }) => {
    const item = await open(page, found!);
    await setCode(page, item, LADDER);
    expect(await check(item)).toBe('10/10 cases passed (100%).');
    const rows = await caseRows(item);
    expect(rows).toHaveLength(10);
    for (const row of rows) expect(row).toMatch(/^Case \d+: score = -?\d+ — ✓$/);

    await setCode(page, item, 'print("Gold")\n');
    const gold = goldCases(found!);
    expect(gold).toBeGreaterThan(0);
    expect(await check(item)).toBe(verdict(gold));
    const after = await caseRows(item);
    expect(after.filter((r) => r.endsWith('✓'))).toHaveLength(gold);
    expect(after.filter((r) => r.includes('✗ — your code printed: Gold'))).toHaveLength(10 - gold);
  });

  test('re-assigning score is reported, not scored', async ({ page }) => {
    const item = await open(page, found!);
    const before = (await stores(page)).events?.length ?? 0;
    await setCode(page, item, `score = 95\n${LADDER}`);
    expect(await check(item)).toContain('sets `score` itself');
    expect((await stores(page)).events?.length ?? 0).toBe(before);
  });

  test('a timed-out case fails alone; the other nine are scored', async ({ page }) => {
    test.setTimeout(180_000);
    const item = await open(page, found!);
    const second = found!.item.cases!.find((c) => c.n === 2)!.given!.score!;
    await setCode(page, item, `if score == ${second}:\n    while True:\n        pass\n${LADDER}`);
    expect(await check(item, 170_000)).toBe('9/10 cases passed (90%).');
    const rows = await caseRows(item);
    expect(rows[1]).toMatch(/^Case 2: .* — ✗ — your code ran out of time$/);
  });

  test('Stop records no score: the event has fewer than 10 case results', async ({ page }) => {
    test.setTimeout(180_000);
    const item = await open(page, found!);
    await setCode(page, item, `import time\ntime.sleep(2)\n${LADDER}`);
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

test.describe('progress on the current check revision', () => {
  const pre = unit3Item();
  test.skip(pre === null, 'needs python-concepts unit 3 in the exported bundles');

  test('an imported pre-cases pass shows "passed an earlier version" and is not counted', async ({ page }) => {
    // A 1.0.0 export, as a device wrote it before revisions existed: one pass, no revision.
    const file = {
      schema: 'py4kids/progress-export/1.0.0',
      exported_at: '2026-11-01T08:00:00.000Z',
      events: [
        {
          schema: 'py4kids/progress-event/1.0.0',
          event_id: '00000000-0000-4000-8000-0000000000aa',
          book: pre!.book,
          item_key: pre!.item.key,
          kind: 'exercise',
          result: 'pass',
          detail: { cases: [{ n: 1, pass: true }] },
          duration_ms: 1000,
          timestamp: '2026-11-01T07:59:00.000Z',
          content_hash: `sha256:${'0'.repeat(64)}`,
        },
      ],
      cards: [],
      resume: [],
    };
    await page.goto('/');
    await page.getByLabel('Import progress from a file').setInputFiles({
      name: 'old-progress.json',
      mimeType: 'application/json',
      buffer: Buffer.from(JSON.stringify(file)),
    });
    await expect(page.locator('[data-transfer-status]')).toHaveAttribute('data-state', 'ok');
    expect(((await stores(page)).events ?? []).filter((e) => e.item_key === pre!.item.key)).toHaveLength(1);

    await openPractice(page, pre!);
    await expect(jumpStatus(page, pre!)).toHaveAttribute('data-state', 'earlier');
    await expect(jumpStatus(page, pre!)).toContainText('passed an earlier version');

    // Not counted: the item's concepts on the unit strip stay "not started" (nothing else recorded).
    await openUnit(page, pre!);
    for (const id of pre!.item.concepts) {
      const row = page.locator(`[data-concept-strip] [data-strip-concept="${id}"]`);
      if ((await row.count()) === 0) continue;
      await expect(row).not.toHaveAttribute('data-state', 'percent');
    }
    await expect(page.locator('[data-unit-status]')).toHaveAttribute('data-state', 'in-progress');
  });
});

test.describe('Medal Ladder progress after a Check', () => {
  test.skip(found === null, 'needs unit 3\'s case set (cases-001 Phase E)');

  test('the strip, the map and the practice list move after a Check and survive a reload', async ({ page }) => {
    const item = await open(page, found!);
    await setCode(page, item, 'print("Gold")\n');
    expect(await check(item)).toBe(verdict(goldCases(found!)));
    await expect(jumpStatus(page, found!)).toHaveAttribute('data-state', 'percent');
    await expect(jumpStatus(page, found!)).toContainText(`${goldCases(found!) * 10}%`);
    await setCode(page, item, LADDER);
    expect(await check(item)).toBe('10/10 cases passed (100%).');
    await expect(jumpStatus(page, found!)).toHaveAttribute('data-state', 'passed');
    const event = ((await stores(page)).events ?? []).filter((e) => e.item_key === found!.item.key).at(-1) as { revision?: string };
    expect(event.revision).toMatch(/^sha256:[0-9a-f]{64}$/);
    await expect(item).toHaveAttribute('data-revision', event.revision!);

    for (let pass = 0; pass < 2; pass++) {
      await openPractice(page, found!);
      // The practice page's TOC (site-ux-001 E.4: the pager's jump list, in the left column).
      const toc = page.locator('[data-pager-nav]');
      await expect(toc).toBeAttached();
      await expect(jumpStatus(page, found!)).toHaveAttribute('data-state', 'passed');
      await expect(toc.locator(`a[data-jump="${found!.anchor}"]`)).toBeAttached();
      await openUnit(page, found!);
      const moved = page.locator('[data-concept-strip] [data-state="percent"]');
      expect(await moved.count()).toBeGreaterThan(0);
      await page.goto(`/${found!.book}/`);
      await page.locator('[data-mastery][data-ready]').waitFor({ state: 'attached' });
      await expect(page.locator('[data-mastery-details]')).toHaveAttribute('open');
      const concept = found!.item.concepts[0]!;
      await expect(page.locator(`[data-mastery] [data-concept="${concept}"] [data-mastery-pct]`)).toHaveText(/^[1-9]\d*%$/);
    }
  });
});

/** WCAG 2.2 A/AA tags: any violation carrying one fails (as e2e/a11y.spec.ts). */
const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

for (const scheme of ['light', 'dark'] as const) {
  test.describe(`axe on the practice page with case results, ${scheme}`, () => {
    test.skip(found === null, 'needs unit 3\'s case set (cases-001 Phase E)');
    test.use({ colorScheme: scheme });
    test('the Given panel, the case rows and the verdict pass WCAG 2.2 AA', async ({ page }) => {
      const item = await open(page, found!);
      await setCode(page, item, 'print("Gold")\n');
      expect(await check(item)).toBe(verdict(goldCases(found!)));
      const results = await new AxeBuilder({ page }).withTags(WCAG_AA).analyze();
      const blocking = results.violations.filter((v) => v.tags.some((t) => WCAG_AA.includes(t)));
      expect(blocking.map((v) => `${v.impact} ${v.id}: ${v.help} (${v.nodes.length})`)).toEqual([]);
    });
  });
}
