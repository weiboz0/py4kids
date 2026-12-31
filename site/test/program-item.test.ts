/**
 * The check of an aio item as its page shows it (scripts/program-item.ts; plan aio-006 Phase D), over a
 * stand-in DOM: what a screen reader is told while it runs, and what stands there at the end.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { loadBook } from '../src/lib/bundle';
import { checkProjection, itemRoutes } from '../src/lib/checks';
import type { ProgramCheck } from '../src/lib/program-check';
import type { Outcome, ResultReply } from '../src/lib/runner-client';
import { fakeDom } from './helpers/fake-dom';

const book = loadBook(join(import.meta.dirname, 'fixtures', 'aio-cases', 'aio-ml'));
const checkOf = (label: string) => checkProjection('aio-ml', itemRoutes([book]).find((r) => r.item.label === label)!.item) as ProgramCheck;
const { document, region, told } = fakeDom();
let page: typeof import('../src/scripts/program-item');
beforeAll(async () => {
  vi.stubGlobal('document', document);
  page = await import('../src/scripts/program-item');
});

const REPLY = { status: 'ok', stdout: '', stderr: '', results: [], segments: [], interrupts: 'sab', timing: { restart_ms: 0 } } as unknown as ResultReply;
/** A runner that answers every part with `outcome`. */
const runner = (check: ProgramCheck, outcome: (set: number, index: number) => Partial<Outcome>, reply: Partial<ResultReply> = {}): Parameters<typeof page.checkSets>[5] =>
  async (options) => {
    for (const [index, one] of check.sets.entries()) {
      for (const c of check.cases.filter((x) => x.set === one.set)) {
        options.onPart!({ v: 5, type: 'part-result', id: 'r', index, outcome: { index: c.part, status: 'value', text: '0', detail: '', ...outcome(one.set, c.part) } });
        await Promise.resolve();
      }
      options.onCase!({ v: 5, type: 'case-result', id: 'r', index, stdout: '', stderr: '' } as never);
    }
    return { ...REPLY, ...reply };
  };
const check = (label: string, ...rest: [Parameters<typeof runner>[1], Partial<ResultReply>?]) => {
  const c = checkOf(label);
  told.length = 0;
  return page.checkSets(region as never, c, c.sets, '', [], runner(c, ...rest), () => false);
};

describe('what a screen reader is told of a Check', () => {
  it('is its start and its end, however many cases it has; the running count is there to see', async () => {
    const all = checkOf('F1-p01').cases.length;
    expect(all).toBeGreaterThan(10);
    const running: string[] = [];
    const c = checkOf('F1-p01');
    told.length = 0;
    await page.checkSets(region as never, c, c.sets, '', [], async (options) => {
      const reply = await runner(c, () => ({}))(options);
      for (let i = 0; i < 50; i++) await new Promise((resolve) => setTimeout(resolve, 0));
      running.push(region.textContent);
      return reply;
    }, () => false);
    expect(running[0]).toContain(`${all} of ${all} cases done`);
    expect(told).toEqual(['Checking…', `All ${all} cases ran.`]);
    expect(region.textContent).not.toContain('cases done');
  });
});

describe('what "Check these values" adds to the practice line', () => {
  it('is nothing unless the set was judged', () => {
    const got = (end: string, passed = 2, total = 2) => page.practised({ end, cases: Array.from({ length: total }, (_, i) => ({ n: i, pass: i < passed })) } as never, total);
    expect([got('finished'), got('finished', 1), got('finished', 0)]).toEqual(['right', 'not right', 'not right']);
    expect([got('time-limit', 0), got('crashed', 0)]).toEqual(['not right', 'not right']);
    expect([got('time-limit'), got('crashed')]).toEqual(['not right', 'not right']); // it did not finish
    for (const end of ['stopped', 'not-scored', 'banned']) expect([got(end), got(end, 0)], end).toEqual([null, null]);
  });
});

