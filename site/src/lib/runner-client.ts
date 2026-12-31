/**
 * The site's side of the runner boundary (design 012 D7, plan 104 Phase A). The site never runs
 * student code itself: it embeds the runner page (a separate origin) in a sandboxed iframe and
 * talks to it only through `postMessage` with schema-validated envelopes
 * (runner/schema/*.json; runner/src/envelope.ts is their hand-written twin).
 *
 * - Every message is posted with the exact runner origin as `targetOrigin`, never `*`: if the
 *   iframe has been navigated elsewhere the browser drops it, so code never reaches another page.
 * - A reply is accepted only if `event.origin` is the runner origin, `event.source` is the
 *   iframe's window, it validates as a reply envelope, and its `id` (and type, and for a result
 *   its session) matches a pending request. Anything else is dropped; a completed id is gone.
 * - Every request has a timeout; on expiry it rejects with `RunnerUnavailableError` (the UI shows
 *   the runner as unavailable and offers a reload).
 *
 * Phase B's check UIs build on `connectRunner` (or `RunnerClient` directly in tests).
 *
 * Envelope version (plans 105, cases-001, aio-005, aio-006): every request carries `v: 5`
 * (`ENVELOPE_VERSION`), and only version-5 replies are accepted. A `version-mismatch` reply comes from
 * an older runner: each origin's service worker is activated and completed by itself, so a device
 * that was cut off during an update can hold the new page beside the runner of an earlier release
 * (plan aio-005). The client then goes on in the highest version that both speak, with whatever that
 * can say: version 4 lacks only the test cases of a program (`program`); version 3 (a runner from
 * before aio-005) also packages, folders, echo and batches, and still runs every Python and ACSL
 * book; version 2 (a runner from before cases-001) also lacks test cases. The rest is refused with
 * `RunnerVersionError`, and the page says that the update has to be finished online. Version
 * 2 added `precache` (with progress), the update handshake's `prepareActivate`, and `state` (the
 * runner's own offline record); version 3 a run's test `case` and the result's raw `observation`;
 * version 4 (plan aio-005) the scientific packages:
 * - a request with `packages` may wait for a download, so its time limit is a stall limit: each
 *   `boot-progress` (sent when more bytes have arrived, then as each module is imported) starts it again;
 * - `boot-failed` rejects the request with `RunnerBootError`;
 * - a `cases` check is one request: each finished case is passed to `onCase`, and the terminal
 *   result settles it.
 * Version 5 (plan aio-006) adds a program item's check: a `cases` check with `program`, whose cases
 * are input sets. Each part is passed to `onPart` as it comes, before its set's `onCase`; the result
 * carries `presence`, or `problems` when nothing was run.
 */
import {
  ACCEPTED_VERSIONS,
  ENVELOPE_VERSION,
  packageSet,
  parseReply,
  parseRequest,
  type BootFailure,
  type CaseResultReply,
  type Check,
  type PackageName,
  type PartResultReply,
  type PrecacheProgressReply,
  type PrecachedReply,
  type RunnerActivatedReply,
  type StateReply,
  type Program,
  type ProgramCase,
  type ReadyReply,
  type Reply,
  type Request,
  type RestartedReply,
  type ResultReply,
  type RunCase,
  type RunFile,
  type Version,
} from '../../../runner/src/envelope';

export type { BootFailure, CaseResultReply, Check, Forbid, Observation, Outcome, PackageName, PartResultReply, PrecachedReply, PresenceKind, Program, ProgramCase, ProgramPart, ProgramProblem, ReadyReply, RestartedReply, ResultReply, RunCase, RunFile, RunImage, RunnerActivatedReply, StateReply } from '../../../runner/src/envelope';

/**
 * The runner origin (deploy/origins.json via astro.config.mjs; plan 105 Phase D): the partner of
 * this page's own origin among the build's pairs (a production build also lists the preview
 * pair), else the primary runner origin.
 */
export const RUNNER_ORIGIN: string =
  (import.meta.env.PY4KIDS_ORIGIN_PAIRS ?? []).find((p) => p.site === globalThis.location?.origin)?.runner ??
  import.meta.env.PY4KIDS_RUNNER_ORIGIN ??
  '';

/** The iframe's sandbox and permissions (plan 104 Global constraints). */
export const SANDBOX = 'allow-scripts allow-same-origin';
export const ALLOW = 'cross-origin-isolated';

