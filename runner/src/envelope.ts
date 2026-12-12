/**
 * The runner's message envelopes (design 012 D7, plan 104 "Message boundary"), shared by the
 * runner page and the site's client (site/src/lib/runner-client.ts).
 *
 * The browser cannot run Ajv (it compiles validators with `new Function`, which both CSPs forbid),
 * so `parseRequest` and `parseReply` are hand-written twins of `runner/schema/request.schema.json`
 * and `runner/schema/reply.schema.json`; `runner/test/envelope.test.ts` proves they agree with Ajv
 * on valid and mutated envelopes. Anything that does not validate is dropped by the caller.
 *
 * **Schema version (plans 105, cases-001).** The current envelope version is `ENVELOPE_VERSION`
 * (3): every message the site sends carries `v: 3`. Each runner release must accept version N−1
 * too (the update handshake leaves runner B serving site A until the site's worker activates), so
 * the runner accepts versions 2 and 3 and answers in the request's own version; version 1 (plan
 * 104's envelope, without `v`) is no longer accepted (the N−1 policy). The site accepts only its
 * own version. A request whose `v` is newer than the runner's is answered with `version-mismatch`
 * (a version-independent reply), so a newer site page talking to an older runner asks for a reload.
 * Version 2 added the offline messages: `precache` (cache a book's runner files and confirm it
 * for a release) with `precache-progress` and `precached`, the update handshake's
 * `prepare-activate` with `runner-activated`, and `get-state` with `state` (the runner's own
 * confirmed record for a book, and its service workers' releases).
 * Version 3 (plan cases-001, design 015 D2-D3) adds test cases: a `run` may carry `case` (the
 * case's prelude: its seed, Given block or stdin lines, its expression and its files) and the
 * check `{kind: 'case'}`; a `result` may carry the raw `observation`, the student's own
 * `student_stdout` (an expression case) and `redefines` (the givens the student's code sets
 * itself). A version-2 message never carries them.
 */

export type Id = string;

/** The envelope schema version this code speaks (plan cases-001). */
export const ENVELOPE_VERSION = 3;
/** The versions the runner accepts: its own and the one before (N−1). */
export const ACCEPTED_VERSIONS = [2, 3] as const;
export type Version = (typeof ACCEPTED_VERSIONS)[number];
/** Every accepted message carries its version. */
interface Versioned {
  v: Version;
}

export interface RunFile {
  path: string;
  data: string;
  encoding: 'utf-8' | 'base64';
}

export type Check =
  | { kind: 'output'; turtle: boolean }
  | { kind: 'fixture'; expected: string; match: 'line' | 'token'; turtle: boolean }
  | { kind: 'asserts'; asserts: string[]; turtle: boolean }
  /** Version 3: one test case (the request's `case`), answered with its raw `observation`. */
  | { kind: 'case' };

/**
 * Version 3: one test case's prelude and observation (design 015 D2-D3). On a `case` check every
 * field applies; on any other run (the Given panel's Run) only the prelude does (`n`,
 * `given_block`, `stdin_lines`, `files`).
 * - `n`: the case number, which seeds `random` (`case_norm.case_seed`);
 * - `given_names`: the declared givens; when the student's code sets one before reading it the
 *   runner answers `redefines` and runs nothing;
 * - `given_block`: the case's Given lines, run before the student's code (its own file, so the
 *   student's line numbers match the editor);
 * - `stdin_lines`: the case's input lines: `sys.stdin` holds them as one stream (each line ended by
 *   `\n`), which `input()` (no prompt is written), `sys.stdin.read*` and `open(0)` all read
 *   (plan acsl-cases-001);
 * - `setup`, `expr`: an expression case, run after the student's code with stdout captured apart;
 * - `observe`: an expression evaluated after the program (given-values or stdin);
 * - `files`: written into the case's directory after the run's own `files`.
 */
export interface RunCase {
  n?: number;
  given_names?: string[];
  given_block?: string;
  stdin_lines?: string[];
  setup?: string;
  expr?: string;
  observe?: string;
  files?: RunFile[];
}