describe('what stands there at the end', () => {
  it('has a line for each answer, and keeps the first set that is wrong in sight', async () => {
    const run = await check('F1-p03', () => ({ text: 'number[1] [7]' }));
    expect(run).toMatchObject({ end: 'finished', presence: [] });
    expect(run.cases.every((c) => !c.pass)).toBe(true);
    const text = region.textContent;
    expect(text).toContain('gaps: wrong on 5 of 5 sets');
    expect(text).toContain('not the expected value. Yours: shape (1,): [7]');
    expect(region.all().filter((n) => n.dataset.case !== undefined)).toHaveLength(run.cases.length);
  });

  it('says that all cases ran only when no answer was cut off by an error', async () => {
    const cut = { status: 'not-reached' as const, text: '', detail: 'Your program stopped before this part. IndexError: far (line 3)' };
    await check('F1-p03', () => ({}));
    expect(region.textContent).toContain('All 10 cases ran.');
    for (const outcome of [() => cut, (_set: number, index: number) => (index === 1 ? cut : {}), (set: number) => (set === 6 ? cut : {})]) {
      const run = await check('F1-p03', outcome);
      expect(run.end).toBe('finished');
      expect(region.textContent).toContain('IndexError');
      expect(region.textContent).not.toContain('cases ran');
    }
  });

  it('says whose output it shows: other values than the page\'s after a full Check, the page\'s own otherwise', async () => {
    const shown = async (label: string, only?: number) => {
      const c = checkOf(label);
      const sets = only === undefined ? c.sets : c.sets.filter((s) => s.set === only);
      await page.checkSets(region as never, c, sets, '', [], async (options) => {
        for (const index of sets.keys()) options.onCase!({ v: 5, type: 'case-result', id: 'r', index, stdout: 'hi\n', stderr: '' } as never);
        return REPLY;
      }, () => false);
      return /Your own output( with other values)?( \(set \d+\))?/.exec(region.textContent)![0];
    };
    expect(await shown('F1-p03')).toBe('Your own output with other values (set 2)'); // set 1 is not scored
    expect(await shown('F1-p03', 2)).toBe('Your own output (set 2)'); // "Check these values": the page shows set 2
    expect(await shown('F1-p01')).toBe('Your own output (set 1)');
    expect(await shown('F1-p20')).toBe('Your own output');
  });

  it('has marks and no bullets on the required answers', async () => {
    await check('F1-p03', () => ({}), { presence: [{ index: 0, status: 'value', text: '', detail: '' }] as Outcome[] });
    const list = region.all().find((n) => n.tag === 'ul' && n.children.some((c) => typeof c !== 'string' && c.dataset.presence !== undefined))!;
    expect(list.className.split(' ')).toContain('marked');
    expect(readFileSync(join(import.meta.dirname, '..', 'src', 'styles', 'checks.css'), 'utf-8')).toMatch(/\.answers,\n\.marked \{\n  padding-left: 0;\n  list-style: none;/);
  });

  it('names a missing answer once', async () => {
    const outcomes = [['not-set', '`same_a` is not set yet.'], ['value', ''], ['error', 'This answer must be a number.'], ['value', '']];
    const presence = outcomes.map(([status, detail], index) => ({ index, status, text: '', detail })) as Outcome[];
    await check('F1-p03', () => ({}), { presence });
    const lines = region.all().filter((n) => n.tag === 'li' && n.dataset.presence !== undefined).map((n) => n.textContent);
    expect(lines).toEqual(['✗ same_a is not set yet.', '✓ same_b', '✗ close_count: This answer must be a number.', '✓ cheap_fraction']);
  });

  it('says after the time limit what was not run, and counts it as not passed', async () => {
    const c = checkOf('F1-p03');
    const run = await page.checkSets(region as never, c, c.sets, '', [], async () => ({ ...REPLY, status: 'timeout', stderr: 'time limit\n' }), () => false);
    expect(run.end).toBe('time-limit');
    expect(run.cases.map((x) => x.pass)).toEqual(c.cases.map(() => false));
    expect(region.textContent).toContain('Not run: time limit');
  });
});
