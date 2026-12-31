/**
 * The runner's Web Worker (plan 104 "Architecture"): boots the self-hosted Pyodide, loads the
 * Python harness (runner/py/harness.py, with the fake_turtle port and the test-case module
 * case_norm.py, plan cases-001) and executes `run` jobs.
 *
 * It only ever talks to the runner page that created it (same origin, a dedicated worker); the
 * page owns the budget timer and the SharedArrayBuffer interrupt (it hands the buffer over at
 * boot) and terminates this worker when an interrupt is swallowed. One worker is one Python
 * process: the page gives each check (and each fixture case) a fresh worker, and lesson sessions
 * share one.
 *
 * A worker booted with a package set (design 019 D1, plan aio-005) loads those packages and imports
 * their modules before it is sealed (packages.ts), so nothing is fetched after the seal and a
 * student's `import` costs nothing. An empty set takes none of that path.
 *
 * Built as a classic worker (IIFE) so `importScripts` can load Pyodide's `pyodide.js`.
 */
/// <reference lib="webworker" />
import type { loadPyodide as LoadPyodide, PyodideInterface } from 'pyodide';
import type { BootFailure, Outcome, PackageName, Program, ProgramCase, ProgramProblem, RunImage } from './envelope';
import { loadPackages, lockReachable, PackageError, type PackageTable } from './packages';
import PROCESS_STATE from '../py/process_state.py';
import HARNESS from '../py/harness.py';
import FAKE_TURTLE from '../py/fake_turtle.py';
import CASE_NORM from '../py/case_norm.py';
import PROGRAM_RUNS from '../py/program_runs.py';
import WIDE_INTS from '../py/wide_ints.py';
import CASE_PROGRAM from '../../tools/aio/case_program.py';
import type { Check, Observation, RunCase, RunFile } from './envelope';
import { signalBuffer, type SignalBuffer } from './interrupt';

// Build-time constants (scripts/build.ts).
declare const PYODIDE_INDEX: string;
declare const PYODIDE_VERSION: string;
declare const PACKAGES: PackageTable;

declare const self: DedicatedWorkerGlobalScope & { loadPyodide: typeof LoadPyodide };

/** The page -> worker messages. */
export type ToWorker =
  | { type: 'boot'; interrupt: Int32Array | null; packages?: PackageName[] }
  | { type: 'run'; job: Job };

export interface Job {
  session: string;
  code: string;
  stdin: string;
  files: RunFile[];
  check: Check | null;
  /** Version 3: the run's test case (its prelude and observation), or null. */
  case: RunCase | null;
  /** Version 4 (each present only when the request has it). */
  cases?: RunCase[] | ProgramCase[];
  /** Version 5: `cases` are program cases. */
  program?: Program;
  packages?: PackageName[];
  cwd?: string;
  echo?: boolean;
  figures?: boolean;
  /** The kept worker's job: undo what the jobs before it left behind first. */
  isolate?: true;
}

/** The worker -> page messages. */
export type FromWorker =
  | { type: 'booted'; python: string; pyodide: string; isolated: boolean; boot_ms: number }
  | { type: 'boot-failed'; error: string; reason: BootFailure }
  /** Package bytes loaded so far: sent when they have grown, at most every half second, then as each module is imported. */
  | { type: 'boot-progress'; loaded: number; total: number }
  /** One finished case of a `cases` check; `done` follows the last one. */
  | { type: 'case'; index: number; out: HarnessOut }
  /** One part of a program case, as soon as it is known; the case's `case` follows. */
  | { type: 'part'; index: number; outcome: Outcome }
  | { type: 'done'; out: HarnessOut }
  | { type: 'crashed'; error: string };

