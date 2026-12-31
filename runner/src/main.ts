/**
 * The runner page (design 012 D7, plan 104): the sandboxed iframe on the runner origin that owns
 * the Python workers.
 *
 * - **Boundary.** A message is accepted only if `event.origin` is the site origin,
 *   `event.source === window.parent`, and it validates as a request envelope; replies go to
 *   `window.parent` with the exact site origin as `targetOrigin`. Anything else is dropped.
 * - **Workers** (pool.ts). At most three Pyodide workers exist: the lesson worker, one prewarmed spare,
 *   and the worker running a check. Every check (and every fixture case: the site sends one run
 *   per case) takes the spare, which is retired after that run; the next spare starts booting the
 *   moment the current one is handed out (pipelined). Lesson sessions share the lesson worker;
 *   `reset` restarts it.
 * - **Packages (design 019 D1, D11; plan aio-005).** A request's `packages` choose a worker booted
 *   with them. A package item's Runs and `cases` checks share one kept worker, which the harness
 *   resets before each; a timeout or a Stop replaces it. A single `case` check still takes a fresh
 *   worker. While packages load, each request waiting for that worker gets `boot-progress`, and a
 *   worker that cannot boot is answered with `boot-failed`.
 * - **Interrupts.** This page allocates a SharedArrayBuffer per worker (`setInterruptBuffer`) and
 *   owns the budget timer. On expiry (or `interrupt`, the Stop button) it raises SIGINT in Python;
 *   if the worker has not answered 1 s later (the student caught KeyboardInterrupt), or the page
 *   is not cross-origin isolated, it terminates the worker and restarts. Every result reports
 *   `interrupts: "sab"` (the worker survived) or `"restart"`.
 * - **Envelope versions (plans 105, cases-001, aio-005, aio-006).** Requests of versions 2 to 5 are served,
 *   and each is answered in its own version (an older reply never carries a newer version's fields); a
 *   request of any other version gets `version-mismatch`, never silence. Why the old ones are still
 *   served: envelope.ts.
 * - **Program checks (plan aio-006).** A `cases` check with `program`: each input set is a case with
 *   the whole budget, its parts are passed on as they come, and the presence checks at the end have
 *   a budget of their own. A timeout or a Stop ends the check; the parts already sent stand.
 * - **Test cases (plan cases-001).** A `case` check is a check: it runs in a fresh worker
 *   (`runCheck`) with its case fields in the job, and answers its raw observation. A run that
 *   carries `case` with any other check (the Given panel's Run) keeps that check's semantics.
 * - **Offline (plan 105 Phase B).** `precache` is forwarded to this origin's service worker
 *   (pwa-page.ts); `prepare-activate` is the runner's step of the update handshake; `get-state`
 *   reports this origin's own confirmed record for a book and its workers' releases.
 */
import {
  ACCEPTED_VERSIONS,
  PACKAGE_NAMES,
  packageSet,
  parseReply,
  parseRequest,
  versioned,
  versionOf,
  type BootFailure,
  type PackageName,
  type Reply,
  type Request,
  type ResultReply,
  type RunRequest,
  type Unversioned,
} from './envelope';
import { Pool, type PoolWorker, type Queue } from './pool';
import { activate, persist, precache, requestCleanup, runnerState, startPwa } from './pwa-page';
import type { FromWorker, HarnessOut, Job, ToWorker } from './worker';

// Build-time constants (scripts/build.ts).
declare const ORIGIN_PAIRS: { site: string; runner: string }[];
declare const WORKER_URL: string;
/** Build-time (scripts/build.ts): true only in a PY4KIDS_TEST_HOOKS=1 build (plan 105 Phase E). */
declare const __PY4KIDS_TEST_HOOKS__: boolean;

/**
 * Test builds only (`window.__py4kidsRunnerTest`): `swallowPrepareActivate` makes this page ignore
 * its next n `prepare-activate` requests, so the site's real request times out in its own
 * RunnerClient (the update-path test's "runner step times out"). Absent from release builds.
 */
