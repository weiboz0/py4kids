/**
 * The runner's message envelopes (design 012 D7, plan 104 "Message boundary"), shared by the
 * runner page and the site's client (site/src/lib/runner-client.ts).
 *
 * The browser cannot run Ajv (it compiles validators with `new Function`, which both CSPs forbid),
 * so `parseRequest` and `parseReply` are hand-written twins of `runner/schema/request.schema.json`
 * and `runner/schema/reply.schema.json`; `runner/test/envelope.test.ts` proves they agree with Ajv
 * on valid and mutated envelopes. Anything that does not validate is dropped by the caller.
 *
 * **Schema version (plans 105, cases-001, aio-005, aio-006).** The current envelope version is
 * `ENVELOPE_VERSION` (5): every message the site sends carries `v: 5`. Each runner release must
 * accept the versions that a device's older pages may still speak, and answers in the request's own.
 * The release before is not enough: a saved book is served from the site's cache first, so its pages
 * keep their old scripts until the book is opened again online, however many releases ago that was.
 * So versions 2, 3, 4 and 5 are accepted. Version 2 came with the first release that could save a book
 * (plan 105), so no saved page speaks version 1 (plan 104's, without `v`). A version can go only when
 * no saved book can hold its pages any more (plan aio-005, ruling on Envelope 4; plan aio-006, ruling
 * 12). The site accepts only the version it is speaking. A request of any other version is answered
 * with `version-mismatch` (a version-independent reply): a newer site page then asks an older runner
 * again in the highest version that both speak, with whatever that version can say
 * (site/src/lib/runner-client.ts).
 * Version 2 added the offline messages: `precache` (cache a book's runner files and confirm it
 * for a release) with `precache-progress` and `precached`, the update handshake's
 * `prepare-activate` with `runner-activated`, and `get-state` with `state` (the runner's own
 * confirmed record for a book, and its service workers' releases).
 * Version 3 (plan cases-001, design 015 D2-D3) added test cases: a `run` may carry `case` (the
 * case's prelude: its seed, Given block or stdin lines, its expression and its files) and the
 * check `{kind: 'case'}`; a `result` may carry the raw `observation`, the student's own
 * `student_stdout` (an expression case) and `redefines` (the givens the student's code sets
 * itself). A version-2 message has none of them.
 * Version 4 (plan aio-005, design 019 D1, D11) adds the scientific packages: `packages` on `run`,
 * `reset`, `ping` and `precache`; `cwd`, `echo`, `figures` and `cases` (with the check `{kind: 'cases'}`) on
 * `run`; `images` and `ran` on `result`; and the replies `case-result`, `boot-progress` and
 * `boot-failed`. A version-3 message has none of them.
 * Version 5 (plan aio-006, design 019 D3) adds program cases: a `run` with `program` (the Given code,
 * the starter's placeholders, the bans and the presence checks) has `ProgramCase`s in its `cases`,
 * each one input set with its parts, graded by `runner/py/case_program.py` in the worker. Each part
 * is answered at once with a `part-result`; the set's `case-result` carries all its `outcomes`; the
 * `result` carries `presence`, or `problems` when nothing was run. A version-4 message has none of
 * them.
 */

export type Id = string;

/** The envelope schema version this code speaks (plan aio-006). */
export const ENVELOPE_VERSION = 5;
/** The versions the runner accepts, and those the site can speak to an older runner; ascending. */
export const ACCEPTED_VERSIONS = [2, 3, 4, 5] as const;
export type Version = (typeof ACCEPTED_VERSIONS)[number];
/** Every accepted message carries its version. */
interface Versioned {
  v: Version;
}

/** The scientific packages the runner serves (runner/packages.json), sorted: a closed set. */
export const PACKAGE_NAMES = ['matplotlib', 'numpy', 'pandas', 'scikit-learn', 'scipy'] as const;
export type PackageName = (typeof PACKAGE_NAMES)[number];

/** `names` as an envelope carries them: closed names only, sorted, each once. */
export const packageSet = (names: Iterable<string>): PackageName[] => {
  const wanted = new Set(names);
  return PACKAGE_NAMES.filter((name) => wanted.has(name));
};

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
  | { kind: 'case' }
  /** Version 4: the request's `cases`, one after another in one worker (design 019 D11). */
  | { kind: 'cases' };

