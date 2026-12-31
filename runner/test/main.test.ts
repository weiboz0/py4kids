/**
 * The runner page's own wiring (src/main.ts) without a browser: the real module in a stand-in window,
 * with a stand-in Worker that keeps what each session ran, as one Python process does.
 */
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { build } from 'esbuild';
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import type { PackageName, Reply } from '../src/envelope';
import type { FromWorker, ToWorker } from '../src/worker';

const SITE = 'http://site.test';
let deliver: (event: object) => void;
let replies: Reply[] = [];
let workers: FakeWorker[] = [];
/** The page's own listener, when a real client is under test. */
let toPage: ((message: Reply) => void) | null = null;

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
  const parent = {
    postMessage: (message: Reply) => {
      replies.push(message);
      toPage?.(message);
    },
  };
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

/** What of the old client these tests use (its site/src/lib/runner-client.ts). */
interface OldClient {
  ping(): Promise<object>;
  run(options: object): { id: string; result: Promise<object> };
  interrupt(id: string): void;
  reset(session: string): Promise<object>;
  state(book: string | null, timeoutMs: number): Promise<object>;
  dispose(): void;
}
/** The site's client as `commit` had it: what a book saved then still runs. */
async function clientOf(commit: string): Promise<OldClient> {
  const root = join(import.meta.dirname, '..', '..');
  const dir = mkdtempSync(join(tmpdir(), 'py4kids-client-'));
  try {
    const tar = spawnSync('bash', ['-c', `set -o pipefail; git -C "${root}" archive ${commit} site/src/lib/runner-client.ts runner/src/envelope.ts deploy | tar x -C "${dir}"`], { encoding: 'utf-8' });
    if (tar.status !== 0) throw new Error(`the client of ${commit}: ${tar.stderr}`);
    const out = await build({
      entryPoints: [join(dir, 'site/src/lib/runner-client.ts')],
      bundle: true,
      format: 'cjs',
      write: false,
      logLevel: 'silent',
      define: { 'import.meta.env.PY4KIDS_RUNNER_ORIGIN': '"http://runner.test"', 'import.meta.env.PY4KIDS_ORIGIN_PAIRS': '[]', 'import.meta.env.PY4KIDS_SITE_ORIGIN': 'undefined' },
    });
    const module = { exports: {} as { RunnerClient: new (options: object) => OldClient } };
    new Function('module', 'exports', out.outputFiles[0]!.text)(module, module.exports);
    const frame = { postMessage: (data: object) => queueMicrotask(() => deliver({ origin: SITE, source: (window as unknown as { parent: object }).parent, data })) };
    return new module.exports.RunnerClient({
      runnerOrigin: 'http://runner.test',
      frame: () => frame,
      listen: (handler: (event: object) => void) => {
        toPage = (data) => handler({ origin: 'http://runner.test', source: frame, data });
        return () => (toPage = null);
      },
      timeouts: { bootMs: 2000, runSlackMs: 2000 },
    });
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

/** A booted worker that never answers a run: what Stop is for. */
async function withSilentWorkers(test: () => Promise<void>): Promise<void> {
  const silent = vi.spyOn(FakeWorker.prototype, 'postMessage').mockImplementation(function (this: FakeWorker, message: ToWorker) {
    if (message.type === 'boot') queueMicrotask(() => this.answer({ type: 'booted', python: '3', pyodide: 'test', isolated: false, boot_ms: 1 }));
  });
  try {
    await test();
  } finally {
    silent.mockRestore();
  }
}

// A saved book keeps its pages, and their scripts, until it is opened again online (envelope.ts).
describe.each([
  { v: 2, commit: '8d669409', what: 'the first offline release (plan 105)' },
  { v: 3, commit: '2187c82d', what: 'the release before aio-005' },
])("a book saved under $what still runs here: its own client speaks version $v", ({ v, commit }) => {
  it('lesson run, Reset, Check and its offline state', async () => {
    const page = await clientOf(commit);
    expect(await page.ping()).toMatchObject({ v, type: 'ready' });
    await page.reset('lesson');
    expect(await page.run({ session: 'lesson', code: 'x = 1' }).result).toMatchObject({ v, status: 'ok', stdout: '' });
    expect(await page.run({ session: 'lesson', code: 'print(x)' }).result).toMatchObject({ v, stdout: 'lesson:x = 1' });
    expect(await page.reset('lesson')).toMatchObject({ v, type: 'restarted' });
    expect(await page.run({ session: 'lesson', code: 'print(x)' }).result).toMatchObject({ v, stdout: '' });
    for (const check of [
      { kind: 'fixture', expected: '42\n', match: 'token', turtle: false },
      { kind: 'asserts', asserts: ['assert f(1) == 1'], turtle: false },
      { kind: 'output', turtle: true },
    ]) {
      expect(await page.run({ session: 'check-1', code: 'print(42)', stdin: '21\n', check }).result, check.kind).toMatchObject({ v, status: 'ok' });
    }
    expect(await page.state(null, 1000)).toMatchObject({ v, type: 'state', record: null });
    page.dispose();
  });
  it('Stop', async () => {
    const page = await clientOf(commit);
    await withSilentWorkers(async () => {
      const run = page.run({ session: 'stop', code: 'while True: pass', check: { kind: 'output', turtle: false }, budget_ms: 5000 });
      await new Promise((resolve) => setTimeout(resolve, 50));
      page.interrupt(run.id);
      expect(await run.result).toMatchObject({ v, status: 'interrupted' });
    });
    page.dispose();
  });
  it('a Python that cannot start: the run says so', async () => {
    const page = await clientOf(commit);
    const answers = FakeWorker.prototype.postMessage;
    const post = vi.spyOn(FakeWorker.prototype, 'postMessage').mockImplementation(function (this: FakeWorker, message: ToWorker) {
      if (message.type === 'boot') queueMicrotask(() => this.answer({ type: 'boot-failed', error: 'no', reason: 'python' }));
      else answers.call(this, message);
    });
    const quiet = vi.spyOn(console, 'error').mockImplementation(() => {});
    try {
      const again = { session: 'check-2', code: '1', check: { kind: 'output', turtle: false } };
      await page.run(again).result; // in the worker that was booted beforehand
      expect(await page.run(again).result).toMatchObject({ v, status: 'error', stderr: expect.stringContaining('Python could not start') });
    } finally {
      post.mockRestore();
      quiet.mockRestore();
    }
    page.dispose();
  });
});

it('tells a page it cannot speak with, older or newer, what it speaks', async () => {
  for (const v of [1, 6]) expect(await ask({ v, type: 'ping' }, 'version-mismatch'), String(v)).toMatchObject({ supported: [2, 3, 4, 5] });
  const parent = (window as unknown as { parent: object }).parent;
  deliver({ origin: SITE, source: parent, data: { type: 'ping', id: 'v1' } }); // plan 104's had no `v`
  expect(replies.at(-1)).toEqual({ type: 'version-mismatch', id: 'v1', supported: [2, 3, 4, 5] });
  const before = replies.length;
  // Not an envelope of any version: dropped, as before.
  for (const data of [{ v: 4, type: 'ping', id: 'x', more: 1 }, { v: 1, type: 'ping', id: '<b>' }, { v: 1, type: 'ping' }, null, 'x', { v: '3', type: 'ping', id: 'x' }]) deliver({ origin: SITE, source: parent, data });
  expect(replies).toHaveLength(before);
});