export interface RunRequest extends Versioned {
  type: 'run';
  id: Id;
  session: string;
  code: string;
  stdin: string;
  files: RunFile[];
  check: Check | null;
  budget_ms: number;
  /** Version 3 only. */
  case?: RunCase;
}
export interface ResetRequest extends Versioned {
  type: 'reset';
  id: Id;
  session: string;
}
export interface PingRequest extends Versioned {
  type: 'ping';
  id: Id;
}
export interface InterruptRequest extends Versioned {
  type: 'interrupt';
  id: Id;
}
/**
 * Version 2: cache this book's runner files, with the shell and Pyodide, and confirm the book for
 * `release_id` (refused when it is not the runner's own release). `files` are runner-origin paths
 * (none today: fixture and asset files live on the site origin and travel inside `run`).
 */
export interface PrecacheRequest {
  v: Version;
  type: 'precache';
  id: Id;
  book: string;
  content_hash: string;
  files: string[];
  release_id: string;
}
/** Version 2: the update handshake's step 1 (activate the runner's waiting worker for `release_id`). */
export interface PrepareActivateRequest {
  v: Version;
  type: 'prepare-activate';
  id: Id;
  release_id: string;
}
/**
 * Version 2: the runner's offline state (plan 105 "Offline status"): its own confirmed record for
 * `book` (null: no book asked about), and the releases of its service workers.
 */
export interface GetStateRequest {
  v: Version;
  type: 'get-state';
  id: Id;
  book: string | null;
}
export type Request = RunRequest | ResetRequest | PingRequest | InterruptRequest | PrecacheRequest | PrepareActivateRequest | GetStateRequest;

export interface CaseResult {
  name: string;
  pass: boolean;
  detail: string;
}
export interface Segment {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  color: string;
  width: number;
}
export type Status = 'ok' | 'error' | 'timeout' | 'interrupted';
/**
 * Version 3: a case's raw observation (design 015 D3): the observed stdout (the program's, or for
 * an expression case only what `setup` and `expr` printed) and, when a value is observed (`expr`
 * or `observe`), its canonical text. The site normalises, frames and hashes it.
 */
export type Observation = { stdout: string; observed: false } | { stdout: string; observed: true; canonical: string };
export interface ResultReply extends Versioned {
  type: 'result';
  id: Id;
  session: string;
  stdout: string;
  stderr: string;
  results: CaseResult[];
  timing: { boot_ms: number; run_ms: number; restart_ms: number };
  status: Status;
  interrupts: 'sab' | 'restart';
  session_new: boolean;
  truncated: boolean;
  segments: Segment[];
  /** Version 3, a `case` check that ran: the raw observation. */
  observation?: Observation;
  /** Version 3, an expression case: what the student's own top-level code printed (never hashed). */
  student_stdout?: string;
  /** Version 3: the givens the student's code sets before reading them (nothing was run). */
  redefines?: string[];
}
export interface ReadyReply extends Versioned {
  type: 'ready';
  id: Id;
  python: string;
  pyodide: string;
  isolated: boolean;
  boot_ms: number;
}
export interface RestartedReply extends Versioned {
  type: 'restarted';
  id: Id;
  boot_ms: number;
}
/** Version 2: progress of a `precache` (bytes now in the runner's caches, of `total`). */
export interface PrecacheProgressReply {
  v: Version;
  type: 'precache-progress';
  id: Id;
  bytes: number;
  total: number;
}
/** Version 2: the answer to `precache`; `persisted` is the runner's own persist() result (informational). */
export interface PrecachedReply {
  v: Version;
  type: 'precached';
  id: Id;
  ok: boolean;
  bytes: number;
  persisted: boolean;
}
/** Version 2: the update handshake's step 2 is done (the runner's worker for `release_id` controls it). */
export interface RunnerActivatedReply {
  v: Version;
  type: 'runner-activated';
  id: Id;
  release_id: string;
}
/**
 * Version 2: the answer to `get-state`. `active` and `waiting`: the releases of the runner's active
 * and waiting service workers (null: none); `installing`: a worker is still installing; `record`:
 * the runner's confirmed record for the book asked about (null: none, e.g. its storage was cleared).
 */