/**
 * One test case's prelude and observation (design 015 D2-D3). On a `case` check every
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

/** How a part's value is rounded: absolute decimals (absent: 6) or significant digits. */
export type Rounding = { decimals: number } | { digits: number };
/** Version 5: one scored answer of a program item. `observe` is evaluated after the program. */
export interface ProgramPart {
  index: number;
  observe: string;
  rounding?: Rounding;
  strict?: string;
  container?: 'array';
  raises?: string;
  fresh?: boolean;
}
/**
 * Version 5: one input set of a program item (design 019 D3), run once for all its parts. Set 1 is the
 * printed data. Another set gives inputs new values (`replace`: the assignment to `target`, found
 * where it stands and compared with `expected`), or binds `arguments` for the parts alone, which then
 * share the run on the printed data.
 */
export interface ProgramCase {
  set: number;
  parts: ProgramPart[];
  replace?: { target: string; expected: string; source: string }[];
  arguments?: { target: string; source: string }[];
  setup?: string;
}
export type PresenceKind = (typeof PRESENCE_KINDS)[number];
export const PRESENCE_KINDS = ['array', 'values', 'number', 'bool', 'text', 'list', 'tuple', 'dict'] as const;
export interface Forbid {
  banned: string[];
  scope: 'editor' | { functions: string[] };
  allow?: string[];
}
/** Version 5: what a program check needs besides the editor's code (the run's `code`). */
export interface Program {
  /** The locked Given code, a file of its own: the student's line numbers are the editor's. */
  given: string;
  /** What the starter holds where the answers go. */
  placeholders?: { target: string; source: string }[];
  forbid?: Forbid[];
  /** Required answers that are not scored. */
  presence?: { name: string; kind: PresenceKind }[];
}

export interface RunRequest extends Versioned {
  type: 'run';
  id: Id;
  session: string;
  code: string;
  stdin: string;
  files: RunFile[];
  check: Check | null;
  /** The run's budget; on a `cases` check, each case's own. */
  budget_ms: number;
  case?: RunCase;
  /** Version 4, a `cases` check (then required, and only there): exclusive with `case`. */
  cases?: RunCase[] | ProgramCase[];
  /** Version 5, a `cases` check: `cases` are then program cases. */
  program?: Program;
  /** Version 4: the packages the code uses (closed names, sorted, unique). */
  packages?: PackageName[];
  /**
   * Version 4: the folder to run in, relative to the session's root. `files` are then mounted at
   * book-root-relative paths, and `AIO_BOOK_ROOT` names the root.
   */
  cwd?: string;
  /** Version 4: show a trailing expression as its `repr`, as a notebook does. */
  echo?: boolean;
  /** Version 4: `false` closes open figures without rendering them (a silent prelude replay). */
  figures?: boolean;
}
export interface ResetRequest extends Versioned {
  type: 'reset';
  id: Id;
  session: string;
  /** Version 4: the packages of the worker to restart with (absent: the ones it had). */
  packages?: PackageName[];
}
export interface PingRequest extends Versioned {
  type: 'ping';
  id: Id;
  /** Version 4: the packages the page will use. */
  packages?: PackageName[];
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
  /** Version 4: the book's scientific packages, cached and confirmed with it. */
  packages?: PackageName[];
}
/** The update handshake's step 1 (activate the runner's waiting worker for `release_id`). */
export interface PrepareActivateRequest {
  v: Version;
  type: 'prepare-activate';
  id: Id;
  release_id: string;
}
/**
 * The runner's offline state (plan 105 "Offline status"): its own confirmed record for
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
  /** Version 4: the figures left open by the run, as PNG. */
  images?: RunImage[];
  /** Version 4, a `cases` check: how many cases finished. */
  ran?: number;
  /** Version 5: why a program check did not start, or was called off: nothing of it is scored as it stands. */
  problems?: ProgramProblem[];
  /** Version 5, a program check that finished: its presence checks, by index. */
  presence?: Outcome[];
}
/**
 * An input's problem, or code nested too deeply to be read, is not scored; a forbidden construct scores zero.
 * `line` is the editor's. An input that the program puts back to its printed value is seen after its run:
 * sets may have been answered by then, and count for nothing.
 */
