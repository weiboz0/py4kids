/**
 * The runner page's part in a program check (src/main.ts, plan aio-006 Phase A2): what it passes on,
 * and what a timeout or a Stop midway through a set leaves. The real page module, with stand-in
 * workers; Python's part is in tests/test_runner_programs.py and harness-programs.test.ts.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Outcome, Reply } from '../src/envelope';
import type { FromWorker, HarnessOut, Job, ToWorker } from '../src/worker';

vi.mock('../src/pwa-page', () => ({ activate: vi.fn(), persist: vi.fn(), precache: vi.fn(), requestCleanup: vi.fn(), runnerState: vi.fn(), startPwa: vi.fn(async () => {}) }));

const SITE = 'http://site.test';
const OUT: HarnessOut = { stdout: '', stderr: '', status: 'ok', results: [], session_new: true, truncated: false, segments: [] };
const outcome = (index: number): Outcome => ({ index, status: 'value', text: `${index}`, detail: '' });

class FakeWorker {
  static all: FakeWorker[] = [];
  onmessage: ((event: { data: FromWorker }) => void) | null = null;
  onerror: unknown = null;
  job: Job | null = null;
  interrupt: Int32Array | null = null;
  terminated = false;
  constructor() {
    FakeWorker.all.push(this);
  }
  postMessage(message: ToWorker): void {
    if (message.type === 'run') this.job = message.job;
    else {
      this.interrupt = message.interrupt;
      queueMicrotask(() => this.say({ type: 'booted', python: '3', pyodide: 'x', isolated: true, boot_ms: 1 }));
    }
  }
  say(data: FromWorker): void {
    if (!this.terminated) this.onmessage?.({ data });
  }
  terminate(): void {
    this.terminated = true;
  }
}

let listener: (event: unknown) => void;
let replies: Reply[];
const parent = { postMessage: (message: Reply) => replies.push(message) };

beforeEach(async () => {
  vi.resetModules();
  vi.useFakeTimers();
  FakeWorker.all = [];
  replies = [];
  vi.stubGlobal('ORIGIN_PAIRS', [{ site: SITE, runner: 'http://runner.test' }]);
  vi.stubGlobal('WORKER_URL', '/worker.js');
  vi.stubGlobal('location', { origin: 'http://runner.test', search: '?packages=numpy' });
  vi.stubGlobal('self', { crossOriginIsolated: true });
  vi.stubGlobal('Worker', FakeWorker);
  vi.stubGlobal('window', { parent, addEventListener: (_type: string, handler: (event: unknown) => void) => (listener = handler) });
  await import('../src/main');
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const send = (data: object) => listener({ origin: SITE, source: parent, data });
const CASES = [1, 2].map((set) => ({ set, parts: [{ index: 0, observe: 'a' }, { index: 1, observe: 'b' }], ...(set > 1 ? { replace: [{ target: 'n', expected: '1', source: '2' }] } : {}) }));
async function start(): Promise<FakeWorker> {
  send({ v: 5, type: 'run', id: 'p-1', session: 'c', code: 'a = n', stdin: '', files: [], check: { kind: 'cases' }, budget_ms: 1000, packages: ['numpy'], program: { given: 'n = 1' }, cases: CASES });
  await vi.advanceTimersByTimeAsync(0);
  return FakeWorker.all.find((w) => w.job)!;
}
const types = () => replies.map((r) => (r.type === 'part-result' ? `part ${r.index}.${r.outcome.index}` : r.type === 'case-result' ? `case ${r.index}` : r.type));

describe('a program check through the page', () => {
  it('passes parts and sets on as they come, and its presence with the result', async () => {
    const w = await start();
    expect(w.job).toMatchObject({ program: { given: 'n = 1' }, cases: CASES, isolate: true });
    for (const index of [0, 1]) {
      w.say({ type: 'part', index, outcome: outcome(0) });
      w.say({ type: 'part', index, outcome: outcome(1) });
      expect(types().at(-1)).toBe(`part ${index}.1`);
      await vi.advanceTimersByTimeAsync(900); // each set has the whole budget
      w.say({ type: 'case', index, out: { ...OUT, outcomes: [outcome(0), outcome(1)] } });
    }
    await vi.advanceTimersByTimeAsync(900); // and so do the presence checks
    w.say({ type: 'done', out: { ...OUT, presence: [outcome(0)] } });
    await vi.advanceTimersByTimeAsync(0);
    expect(types()).toEqual(['part 0.0', 'part 0.1', 'case 0', 'part 1.0', 'part 1.1', 'case 1', 'result']);
    expect(replies.at(-1)).toMatchObject({ v: 5, status: 'ok', ran: 2, presence: [outcome(0)] });
    expect(replies[2]).toMatchObject({ outcomes: [outcome(0), outcome(1)] });
  });

  it('reports the problems of a check that did not start', async () => {
    const w = await start();
    const problems = [{ kind: 'forbidden' as const, name: 'for', line: 2, message: 'Line 2' }];
    w.say({ type: 'done', out: { ...OUT, problems } });
    await vi.advanceTimersByTimeAsync(0);
    expect(types()).toEqual(['result']);
    expect(replies[0]).toMatchObject({ status: 'ok', ran: 0, problems });
  });

  it('ends at a timeout midway through a set: parts sent before it stand, later ones do not count', async () => {
    const w = await start();
    w.say({ type: 'part', index: 0, outcome: outcome(0) });
    await vi.advanceTimersByTimeAsync(1000);
    expect(w.interrupt![0]).toBe(2);
    w.say({ type: 'part', index: 0, outcome: outcome(1) });
    w.say({ type: 'case', index: 0, out: { ...OUT, outcomes: [outcome(0), outcome(1)] } });
    w.say({ type: 'done', out: { ...OUT, status: 'interrupted', presence: [] } });
    await vi.advanceTimersByTimeAsync(0);
    expect(types()).toEqual(['part 0.0', 'result']);
    expect(replies.at(-1)).toMatchObject({ status: 'timeout', interrupts: 'sab', ran: 0 });
    expect(replies.at(-1)).not.toHaveProperty('presence');
  });

  it('ends at Stop in the second set, and restarts a Python that does not answer', async () => {
    const w = await start();
    w.say({ type: 'case', index: 0, out: { ...OUT, outcomes: [outcome(0), outcome(1)] } });
    w.say({ type: 'part', index: 1, outcome: outcome(0) });
    send({ v: 5, type: 'interrupt', id: 'p-1' });
    await vi.advanceTimersByTimeAsync(1000);
    expect(types()).toEqual(['case 0', 'part 1.0', 'result']);
    expect(replies.at(-1)).toMatchObject({ status: 'interrupted', interrupts: 'restart', ran: 1 });
    expect(w.terminated).toBe(true);
  });
});