const runnerTest: { swallowPrepareActivate: number } | null =
  typeof __PY4KIDS_TEST_HOOKS__ !== 'undefined' && __PY4KIDS_TEST_HOOKS__
    ? ((globalThis as unknown as { __py4kidsRunnerTest: { swallowPrepareActivate: number } }).__py4kidsRunnerTest = { swallowPrepareActivate: 0 })
    : null;

/**
 * The one site origin this runner serves: the partner of this runner's own origin in
 * deploy/origins.json (a production build also lists the preview pair), else the primary pair's.
 */
const SITE_ORIGIN: string = (ORIGIN_PAIRS.find((p) => p.runner === location.origin) ?? ORIGIN_PAIRS[0]!).site;

export const GRACE_MS = 1000;
const SIGINT = 2;

interface BootInfo {
  python: string;
  pyodide: string;
  isolated: boolean;
  boot_ms: number;
}

/** A worker that could not start: its packages, or Python itself. */
class BootError extends Error {
  readonly reason: BootFailure;
  constructor(message: string, reason: BootFailure) {
    super(message);
    this.reason = reason;
  }
}
/** The worker was retired while it was still booting (for one with more packages). */
class RetiredError extends Error {}

class PyWorker implements PoolWorker {
  readonly worker: Worker;
  readonly interrupt: Int32Array | null;
  readonly packages: readonly PackageName[];
  readonly booted: Promise<BootInfo>;
  private rejectBoot: (error: Error) => void = () => {};
  private onDone: ((message: FromWorker) => void) | null = null;
  dead = false;
  /** Has it been given a job? */
  used = false;

  constructor(packages: PackageName[]) {
    this.packages = packages;
    this.worker = new Worker(WORKER_URL, { name: 'py4kids-python' });
    this.interrupt = self.crossOriginIsolated ? new Int32Array(new SharedArrayBuffer(4)) : null;
    this.booted = new Promise<BootInfo>((resolve, reject) => {
      this.rejectBoot = reject;
      this.worker.onmessage = (event: MessageEvent<FromWorker>) => {
        const message = event.data;
        if (message.type === 'booted') resolve(message);
        else if (message.type === 'boot-failed') reject(new BootError(message.error, message.reason));
        else if (message.type === 'boot-progress') bootProgress(this, message.loaded, message.total);
        else this.onDone?.(message);
      };
      this.worker.onerror = (event) => {
        event.preventDefault();
        reject(new BootError(event.message || 'worker error', 'python'));
        this.onDone?.({ type: 'crashed', error: event.message || 'worker error' });
      };
    });
    // A failed boot is reported to whoever awaits it; never an unhandled rejection.
    this.booted.catch(() => {});
    this.post({ type: 'boot', interrupt: this.interrupt, packages });
  }

  post(message: ToWorker): void {
    this.worker.postMessage(message);
  }

  /** Run one job; `onAnswer` gets the worker's answers (each `case`, then `done` or `crashed`). */
  start(job: Job, onAnswer: (message: FromWorker) => void): void {
    if (this.interrupt) Atomics.store(this.interrupt, 0, 0);
    this.onDone = onAnswer;
    this.used = true;
    this.post({ type: 'run', job });
  }

  terminate(): void {
    if (this.dead) return;
    this.dead = true;
    this.worker.terminate();
    this.rejectBoot(new RetiredError('retired'));
  }
}

// --- the pool ----------------------------------------------------------------------------------

/** The packages the site named in this page's URL (`?packages=numpy,pandas`): what to prewarm. */
function prewarmed(): PackageName[] {
  const names = (new URLSearchParams(location.search).get('packages') ?? '').split(',').filter(Boolean);
  return names.every((name) => (PACKAGE_NAMES as readonly string[]).includes(name)) ? packageSet(names) : [];
}

const pool = new Pool<PyWorker>((packages) => new PyWorker(packages), prewarmed());

/**
 * The requests with packages that are waiting for a worker: `worker`, the one it waits for, or
 * null while it is queued behind another request of its `queue`.
 */
interface Waiting {
  queue: object | null;
  worker: PyWorker | null;
  progress: (loaded: number, total: number) => void;
}
const waiting = new Map<string, Waiting>();

