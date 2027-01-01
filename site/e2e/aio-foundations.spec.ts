/**
 * The units F2 to F5 of aio-ml in the browser with the real runner (plan aio-008 Phase D): for each unit its first
 * program Try-it in the reading view and one scored item on its practice page, wrong and then right; one unit at
 * phone width, axe on one lesson, and the time of the slowest item's Check. The programs are those of
 * `aio_tools/tests/independent/`. A build without these units' test cases skips.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Locator, type Page } from '@playwright/test';
import { join } from 'node:path';
import { aioTryits, openTryit, program } from './helpers/aio-tryits';
import { allItems, type Found } from './helpers/content';
import { check, open, setCode } from './helpers/practice';

/** The scored item of each unit; F5-p13 is the slowest one of the four units. */
const UNITS = { '02-F2-vectors': 'F2-p03', '03-F3-multivar-calculus': 'F3-p07', '04-F4-matrices': 'F4-p07', '05-F5-probability': 'F5-p13' };
const PHONE = '04-F4-matrices';
const AXE = '03-F3-multivar-calculus';
const cased = allItems({ aio: true }).filter((f) => f.book === 'aio-ml' && f.item.program !== undefined);
const scored = (label: string): Found | undefined => cased.find((f) => f.item.label === label);
const tryit = (unit: string): Found | undefined => aioTryits().find((f) => f.entry === unit && f.item.program !== undefined);

test.skip(!Object.entries(UNITS).every(([unit, label]) => scored(label) && tryit(unit)), 'the units F2 to F5 have no test cases in this build');
test.describe.configure({ timeout: 240_000 });

const overflow = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
const full = (f: Found) => `${f.item.cases!.length}/${f.item.cases!.length} cases passed (100%).`;
/** Pictures for review, when PY4KIDS_SHOTS names a folder. */
async function shot(item: Locator, name: string): Promise<void> {
  const dir = process.env.PY4KIDS_SHOTS;
  if (dir) await item.screenshot({ path: join(dir, `${name}.png`) });
}

for (const [unit, label] of Object.entries(UNITS)) {
  const short = unit.slice(3, 5);
  test.describe(unit, () => {
    if (unit === PHONE) test.use({ viewport: { width: 375, height: 740 } });

    for (const kind of ['Try-it', 'scored item'] as const) {
      test(`the ${kind}: a program that sets nothing is not passed, a right one is`, async ({ page }) => {
        const f = kind === 'Try-it' ? tryit(unit)! : scored(label)!;
        const item = kind === 'Try-it' ? await openTryit(page, f) : await open(page, f);
        await shot(item, `${short}-${kind === 'Try-it' ? 'tryit' : label}-start`);
        await setCode(page, item, 'nothing = 0\n');
        expect(await check(item)).not.toContain('(100%)');
        if (unit === PHONE) expect(await overflow(page)).toBeLessThanOrEqual(0);
        await setCode(page, item, program(f));
        expect(await check(item)).toContain(full(f));
        if (unit === PHONE) expect(await overflow(page)).toBeLessThanOrEqual(0);
        await shot(item, `${short}-${kind === 'Try-it' ? 'tryit' : label}-right`);
        if (unit === AXE && kind === 'Try-it') {
          expect((await new AxeBuilder({ page }).analyze()).violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' ')}`)).toEqual([]);
        }
      });
    }
  });
}

test("the slowest item's Check: the first one on a new page, and two warm ones (design 019 D11)", async ({ page }) => {
  const f = scored(UNITS['05-F5-probability'])!;
  const item = await open(page, f);
  await setCode(page, item, program(f));
  const times: number[] = [];
  for (let i = 0; i < 3; i++) {
    const start = Date.now();
    expect(await check(item)).toContain(full(f));
    times.push(Date.now() - start);
  }
  console.log(`${f.item.label}, ${f.item.cases!.length} cases: first Check ${times[0]} ms, warm ${times[1]} ms and ${times[2]} ms`);
});