/** The runner's grace period after an interrupt before it restarts the worker. */
export const GRACE_MS = 1000;
/** Default budget of a run that is not a fixture case (plan 104 "Budgets"). */
export const DEFAULT_BUDGET_MS = 5000;

export interface Timeouts {
  /** ping and reset (both may wait for Python to boot); with packages, since their last progress. */
  bootMs: number;
  /** Added to a run's budget and grace: queueing behind other runs, a fresh worker's boot. */
  runSlackMs: number;
}
export const DEFAULT_TIMEOUTS: Timeouts = { bootMs: 60_000, runSlackMs: 60_000 };

export class RunnerUnavailableError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'RunnerUnavailableError';
  }
}

/** The runner speaks an older envelope version than this page (plan 105): reload the page. */
export class RunnerVersionError extends RunnerUnavailableError {
  constructor(supported: number[]) {
    super(`the Python runner is of an earlier release (it speaks ${supported.join(', ')})`);
    this.name = 'RunnerVersionError';
  }
}

/** Python could not start (plan aio-005): its packages could not be loaded, or Python itself. */
export class RunnerBootError extends RunnerUnavailableError {
  readonly reason: BootFailure;
  constructor(reason: BootFailure) {
    super(
      reason === 'packages'
        ? "The Python packages for this book aren't on this device. Connect once, or download the book again."
        : 'Python could not start',
    );
    this.name = 'RunnerBootError';
    this.reason = reason;
  }
}

/** A request this client sends: the envelope minus the version, which the client adds. */
type Outgoing = Request extends infer R ? (R extends Request ? Omit<R, 'v'> : never) : never;

/** The window the client posts to (the iframe's `contentWindow`). */
export interface RunnerPort {
  postMessage(message: unknown, targetOrigin: string): void;
}

/** What a received message must carry (a `MessageEvent` has these). */
export interface Incoming {
  origin: string;
  source: unknown;
  data: unknown;
}

export interface RunnerClientOptions {
  runnerOrigin: string;
  /** The iframe's current window: replies must come from it (`event.source`). */
  frame: () => RunnerPort | null;
  /** Subscribe to the page's `message` events; returns the unsubscribe function. */
  listen: (handler: (event: Incoming) => void) => () => void;
  /** Resolves when the runner page has loaded (messages wait for it). */
  loaded?: Promise<void>;
  timeouts?: Partial<Timeouts>;
  newId?: () => string;
}

/** Version 4: what a request says about the scientific packages. */
export interface PackageOptions {
  /** The packages the code uses, in any order. */
  packages?: PackageName[];
  /** Package bytes loaded while the request waits for its worker. */
  onLoading?: (loaded: number, total: number) => void;
}

export interface RunOptions extends PackageOptions {
  session: string;
  code: string;
  stdin?: string;
  files?: RunFile[];
  check?: Check | null;
  budget_ms?: number;
  /** A test case (version 3): with `check: {kind: 'case'}` one case; with any other check, its prelude only. */
  case?: RunCase;
  /** Version 4, with `check: {kind: 'cases'}`: the cases, run in one worker; `budget_ms` is each one's. */
  cases?: RunCase[] | ProgramCase[];
  /** Version 5: `cases` are program cases; `code` is the editor's, without the Given code. */
  program?: Program;
  /** A program check: each part as soon as it is known, before its case. */
  onPart?: (reply: PartResultReply) => void;
  /** A `cases` check: each finished case, in order, before the result. */
  onCase?: (reply: CaseResultReply) => void;
  /** Version 4: the folder to run in; `files` are then at book-root-relative paths. */
  cwd?: string;
  /** Version 4: show a trailing expression, as a notebook does. */
  echo?: boolean;
  /** Version 4: `false` drops the run's figures (a silent prelude replay). */
  figures?: boolean;
}

interface Pending {
  type: Reply['type'];
  session?: string;
  resolve: (reply: Reply) => void;
  reject: (error: Error) => void;
  timer: ReturnType<typeof setTimeout>;
  /** Start the time limit again. */
  restart: () => void;
  on: Listeners;
  /** Post the request (again), in the version this client speaks now. */
  send: () => Promise<void>;
  /** The version it was last posted in. */
  v?: Version;
  /** A run: Stop was pressed. The runner may not have had the run yet, so Stop goes again after a new posting. */
  stopped?: boolean;
}