/** `w` has loaded more package bytes: tell every request that waits for it, queued ones included. */
function bootProgress(w: PyWorker, loaded: number, total: number): void {
  const entries = [...waiting.values()];
  const queues = new Set(entries.filter((e) => e.worker === w && e.queue).map((e) => e.queue));
  for (const e of entries) if (e.worker === w || (!e.worker && e.queue && queues.has(e.queue))) e.progress(loaded, total);
}

/**
 * A booted worker from `get`; throws a `BootError` when it cannot start. A worker with more
 * packages than `need` that could not load them all is replaced once by one with just `need`.
 */
async function booted(id: string, need: readonly PackageName[], get: () => PyWorker | Promise<PyWorker>, abandoned: () => boolean = () => false): Promise<PyWorker> {
  const entry = waiting.get(id);
  let retried = false;
  for (;;) {
    const w = await get();
    if (entry) entry.worker = w;
    try {
      await w.booted;
      return w;
    } catch (error) {
      if (abandoned()) throw error;
      if (error instanceof RetiredError) continue;
      pool.failed(w);
      if (retried || !(error instanceof BootError) || error.reason !== 'packages' || w.packages.length <= need.length) throw error;
      retried = true;
    } finally {
      if (entry) entry.worker = null;
    }
  }
}

/** One queue per worker kind: checks run one at a time, lesson runs one at a time. */
function queue(): Queue {
  let tail: Promise<unknown> = Promise.resolve();
  return <T>(task: () => Promise<T>): Promise<T> => {
    const next = tail.then(task, task);
    tail = next.catch(() => {});
    return next;
  };
}
const checkQueue = queue();
const lessonQueue = queue();

/** Stop functions of running jobs, and ids of queued jobs a Stop arrived for, by request id. */
const running = new Map<string, () => void>();
const cancelled = new Set<string>();
const queued = new Set<string>();

// --- running a job -----------------------------------------------------------------------------

function emptyOut(stderr: string): HarnessOut {
  return { stdout: '', stderr, status: 'interrupted', results: [], session_new: false, truncated: false, segments: [] };
}

/** A result without its version: `handle` adds the request's own `v`. */
type UnversionedResult = Omit<ResultReply, 'v'>;

function result(req: RunRequest, out: HarnessOut, fields: Pick<ResultReply, 'status' | 'interrupts' | 'timing'>): UnversionedResult {
  const reply: UnversionedResult = {
    type: 'result',
    id: req.id,
    session: req.session,
    stdout: out.stdout,
    stderr: out.stderr,
    results: out.results,
    session_new: out.session_new,
    truncated: out.truncated,
    segments: out.segments,
    ...fields,
  };
  // Version 3: a case's raw observation, an expression case's own output, redefined givens.
  if (out.observation !== undefined) reply.observation = out.observation;
  if (out.student_stdout !== undefined) reply.student_stdout = out.student_stdout;
  if (out.redefines !== undefined) reply.redefines = out.redefines;
  // Version 4: the run's plots.
  if (out.images?.length) reply.images = out.images;
  // Version 5: a program check's own answers.
  if (out.problems !== undefined) reply.problems = out.problems;
  if (out.presence !== undefined) reply.presence = out.presence;
  return reply;
}

type Send = (message: Unversioned) => void;
const needOf = (req: { packages?: PackageName[] }): PackageName[] => req.packages ?? [];
const isBatch = (req: RunRequest): boolean => req.check?.kind === 'cases';

/**
 * Run `req` on the worker `get` gives, within its budget; throws a `BootError` when none can
 * start. A worker that had to be terminated is dead afterwards: the caller replaces it.
 */
async function execute(get: () => PyWorker, req: RunRequest, send: Send, isolate = false): Promise<UnversionedResult> {
  const waitStart = performance.now();
  const need = needOf(req);
  let abandoned = false;
  const boot = booted(req.id, need, get, () => abandoned);
  let w: PyWorker | null;
  if (need.length === 0) {
    w = await boot;
  } else {
    // Loading packages can take a while, so Stop answers at once; the worker goes on booting.
    boot.catch(() => {});
    w = await Promise.race([boot, new Promise<null>((resolve) => running.set(req.id, () => resolve(null)))]).finally(() => running.delete(req.id));
    if (!w) {
      abandoned = true;
      return stopped(req);
    }
  }
  return runOn(w, req, send, performance.now() - waitStart, isolate);
}