/** What harness.handle returns. */
export interface HarnessOut {
  stdout: string;
  stderr: string;
  status: 'ok' | 'error' | 'interrupted';
  results: { name: string; pass: boolean; detail: string }[];
  session_new: boolean;
  truncated: boolean;
  segments: { x1: number; y1: number; x2: number; y2: number; color: string; width: number }[];
  /** A `case` check: the raw observation (absent when the program did not finish cleanly). */
  observation?: Observation;
  /** An expression case: the student's own top-level output. */
  student_stdout?: string;
  /** A case with `given_names`: the givens the student's code sets before reading them. */
  redefines?: string[];
  images?: RunImage[];
  /** A program case: its parts. */
  outcomes?: Outcome[];
  /** A program check: why it did not start, or its presence checks. */
  problems?: ProgramProblem[];
  presence?: Outcome[];
}

const LIB = '/home/pyodide/py4kids-runner';
let handle: ((request: string) => string) | null = null;
/** The stop signal's buffer; null on a page that is not isolated. */
let signals: SignalBuffer | null = null;

// Captured before any student code runs: `seal` removes `postMessage` from the global scope.
const postToPage = self.postMessage.bind(self);

function post(message: FromWorker): void {
  postToPage(message);
}

/** Every global that can make a request, start a script or reach another context. */
const SEALED = [
  'fetch', 'fetchLater', 'XMLHttpRequest', 'importScripts', 'EventSource', 'WebSocket', 'WebSocketStream',
  'WebTransport', 'Worker', 'SharedWorker', 'BroadcastChannel', 'caches', 'indexedDB', 'postMessage',
];
// storage (OPFS) and locks: persistent or shared runner-origin state between "fresh" check workers.
const SEALED_NAVIGATOR = ['serviceWorker', 'sendBeacon', 'storage', 'locks'];

/** Delete `names` from `target` and every object on its prototype chain; true when none is left. */
function strip(target: object, names: string[]): boolean {
  for (let o: object | null = target; o; o = Object.getPrototypeOf(o)) {
    for (const name of names) {
      if (Object.prototype.hasOwnProperty.call(o, name)) Reflect.deleteProperty(o, name);
    }
  }
  return names.every((name) => !(name in target));
}

/**
 * [sol] plan 104 content review: student Python reaches this scope through Pyodide's `js`
 * module, so once Pyodide and the harness have loaded (nothing more is fetched: the page sends
 * code, stdin and files inside each job) every way to make a request, load a script or post a
 * message is deleted from the global scope, its prototypes and the navigator. `eval` is already
 * blocked by the runner's CSP (no 'unsafe-eval'), so a deleted constructor cannot be rebuilt.
 * Failing closed: a browser where a name cannot be removed does not boot.
 */
function seal(): void {
  if (!strip(self, SEALED) || !strip(self.navigator, SEALED_NAVIGATOR)) {
    throw new Error('the runner could not remove network access from Python');
  }
}

