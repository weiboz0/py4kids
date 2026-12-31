/**
 * The worker's own wiring for packages and streamed cases (src/worker.ts, plan aio-005 Phase B):
 * the real module in a stand-in worker scope, with a stand-in Pyodide. The real packages are in
 * harness-packages.test.ts and site/e2e/packages.spec.ts.
 */
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import type { PackageName } from '../src/envelope';
import type { FromWorker, Job, ToWorker } from '../src/worker';

const JOB: Job = { session: 's', code: '', stdin: '', files: [], check: null, case: null };
const OUT = { stdout: '', stderr: '', status: 'ok', results: [], session_new: false, truncated: false, segments: [] };
const TABLE = {
  lock: '/p/lock-1.json',
  modules: { numpy: ['numpy'] },
  closure: { numpy: ['numpy'] },
  files: { numpy: { name: 'numpy', url: '/p/numpy.whl', bytes: 5 } },
};

let scope: Record<string, unknown> & { onmessage: ((event: { data: ToWorker }) => void) | null };
let posted: FromWorker[];
let calls: string[];
let written: string[];
let loadOptions: Record<string, unknown> | null;
let loads: () => Promise<void>;
let prepare: () => void;
let runCases: (done: (outcome: string) => void) => void;

beforeEach(async () => {
  vi.resetModules();
  posted = [];
  calls = [];
  written = [];
  loadOptions = null;
  prepare = () => {};
  const loadedPackages: Record<string, string> = {};
  loads = async () => {
    await (await (scope.fetch as typeof fetch)('/p/numpy.whl')).arrayBuffer();
    loadedPackages.numpy = 'default channel';
  };
  const pyodide = {
    version: 'test',
    loadedPackages,
    loadPackage: async () => (calls.push('load'), await loads()),
    setInterruptBuffer: () => {},
    FS: { mkdirTree: () => {}, writeFile: (path: string) => void written.push(path) },
    runPython: () => '3',
    pyimport: () => ({
      handle: () => (calls.push('handle'), JSON.stringify(OUT)),
      handle_cases: (_request: string, done: (outcome: string) => void) => (calls.push('handle_cases'), runCases(done), JSON.stringify(OUT)),
      prepare: (modules: string, imported: () => void) => {
        // Imports come before the seal.
        calls.push(`prepare ${modules} ${'fetch' in scope ? 'open' : 'sealed'}`);
        prepare();
        for (const _ of JSON.parse(modules) as string[]) imported();
      },
    }),
  };
  scope = {
    postMessage: (message: FromWorker) => posted.push(message),
    importScripts: () => {},
    fetch: async () => new Response('wheel'),
    loadPyodide: async (options: Record<string, unknown>) => ((loadOptions = options), pyodide),
    navigator: {},
    crossOriginIsolated: true,
    onmessage: null,
  };
  vi.stubGlobal('self', scope);
  vi.stubGlobal('PYODIDE_INDEX', '/core/');
  vi.stubGlobal('PYODIDE_VERSION', 'test');
  vi.stubGlobal('PACKAGES', TABLE);
  await import('../src/worker');
});
afterEach(() => {
  vi.unstubAllGlobals();
});

const send = (data: ToWorker) => scope.onmessage!({ data });
async function boot(packages: PackageName[]): Promise<FromWorker> {
  posted = [];
  send({ type: 'boot', interrupt: null, packages });
  await vi.waitFor(() => expect(['booted', 'boot-failed']).toContain(posted.at(-1)?.type));
  return posted.at(-1)!;
}

it("boots an empty set as before: the core's own lockfile, nothing loaded or prepared", async () => {
  expect(await boot([])).toMatchObject({ type: 'booted' });
  expect(loadOptions).not.toHaveProperty('lockFileURL');
  send({ type: 'run', job: JOB });
  expect(calls).toEqual(['handle']);
});

it('loads the packages and imports their modules before the seal, reporting progress', async () => {
  expect(await boot(['numpy'])).toMatchObject({ type: 'booted' });
  expect(loadOptions).toMatchObject({ indexURL: '/core/', lockFileURL: '/p/lock-1.json' });
  expect(calls).toEqual(['load', 'prepare ["numpy"] open']);
  expect(posted.map((m) => m.type)).toEqual(['boot-progress', 'boot-progress', 'booted']);
  // The bytes, then one for each imported module, so that a slow import is not taken for a stall.
  for (const at of [0, 1]) expect(posted[at]).toEqual({ type: 'boot-progress', loaded: 5, total: 5 });
  for (const name of ['fetch', 'postMessage']) expect(name in scope, name).toBe(false);
});

it('says whether the packages or Python could not start', async () => {
  vi.stubGlobal('fetch', async () => new Response('{}'));
  prepare = () => {
    throw new Error('ImportError');
  };
  expect(await boot(['numpy'])).toMatchObject({ type: 'boot-failed', reason: 'packages' });
  prepare = () => {};
  scope.loadPyodide = async () => Promise.reject(new Error('no core'));
  expect(await boot(['numpy'])).toMatchObject({ type: 'boot-failed', reason: 'python' });
  vi.stubGlobal('fetch', async () => new Response('', { status: 404 }));
  expect(await boot(['numpy'])).toMatchObject({ type: 'boot-failed', reason: 'packages' });
});

it('posts each finished case as it finishes, after the seal, then the end', async () => {
  await boot([]);
  const seen: number[] = [];
  runCases = (done) => {
    for (const index of [0, 1]) {
      done(JSON.stringify({ index, out: { ...OUT, stdout: `${index}\n` } }));
      seen.push(posted.filter((m) => m.type === 'case').length);
    }
  };
  send({ type: 'run', job: { ...JOB, check: { kind: 'cases' }, cases: [{ n: 1 }, { n: 2 }] } });
  expect(seen).toEqual([1, 2]);
  expect(posted.slice(1)).toMatchObject([{ type: 'case', index: 0, out: { stdout: '0\n' } }, { type: 'case', index: 1 }, { type: 'done' }]);
  // A program check's parts go out one by one, before their set.
  runCases = (done) => {
    done(JSON.stringify({ index: 0, outcome: { index: 4, status: 'value', text: '1', detail: '' } }));
    done(JSON.stringify({ index: 0, out: OUT }));
  };
  const at = posted.length;
  send({ type: 'run', job: { ...JOB, check: { kind: 'cases' }, cases: [{ set: 1, parts: [{ index: 4, observe: 'x' }] }], program: { given: '' } } });
  expect(posted.slice(at)).toMatchObject([{ type: 'part', index: 0, outcome: { index: 4 } }, { type: 'case', index: 0 }, { type: 'done' }]);
  runCases = () => {
    throw new Error('PythonError: KeyboardInterrupt');
  };
  send({ type: 'run', job: { ...JOB, check: { kind: 'cases' }, cases: [{ n: 1 }] } });
  expect(posted.at(-1)).toMatchObject({ type: 'done', out: { status: 'interrupted' } });
});

it('writes every Python file that the harness needs', async () => {
  const { pythonFiles } = await import('../scripts/python-files');
  expect(written.length).toBe(0);
  await boot([]);
  expect(written.map((path) => path.split('/').at(-1)).sort()).toEqual(pythonFiles().map(([name]) => name).sort());
});