function runOn(w: PyWorker, req: RunRequest, send: Send, boot_ms: number, isolate: boolean): Promise<UnversionedResult> {
  const job: Job = { session: req.session, code: req.code, stdin: req.stdin, files: req.files, check: req.check, case: req.case ?? null };
  for (const key of ['cases', 'program', 'packages', 'cwd', 'echo', 'figures'] as const) {
    if (req[key] !== undefined) Object.assign(job, { [key]: req[key] });
  }
  if (isolate) job.isolate = true;

  return new Promise<UnversionedResult>((resolve) => {
    const started = performance.now();
    let reason: 'timeout' | 'interrupted' | null = null;
    let budgetTimer: ReturnType<typeof setTimeout> | undefined;
    let graceTimer: ReturnType<typeof setTimeout> | undefined;
    let settled = false;
    /** A `cases` check: the cases that finished in time, and when the running one started. */
    let ran = 0;
    let caseStarted = started;

    const settle = (reply: UnversionedResult) => {
      if (settled) return;
      settled = true;
      clearTimeout(budgetTimer);
      clearTimeout(graceTimer);
      running.delete(req.id);
      if (isBatch(req)) reply.ran = ran;
      resolve(reply);
    };

    const kill = () => {
      const restartStart = performance.now();
      w.terminate();
      const status = reason ?? 'error';
      const note = status === 'timeout' ? 'time limit: Python was restarted\n' : status === 'interrupted' ? 'stopped: Python was restarted\n' : 'Python stopped unexpectedly and was restarted\n';
      const out = emptyOut(note);
      if (req.check?.kind === 'fixture') out.results = [{ name: 'case', pass: false, detail: status === 'timeout' ? 'time limit' : status === 'interrupted' ? 'stopped' : 'Python stopped unexpectedly' }];
      settle(
        result(req, out, {
          status,
          interrupts: 'restart',
          timing: { boot_ms, run_ms: restartStart - started, restart_ms: performance.now() - restartStart },
        }),
      );
    };

    const stop = (why: 'timeout' | 'interrupted') => {
      if (reason || settled) return;
      reason = why;
      if (w.interrupt) {
        Atomics.store(w.interrupt, 0, SIGINT);
        graceTimer = setTimeout(kill, GRACE_MS);
      } else {
        kill();
      }
    };

    running.set(req.id, () => stop('interrupted'));
    const startBudget = () => {
      clearTimeout(budgetTimer);
      budgetTimer = setTimeout(() => stop('timeout'), req.budget_ms);
    };
    startBudget();

    w.start(job, (message) => {
      if (message.type === 'crashed') {
        kill();
        return;
      }
      if (message.type === 'part') {
        if (!reason && !settled) send({ type: 'part-result', id: req.id, index: message.index, outcome: message.outcome });
        return;
      }
      if (message.type === 'case') {
        // The budget is each case's own. One that finished after the end of the batch is not run.
        if (reason || settled) return;
        const now = performance.now();
        const { status, results: _results, session_new: _new, images: _images, problems: _problems, presence: _presence, ...out } = message.out;
        send({ type: 'case-result', id: req.id, index: message.index, status: status === 'ok' ? 'ok' : 'error', run_ms: now - caseStarted, ...out });
        ran++;
        caseStarted = now;
        startBudget();
        return;
      }
      if (message.type !== 'done') return;
      const out = message.out;
      let status: ResultReply['status'] = out.status === 'interrupted' ? 'interrupted' : out.status;
      if (reason) {
        // The budget ran out or Stop was pressed: whatever Python did after the interrupt (a
        // swallowed KeyboardInterrupt that then finished) does not count.
        status = reason;
        if (req.check?.kind === 'fixture') out.results = [{ name: 'case', pass: false, detail: reason === 'timeout' ? 'time limit' : 'stopped' }];
        else out.results = [];
        // A case that ran past its budget observed nothing that counts.
        delete out.observation;
        delete out.images;
        delete out.presence;
        if (reason === 'timeout' && !/time limit/.test(out.stderr)) out.stderr += 'time limit\n';
      }
      settle(result(req, out, { status, interrupts: 'sab', timing: { boot_ms, run_ms: performance.now() - started, restart_ms: 0 } }));
    });
  });
}