/** What a request takes besides its answer. */
interface Listeners {
  /** `precache` only: its progress replies. */
  onProgress?: (reply: PrecacheProgressReply) => void;
  /** A request with packages: `boot-progress`. */
  onLoading?: (loaded: number, total: number) => void;
  /** A `cases` check: how many it sent, and its finished cases. */
  cases?: number;
  onCase?: (reply: CaseResultReply) => void;
  onPart?: (reply: PartResultReply) => void;
}

/** Why `receive` dropped a message (for tests and debugging); `accepted` when it did not. */
export type Verdict = 'accepted' | 'wrong-origin' | 'wrong-source' | 'invalid' | 'unknown-id';

/** What to speak to an older runner: the highest version that both know, if any. */
const common = (supported: readonly number[]): Version | undefined => ACCEPTED_VERSIONS.filter((v) => v < ENVELOPE_VERSION && supported.includes(v)).at(-1);

export class RunnerClient {
  private readonly pending = new Map<string, Pending>();
  private readonly unlisten: () => void;
  private readonly timeouts: Timeouts;
  private readonly newId: () => string;
  private readonly options: RunnerClientOptions;
  private disposed = false;
  /** The version this client speaks: its own, or an earlier one to an older runner. */
  private version: Version = ENVELOPE_VERSION;

  constructor(options: RunnerClientOptions) {
    this.options = options;
    if (!options.runnerOrigin || new URL(options.runnerOrigin).origin !== options.runnerOrigin) {
      throw new Error(`not a runner origin: ${options.runnerOrigin}`);
    }
    this.timeouts = { ...DEFAULT_TIMEOUTS, ...options.timeouts };
    this.newId = options.newId ?? (() => crypto.randomUUID());
    this.unlisten = options.listen((event) => {
      this.receive(event);
    });
  }

  /** Handle one incoming message: resolve its pending request, or drop it. */
  receive(event: Incoming): Verdict {
    if (event.origin !== this.options.runnerOrigin) return 'wrong-origin';
    const frame = this.options.frame();
    if (!frame || event.source !== frame) return 'wrong-source';
    const reply = parseReply(event.data);
    if (!reply) return 'invalid';
    // Only the version this client speaks, or the version-independent mismatch reply.
    if (reply.type !== 'version-mismatch' && reply.v !== this.version) return 'invalid';
    const pending = this.pending.get(reply.id);
    if (!pending) return 'unknown-id';
    if (reply.type === 'version-mismatch') {
      const version = common(reply.supported);
      if (version !== undefined && pending.v === version) {
        // The request has been sent again already: this one refuses its Stop, which went after it.
        return 'accepted';
      }
      if (version !== undefined) {
        // Again, as that runner knows it (`post` refuses what it does not).
        this.version = version;
        pending.v = version;
        pending.restart();
        void pending.send().then(() => {
          if (pending.stopped) this.interrupt(reply.id);
        });
        return 'accepted';
      }
      this.pending.delete(reply.id);
      clearTimeout(pending.timer);
      pending.reject(new RunnerVersionError(reply.supported));
      return 'accepted';
    }
    if (reply.type === 'precache-progress') {
      if (pending.type !== 'precached') return 'unknown-id';
      pending.restart();
      pending.on.onProgress?.(reply);
      return 'accepted';
    }
    if (reply.type === 'boot-progress') {
      if (!pending.on.onLoading) return 'unknown-id';
      pending.restart();
      pending.on.onLoading(reply.loaded, reply.total);
      return 'accepted';
    }
    if (reply.type === 'case-result') {
      if (reply.index >= (pending.on.cases ?? 0)) return 'unknown-id';
      pending.on.onCase?.(reply);
      return 'accepted';
    }
    if (reply.type === 'part-result') {
      if (!pending.on.onPart || reply.index >= (pending.on.cases ?? 0)) return 'unknown-id';
      pending.on.onPart(reply);
      return 'accepted';
    }
    if (reply.type === 'boot-failed') {
      if (pending.type !== 'ready' && pending.type !== 'restarted' && pending.type !== 'result') return 'unknown-id';
      this.pending.delete(reply.id);
      clearTimeout(pending.timer);
      pending.reject(new RunnerBootError(reply.reason));
      return 'accepted';
    }
    if (pending.type !== reply.type) return 'unknown-id';
    if (reply.type === 'result' && reply.session !== pending.session) return 'unknown-id';
    this.pending.delete(reply.id);
    clearTimeout(pending.timer);
    pending.resolve(reply);
    return 'accepted';
  }

