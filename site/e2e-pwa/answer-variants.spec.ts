/**
 * Short-answer variants offline (plan sav-001 Part 5; design 018 D4): a downloaded book holds its
 * versioned variants files, so with both servers stopped and the page reloaded, a variant loads
 * from the page's own cache and is checked. It lives here because the main suite blocks service
 * workers (playwright.config.ts).
 */
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { answerTo, variantItem, versions } from '../e2e/helpers/answer-variants';
import { DIST, RUNNER_URL } from '../e2e/helpers/env';
import { open } from '../e2e/helpers/practice';
import { stores } from '../e2e/helpers/site';
import { valuesLabel } from '../src/lib/variants';
import { assertOfflineContract, downloadBook, NetLog } from './helpers';
import { expect, test } from './servers';

const ITEM = variantItem('unit-05-bit-string-flicking/exercises/e-012');

test('a downloaded ACSL works a short answer\'s variant offline', async ({ page, context, servers }) => {
  test.setTimeout(400_000);
  const log = new NetLog(context);
  await downloadBook(page, 'acsl');
  await log.settle();
  // The download never opened the item's page, so its variants file is cached by the manifest alone.
  const manifest = readdirSync(join(DIST, '_offline')).find((name) => name.startsWith('acsl.'))!;
  const listed = (JSON.parse(readFileSync(join(DIST, '_offline', manifest), 'utf-8')) as { files: { url: string }[] }).files.map((f) => f.url);

  await servers.stop();
  await expect(page.request.get(`${RUNNER_URL}/release.json`)).rejects.toThrow();
  log.reset();
  await page.reload();
  const item = await open(page, ITEM);
  const href = (await item.getAttribute('data-variants-href'))!;
  expect(listed).toContain(href);

  await item.locator('[data-variant-next]').click();
  await expect(item.locator('[data-variant-values]')).toHaveText(valuesLabel(2, versions(ITEM)));
  const box = item.locator('textarea[data-answer]');
  const verdict = item.locator('[data-result] .verdict');
  await box.fill('0');
  await item.locator('[data-variant-check]').click();
  await expect(verdict).toHaveText('Not yet');
  await box.fill(answerTo(ITEM, 2));
  await item.locator('[data-variant-check]').click();
  await expect(verdict).toHaveText('✓');
  await expect(item.locator('[data-variant-feedback]')).toHaveText(`passed 1 of ${versions(ITEM) - 1} variants`);

  const served = log.entries.filter((e) => new URL(e.url).pathname === href);
  expect(served.map((e) => e.outcome)).toEqual(['served-by-sw']);
  expect((await stores(page)).events ?? []).toEqual([]);
  await log.settle();
  assertOfflineContract(log);
});