async function runCheck(req: RunRequest, send: Send): Promise<UnversionedResult> {
  let w: PyWorker | null = null;
  try {
    return await execute(() => (w = pool.take(needOf(req))), req, send);
  } finally {
    // Retire the check's worker: one Python process per check, never reused.
    if (w) pool.retire(w);
  }
}

/** A package item's Run or `cases` check: the kept worker, replaced after a timeout, a Stop or a crash. */
async function runKept(req: RunRequest, send: Send): Promise<UnversionedResult> {
  const out = await execute(() => pool.keptFor(needOf(req)), req, send, true);
  const w = pool.kept;
  // (A Stop while the packages were still loading has not touched the worker.)
  if (w && (w.dead || ((out.status === 'timeout' || out.status === 'interrupted') && w.used))) pool.retire(w);
  return out;
}

async function runLesson(req: RunRequest, send: Send): Promise<UnversionedResult> {
  const out = await execute(() => pool.lessonFor(needOf(req)), req, send);
  if (pool.lesson?.dead) pool.retire(pool.lesson);
  return out;
}

function runnerFor(req: RunRequest): (req: RunRequest, send: Send) => Promise<UnversionedResult> {
  if (req.check === null) return runLesson;
  // A single `case` is one worker's work with packages too (design 019 D11 `isolate`).
  return needOf(req).length > 0 && req.check.kind !== 'case' ? runKept : runCheck;
}

function stopped(req: RunRequest): UnversionedResult {
  const reply = result(req, emptyOut('stopped\n'), { status: 'interrupted', interrupts: 'sab', timing: { boot_ms: 0, run_ms: 0, restart_ms: 0 } });
  if (isBatch(req)) reply.ran = 0;
  return reply;
}

// --- the boundary ------------------------------------------------------------------------------

function post(message: Reply): void {
  // Validated on the way out too: the site drops anything that does not validate.
  if (!parseReply(message)) {
    console.error('runner: refusing to send an invalid reply', message.type, message.id);
    return;
  }
  window.parent.postMessage(message, SITE_ORIGIN);
}

/** The answer to a request whose worker could not start. Before version 4 there is none for `ping` and `reset`. */
function bootFailure(req: Request, error: unknown): Unversioned | null {
  console.error('runner: Python failed to boot', error);
  const reason = error instanceof BootError ? error.reason : 'python';
  if (req.v >= 4) return { type: 'boot-failed', id: req.id, reason };
  if (req.type !== 'run') return null;
  return result(req, { ...emptyOut(`Python could not start: ${String(error)}\n`), status: 'error' }, {
    status: 'error',
    interrupts: 'restart',
    timing: { boot_ms: 0, run_ms: 0, restart_ms: 0 },
  });
}

async function handle(req: Request): Promise<void> {
  // Answer in the request's own envelope version (2, 3, 4 or 5; parseRequest accepts nothing else).
  const reply: Send = (message) => post(versioned(message, req.v));
  if (req.type !== 'run' && req.type !== 'reset' && req.type !== 'ping') return handleOther(req, reply);
  const queue = req.type === 'ping' ? null : req.type === 'reset' || req.check === null ? lessonQueue : checkQueue;
  if (needOf(req).length > 0) {
    waiting.set(req.id, { queue, worker: null, progress: (loaded, total) => reply({ type: 'boot-progress', id: req.id, loaded, total }) });
  }
  try {
    await handlePython(req, reply);
  } catch (error) {
    const answer = bootFailure(req, error);
    if (answer) reply(answer);
  } finally {
    waiting.delete(req.id);
  }
}

