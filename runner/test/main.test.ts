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
