/** Which worker serves a request (plan aio-005 Phase B, "Choosing a worker"): superset, union, retire, limits. */
import { describe, expect, it } from 'vitest';
import type { PackageName } from '../src/envelope';
import { Pool, type PoolWorker, type Queue } from '../src/pool';

class Fake implements PoolWorker {
  dead = false;
  readonly packages: PackageName[];
  readonly booted: Promise<unknown>;
  failBoot!: (error: Error) => void;
  constructor(packages: PackageName[]) {
    this.packages = packages;
    this.booted = new Promise((_, reject) => (this.failBoot = reject));
    this.booted.catch(() => {});
  }
  terminate() {
    this.dead = true;
  }
}
function pooled(prewarm: PackageName[] = []) {
  const booted: PackageName[][] = [];
  const pool = new Pool<Fake>((packages) => {
    booted.push(packages);
    return new Fake(packages);
  }, prewarm);
  return { pool, booted };
}

describe('a page without packages (plan 104)', () => {
  it('hands out the spare, starts the next at once, and never has more than three', () => {
    const { pool, booted } = pooled();
    pool.ensureSpare();
    const spare = pool.spare;
    const lesson = pool.lessonFor([]);
    expect(lesson).toBe(spare);
    expect(pool.lessonFor([])).toBe(lesson);
    const check = pool.take([]);
    expect(pool.alive).toBe(3);
    pool.ensureSpare();
    expect(pool.alive).toBe(3);
    pool.retire(check);
    pool.ensureSpare();
    expect(pool.alive).toBe(2);
    expect(new Set(booted.flat())).toEqual(new Set());
    expect(pool.peek([])).toBe(pool.spare);
  });
  it('answers a ping with the lesson worker when there is no room for a spare, and with none when all are busy', () => {
    const { pool } = pooled();
    pool.take([]);
    pool.retire(pool.spare!);
    pool.take([]);
    expect([pool.alive, pool.spare !== null]).toEqual([3, true]);
    pool.take([]);
    expect(pool.spare).toBeNull();
    expect(pool.peek([])).toBeNull();
  });
});

describe('package sets', () => {
  it('serves a request with a spare that holds a superset', () => {
    const { pool, booted } = pooled(['matplotlib', 'numpy']);
    pool.ensureSpare();
    const spare = pool.spare!;
    expect(pool.take(['numpy'])).toBe(spare);
    expect(booted).toEqual([['matplotlib', 'numpy'], ['matplotlib', 'numpy']]);
    expect(pool.take([])).not.toBe(spare);
  });
  it('retires a spare that does not, and boots the union of what the page has asked for', () => {
    const { pool, booted } = pooled();
    pool.ensureSpare();
    const empty = pool.spare!;
    const first = pool.keptFor(['numpy']);
    expect(empty.dead).toBe(true);
    expect(first.packages).toEqual(['numpy']);
    pool.retire(pool.spare!);
    const second = pool.keptFor(['matplotlib']);
    expect(first.dead).toBe(true);
    expect(second.packages).toEqual(['matplotlib', 'numpy']);
    expect(pool.keptFor(['numpy'])).toBe(second);
    expect(booted.at(-1)).toEqual(['matplotlib', 'numpy']);
  });
  it('keeps a lesson worker that covers the request, and replaces one that does not', () => {
    const { pool } = pooled(['numpy']);
    const lesson = pool.lessonFor(['numpy']);
    expect(pool.lessonFor([])).toBe(lesson);
    const larger = pool.lessonFor(['pandas']);
    expect([lesson.dead, larger.packages]).toEqual([true, ['numpy', 'pandas']]);
  });
  it('has at most two workers with pandas or scikit-learn, and retires the kept one first for a slot', () => {
    for (const large of ['pandas', 'scikit-learn'] as const) {
      const { pool } = pooled([large]);
      const kept = pool.keptFor([large]);
      pool.ensureSpare();
      expect([pool.alive, pool.limit, pool.spare?.dead]).toEqual([2, 2, false]);
      const lesson = pool.lessonFor([large]);
      // The spare became the lesson worker; there is no room for the next spare.
      expect([pool.alive, pool.spare, kept.dead]).toEqual([2, null, false]);
      const check = pool.take([large]);
      expect([kept.dead, lesson.dead, check.dead, pool.alive]).toEqual([true, false, false, 2]);
    }
  });
  it('lowers the limit when a large package is first asked for', () => {
    const { pool } = pooled(['numpy']);
    const lesson = pool.lessonFor(['numpy']);
    const kept = pool.keptFor(['numpy']);
    expect(pool.alive).toBe(3);
    // Room is made only once nothing is running: the kept worker may be.
    expect(pool.peek(['scikit-learn'])).toBeNull();
    const w = pool.spareFor(['scikit-learn']);
    expect([kept.dead, lesson.dead, w.packages, pool.alive]).toEqual([true, false, ['numpy', 'scikit-learn'], 2]);
    expect(pool.peek(['numpy'])).toBe(w);
  });
  it('a set that could not load is not asked for again by a request that does not need it', () => {
    const { pool } = pooled(['numpy', 'scikit-learn']);
    const w = pool.keptFor(['numpy']);
    pool.ensureSpare();
    pool.failed(w);
    pool.failed(pool.spare!);
    expect(pool.keptFor(['numpy']).packages).toEqual(['numpy']);
    expect(pool.limit).toBe(3);
  });
});

