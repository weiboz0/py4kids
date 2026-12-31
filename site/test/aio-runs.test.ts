/** What of an aio book the site runs, and what it says of the rest (plan aio-005 Phases D and E). */
import { describe, expect, it } from 'vitest';
import { loadBook } from '../src/lib/bundle';
import { DEFAULT_BUDGET_MS, PACKAGES_BUDGET_MS } from '../src/lib/check-model';
import { bundleFiles, checkProjection, clientFile, lessonPackages, lessonRunProjection } from '../src/lib/checks';
import { practiceView, READ_ONLY_LINE, readingView, readOnlyLine, reviewView } from '../src/lib/entry';
import { wordList } from '../src/lib/words';
import { DATA, RUN_UNIT, runnableBundle } from './helpers/aio-runs';

const aio = loadBook(runnableBundle());
const unit = aio.entries.find((e) => e.record.id === RUN_UNIT)!;
const item = (label: string) => unit.data.items.find((i) => i.label === label)!;
const key = (id: string) => `aio-demo/${RUN_UNIT}/${id}`;

describe('an aio lesson that runs', () => {
  it("projects each block's packages, folder, session and mounted files, and the lesson's own set", () => {
    const run = lessonRunProjection(aio, unit)!;
    expect(run.packages).toEqual(['matplotlib', 'numpy']);
    expect(run.budget_ms).toBe(PACKAGES_BUDGET_MS);
    expect(Object.keys(run.blocks)).toEqual([key('lesson/ov2'), key('lesson/ov3'), key('01-arrays/s0')]);
    expect(run.blocks[key('lesson/ov3')]).toMatchObject({
      packages: ['matplotlib', 'numpy'],
      prelude: [key('lesson/ov2')],
      cwd: `units/${RUN_UNIT}`,
      session: `${RUN_UNIT}-p1`,
      files: [{ path: `units/${RUN_UNIT}/practice/data/rows.csv`, url: `/aio-demo/${DATA}` }],
    });
    // Another part is another notebook: its own session and folder. No package is still said.
    expect(run.blocks[key('01-arrays/s0')]).toMatchObject({ packages: [], cwd: `units/${RUN_UNIT}/lessons`, session: `${RUN_UNIT}-p2`, files: [] });
    expect(bundleFiles(aio)).toContain(DATA);
  });

  it('leaves a py4kids lesson and file as they were', () => {
    expect(clientFile('demo', 'files/unit-01-demo/assets/x.txt')).toEqual({ path: 'assets/x.txt', url: '/demo/files/unit-01-demo/assets/x.txt' });
    const demo = loadBook(new URL('./fixtures/bundles/demo', import.meta.url).pathname);
    const run = lessonRunProjection(demo, demo.entries[0]!)!;
    expect(Object.keys(run)).toEqual(['session', 'budget_ms', 'blocks']);
    expect(run.budget_ms).toBe(DEFAULT_BUDGET_MS);
    for (const block of Object.values(run.blocks)) expect(Object.keys(block)).toEqual(['code', 'prelude', 'stdin', 'sample_input', 'files']);
    expect(lessonPackages(demo.entries[0]!)).toBeUndefined();
    expect([readingView(demo, 'unit-01-demo').packages, practiceView(demo, 'unit-01-demo').packages]).toEqual([null, null]);
  });

  it('offers Run on what runs, and says under the rest why it does not', () => {
    const view = readingView(aio, RUN_UNIT);
    const html = view.blocks.join('\n');
    expect(view.runHref).toBe(`/aio-demo/${RUN_UNIT}/run.json`);
    expect(view.packages).toEqual(['matplotlib', 'numpy']);
    expect(view.readOnlyNote).toBeNull();
    expect(html.match(/ data-run>/g)).toHaveLength(3);
    expect(html.match(/data-read-only/g)).toHaveLength(1);
    expect(html).toContain('This code needs PyTorch, which a browser can&#39;t run. Run it in Jupyter.');
  });

  it('keeps the review read-only', () => {
    const view = reviewView(aio, RUN_UNIT);
    expect(view.readOnlyNote).toBe(READ_ONLY_LINE);
    expect(view.blocks.join('')).not.toContain('data-run');
  });
});

describe('aio practice items', () => {
  const view = practiceView(aio, RUN_UNIT);
  const shown = (label: string) => view.items.find((i) => i.label === label)!;

  it('an item that runs gets an editor with its whole program, and keeps its self-check', () => {
    const p02 = shown('F1-p02');
    expect([p02.editor, p02.readOnly, p02.scratch, p02.readOnlyNote, p02.checkKind]).toEqual([true, false, false, null, 'self-check']);
    expect(p02.starterCode).toBe(item('F1-p02').starter);
    expect(checkProjection('aio-demo', item('F1-p02'))).toMatchObject({
      kind: 'self-check',
      budget_ms: PACKAGES_BUDGET_MS,
      packages: ['numpy'],
      cwd: `units/${RUN_UNIT}/practice`,
      files: [{ path: `units/${RUN_UNIT}/practice/data/rows.csv` }],
    });
    expect(view.packages).toEqual(['numpy']);
  });

  it('a read-only item says why only when it has code, and only what its statement shows', () => {
    expect(shown('F1-p04').readOnlyNote).toBe(READ_ONLY_LINE);
    expect(shown('F1-p05').readOnlyNote).toBe("This code needs PyTorch and torchvision, which a browser can't run. Run it in Jupyter.");
    // Multiple choice and a proof have none.
    expect([shown('F1-p01').readOnlyNote, shown('F1-p03').readOnlyNote]).toEqual([null, null]);
    expect(checkProjection('aio-demo', item('F1-p04'))).not.toHaveProperty('packages');
  });
});

it('words', () => {
  expect([[], ['a'], ['a', 'b'], ['a', 'b', 'c']].map(wordList)).toEqual(['', 'a', 'a and b', 'a, b and c']);
  expect(readOnlyLine([])).toBe(READ_ONLY_LINE);
});