export interface StateReply {
  v: Version;
  type: 'state';
  id: Id;
  active: string | null;
  waiting: string | null;
  installing: boolean;
  record: { content_hash: string; release_id: string } | null;
}
/** Any version: the request's `v` is newer than this runner speaks (`supported`): reload. */
export interface VersionMismatchReply {
  type: 'version-mismatch';
  id: Id;
  supported: number[];
}
export type Reply =
  | ResultReply
  | ReadyReply
  | RestartedReply
  | PrecacheProgressReply
  | PrecachedReply
  | RunnerActivatedReply
  | StateReply
  | VersionMismatchReply;

/** A reply without its version (the runner adds the request's own `v`). */
export type Unversioned = Reply extends infer R ? (R extends Reply ? Omit<R, 'v'> : never) : never;

/** The fields only a version-3 result may carry. */
export const V3_RESULT_FIELDS = ['observation', 'student_stdout', 'redefines'] as const;

/**
 * `message` in envelope version `v` (the request's): `v` added, and a version-2 result stripped
 * of the version-3 fields, so a version-2 reply never carries them. `version-mismatch` is
 * version-independent and passes as it is.
 */
export function versioned(message: Unversioned, v: Version): Reply {
  if (message.type === 'version-mismatch') return message as Reply;
  const out = { v, ...message } as Record<string, unknown>;
  if (v < 3 && message.type === 'result') for (const key of V3_RESULT_FIELDS) delete out[key];
  return out as unknown as Reply;
}

// Limits, as in the schemas.
export const LIMITS = {
  code: 500_000,
  stdin: 2_000_000,
  files: 64,
  fileData: 8_000_000,
  filePath: 200,
  expected: 2_000_000,
  asserts: 200,
  assertSource: 100_000,
  budgetMin: 100,
  budgetMax: 60_000,
  results: 300,
  caseName: 200,
  caseDetail: 2000,
  segments: 10_000,
  color: 100,
  python: 200,
  pyodide: 50,
  precacheFiles: 5000,
  precachePath: 300,
  caseNumber: 1000,
  givenNames: 50,
  name: 100,
  caseSource: 100_000,
  stdinLines: 1000,
  stdinLine: 100_000,
} as const;

/** A release id (deploy/release.mjs) or a book content hash: 64 lower-case hex digits. */
const HEX64 = /^[0-9a-f]{64}$/;
/** A book id (a folder name in books.yaml). */
const BOOK = /^[a-z0-9][a-z0-9-]{0,63}$/;
/** A runner-origin path: absolute, no `.`-led segment (so no `..`), no query. */
const ORIGIN_PATH = /^\/(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*\/)*(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*)?$/;

const ID = /^[A-Za-z0-9_-]{1,64}$/;
/** A Python identifier (ASCII): a given's name. */
const NAME = /^[A-Za-z_][A-Za-z0-9_]*$/;
const PATH = /^[A-Za-z0-9_-][A-Za-z0-9_.-]*(\/[A-Za-z0-9_-][A-Za-z0-9_.-]*)*$/;

type Obj = Record<string, unknown>;

/** A JSON-like plain object whose keys are exactly `required` (all present, nothing else). */
function exact(value: unknown, required: readonly string[]): value is Obj {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return false;
  const proto = Object.getPrototypeOf(value);
  if (proto !== Object.prototype && proto !== null) return false;
  const keys = Object.keys(value);
  return keys.length === required.length && required.every((k) => Object.hasOwn(value, k));
}

// JSON Schema's maxLength counts code points, not UTF-16 units.
function codePoints(s: string): number {
  let n = 0;
  for (const _ of s) n++;
  return n;
}
const str = (v: unknown, max?: number): v is string =>
  typeof v === 'string' && (max === undefined || v.length <= max || codePoints(v) <= max);