export interface ProgramProblem {
  kind: (typeof PROBLEM_KINDS)[number];
  name: string;
  line: number | null;
  message: string;
}
export const PROBLEM_KINDS = ['changed-input', 'input-reassigned', 'unreadable', 'forbidden'] as const;
export const OUTCOME_STATUSES = ['value', 'not-set', 'not-reached', 'error'] as const;
/** Version 5: what one part came to. `text` is the value's n1 text, which the site hashes. */
export interface Outcome {
  index: number;
  status: (typeof OUTCOME_STATUSES)[number];
  text: string;
  detail: string;
}
/** Version 5: one part of a program case, as soon as it is known. It does not settle the request. */
export interface PartResultReply extends Versioned {
  type: 'part-result';
  id: Id;
  /** The case's place in the request's `cases`. */
  index: number;
  outcome: Outcome;
}
export interface RunImage {
  /** Base64. */
  png: string;
  width: number;
  height: number;
}
/** Version 4: one finished case of a `cases` check. It does not settle the request. */
export interface CaseResultReply extends Versioned {
  type: 'case-result';
  id: Id;
  /** The case's place in the request's `cases`. */
  index: number;
  stdout: string;
  stderr: string;
  /** A case that ran out of time or was stopped has no `case-result`. */
  status: 'ok' | 'error';
  run_ms: number;
  truncated: boolean;
  segments: Segment[];
  observation?: Observation;
  student_stdout?: string;
  redefines?: string[];
  /** Version 5, a program case: every part's outcome, in order. */
  outcomes?: Outcome[];
}
/** Version 4: package bytes loaded for the worker this request waits for; sent when they have grown, then (`loaded === total`) once for each module imported. */
export interface BootProgressReply extends Versioned {
  type: 'boot-progress';
  id: Id;
  loaded: number;
  total: number;
}
/** Version 4: the answer to a `ping`, `reset` or `run` whose Python worker could not start. */
export interface BootFailedReply extends Versioned {
  type: 'boot-failed';
  id: Id;
  reason: BootFailure;
}
export type BootFailure = 'packages' | 'python';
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
/** Progress of a `precache` (bytes now in the runner's caches, of `total`). */
export interface PrecacheProgressReply {
  v: Version;
  type: 'precache-progress';
  id: Id;
  bytes: number;
  total: number;
}
/** The answer to `precache`; `persisted` is the runner's own persist() result (informational). */
export interface PrecachedReply {
  v: Version;
  type: 'precached';
  id: Id;
  ok: boolean;
  bytes: number;
  persisted: boolean;
}
/** The update handshake's step 2 is done (the runner's worker for `release_id` controls it). */
export interface RunnerActivatedReply {
  v: Version;
  type: 'runner-activated';
  id: Id;
  release_id: string;
}
/**
 * The answer to `get-state`. `active` and `waiting`: the releases of the runner's active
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
/** Any version: the request's `v` is none that this runner speaks (`supported`). */
export interface VersionMismatchReply {
  type: 'version-mismatch';
  id: Id;
  supported: number[];
}
export type Reply =
  | ResultReply
  | CaseResultReply
  | PartResultReply
  | BootProgressReply
  | BootFailedReply
  | ReadyReply
  | RestartedReply
  | PrecacheProgressReply
  | PrecachedReply
  | RunnerActivatedReply
  | StateReply
  | VersionMismatchReply;

/** A reply without its version (the runner adds the request's own `v`). */
export type Unversioned = Reply extends infer R ? (R extends Reply ? Omit<R, 'v'> : never) : never;

/** The fields only a result since version 3 may carry: a case's (`result`, and version 4's `case-result`). */
export const V3_RESULT_FIELDS = ['observation', 'student_stdout', 'redefines'] as const;
/** The fields only a result since version 4 may carry. */
export const V4_RESULT_FIELDS = ['images', 'ran'] as const;
/** The fields only a version-5 result may carry. */
export const V5_RESULT_FIELDS = ['problems', 'presence'] as const;

/**
 * `message` in envelope version `v` (the request's): `v` added, and an older result stripped
 * of the newer versions' fields, so it never carries them. `version-mismatch` is
 * version-independent and passes as it is.
 */
