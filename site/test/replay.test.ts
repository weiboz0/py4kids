/** Replaying earlier code, and scratch work kept from before an exercise could run (src/lib/replay.ts). */
import { describe, expect, it } from 'vitest';
import { cutShort, earlierScratch, replay, replayFailed } from '../src/lib/replay';

const ok = { status: 'ok', interrupts: 'sab' } as const;
const late = { status: 'timeout', interrupts: 'sab' } as const;
const gone = { status: 'error', interrupts: 'restart' } as const;

describe('replay', () => {
  const run = async (results: Record<string, typeof ok | typeof late | typeof gone | { status: 'error'; interrupts: 'sab' }>, ran: string[] = []) => {
    const seen: string[] = [];
    const out = await replay(['a', 'b', 'c'], new Set(ran), async (key) => (seen.push(key), results[key] ?? ok));
    return { seen, ...out };
  };
  it('runs what has not run, in order', async () => {
    expect(await run({}, ['b'])).toEqual({ seen: ['a', 'c'], count: 2, failed: null });
    expect(await run({}, ['a', 'b', 'c'])).toEqual({ seen: [], count: 0, failed: null });
  });
  it('stops at a block that ran out of time, or took Python with it', async () => {
    expect(await run({ a: late })).toEqual({ seen: ['a'], count: 3, failed: late });
    expect(await run({ b: gone })).toEqual({ seen: ['a', 'b'], count: 3, failed: gone });
  });
  it('goes on after an ordinary error, as a notebook does', async () => {
    expect((await run({ a: { status: 'error', interrupts: 'sab' } })).seen).toEqual(['a', 'b', 'c']);
  });
  it('says why', () => {
    expect([ok, late, gone].map(cutShort)).toEqual([false, true, true]);
    expect(replayFailed(late)).toContain('An earlier example this one needs ran out of time');
  });
});

it('shows scratch work only when it is the student\'s own, until an attempt is a program of their own', () => {
  expect(earlierScratch('x = 1\n', '# starter', [])).toBe('x = 1\n');
  expect(earlierScratch('x = 1\n', '# starter', ['# starter\n', '# starter'])).toBe('x = 1\n');
  expect(earlierScratch('x = 1\n', '# starter', ['# starter', 'print(1)'])).toBeNull();
  expect(earlierScratch('# starter\r\n', '# starter', [])).toBeNull();
  for (const nothing of [null, '', '  \n']) expect(earlierScratch(nothing, '# starter', [])).toBeNull();
});