  private async post(outgoing: Outgoing): Promise<void> {
    if (!parseRequest({ v: ENVELOPE_VERSION, ...outgoing })) throw new TypeError(`invalid runner request (${outgoing.type})`);
    await this.options.loaded;
    const request = { v: this.version, ...outgoing } as Request;
    if (!parseRequest(request)) throw new RunnerVersionError([this.version]);
    const pending = this.pending.get(request.id);
    if (pending && request.type !== 'interrupt') pending.v = this.version;
    const frame = this.options.frame();
    if (!frame) throw new RunnerUnavailableError('the runner frame is gone');
    frame.postMessage(request, this.options.runnerOrigin);
  }

  private request<T extends Reply>(
    request: Outgoing,
    type: T['type'],
    timeoutMs: number,
    session?: string,
    on: Listeners = {},
  ): Promise<T> {
    if (this.disposed) return Promise.reject(new RunnerUnavailableError('the runner client is closed'));
    if (this.pending.has(request.id)) return Promise.reject(new Error(`duplicate request id ${request.id}`));
    return new Promise<T>((resolve, reject) => {
      const start = () =>
        setTimeout(() => {
          this.pending.delete(request.id);
          reject(new RunnerUnavailableError(`the runner did not answer (${request.type})`));
        }, timeoutMs);
      const pending: Pending = {
        type,
        session,
        resolve: resolve as (r: Reply) => void,
        reject,
        timer: start(),
        restart: () => {
          clearTimeout(pending.timer);
          pending.timer = start();
        },
        on,
        send: () =>
          this.post(request).catch((error: unknown) => {
            clearTimeout(pending.timer);
            this.pending.delete(request.id);
            reject(error instanceof Error ? error : new Error(String(error)));
          }),
      };
      this.pending.set(request.id, pending);
      void pending.send();
    });
  }

  /** Is a request with this id still waiting? */
  isPending(id: string): boolean {
    return this.pending.has(id);
  }

  /** Is Python booted? Resolves with its versions and boot time. */
  ping(options: PackageOptions = {}): Promise<ReadyReply> {
    return this.request<ReadyReply>({ type: 'ping', id: this.newId(), ...packagesOf(options) }, 'ready', this.timeouts.bootMs, undefined, loadingOf(options));
  }

  /**
   * Run code. `id` names the run (for `interrupt`); `result` resolves with the runner's result.
   * A `check` runs in a fresh Python worker (with packages: in the kept one, reset first);
   * `check: null` runs in the lesson session.
   */
  run(options: RunOptions): { id: string; result: Promise<ResultReply> } {
    const id = this.newId();
    const budget = options.budget_ms ?? DEFAULT_BUDGET_MS;
    const request: Outgoing = {
      type: 'run',
      id,
      session: options.session,
      code: options.code,
      stdin: options.stdin ?? '',
      files: options.files ?? [],
      check: options.check ?? null,
      budget_ms: budget,
      ...packagesOf(options),
    };
    for (const key of ['case', 'cases', 'program', 'cwd', 'echo', 'figures'] as const) {
      if (options[key] !== undefined) Object.assign(request, { [key]: options[key] });
    }
    // Each case of a `cases` check has the whole budget, and so do a program's presence checks.
    const budgets = (options.cases?.length ?? 1) + (options.program ? 1 : 0);
    const timeout = budget * budgets + GRACE_MS + this.timeouts.runSlackMs;
    const on: Listeners = {
      ...loadingOf(options),
      cases: options.cases?.length,
      onCase: options.onCase,
      ...(options.program ? { onPart: options.onPart ?? (() => {}) } : {}),
    };
    return { id, result: this.request<ResultReply>(request, 'result', timeout, options.session, on) };
  }

  /** The Stop button: the run's own result answers (status `interrupted`). */
  interrupt(runId: string): void {
    const pending = this.pending.get(runId);
    if (!pending) return;
    pending.stopped = true;
    void this.post({ type: 'interrupt', id: runId }).catch(() => {});
  }

  /** Clear a lesson session (the runner restarts the lesson worker). */
  reset(session: string, options: PackageOptions = {}): Promise<RestartedReply> {
    const request: Outgoing = { type: 'reset', id: this.newId(), session, ...packagesOf(options) };
    return this.request<RestartedReply>(request, 'restarted', this.timeouts.bootMs, undefined, loadingOf(options));
  }