export function versioned(message: Unversioned, v: Version): Reply {
  if (message.type === 'version-mismatch') return message as Reply;
  const out = { v, ...message } as Record<string, unknown>;
  const newer = [...(v < 3 ? V3_RESULT_FIELDS : []), ...(v < 4 ? V4_RESULT_FIELDS : []), ...(v < 5 ? V5_RESULT_FIELDS : [])];
  if (message.type === 'result') for (const key of newer) delete out[key];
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
  cases: 100,
  images: 6,
  imageSide: 1600,
  imageData: 6_000_000,
  parts: 100,
  partIndex: 999,
  target: 1000,
  inputs: 50,
  placeholders: 200,
  bans: 50,
  banWords: 100,
  banWord: 200,
  presence: 50,
  outcomeText: 22_000,
  outcomeDetail: 2000,
  problems: 100,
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
const BASE64 = /^[A-Za-z0-9+/]+={0,2}$/;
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

/** Closed names, sorted, each once. */
const isPackages = (v: unknown): boolean =>
  Array.isArray(v) &&
  v.every((name, i) => (PACKAGE_NAMES as readonly unknown[]).includes(name) && (i === 0 || (v[i - 1] as string) < (name as string)));

const present = (data: object, keys: readonly string[]): string[] => keys.filter((key) => Object.hasOwn(data, key));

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
  if (kind === 'case') return version >= 3 && exact(v, ['kind']);
  if (kind === 'cases') return version >= 4 && exact(v, ['kind']);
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

/** `data`'s accepted envelope version (its own `v`: 2, 3, 4 or 5), else null. */
function acceptedVersion(data: object): Version | null {
  if (!Object.hasOwn(data, 'v')) return null;
  const v = (data as Obj).v;
  return v === 2 || v === 3 || v === 4 || v === 5 ? v : null;
}

/** `data`'s envelope version: 1 without `v` (plan 104's), else its `v` when it is an integer (or null). */
export function versionOf(data: unknown): number | null {
  if (typeof data !== 'object' || data === null || Array.isArray(data)) return null;
  if (!Object.hasOwn(data, 'v')) return 1;
  const v = (data as Obj).v;
  return Number.isInteger(v) ? (v as number) : null;
}

const RUN_CASE_KEYS = ['n', 'given_names', 'given_block', 'stdin_lines', 'setup', 'expr', 'observe', 'files'] as const;

const isKind = (check: unknown, kind: string): boolean => check !== null && typeof check === 'object' && (check as Obj).kind === kind;

/** A `case`: only its own keys, each optional. */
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

/** A checked case: its number is required (the seed prelude, plan cases-001 content review). */
const isNumberedCase = (v: unknown): boolean => isRunCase(v) && Number.isInteger((v as Obj).n);

/** A plain object with every key of `required`, any of `optional`, and nothing else. */
function shaped(v: unknown, required: readonly string[], optional: readonly string[] = []): v is Obj {
  return typeof v === 'object' && v !== null && exact(v, [...required, ...present(v, optional)]);
}
const integer = (v: unknown, min: number, max: number): boolean => Number.isInteger(v) && (v as number) >= min && (v as number) <= max;
const word = (v: unknown, max: number): v is string => str(v, max) && v.length > 0;
const pySource = (v: unknown): boolean => str(v, LIMITS.caseSource);
const isBinding = (v: unknown): boolean => shaped(v, ['target', 'source']) && word(v.target, LIMITS.target) && pySource(v.source);
const words = (v: unknown, max: number, min: number): boolean => arrayOf(v, max, (w) => word(w, LIMITS.banWord), min);
/** `v[key]` is absent or passes. */
const maybe = (v: Obj, key: string, test: (x: unknown) => boolean): boolean => !Object.hasOwn(v, key) || test(v[key]);

const isRounding = (v: unknown): boolean => (shaped(v, ['decimals']) && integer(v.decimals, 0, 12)) || (shaped(v, ['digits']) && integer(v.digits, 1, 12));

const isPart = (v: unknown): boolean =>
  shaped(v, ['index', 'observe'], ['rounding', 'strict', 'container', 'raises', 'fresh']) &&
  integer(v.index, 0, LIMITS.partIndex) &&
  pySource(v.observe) &&
  maybe(v, 'rounding', isRounding) &&
  maybe(v, 'strict', (s) => typeof s === 'string' && /^[a-z]{1,16}[0-9]{0,3}$/.test(s)) &&
  maybe(v, 'container', (c) => c === 'array') &&
  maybe(v, 'raises', (r) => word(r, LIMITS.name)) &&
  maybe(v, 'fresh', bool);

const isProgramCase = (v: unknown): boolean =>
  shaped(v, ['set', 'parts'], ['replace', 'arguments', 'setup']) &&
  integer(v.set, 1, LIMITS.caseNumber) &&
  arrayOf(v.parts, LIMITS.parts, isPart, 1) &&
  maybe(v, 'replace', (list) =>
    arrayOf(list, LIMITS.inputs, (r) => shaped(r, ['target', 'expected', 'source']) && word(r.target, LIMITS.target) && pySource(r.expected) && pySource(r.source), 1),
  ) &&
  maybe(v, 'arguments', (list) => arrayOf(list, LIMITS.inputs, isBinding, 1)) &&
  maybe(v, 'setup', pySource);

const isForbid = (v: unknown): boolean =>
  shaped(v, ['banned', 'scope'], ['allow']) &&
  words(v.banned, LIMITS.banWords, 1) &&
  (v.scope === 'editor' || (shaped(v.scope, ['functions']) && words(v.scope.functions, LIMITS.bans, 1))) &&
  maybe(v, 'allow', (allow) => words(allow, LIMITS.banWords, 0));

const isPresence = (v: unknown): boolean =>
  shaped(v, ['name', 'kind']) && word(v.name, LIMITS.name) && (PRESENCE_KINDS as readonly unknown[]).includes(v.kind);

const isProgram = (v: unknown): boolean =>
  shaped(v, ['given'], ['placeholders', 'forbid', 'presence']) &&
  str(v.given, LIMITS.code) &&
  maybe(v, 'placeholders', (list) => arrayOf(list, LIMITS.placeholders, isBinding)) &&
  maybe(v, 'forbid', (list) => arrayOf(list, LIMITS.bans, isForbid)) &&
  maybe(v, 'presence', (list) => arrayOf(list, LIMITS.presence, isPresence));

/** The request if `data` is a valid site -> runner envelope (version 2, 3, 4 or 5), else `null`. */
export function parseRequest(data: unknown): Request | null {
  if (typeof data !== 'object' || data === null) return null;
  const v = acceptedVersion(data);
  if (v === null) return null;
  const k = (base: string[]) => [...base, 'v'];
  const packaged = v >= 4 ? ['packages'] : [];
  switch ((data as Obj).type) {
    case 'run': {
      const has = present(data, [...(v >= 3 ? ['case'] : []), ...(v >= 4 ? ['cases', 'packages', 'cwd', 'echo', 'figures'] : []), ...(v === 5 ? ['program'] : [])]);
      const isItem = has.includes('program') ? isProgramCase : isNumberedCase;
      return exact(data, k(['type', 'id', 'session', 'code', 'stdin', 'files', 'check', 'budget_ms', ...has])) &&
        id(data.id) &&
        id(data.session) &&
        str(data.code, LIMITS.code) &&
        str(data.stdin, LIMITS.stdin) &&
        arrayOf(data.files, LIMITS.files, isFile) &&
        isCheck(data.check, v) &&
        Number.isInteger(data.budget_ms) &&
        (data.budget_ms as number) >= LIMITS.budgetMin &&
        (data.budget_ms as number) <= LIMITS.budgetMax &&
        (!has.includes('case') || isRunCase(data.case)) &&
        (!isKind(data.check, 'case') || isNumberedCase(data.case)) &&
        // `cases` comes with its own check, and never beside `case`.
        (isKind(data.check, 'cases') ? arrayOf(data.cases, LIMITS.cases, isItem, 1) && !has.includes('case') : !has.includes('cases') && !has.includes('program')) &&
        (!has.includes('program') || isProgram(data.program)) &&
        (!has.includes('packages') || isPackages(data.packages)) &&
        (!has.includes('cwd') || (str(data.cwd, LIMITS.filePath) && PATH.test(data.cwd))) &&
        (!has.includes('echo') || bool(data.echo)) &&
        (!has.includes('figures') || bool(data.figures))
        ? (data as unknown as RunRequest)
        : null;
    }
    case 'reset': {
      const has = present(data, packaged);
      return exact(data, k(['type', 'id', 'session', ...has])) && id(data.id) && id(data.session) && (has.length === 0 || isPackages(data.packages))
        ? (data as unknown as ResetRequest)
        : null;
    }
    case 'ping': {
      const has = present(data, packaged);
      return exact(data, k(['type', 'id', ...has])) && id(data.id) && (has.length === 0 || isPackages(data.packages))
        ? (data as unknown as PingRequest)
        : null;
    }
    case 'interrupt':
      return exact(data, k(['type', 'id'])) && id(data.id) ? (data as unknown as InterruptRequest) : null;
    case 'precache': {
      const has = present(data, packaged);
      return exact(data, k(['type', 'id', 'book', 'content_hash', 'files', 'release_id', ...has])) &&
        (has.length === 0 || isPackages(data.packages)) &&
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
    }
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

const isOutcome = (v: unknown): boolean =>
  shaped(v, ['index', 'status', 'text', 'detail']) &&
  integer(v.index, 0, LIMITS.partIndex) &&
  (OUTCOME_STATUSES as readonly unknown[]).includes(v.status) &&
  str(v.text, LIMITS.outcomeText) &&
  str(v.detail, LIMITS.outcomeDetail);

const isProblem = (v: unknown): boolean =>
  shaped(v, ['kind', 'name', 'line', 'message']) &&
  (PROBLEM_KINDS as readonly unknown[]).includes(v.kind) &&
  word(v.name, LIMITS.target) &&
  (v.line === null || (Number.isInteger(v.line) && (v.line as number) >= 1)) &&
  str(v.message, LIMITS.outcomeDetail);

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

/** A case's raw observation. */
function isObservation(v: unknown): boolean {
  if (typeof v !== 'object' || v === null || Array.isArray(v)) return false;
  const o = v as Obj;
  if (o.observed === true) return exact(v, ['stdout', 'observed', 'canonical']) && str(o.stdout) && str(o.canonical);
  return exact(v, ['stdout', 'observed']) && o.observed === false && str(o.stdout);
}

const areCaseFields = (data: Obj, has: string[]): boolean =>
  (!has.includes('observation') || isObservation(data.observation)) &&
  (!has.includes('student_stdout') || str(data.student_stdout)) &&
  (!has.includes('redefines') || arrayOf(data.redefines, LIMITS.givenNames, (n) => str(n, LIMITS.name) && NAME.test(n as string)));

const between = (v: unknown, min: number, max: number): boolean => Number.isInteger(v) && (v as number) >= min && (v as number) <= max;

function isImage(v: unknown): boolean {
  return (
    exact(v, ['png', 'width', 'height']) &&
    str(v.png, LIMITS.imageData) &&
    BASE64.test(v.png) &&
    between(v.width, 1, LIMITS.imageSide) &&
    between(v.height, 1, LIMITS.imageSide)
  );
}

/** The reply if `data` is a valid runner -> site envelope (version 2, 3 or 4), else `null`. */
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
      const extra = present(data, [...(v >= 3 ? V3_RESULT_FIELDS : []), ...(v >= 4 ? V4_RESULT_FIELDS : []), ...(v === 5 ? V5_RESULT_FIELDS : [])]);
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
        areCaseFields(data, extra) &&
        (!extra.includes('images') || arrayOf(data.images, LIMITS.images, isImage)) &&
        (!extra.includes('ran') || between(data.ran, 0, LIMITS.cases)) &&
        maybe(data, 'problems', (list) => arrayOf(list, LIMITS.problems, isProblem, 1)) &&
        maybe(data, 'presence', (list) => arrayOf(list, LIMITS.presence, isOutcome))
        ? (data as unknown as ResultReply)
        : null;
    }
    case 'case-result': {
      const extra = present(data, [...V3_RESULT_FIELDS, ...(v === 5 ? ['outcomes'] : [])]);
      return v >= 4 &&
        exact(data, k(['type', 'id', 'index', 'stdout', 'stderr', 'status', 'run_ms', 'truncated', 'segments', ...extra])) &&
        id(data.id) &&
        between(data.index, 0, LIMITS.cases - 1) &&
        str(data.stdout) &&
        str(data.stderr) &&
        (data.status === 'ok' || data.status === 'error') &&
        ms(data.run_ms) &&
        bool(data.truncated) &&
        arrayOf(data.segments, LIMITS.segments, isSegment) &&
        areCaseFields(data, extra) &&
        maybe(data, 'outcomes', (list) => arrayOf(list, LIMITS.parts, isOutcome, 1))
        ? (data as unknown as CaseResultReply)
        : null;
    }
    case 'part-result':
      return v === 5 && exact(data, k(['type', 'id', 'index', 'outcome'])) && id(data.id) && between(data.index, 0, LIMITS.cases - 1) && isOutcome(data.outcome)
        ? (data as unknown as PartResultReply)
        : null;
    case 'boot-progress':
      return v >= 4 && exact(data, k(['type', 'id', 'loaded', 'total'])) && id(data.id) && ms(data.loaded) && ms(data.total)
        ? (data as unknown as BootProgressReply)
        : null;
    case 'boot-failed':
      return v >= 4 && exact(data, k(['type', 'id', 'reason'])) && id(data.id) && (data.reason === 'packages' || data.reason === 'python')
        ? (data as unknown as BootFailedReply)
        : null;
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