/** The requests that need a Python worker; a `BootError` is the caller's to answer. */
async function handlePython(req: Request, reply: Send): Promise<void> {
  switch (req.type) {
    case 'ping': {
      const need = needOf(req);
      // Every slot taken by a worker without `need`: it waits for the running check, then makes room.
      const w = await booted(req.id, need, () => pool.peekWhenFree(need, checkQueue));
      const info = await w.booted;
      reply({ type: 'ready', id: req.id, python: info.python, pyodide: info.pyodide, isolated: self.crossOriginIsolated && info.isolated, boot_ms: info.boot_ms });
      return;
    }
    case 'reset': {
      await lessonQueue(async () => {
        const need = packageSet([...needOf(req), ...(pool.lesson?.packages ?? [])]);
        if (pool.lesson) pool.retire(pool.lesson);
        const started = performance.now();
        await booted(req.id, need, () => pool.lessonFor(need));
        reply({ type: 'restarted', id: req.id, boot_ms: performance.now() - started });
      });
      return;
    }
    case 'run': {
      queued.add(req.id);
      // Every check of a package-free item (a `case` check included) takes a fresh worker;
      // `check: null` is a lesson run.
      const q = req.check === null ? lessonQueue : checkQueue;
      const out = await q(async () => {
        queued.delete(req.id);
        if (cancelled.delete(req.id)) return stopped(req);
        return runnerFor(req)(req, reply);
      });
      reply(out);
      pool.ensureSpare();
      return;
    }
  }
}

/** The requests Python has no part in. */
async function handleOther(req: Request, reply: Send): Promise<void> {
  switch (req.type) {
    case 'interrupt': {
      const stop = running.get(req.id);
      if (stop) stop();
      else if (queued.has(req.id)) cancelled.add(req.id);
      return;
    }
    case 'precache': {
      // Ask for persistent storage here too; the result is informational (the site's counts).
      const persisted = persist();
      let lastSent = 0;
      const done = await precache(
        { book: req.book, content_hash: req.content_hash, files: req.files, release_id: req.release_id, ...(req.packages ? { packages: req.packages } : {}) },
        (bytes, total) => {
          const now = performance.now();
          if (now - lastSent < 250) return;
          lastSent = now;
          reply({ type: 'precache-progress', id: req.id, bytes, total });
        },
      );
      reply({ type: 'precached', id: req.id, ok: done.ok, bytes: done.bytes, persisted: await persisted });
      if (done.ok) requestCleanup();
      return;
    }
    case 'prepare-activate': {
      if (runnerTest && runnerTest.swallowPrepareActivate > 0) {
        runnerTest.swallowPrepareActivate--;
        return;
      }
      // Step 2 of the update handshake; no answer when it cannot happen (the site's step times out).
      if (await activate(req.release_id)) reply({ type: 'runner-activated', id: req.id, release_id: req.release_id });
      return;
    }
    case 'get-state': {
      // This origin's own record and workers (plan 105 "Offline status"): read here, never assumed.
      reply({ type: 'state', id: req.id, ...(await runnerState(req.book)) });
      return;
    }
  }
}

window.addEventListener('message', (event: MessageEvent) => {
  if (window.parent === window) return;
  if (event.origin !== SITE_ORIGIN || event.source !== window.parent) return;
  const req = parseRequest(event.data);
  if (!req) {
    // A site page of a version this runner does not speak, newer or older: tell it at once.
    const v = versionOf(event.data);
    const id = (event.data as { id?: unknown } | null)?.id;
    if (v !== null && !(ACCEPTED_VERSIONS as readonly number[]).includes(v) && typeof id === 'string' && /^[A-Za-z0-9_-]{1,64}$/.test(id)) {
      post({ type: 'version-mismatch', id, supported: [...ACCEPTED_VERSIONS] });
    }
    return;
  }
  void handle(req);
});

// Test hook (Playwright reads it in the runner frame): how many Python workers exist, and their packages.
(globalThis as unknown as { py4kidsRunner: object }).py4kidsRunner = {
  workers: () => pool.alive,
  packages: () => ({ spare: pool.spare?.packages ?? null, lesson: pool.lesson?.packages ?? null, kept: pool.kept?.packages ?? null }),
  isolated: () => self.crossOriginIsolated,
};

// Prewarm: boot the first spare as soon as the page loads; check for an update (plan 105).
if (window.parent !== window) {
  pool.ensureSpare();
  void startPwa();
}