/** Checks one after another, as main.ts runs them. */
function checkQueue(): Queue {
  let tail: Promise<unknown> = Promise.resolve();
  return (task) => {
    const next = tail.then(task, task);
    tail = next.catch(() => {});
    return next;
  };
}

describe('a busy kept worker', () => {
  const tick = () => new Promise((resolve) => setTimeout(resolve));
  it('is not retired for a ping, which waits for the check instead', async () => {
    const { pool } = pooled(['numpy', 'pandas']);
    const checks = checkQueue();
    let finish = () => {};
    const check = checks(async () => {
      const kept = pool.keptFor(['numpy']);
      await new Promise<void>((resolve) => (finish = resolve));
      return kept.dead;
    });
    await tick();
    pool.lessonFor(['numpy']);
    const ping = pool.peekWhenFree(['matplotlib'], checks);
    await tick();
    finish();
    expect(await check).toBe(false);
    expect((await ping).packages).toContain('matplotlib');
  });
  it('is never retired, and there are never too many workers, whatever is asked and when', async () => {
    const SETS: PackageName[][] = [[], ['numpy'], ['matplotlib', 'numpy'], ['numpy', 'pandas'], ['scikit-learn'], ['scipy']];
    let seed = 7;
    const pick = (n: number) => (seed = (seed * 48271) % 2147483647) % n;
    for (let round = 0; round < 300; round++) {
      const { pool } = pooled(SETS[pick(SETS.length)]);
      const checks = checkQueue();
      const finish: (() => void)[] = [];
      const work: Promise<unknown>[] = [];
      for (let step = 0; step < 12; step++) {
        const need = SETS[pick(SETS.length)]!;
        const kind = pick(5);
        if (kind === 0) pool.lessonFor(need);
        else if (kind === 1) work.push(pool.peekWhenFree(need, checks));
        else if (kind === 2) finish.shift()?.();
        else {
          work.push(
            checks(async () => {
              const w = kind === 3 ? pool.keptFor(need) : pool.take(need);
              await new Promise<void>((resolve) => finish.push(resolve));
              expect(w.dead).toBe(false);
              if (kind === 4) pool.retire(w);
              pool.ensureSpare();
            }),
          );
        }
        if (pick(2)) await Promise.resolve();
        else for (let i = 0; i < 6; i++) await Promise.resolve();
        // (A set that lowers the limit takes effect with the next worker handed out.)
        expect(pool.alive).toBeLessThanOrEqual(3);
      }
      let done = false;
      const all = Promise.all(work).then(() => (done = true));
      while (!done) {
        finish.shift()?.();
        await Promise.race([all, tick()]);
      }
    }
  });
});

describe('a spare nobody has asked for yet', () => {
  it('is retired when its boot fails, so the next request boots afresh', async () => {
    const { pool } = pooled(['numpy']);
    pool.ensureSpare();
    const failed = pool.spare!;
    failed.failBoot(new Error('offline'));
    await Promise.resolve();
    await Promise.resolve();
    expect([pool.spare, failed.dead, pool.alive]).toEqual([null, true, 0]);
    expect(pool.keptFor(['numpy'])).not.toBe(failed);
  });
  it('is not booted beside the first worker with large packages, only once asked to', () => {
    const { pool } = pooled(['numpy', 'pandas']);
    pool.keptFor(['pandas']);
    expect([pool.alive, pool.spare]).toEqual([1, null]);
    pool.ensureSpare();
    expect([pool.alive, pool.spare?.packages]).toEqual([2, ['numpy', 'pandas']]);
  });
});