async function boot(interrupt: Int32Array | null, packages: PackageName[]): Promise<void> {
  const started = performance.now();
  try {
    self.importScripts(`${PYODIDE_INDEX}pyodide.js`);
    const pyodide: PyodideInterface = await self.loadPyodide({
      indexURL: PYODIDE_INDEX,
      // Our own packages' lockfile; without packages, the core's own (the default).
      ...(packages.length > 0 ? { lockFileURL: PACKAGES.lock } : {}),
      // The harness captures the student's streams; anything Pyodide itself prints is dropped.
      stdout: () => {},
      stderr: () => {},
    });
    if (pyodide.version !== PYODIDE_VERSION) throw new Error(`Pyodide ${pyodide.version}, expected ${PYODIDE_VERSION}`);
    if (interrupt) {
      signals = signalBuffer(interrupt);
      // Typed as a TypedArray; Pyodide uses only `[0]` and whether there is one (interrupt.ts).
      pyodide.setInterruptBuffer(signals.buffer as unknown as Int32Array);
    }
    pyodide.FS.mkdirTree(LIB);
    pyodide.FS.writeFile(`${LIB}/harness.py`, HARNESS);
    pyodide.FS.writeFile(`${LIB}/fake_turtle.py`, FAKE_TURTLE);
    // The test-case module (plan cases-001): harness.py imports it at module level, before LIB
    // leaves sys.path.
    pyodide.FS.writeFile(`${LIB}/case_norm.py`, CASE_NORM);
    pyodide.FS.writeFile(`${LIB}/process_state.py`, PROCESS_STATE);
    // Program checks (plan aio-006), the graded half shared with the exporter; imported when first
    // used, so a Python book's worker pays nothing for them.
    pyodide.FS.writeFile(`${LIB}/program_runs.py`, PROGRAM_RUNS);
    pyodide.FS.writeFile(`${LIB}/case_program.py`, CASE_PROGRAM);
    // 64-bit counts and positions for NumPy; `prepare` loads it, only in a worker with packages.
    pyodide.FS.writeFile(`${LIB}/wide_ints.py`, WIDE_INTS);
    // Import the harness, then take its directory off sys.path (a student's own module named
    // `harness` must not be shadowed by it).
    const python = pyodide.runPython(
      `import sys\nsys.path.insert(0, ${JSON.stringify(LIB)})\nimport harness\nsys.path.remove(${JSON.stringify(LIB)})\nsys.version`,
    ) as string;
    const harness = pyodide.pyimport('harness');
    const fn = harness.handle as (request: string) => string;
    handle = (request) => fn(request);
    handleCases = harness.handle_cases as typeof handleCases;
    if (packages.length > 0) {
      let total = 0;
      await loadPackages(pyodide, PACKAGES, packages, self, (loaded, all) => post({ type: 'boot-progress', loaded, total: (total = all) }));
      try {
        // Importing them takes a while too: each module imported says that the worker is alive.
        harness.prepare(JSON.stringify(packages.flatMap((name) => PACKAGES.modules[name])), () => post({ type: 'boot-progress', loaded: total, total }));
      } catch (error) {
        throw new PackageError(String(error));
      }
    }
    seal();
    post({
      type: 'booted',
      python,
      pyodide: pyodide.version,
      isolated: self.crossOriginIsolated,
      boot_ms: performance.now() - started,
    });
  } catch (error) {
    // loadPyodide itself reads our lockfile: when that is what is missing, the packages are.
    const packagesMissing = error instanceof PackageError || (packages.length > 0 && !(await lockReachable(PACKAGES)));
    post({ type: 'boot-failed', error: String(error), reason: packagesMissing ? 'packages' : 'python' });
  }
}

/** `handle` for a `cases` check: `done` gets each finished case. */
let handleCases: ((request: string, done: (outcome: string) => void) => string) | null = null;

/** Posts one finished case of a `cases` check, or one part of a program case (through `postToPage`,
 * captured before the seal). */
function caseDone(outcome: string): void {
  const done = JSON.parse(outcome) as { index: number; out: HarnessOut } | { index: number; outcome: Outcome };
  post('outcome' in done ? { type: 'part', ...done } : { type: 'case', ...done });
}

function run(job: Job): void {
  if (!handle) {
    post({ type: 'crashed', error: 'Python is not booted' });
    return;
  }
  // A signal the last job read but never acted on must not stop this one.
  signals?.reset();
  try {
    post({ type: 'done', out: JSON.parse(job.cases ? handleCases!(JSON.stringify(job), caseDone) : handle(JSON.stringify(job))) as HarnessOut });
  } catch (error) {
    // A KeyboardInterrupt that escaped the harness, or an internal error.
    const text = String(error);
    if (/KeyboardInterrupt/.test(text)) {
      post({
        type: 'done',
        out: { stdout: '', stderr: 'KeyboardInterrupt\n', status: 'interrupted', results: [], session_new: false, truncated: false, segments: [] },
      });
    } else {
      post({ type: 'crashed', error: text.slice(0, 2000) });
    }
  }
}

self.onmessage = (event: MessageEvent<ToWorker>) => {
  const message = event.data;
  if (message?.type === 'boot') void boot(message.interrupt, message.packages ?? []);
  else if (message?.type === 'run') run(message.job);
};