const bool = (v: unknown): v is boolean => typeof v === 'boolean';
const num = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const ms = (v: unknown): v is number => num(v) && v >= 0;
const id = (v: unknown): v is string => typeof v === 'string' && ID.test(v);
const hex = (v: unknown): v is string => typeof v === 'string' && HEX64.test(v);
const hexOrNull = (v: unknown): boolean => v === null || hex(v);
const arrayOf = (v: unknown, max: number, item: (x: unknown) => boolean, min = 0): v is unknown[] =>
  Array.isArray(v) && v.length >= min && v.length <= max && v.every(item);

function isFile(v: unknown): boolean {
  return (
    exact(v, ['path', 'data', 'encoding']) &&
    str(v.path, LIMITS.filePath) &&
    PATH.test(v.path) &&
    str(v.data, LIMITS.fileData) &&
    (v.encoding === 'utf-8' || v.encoding === 'base64')
  );
}

function isCheck(v: unknown, version: Version): boolean {
  if (v === null) return true;
  if (typeof v !== 'object' || Array.isArray(v)) return false;
  const kind = (v as Obj).kind;
  if (kind === 'case') return version === 3 && exact(v, ['kind']);
  if (kind === 'output') return exact(v, ['kind', 'turtle']) && bool(v.turtle);
  if (kind === 'fixture')
    return (
      exact(v, ['kind', 'expected', 'match', 'turtle']) &&
      str(v.expected, LIMITS.expected) &&
      (v.match === 'line' || v.match === 'token') &&
      bool(v.turtle)
    );
  if (kind === 'asserts')
    return (
      exact(v, ['kind', 'asserts', 'turtle']) &&
      arrayOf(v.asserts, LIMITS.asserts, (a) => str(a, LIMITS.assertSource), 1) &&
      bool(v.turtle)
    );
  return false;
}

/** `data`'s accepted envelope version (its own `v`: 2 or 3), else null. */
function acceptedVersion(data: object): Version | null {
  if (!Object.hasOwn(data, 'v')) return null;
  const v = (data as Obj).v;
  return v === 2 || v === 3 ? v : null;
}

/** `data`'s envelope version: 1 without `v` (plan 104's), else its `v` when it is an integer (or null). */
export function versionOf(data: unknown): number | null {
  if (typeof data !== 'object' || data === null || Array.isArray(data)) return null;
  if (!Object.hasOwn(data, 'v')) return 1;
  const v = (data as Obj).v;
  return Number.isInteger(v) ? (v as number) : null;
}

const RUN_CASE_KEYS = ['n', 'given_names', 'given_block', 'stdin_lines', 'setup', 'expr', 'observe', 'files'] as const;

/** A version-3 `case`: only its own keys, each optional. */
const isCaseCheck = (check: unknown): boolean =>
  check !== null && typeof check === 'object' && (check as Obj).kind === 'case';

function isRunCase(v: unknown): boolean {
  if (typeof v !== 'object' || v === null || Array.isArray(v)) return false;
  const present = RUN_CASE_KEYS.filter((k) => Object.hasOwn(v, k));
  if (!exact(v, present)) return false;
  const c = v as Obj;
  const source = (x: unknown) => str(x, LIMITS.caseSource);
  return (
    (!present.includes('n') || (Number.isInteger(c.n) && (c.n as number) >= 1 && (c.n as number) <= LIMITS.caseNumber)) &&
    (!present.includes('given_names') ||
      arrayOf(c.given_names, LIMITS.givenNames, (n) => str(n, LIMITS.name) && NAME.test(n as string))) &&
    (!present.includes('given_block') || source(c.given_block)) &&
    (!present.includes('stdin_lines') || arrayOf(c.stdin_lines, LIMITS.stdinLines, (l) => str(l, LIMITS.stdinLine))) &&
    (!present.includes('setup') || source(c.setup)) &&
    (!present.includes('expr') || source(c.expr)) &&
    (!present.includes('observe') || source(c.observe)) &&
    (!present.includes('files') || arrayOf(c.files, LIMITS.files, isFile))
  );
}

