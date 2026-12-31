/**
 * The worker's own wiring of the interrupt buffer (src/worker.ts, plan runner-001): the real
 * module, in a stand-in worker scope, with a stand-in Pyodide whose jobs poll as Pyodide does.
 */
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import type { FromWorker, Job, ToWorker } from '../src/worker';

vi.mock('../py/harness.py', () => ({ default: '' }));
vi.mock('../py/fake_turtle.py', () => ({ default: '' }));
vi.mock('../py/case_norm.py', () => ({ default: '' }));

const SIGINT = 2;
const VERSION = 'test';
const JOB: Job = { session: 's', code: '', stdin: '', files: [], check: null, case: null };

let buffer: { 0: number } | undefined;
/** The body of the next job: what Python would do. */
let program: () => void;
let posted: FromWorker[];
let send: (message: ToWorker) => void;

function poll(between: () => void = () => {}): number {
  const result = buffer![0];
  between();
  buffer![0] = 0;
  return result;
}

beforeEach(async () => {
  vi.resetModules();
  buffer = undefined;
  posted = [];
  const pyodide = {
    version: VERSION,
    setInterruptBuffer: (b: { 0: number }) => (buffer = b),
    FS: { mkdirTree: () => {}, writeFile: () => {} },
    runPython: () => '3',
    pyimport: () => ({
      handle: () => {
        program();
        return JSON.stringify({ stdout: '', stderr: '', status: 'ok', results: [], session_new: false, truncated: false, segments: [] });
      },
    }),
  };
  const scope = {
    postMessage: (message: FromWorker) => posted.push(message),
    importScripts: () => {},
    loadPyodide: async () => pyodide,
    navigator: {},
    crossOriginIsolated: true,
    onmessage: null as ((event: { data: ToWorker }) => void) | null,
  };
  vi.stubGlobal('self', scope);
  vi.stubGlobal('PYODIDE_INDEX', '/');
  vi.stubGlobal('PYODIDE_VERSION', VERSION);
  await import('../src/worker');
  send = (data) => scope.onmessage!({ data });
});
afterEach(() => {
  vi.unstubAllGlobals();
});

async function boot(interrupt: Int32Array | null): Promise<void> {
  send({ type: 'boot', interrupt });
  await vi.waitFor(() => expect(posted.map((m) => m.type)).toEqual(['booted']));
}

it('a stop written between the read and the clear reaches the running job', async () => {
  const array = new Int32Array(new SharedArrayBuffer(4));
  await boot(array);
  const seen: number[] = [];
  program = () => seen.push(poll(() => Atomics.store(array, 0, SIGINT)), poll(), poll());
  send({ type: 'run', job: JOB });
  expect(seen).toEqual([0, SIGINT, 0]);
  expect(posted.at(-1)!.type).toBe('done');
});

it.each([
  { name: 'with no new stop, the next job sees none', stop: false, expected: [0, 0] },
  { name: 'a stop for the next job, written before it starts, is seen once', stop: true, expected: [SIGINT, 0] },
])('a signal one job read but did not clear stays there: $name', async ({ stop, expected }) => {
  const array = new Int32Array(new SharedArrayBuffer(4));
  await boot(array);
  program = () => {
    Atomics.store(array, 0, SIGINT);
    expect(buffer![0]).toBe(SIGINT);
  };
  send({ type: 'run', job: JOB });
  expect(posted.at(-1)!.type).toBe('done');
  // The page (main.ts, PyWorker.start) clears the array, then posts the job.
  Atomics.store(array, 0, 0);
  if (stop) Atomics.store(array, 0, SIGINT);
  const seen: number[] = [];
  program = () => seen.push(poll(), poll());
  send({ type: 'run', job: JOB });
  expect(seen).toEqual(expected);
});

it('a page without isolation has no buffer, and its jobs run', async () => {
  await boot(null);
  expect(buffer).toBeUndefined();
  program = () => {};
  send({ type: 'run', job: JOB });
  expect(posted.at(-1)!.type).toBe('done');
});
