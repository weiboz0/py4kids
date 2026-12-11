/**
 * Accessibility (plan 103 Phase F): axe on every page template, in the light and the dark
 * colour scheme, after the page's islands have run, plus acsl unit 08's math lesson (its MathML
 * must be in the accessibility tree), and an entry page with the unit switcher open (plan
 * site-ux-002). Zero violations carrying a WCAG 2.2 AA tag (wcag2a, wcag2aa, wcag21a, wcag21aa,
 * wcag22aa), whatever their impact (plan 103 content review, [sol] 3); best-practice-only
 * violations are printed.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { settle, TEMPLATES } from './helpers/site';

/** The WCAG 2.2 level A and AA rule tags: any violation carrying one fails the test. */
const WCAG_AA = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const isBlocking = (v: { tags: string[] }): boolean => v.tags.some((tag) => WCAG_AA.includes(tag));

test('the gate blocks every WCAG 2.2 AA violation, minor and moderate included', () => {
  expect(isBlocking({ tags: ['cat.color', 'wcag2aa', 'wcag143'] })).toBe(true);
  expect(isBlocking({ tags: ['wcag22aa', 'wcag258'] })).toBe(true);
  expect(isBlocking({ tags: ['cat.keyboard', 'best-practice'] })).toBe(false);
});

for (const scheme of ['light', 'dark'] as const) {
  test.describe(`axe, ${scheme}`, () => {
    test.use({ colorScheme: scheme });
    for (const [name, path] of Object.entries(TEMPLATES)) {
      test(`${name} (${path})`, async ({ page }) => {
        await page.goto(path);
        await settle(page);
        if (path === '/search/') {
          await page.locator('[data-search-input]').fill('loop');
          await page.locator('[data-search-results] .search-result').first().waitFor();
        }
        const results = await new AxeBuilder({ page }).withTags([...WCAG_AA, 'best-practice']).analyze();
        const blocking = results.violations.filter(isBlocking);
        const describe = (v: (typeof results.violations)[number]) =>
          `${v.impact} ${v.id}: ${v.help} — ${v.nodes.length} node(s): ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`;
        const other = results.violations.filter((v) => !blocking.includes(v));
        if (other.length) console.log(`${name} (${scheme}) best practice:\n  ${other.map(describe).join('\n  ')}`);
        expect(blocking.map(describe)).toEqual([]);
        expect(results.passes.length).toBeGreaterThan(0);
      });
    }

    // Plan site-ux-002: the header's unit switcher, open, on an entry page.
    test(`the unit switcher, open (${TEMPLATES.practice})`, async ({ page }) => {
      await page.goto(TEMPLATES.practice!);
      await settle(page);
      await page.locator('nav.unit-switcher summary').click();
      await page.locator('nav.unit-switcher ul').waitFor();
      const results = await new AxeBuilder({ page }).withTags(WCAG_AA).analyze();
      expect(results.violations.filter(isBlocking).map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(' | ')}`)).toEqual([]);
    });
  });
}

test('the math lesson exposes its MathML to the accessibility tree', async ({ page }) => {
  await page.goto('/acsl/unit-08-boolean-algebra/');
  const math = page.locator('article.lesson math');
  expect(await math.count()).toBeGreaterThan(0);
  // Chromium maps <math> to the "math" role; the snapshot must carry it with its content.
  const snapshot = await page.locator('article.lesson').ariaSnapshot();
  expect(snapshot).toMatch(/- math/);
  // The overline (NOT A) is MathML, not an image or a styled span.
  expect(await page.locator('article.lesson math mover, article.lesson math menclose').count()).toBeGreaterThan(0);
});