/** The request if `data` is a valid site -> runner envelope (version 2 or 3), else `null`. */
export function parseRequest(data: unknown): Request | null {
  if (typeof data !== 'object' || data === null) return null;
  const v = acceptedVersion(data);
  if (v === null) return null;
  const k = (base: string[]) => [...base, 'v'];
  switch ((data as Obj).type) {
    case 'run': {
      const hasCase = v === 3 && Object.hasOwn(data, 'case');
      const keys = k(['type', 'id', 'session', 'code', 'stdin', 'files', 'check', 'budget_ms']);
      return exact(data, hasCase ? [...keys, 'case'] : keys) &&
        id(data.id) &&
        id(data.session) &&
        str(data.code, LIMITS.code) &&
        str(data.stdin, LIMITS.stdin) &&
        arrayOf(data.files, LIMITS.files, isFile) &&
        isCheck(data.check, v) &&
        Number.isInteger(data.budget_ms) &&
        (data.budget_ms as number) >= LIMITS.budgetMin &&
        (data.budget_ms as number) <= LIMITS.budgetMax &&
        (!hasCase || isRunCase(data.case)) &&
        // A case check needs its case and its number (the seed prelude, plan cases-001 content review).
        (!isCaseCheck(data.check) || (hasCase && Number.isInteger((data.case as Obj).n)))
        ? (data as unknown as RunRequest)
        : null;
    }
    case 'reset':
      return exact(data, k(['type', 'id', 'session'])) && id(data.id) && id(data.session)
        ? (data as unknown as ResetRequest)
        : null;
    case 'ping':
    case 'interrupt':
      return exact(data, k(['type', 'id'])) && id(data.id) ? (data as unknown as PingRequest | InterruptRequest) : null;
    case 'precache':
      return exact(data, ['v', 'type', 'id', 'book', 'content_hash', 'files', 'release_id']) &&
        id(data.id) &&
        typeof data.book === 'string' &&
        BOOK.test(data.book) &&
        typeof data.content_hash === 'string' &&
        HEX64.test(data.content_hash) &&
        arrayOf(data.files, LIMITS.precacheFiles, (f) => str(f, LIMITS.precachePath) && ORIGIN_PATH.test(f as string)) &&
        typeof data.release_id === 'string' &&
        HEX64.test(data.release_id)
        ? (data as unknown as PrecacheRequest)
        : null;
    case 'prepare-activate':
      return exact(data, ['v', 'type', 'id', 'release_id']) &&
        id(data.id) &&
        typeof data.release_id === 'string' &&
        HEX64.test(data.release_id)
        ? (data as unknown as PrepareActivateRequest)
        : null;
    case 'get-state':
      return exact(data, ['v', 'type', 'id', 'book']) &&
        id(data.id) &&
        (data.book === null || (typeof data.book === 'string' && BOOK.test(data.book)))
        ? (data as unknown as GetStateRequest)
        : null;
    default:
      return null;
  }
}

function isCase(v: unknown): boolean {
  return (
    exact(v, ['name', 'pass', 'detail']) &&
    str(v.name, LIMITS.caseName) &&
    bool(v.pass) &&
    str(v.detail, LIMITS.caseDetail)
  );
}

function isSegment(v: unknown): boolean {
  return (
    exact(v, ['x1', 'y1', 'x2', 'y2', 'color', 'width']) &&
    num(v.x1) &&
    num(v.y1) &&
    num(v.x2) &&
    num(v.y2) &&
    str(v.color, LIMITS.color) &&
    num(v.width)
  );
}

/** A version-3 result's raw observation. */
function isObservation(v: unknown): boolean {
  if (typeof v !== 'object' || v === null || Array.isArray(v)) return false;
  const o = v as Obj;
  if (o.observed === true) return exact(v, ['stdout', 'observed', 'canonical']) && str(o.stdout) && str(o.canonical);
  return exact(v, ['stdout', 'observed']) && o.observed === false && str(o.stdout);
}

const RESULT_V3_KEYS = ['observation', 'student_stdout', 'redefines'] as const;

