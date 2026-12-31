/**
 * Which Python worker serves a request (plan 104; package sets: design 019 D1, D11, plan aio-005
 * Phase B). Pure bookkeeping over workers it is given a factory for, unit tested in
 * runner/test/pool.test.ts.
 *
 * - At most three workers exist: the lesson worker, one prewarmed spare, and one running a check.
 *   When the page's packages include scikit-learn or pandas (large heaps) at most two do.
 * - A worker keeps the package set it was booted with and serves any request whose set it covers.
 *   A spare that does not cover a request is retired, and one is booted for the union of the sets
 *   the page has asked for, so a mixed page does not reboot again and again.
 * - The **kept** worker serves a package item's Runs and `cases` checks, one after another. It
 *   counts toward the limit and is retired first when a slot is needed, but never while it works:
 *   checks run one at a time, so it is idle when another check needs the slot; a lesson run takes
 *   the place of the spare or of its own old worker; a ping waits its turn among the checks
 *   (`peekWhenFree`).
 * - A page that never asks for a package has only empty sets: exactly plan 104's pool.
 */
import { packageSet, type PackageName } from './envelope';

export const MAX_WORKERS = 3;
/** With one of these in the page's packages, at most two workers. */
const LARGE: readonly PackageName[] = ['pandas', 'scikit-learn'];
export const MAX_LARGE_WORKERS = 2;

export interface PoolWorker {
  readonly packages: readonly PackageName[];
  readonly dead: boolean;
  /** Rejects when it cannot start. */
  readonly booted: Promise<unknown>;
  terminate(): void;
}

/** Runs tasks one after another. */
export type Queue = <T>(task: () => Promise<T>) => Promise<T>;

export const covers = (have: readonly PackageName[], need: readonly PackageName[]): boolean => need.every((name) => have.includes(name));

export class Pool<W extends PoolWorker> {
  spare: W | null = null;
  lesson: W | null = null;
  kept: W | null = null;
  /** The union of the package sets this page has asked for. */
  private asked: PackageName[];
  private readonly boot: (packages: PackageName[]) => W;
  private readonly workers = new Set<W>();

  constructor(boot: (packages: PackageName[]) => W, packages: readonly PackageName[] = []) {
    this.boot = boot;
    this.asked = [...packages];
  }

  get alive(): number {
    for (const w of this.workers) if (w.dead) this.workers.delete(w);
    return this.workers.size;
  }

  get limit(): number {
    return this.large ? MAX_LARGE_WORKERS : MAX_WORKERS;
  }

  private get large(): boolean {
    return this.asked.some((name) => LARGE.includes(name));
  }

  /** Terminate `w` and forget it, whatever it was. */
  retire(w: W): void {
    w.terminate();
    if (this.spare === w) this.spare = null;
    if (this.lesson === w) this.lesson = null;
    if (this.kept === w) this.kept = null;
  }

  /** `w` could not boot: the next request asks afresh, for its own packages only. */
  failed(w: W): void {
    this.retire(w);
    this.asked = [];
  }

  /** Boot the next spare if there is none and there is room. */
  ensureSpare(): void {
    if (!this.spare && this.alive < this.limit) this.spare = this.start();
  }

  /** Hand out a worker nobody else holds (booting or booted) and start the next spare at once (without large packages). */
  take(need: readonly PackageName[]): W {
    const taken = this.spareFor(need);
    this.spare = null;
    // A set that lowered the limit: the kept worker makes room.
    if (this.kept && this.alive > this.limit) this.retire(this.kept);
    // Two large boots side by side would make the first result wait: main.ts starts that spare after it.
    if (!this.large) this.ensureSpare();
    return taken;
  }

  lessonFor(need: readonly PackageName[]): W {
    if (this.lesson && (this.lesson.dead || !covers(this.lesson.packages, need))) this.retire(this.lesson);
    this.lesson ??= this.take(need);
    return this.lesson;
  }

  /** `peek`, or a new spare once no check runs on the kept worker, which makes room. */
  async peekWhenFree(need: readonly PackageName[], checks: Queue): Promise<W> {
    return this.peek(need) ?? checks(async () => this.peek(need) ?? this.spareFor(need));
  }

  keptFor(need: readonly PackageName[]): W {
    if (this.kept && (this.kept.dead || !covers(this.kept.packages, need))) this.retire(this.kept);
    this.kept ??= this.take(need);
    return this.kept;
  }

  /** The worker a `ping` waits for: one that covers `need`, else a new spare; null when every slot is taken. */
  peek(need: readonly PackageName[]): W | null {
    this.ask(need);
    const held = [this.spare, this.lesson, this.kept].find((w) => w && !w.dead && covers(w.packages, need));
    if (held && need.length > 0) return held;
    if (need.length === 0) {
      this.ensureSpare();
      return this.spare ?? held ?? null;
    }
    return this.alive - (this.spare ? 1 : 0) < this.limit ? this.spareFor(need) : null;
  }

  private ask(need: readonly PackageName[]): void {
    this.asked = packageSet([...this.asked, ...need]);
  }

  private start(): W {
    const w = this.boot([...this.asked]);
    this.workers.add(w);
    // A spare nobody waits for must not answer the next request with an old failure.
    w.booted.catch(() => {
      if (this.spare === w) this.retire(w);
    });
    return w;
  }

  /** The spare if it covers `need`, else a new one in its place (the kept worker, idle, makes room). */
  spareFor(need: readonly PackageName[]): W {
    this.ask(need);
    if (this.spare && covers(this.spare.packages, need)) return this.spare;
    if (this.spare) this.retire(this.spare);
    if (this.kept && this.alive >= this.limit) this.retire(this.kept);
    if (this.alive >= this.limit) throw new Error(`more than ${this.limit} Python workers`);
    return (this.spare = this.start());
  }
}