  /**
   * Ask the runner to cache its shell, Pyodide and this book's runner files, and confirm the book
   * for `release_id` (plan 105), with its scientific packages if it has any. `timeoutMs` counts from the
   * last progress. `ok: false` when the runner refuses (another release) or fails.
   */
  precache(
    options: { book: string; content_hash: string; files?: string[]; release_id: string; packages?: PackageName[] },
    onProgress?: (bytes: number, total: number) => void,
    timeoutMs = 600_000,
  ): Promise<PrecachedReply> {
    const request: Outgoing = {
      type: 'precache',
      id: this.newId(),
      book: options.book,
      content_hash: options.content_hash,
      files: options.files ?? [],
      release_id: options.release_id,
      ...packagesOf(options),
    };
    return this.request<PrecachedReply>(request, 'precached', timeoutMs, undefined, { onProgress: (p) => onProgress?.(p.bytes, p.total) });
  }

  /** The update handshake's step 1 (plan 105): resolves once the runner's worker for `release_id` controls it. */
  prepareActivate(releaseId: string, timeoutMs: number): Promise<RunnerActivatedReply> {
    return this.request<RunnerActivatedReply>({ type: 'prepare-activate', id: this.newId(), release_id: releaseId }, 'runner-activated', timeoutMs);
  }

  /**
   * The runner's offline state (plan 105): its own confirmed record for `book` (null: none asked
   * about) and its service workers' releases, read on the runner origin itself.
   */
  state(book: string | null, timeoutMs: number): Promise<StateReply> {
    return this.request<StateReply>({ type: 'get-state', id: this.newId(), book }, 'state', timeoutMs);
  }

  /** Stop listening and reject everything still pending. */
  dispose(): void {
    this.disposed = true;
    this.unlisten();
    for (const [id, pending] of this.pending) {
      clearTimeout(pending.timer);
      pending.reject(new RunnerUnavailableError('the runner client is closed'));
      this.pending.delete(id);
    }
  }
}

const packagesOf = (options: PackageOptions): { packages?: PackageName[] } => (options.packages ? { packages: packageSet(options.packages) } : {});
/** Only a request that names packages is told of their loading (and has a stall limit). */
const loadingOf = (options: PackageOptions): Listeners => (options.packages?.length ? { onLoading: options.onLoading ?? (() => {}) } : {});

/**
 * The runner iframe: sandboxed, cross-origin-isolated-capable, hidden (it has no UI).
 * `packages`: the page's scientific packages, named in its URL so that it prewarms the right worker.
 */
export function createRunnerFrame(parent: HTMLElement, runnerOrigin: string = RUNNER_ORIGIN, packages: PackageName[] = []): HTMLIFrameElement {
  const iframe = parent.ownerDocument.createElement('iframe');
  // sandbox and allow must be set before src: they apply at navigation.
  iframe.setAttribute('sandbox', SANDBOX);
  iframe.setAttribute('allow', ALLOW);
  iframe.title = 'Python runner';
  iframe.hidden = true;
  iframe.tabIndex = -1;
  iframe.setAttribute('aria-hidden', 'true');
  iframe.src = `${runnerOrigin}/${packages.length > 0 ? `?packages=${packageSet(packages).join(',')}` : ''}`;
  parent.append(iframe);
  return iframe;
}

/** Create the runner iframe in `parent` and a client bound to it. */
export function connectRunner(
  parent: HTMLElement,
  runnerOrigin: string = RUNNER_ORIGIN,
  timeouts?: Partial<Timeouts>,
  packages: PackageName[] = [],
): { iframe: HTMLIFrameElement; client: RunnerClient } {
  const win = parent.ownerDocument.defaultView;
  if (!win) throw new Error('connectRunner: the parent is not in a window');
  const iframe = createRunnerFrame(parent, runnerOrigin, packages);
  const loaded = new Promise<void>((resolve) => iframe.addEventListener('load', () => resolve(), { once: true }));
  const client = new RunnerClient({
    runnerOrigin,
    frame: () => iframe.contentWindow,
    listen: (handler) => {
      const listener = (event: MessageEvent) => handler(event);
      win.addEventListener('message', listener);
      return () => win.removeEventListener('message', listener);
    },
    loaded,
    timeouts,
  });
  return { iframe, client };
}