/** The reply if `data` is a valid runner -> site envelope (version 2 or 3), else `null`. */
export function parseReply(data: unknown): Reply | null {
  if (typeof data !== 'object' || data === null) return null;
  if ((data as Obj).type === 'version-mismatch') {
    return exact(data, ['type', 'id', 'supported']) &&
      id(data.id) &&
      arrayOf(data.supported, 16, (n) => Number.isInteger(n) && (n as number) >= 1, 1)
      ? (data as unknown as VersionMismatchReply)
      : null;
  }
  const v = acceptedVersion(data);
  if (v === null) return null;
  const k = (base: string[]) => [...base, 'v'];
  switch ((data as Obj).type) {
    case 'result': {
      const extra = v === 3 ? RESULT_V3_KEYS.filter((key) => Object.hasOwn(data, key)) : [];
      const keys = k(['type', 'id', 'session', 'stdout', 'stderr', 'results', 'timing', 'status', 'interrupts', 'session_new', 'truncated', 'segments', ...extra]);
      if (!exact(data, keys)) return null;
      const t = data.timing;
      return id(data.id) &&
        id(data.session) &&
        str(data.stdout) &&
        str(data.stderr) &&
        arrayOf(data.results, LIMITS.results, isCase) &&
        exact(t, ['boot_ms', 'run_ms', 'restart_ms']) &&
        ms(t.boot_ms) &&
        ms(t.run_ms) &&
        ms(t.restart_ms) &&
        ['ok', 'error', 'timeout', 'interrupted'].includes(data.status as string) &&
        (data.interrupts === 'sab' || data.interrupts === 'restart') &&
        bool(data.session_new) &&
        bool(data.truncated) &&
        arrayOf(data.segments, LIMITS.segments, isSegment) &&
        (!extra.includes('observation') || isObservation(data.observation)) &&
        (!extra.includes('student_stdout') || str(data.student_stdout)) &&
        (!extra.includes('redefines') || arrayOf(data.redefines, LIMITS.givenNames, (n) => str(n, LIMITS.name) && NAME.test(n as string)))
        ? (data as unknown as ResultReply)
        : null;
    }
    case 'ready':
      return exact(data, k(['type', 'id', 'python', 'pyodide', 'isolated', 'boot_ms'])) &&
        id(data.id) &&
        str(data.python, LIMITS.python) &&
        str(data.pyodide, LIMITS.pyodide) &&
        bool(data.isolated) &&
        ms(data.boot_ms)
        ? (data as unknown as ReadyReply)
        : null;
    case 'restarted':
      return exact(data, k(['type', 'id', 'boot_ms'])) && id(data.id) && ms(data.boot_ms)
        ? (data as unknown as RestartedReply)
        : null;
    case 'precache-progress':
      return exact(data, ['v', 'type', 'id', 'bytes', 'total']) && id(data.id) && ms(data.bytes) && ms(data.total)
        ? (data as unknown as PrecacheProgressReply)
        : null;
    case 'precached':
      return exact(data, ['v', 'type', 'id', 'ok', 'bytes', 'persisted']) &&
        id(data.id) &&
        bool(data.ok) &&
        ms(data.bytes) &&
        bool(data.persisted)
        ? (data as unknown as PrecachedReply)
        : null;
    case 'runner-activated':
      return exact(data, ['v', 'type', 'id', 'release_id']) &&
        id(data.id) &&
        typeof data.release_id === 'string' &&
        HEX64.test(data.release_id)
        ? (data as unknown as RunnerActivatedReply)
        : null;
    case 'state': {
      const r = (data as Obj).record;
      return exact(data, ['v', 'type', 'id', 'active', 'waiting', 'installing', 'record']) &&
        id(data.id) &&
        hexOrNull(data.active) &&
        hexOrNull(data.waiting) &&
        bool(data.installing) &&
        (r === null || (exact(r, ['content_hash', 'release_id']) && hex(r.content_hash) && hex(r.release_id)))
        ? (data as unknown as StateReply)
        : null;
    }
    default:
      return null;
  }
}
