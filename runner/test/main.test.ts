/**
 * The runner page's own wiring (src/main.ts) without a browser: the real module in a stand-in window,
 * with a stand-in Worker that keeps what each session ran, as one Python process does.
 */
import { beforeAll, beforeEach, expect, it, vi } from 'vitest';
import type { PackageName, Reply } from '../src/envelope';
import type { FromWorker, ToWorker } from '../src/worker';

const SITE = 'http://site.test';
let deliver: (event: object) => void;
let replies: Reply[] = [];
let workers: FakeWorker[] = [];

class FakeWorker {
  onmessage: ((event: { data: FromWorker }) => void) | null = null;
  terminated = false;
  packages: PackageName[] = [];
  readonly sessions = new Map<string, string[]>();
  constructor() {
    workers.push(this);
  }
  postMessage(message: ToWorker): void {
    queueMicrotask(() => {
      if (this.terminated) return;
      if (message.type === 'boot') {
        this.packages = message.packages ?? [];
        this.answer({ type: 'booted', python: '3', pyodide: 'test', isolated: false, boot_ms: 1 });
        return;
      }
      const before = [...this.sessions].map(([name, codes]) => `${name}:${codes.join('+')}`).join(' ');
      this.sessions.set(message.job.session, [...(this.sessions.get(message.job.session) ?? []), message.job.code]);
      this.answer({ type: 'done', out: { stdout: before, stderr: '', status: 'ok', results: [], session_new: false, truncated: false, segments: [] } });
    });
  }
  answer(data: FromWorker): void {
    this.onmessage?.({ data });
  }
  terminate(): void {
    this.terminated = true;
  }
}

beforeAll(async () => {
  const parent = { postMessage: (message: Reply) => replies.push(message) };
  const page = { parent, addEventListener: (type: string, listener: (event: object) => void) => type === 'message' && (deliver = listener) };
  vi.stubGlobal('window', page);
  vi.stubGlobal('self', { crossOriginIsolated: false });
  vi.stubGlobal('location', { origin: 'http://runner.test', search: '?packages=numpy' });
  vi.stubGlobal('navigator', {});
  vi.stubGlobal('Worker', FakeWorker);
  vi.stubGlobal('ORIGIN_PAIRS', [{ site: SITE, runner: 'http://runner.test' }]);
  vi.stubGlobal('WORKER_URL', '/worker.js');
  await import('../src/main');
});
beforeEach(() => {
  replies = [];
});

let ids = 0;
async function ask(request: object, type: Reply['type']): Promise<Reply> {
  const id = `r${++ids}`;
  deliver({ origin: SITE, source: (window as unknown as { parent: object }).parent, data: { v: 4, id, ...request } });
  return vi.waitFor(() => {
    const reply = replies.find((r) => r.type === type && (r as { id: string }).id === id);
    if (!reply) throw new Error('no answer yet');
    return reply;
  });
}
const run = async (session: string, code: string) =>
  ((await ask({ type: 'run', session, code, stdin: '', files: [], check: null, budget_ms: 1000, packages: ['numpy'], cwd: 'units/x' }, 'result')) as unknown as { stdout: string }).stdout;

it('Reset clears every part of an aio lesson, not only the session it names', async () => {
  await run('part-1', 'a');
  await run('part-2', 'b');
  // One worker holds both parts.
  expect(await run('part-1', 'c')).toBe('part-1:a part-2:b');
  const old = workers.find((w) => w.sessions.size > 0)!;
  await ask({ type: 'reset', session: 'the-lesson', packages: ['numpy'] }, 'restarted');
  expect(old.terminated).toBe(true);
  expect(await run('part-2', 'd')).toBe('');
});

it('answers a page from before aio-005, which speaks version 3, in that version, a boot that failed included', async () => {
  const plain = { v: 3, type: 'run', session: 'old', code: 'x', stdin: '', files: [], budget_ms: 1000 };
  expect(await ask({ v: 3, type: 'ping' }, 'ready')).toMatchObject({ v: 3 });
  expect(await ask({ ...plain, check: null }, 'result')).toMatchObject({ v: 3, status: 'ok' });
  expect(await ask({ ...plain, check: { kind: 'case' }, case: { n: 2, given_block: 'n = 3\n' } }, 'result')).toMatchObject({ v: 3, status: 'ok' });
  expect(await ask({ ...plain, check: { kind: 'case' }, case: { n: 3, stdin_lines: ['4'] } }, 'result')).toMatchObject({ v: 3, status: 'ok' }); // an ACSL answer
  expect(await ask({ v: 3, type: 'reset', session: 'old' }, 'restarted')).toMatchObject({ v: 3 });
  // Version 3 has no `boot-failed`: its run gets a result that says so.
  const answers = FakeWorker.prototype.postMessage;
  const post = vi.spyOn(FakeWorker.prototype, 'postMessage').mockImplementation(function (this: FakeWorker, message: ToWorker) {
    if (message.type === 'boot') queueMicrotask(() => this.answer({ type: 'boot-failed', error: 'no', reason: 'python' }));
    else answers.call(this, message);
  });
  const quiet = vi.spyOn(console, 'error').mockImplementation(() => {});
  try {
    const again = { ...plain, check: { kind: 'case' }, case: { n: 2 } };
    await ask(again, 'result'); // in the worker that was booted beforehand
    expect(await ask(again, 'result')).toMatchObject({ v: 3, status: 'error', stderr: expect.stringContaining('Python could not start') });
  } finally {
    post.mockRestore();
    quiet.mockRestore();
  }
});

it('stops a version-3 run, and says so in version 3', async () => {
  const parent = (window as unknown as { parent: object }).parent;
  const slow = vi.spyOn(FakeWorker.prototype, 'postMessage').mockImplementation(function (this: FakeWorker, message: ToWorker) {
    if (message.type === 'boot') queueMicrotask(() => this.answer({ type: 'booted', python: '3', pyodide: 'test', isolated: false, boot_ms: 1 }));
  });
  try {
    const run = ask({ v: 3, type: 'run', session: 'stop', code: 'while True: pass', stdin: '', files: [], check: { kind: 'case' }, case: { n: 2 }, budget_ms: 5000 }, 'result');
    const id = `r${ids}`;
    await new Promise((resolve) => setTimeout(resolve, 50));
    deliver({ origin: SITE, source: parent, data: { v: 3, type: 'interrupt', id } });
    expect(await run).toMatchObject({ v: 3, status: 'interrupted' });
  } finally {
    slow.mockRestore();
  }
});

it('tells a page it cannot speak with, older or newer, what it speaks', async () => {
  for (const v of [1, 2, 6]) expect(await ask({ v, type: 'ping' }, 'version-mismatch'), String(v)).toMatchObject({ supported: [3, 4, 5] });
  const parent = (window as unknown as { parent: object }).parent;
  deliver({ origin: SITE, source: parent, data: { type: 'ping', id: 'v1' } }); // plan 104's had no `v`
  expect(replies.at(-1)).toEqual({ type: 'version-mismatch', id: 'v1', supported: [3, 4, 5] });
  const before = replies.length;
  for (const data of [{ v: 4, type: 'ping', id: 'x', more: 1 }, { v: 2, type: 'ping', id: '<b>' }, { v: 2, type: 'ping' }, null, 'x', { v: '3', type: 'ping', id: 'x' }]) deliver({ origin: SITE, source: parent, data });
  expect(replies).toHaveLength(before);
});
