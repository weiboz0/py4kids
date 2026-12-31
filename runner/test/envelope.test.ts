/**
 * The hand-written envelope validators (src/envelope.ts) agree with the JSON Schemas
 * (schema/request.schema.json, schema/reply.schema.json) checked by Ajv, on valid envelopes and
 * on every single-point mutation of them (a key removed, a key added, a value replaced).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import Ajv2020 from 'ajv/dist/2020.js';
import { describe, expect, it } from 'vitest';
import { ACCEPTED_VERSIONS, ENVELOPE_VERSION, PACKAGE_NAMES, packageSet, parseReply, parseRequest, versioned, versionOf, type Unversioned } from '../src/envelope';

const RID = 'a'.repeat(64);
const HASH = '0123456789abcdef'.repeat(4);

const SCHEMA = join(import.meta.dirname, '..', 'schema');
const ajv = new Ajv2020({ strict: true, allErrors: false });
const requestSchema = ajv.compile(JSON.parse(readFileSync(join(SCHEMA, 'request.schema.json'), 'utf-8')));
const replySchema = ajv.compile(JSON.parse(readFileSync(join(SCHEMA, 'reply.schema.json'), 'utf-8')));

const VALID_REQUESTS: unknown[] = [
  {
    v: 5,
    type: 'run',
    id: 'r-1',
    session: 'u03-loops',
    code: 'print(1)',
    stdin: '',
    files: [],
    check: null,
    budget_ms: 5000,
  },
  {
    v: 5,
    type: 'run',
    id: 'abc_DEF-123',
    session: 'check-9f2',
    code: 'n = int(input())\nprint(n * 2)\n',
    stdin: '21\n',
    files: [
      { path: 'data/scores.txt', data: '1 2 3\n', encoding: 'utf-8' },
      { path: 'img.png', data: 'iVBORw0KGgo=', encoding: 'base64' },
    ],
    check: { kind: 'fixture', expected: '42\n', match: 'token', turtle: false },
    budget_ms: 100,
  },
  {
    v: 5,
    type: 'run',
    id: 'x',
    session: 's',
    code: 'def f(x):\n    return x\n',
    stdin: '',
    files: [],
    check: { kind: 'asserts', asserts: ['assert f(1) == 1', 'assert f(2) == 2'], turtle: false },
    budget_ms: 60000,
  },
  { v: 5, type: 'run', id: 'x', session: 's', code: '', stdin: '', files: [], check: { kind: 'output', turtle: true }, budget_ms: 1000 },
  { v: 5, type: 'run', id: 'x', session: 's', code: '', stdin: '', files: [], check: { kind: 'fixture', expected: '', match: 'line', turtle: true }, budget_ms: 1000 },
  // Test cases (version 3, plan cases-001).
  {
    v: 5,
    type: 'run',
    id: 'c-1',
    session: 'check-1',
    code: 'if score >= 90:\n    print("Gold")\n',
    stdin: '',
    files: [{ path: 'scores.txt', data: '3\n', encoding: 'utf-8' }],
    check: { kind: 'case' },
    budget_ms: 5000,
    case: { n: 2, given_names: ['score'], given_block: 'score = 85\n', observe: 'score', files: [{ path: 'extra.txt', data: 'x', encoding: 'utf-8' }] },
  },
  { v: 5, type: 'run', id: 'c-2', session: 'check-2', code: 'def f(x):\n    return x\n', stdin: '', files: [], check: { kind: 'case' }, budget_ms: 5000, case: { n: 10, setup: 'xs = [1]', expr: 'f(xs)' } },
  { v: 5, type: 'run', id: 'c-3', session: 'check-3', code: 'name = input("Name? ")\n', stdin: '', files: [], check: { kind: 'case' }, budget_ms: 5000, case: { n: 1, stdin_lines: ['Sam', ''] } },
  { v: 5, type: 'run', id: 'c-4', session: 'check-4', code: '', stdin: '', files: [], check: { kind: 'case' }, budget_ms: 5000, case: { n: 3 } },
  // The Given panel's Run: the block as a prelude, Run semantics kept.
  { v: 5, type: 'run', id: 'g-1', session: 'check-5', code: 'print(score)\n', stdin: '', files: [], check: { kind: 'output', turtle: false }, budget_ms: 5000, case: { given_block: 'score = 95\n' } },
  { v: 5, type: 'reset', id: 'r2', session: 'u01' },
  { v: 5, type: 'ping', id: 'p' },
  { v: 5, type: 'interrupt', id: 'r-1' },
  { v: 5, type: 'precache', id: 'pc-3', book: 'python-concepts', content_hash: HASH, files: [], release_id: RID },
  { v: 5, type: 'prepare-activate', id: 'pa-3', release_id: RID },
  { v: 5, type: 'get-state', id: 'gs-3', book: null },
  // Version 4 (plan aio-005): packages, the working folder, echo, figures and a cases check.
  { v: 5, type: 'ping', id: 'p-pk', packages: ['numpy'] },
  { v: 5, type: 'ping', id: 'p-none', packages: [] },
  { v: 5, type: 'precache', id: 'pc-pk', book: 'aio-ml', content_hash: HASH, files: [], release_id: RID, packages: ['numpy', 'pandas'] },
  { v: 5, type: 'reset', id: 'r-pk', session: 'u01', packages: ['matplotlib', 'numpy', 'pandas', 'scikit-learn', 'scipy'] },
  {
    v: 5,
    type: 'run',
    id: 'l-1',
    session: 'f6-part-1',
    code: 'import numpy as np\nnp.arange(3)',
    stdin: '',
    files: [{ path: 'units/u/practice/data/beans.csv', data: 'a,b\n', encoding: 'utf-8' }],
    check: null,
    budget_ms: 20000,
    packages: ['numpy', 'pandas'],
    cwd: 'units/u/lessons',
    echo: true,
    figures: false,
  },
  {
    v: 5,
    type: 'run',
    id: 'b-1',
    session: 'check-b1',
    code: 'print(n)',
    stdin: '',
    files: [],
    check: { kind: 'cases' },
    budget_ms: 20000,
    packages: ['numpy'],
    cases: [{ n: 1, given_block: 'n = 1\n' }, { n: 2, expr: 'f(2)' }],
  },
  // Version 5 (plan aio-006): a program item's check.
  {
    v: 5,
    type: 'run',
    id: 'pr-1',
    session: 'check-p1',
    code: 'gaps = ...\n',
    stdin: '',
    files: [],
    check: { kind: 'cases' },
    budget_ms: 20000,
    packages: ['numpy'],
    cwd: 'units/u/practice',
    program: {
      given: 'import numpy as np\nSEED = 7\n',
      placeholders: [{ target: 'gaps', source: '...' }],
      forbid: [{ banned: ['for', 'np.linalg'], scope: 'editor', allow: ['np.linalg.eigh'] }, { banned: ['matmul'], scope: { functions: ['f'] } }],
      presence: [{ name: 'preds', kind: 'array' }, { name: 'y', kind: 'values' }],
    },
    cases: [
      { set: 1, parts: [{ index: 0, observe: 'gaps', rounding: { decimals: 4 }, strict: 'float64', container: 'array' }] },
      { set: 2, replace: [{ target: 'SEED', expected: '7', source: '11' }], parts: [{ index: 1, observe: 'f(gaps)', rounding: { digits: 3 }, raises: 'ValueError', fresh: true }] },
      { set: 3, arguments: [{ target: 'a, b', source: '1, 2' }], setup: 'c = a', parts: [{ index: 2, observe: 'f(c)' }] },
    ],
  },
  { v: 5, type: 'run', id: 'pr-2', session: 's', code: '', stdin: '', files: [], check: { kind: 'cases' }, budget_ms: 1000, program: { given: '' }, cases: [{ set: 1, parts: [{ index: 0, observe: 'x' }] }] },
  // Version 4: the same requests with v: 4, and the offline messages.
  { v: 4, type: 'run', id: 'c-v3', session: 'check-9', code: '', stdin: '', files: [], check: { kind: 'case' }, budget_ms: 5000, case: { n: 3, observe: 'x' } },
  { v: 4, type: 'run', id: 'r-2', session: 'u03', code: 'print(1)', stdin: '', files: [], check: null, budget_ms: 5000 },
  { v: 4, type: 'run', id: 'r-5', session: 's', code: '', stdin: '', files: [], check: { kind: 'output', turtle: true }, budget_ms: 1000 },
  { v: 4, type: 'reset', id: 'r3', session: 'u01' },
  { v: 4, type: 'ping', id: 'p2' },
  { v: 4, type: 'interrupt', id: 'r-2' },
  { v: 4, type: 'precache', id: 'pc-1', book: 'python-projects', content_hash: HASH, files: [], release_id: RID },
  { v: 4, type: 'precache', id: 'pc-2', book: 'acsl', content_hash: HASH, files: ['/books/acsl/a.txt', '/x'], release_id: RID },
  { v: 4, type: 'prepare-activate', id: 'pa-1', release_id: RID },
  { v: 4, type: 'get-state', id: 'gs-1', book: 'python-projects' },
  { v: 4, type: 'get-state', id: 'gs-2', book: null },
  // Version 3: the same requests with v: 3, and the offline messages.
  { v: 3, type: 'run', id: 'o-1', session: 'check-9', code: '', stdin: '', files: [], check: { kind: 'case' }, budget_ms: 5000, case: { n: 3, observe: 'x' } },
  { v: 3, type: 'run', id: 'o-2', session: 'u03', code: 'print(1)', stdin: '', files: [], check: null, budget_ms: 5000 },
  { v: 3, type: 'run', id: 'r-5', session: 's', code: '', stdin: '', files: [], check: { kind: 'output', turtle: true }, budget_ms: 1000 },
  { v: 3, type: 'reset', id: 'r3', session: 'u01' },
  { v: 3, type: 'ping', id: 'p2' },
  { v: 3, type: 'interrupt', id: 'o-2' },
  { v: 3, type: 'precache', id: 'o-5', book: 'python-projects', content_hash: HASH, files: [], release_id: RID },
  { v: 3, type: 'precache', id: 'pc-2', book: 'acsl', content_hash: HASH, files: ['/books/acsl/a.txt', '/x'], release_id: RID },
  { v: 3, type: 'prepare-activate', id: 'pa-1', release_id: RID },
  { v: 3, type: 'get-state', id: 'gs-1', book: 'python-projects' },
  { v: 3, type: 'get-state', id: 'gs-2', book: null },
  // Version 2 (plan 105, a saved page's): no test cases.
  { v: 2, type: 'run', id: 'r-v2', session: 'u03', code: 'print(1)', stdin: '', files: [], check: null, budget_ms: 5000 },
  { v: 2, type: 'run', id: 'f-v2', session: 's', code: '', stdin: '21\n', files: [], check: { kind: 'fixture', expected: '42\n', match: 'token', turtle: false }, budget_ms: 1000 },
  { v: 2, type: 'run', id: 'a-v2', session: 's', code: '', stdin: '', files: [], check: { kind: 'asserts', asserts: ['assert True'], turtle: false }, budget_ms: 1000 },
  { v: 2, type: 'reset', id: 'r-v2', session: 'u01' },
  { v: 2, type: 'ping', id: 'p-v2' },
  { v: 2, type: 'interrupt', id: 'r-v2' },
  { v: 2, type: 'precache', id: 'pc-v2', book: 'python-projects', content_hash: HASH, files: [], release_id: RID },
  { v: 2, type: 'prepare-activate', id: 'pa-v2', release_id: RID },
  { v: 2, type: 'get-state', id: 'gs-v2', book: 'python-projects' },
];

const RESULT = {
  type: 'result',
  id: 'r-1',
  session: 'u03',
  stdout: 'hello\n',
  stderr: '',
  results: [{ name: 'case', pass: true, detail: '' }],
  timing: { boot_ms: 1200.5, run_ms: 3, restart_ms: 0 },
  status: 'ok',
  interrupts: 'sab',
  session_new: true,
  truncated: false,
  segments: [{ x1: 0, y1: 0, x2: 100, y2: -0.5, color: 'red', width: 2 }],
};

const VALID_REPLIES: unknown[] = [
  { v: 5, ...RESULT },
  {
    v: 5,
    type: 'result',
    id: 'r-2',
    session: 'c',
    stdout: '',
    stderr: 'time limit',
    results: [],
    timing: { boot_ms: 0, run_ms: 1000, restart_ms: 900 },
    status: 'timeout',
    interrupts: 'restart',
    session_new: false,
    truncated: true,
    segments: [],
  },
  // A case's observation, an expression case's own output, redefines.
  { v: 5, ...RESULT, results: [], observation: { stdout: 'Silver\n', observed: false } },
  { v: 5, ...RESULT, results: [], observation: { stdout: '', observed: true, canonical: 'None' }, student_stdout: '12\n' },
  { v: 5, ...RESULT, results: [], stdout: '', redefines: ['score', 'n_2'] },
  { v: 5, type: 'ready', id: 'p', python: '3.12.7 (main, ...)', pyodide: '0.27.8', isolated: true, boot_ms: 1500 },
  { v: 5, type: 'restarted', id: 'r', boot_ms: 1100 },
  { v: 5, type: 'precache-progress', id: 'pc-3', bytes: 1, total: 2 },
  { v: 5, type: 'precached', id: 'pc-3', ok: false, bytes: 0, persisted: true },
  { v: 5, type: 'runner-activated', id: 'pa-3', release_id: RID },
  { v: 5, type: 'state', id: 'gs-3', active: null, waiting: null, installing: false, record: null },
  // Version 4 (plan aio-005): images, a cases check's count and cases, package loading.
  { v: 5, ...RESULT, images: [{ png: 'iVBORw0KGgo=', width: 640, height: 480 }] },
  { v: 5, ...RESULT, results: [], status: 'timeout', ran: 2 },
  { v: 5, type: 'case-result', id: 'b-1', index: 0, stdout: '1\n', stderr: '', status: 'ok', run_ms: 12.5, truncated: false, segments: [], observation: { stdout: '1\n', observed: false } },
  { v: 5, type: 'case-result', id: 'b-1', index: 99, stdout: '', stderr: 'x', status: 'error', run_ms: 0, truncated: true, segments: [], student_stdout: '', redefines: ['n'] },
  { v: 5, type: 'boot-progress', id: 'p-pk', loaded: 1024, total: 3_061_133 },
  { v: 5, type: 'boot-failed', id: 'p-pk', reason: 'packages' },
  { v: 5, type: 'boot-failed', id: 'p', reason: 'python' },
  { v: 4, ...RESULT, images: [{ png: 'iVBORw0KGgo=', width: 640, height: 480 }] },
  { v: 4, ...RESULT, results: [], status: 'timeout', ran: 2 },
  { v: 4, type: 'case-result', id: 'b-1', index: 0, stdout: '1\n', stderr: '', status: 'ok', run_ms: 12.5, truncated: false, segments: [], observation: { stdout: '1\n', observed: false } },
  { v: 4, type: 'case-result', id: 'b-1', index: 99, stdout: '', stderr: 'x', status: 'error', run_ms: 0, truncated: true, segments: [], student_stdout: '', redefines: ['n'] },
  { v: 4, type: 'boot-progress', id: 'p-pk', loaded: 1024, total: 3_061_133 },
  { v: 4, type: 'boot-failed', id: 'p-pk', reason: 'packages' },
  { v: 4, type: 'boot-failed', id: 'p', reason: 'python' },
  // Version 3.
  { v: 3, ...RESULT, results: [], observation: { stdout: 'Silver\n', observed: false }, student_stdout: '' },
  { v: 3, type: 'ready', id: 'p', python: '3.12.7', pyodide: '0.27.8', isolated: true, boot_ms: 1500 },
  { v: 3, type: 'restarted', id: 'r', boot_ms: 1100 },
  // Version 5 (plan aio-006): a program check's parts, sets, problems and presence.
  { v: 5, type: 'part-result', id: 'pr-1', index: 0, outcome: { index: 3, status: 'value', text: 'number[2] [1, 2]', detail: '' } },
  {
    v: 5,
    type: 'case-result',
    id: 'pr-1',
    index: 1,
    stdout: '',
    stderr: '',
    status: 'error',
    run_ms: 3,
    truncated: false,
    segments: [],
    outcomes: [
      { index: 0, status: 'not-set', text: '', detail: '`x` is not set yet.' },
      { index: 1, status: 'not-reached', text: '', detail: 'stopped' },
      { index: 2, status: 'error', text: '', detail: 'TypeError' },
    ],
  },
  { v: 5, ...RESULT, results: [], problems: [{ kind: 'forbidden', name: 'for', line: 3, message: 'Line 3' }, { kind: 'changed-input', name: 'X, y', line: null, message: 'm' }, { kind: 'unreadable', name: 'code', line: 2, message: 'm' }] },
  { v: 5, ...RESULT, results: [], ran: 2, presence: [{ index: 0, status: 'value', text: 'set', detail: '' }] },
  // Version 4.
  { v: 4, ...RESULT, results: [], observation: { stdout: 'Silver\n', observed: false }, student_stdout: '' },
  { v: 4, type: 'ready', id: 'p', python: '3.12.7', pyodide: '0.27.8', isolated: true, boot_ms: 1500 },
  { v: 4, type: 'restarted', id: 'r', boot_ms: 1100 },
  {
    v: 4,
    type: 'result',
    id: 'r-3',
    session: 'c',
    stdout: '',
    stderr: '',
    results: [],
    timing: { boot_ms: 0, run_ms: 1, restart_ms: 0 },
    status: 'ok',
    interrupts: 'sab',
    session_new: false,
    truncated: false,
    segments: [],
  },
  { v: 4, type: 'precache-progress', id: 'pc-1', bytes: 1024, total: 15_000_000 },
  { v: 4, type: 'precached', id: 'pc-1', ok: true, bytes: 15_000_000, persisted: false },
  { v: 4, type: 'runner-activated', id: 'pa-1', release_id: RID },
  { v: 4, type: 'state', id: 'gs-1', active: RID, waiting: null, installing: false, record: { content_hash: HASH, release_id: RID } },
  { v: 4, type: 'state', id: 'gs-2', active: null, waiting: RID, installing: true, record: null },
  // Version 3.
  { v: 3, ...RESULT, results: [], observation: { stdout: 'Silver\n', observed: false }, student_stdout: '' },
  { v: 3, type: 'ready', id: 'p', python: '3.12.7', pyodide: '0.27.8', isolated: true, boot_ms: 1500 },
  { v: 3, type: 'restarted', id: 'r', boot_ms: 1100 },
  { v: 3, type: 'precached', id: 'pc-1', ok: true, bytes: 15_000_000, persisted: false },
  { v: 3, type: 'state', id: 'gs-1', active: RID, waiting: null, installing: false, record: { content_hash: HASH, release_id: RID } },
  { v: 3, type: 'state', id: 'gs-2', active: null, waiting: RID, installing: true, record: null },
  // Version 2.
  { v: 2, ...RESULT },
  { v: 2, type: 'ready', id: 'p', python: '3.12.7', pyodide: '0.27.8', isolated: true, boot_ms: 1500 },
  { v: 2, type: 'restarted', id: 'r', boot_ms: 1100 },
  { v: 2, type: 'precache-progress', id: 'pc-v2', bytes: 1024, total: 15_000_000 },
  { v: 2, type: 'precached', id: 'pc-v2', ok: true, bytes: 15_000_000, persisted: false },
  { v: 2, type: 'runner-activated', id: 'pa-v2', release_id: RID },
  { v: 2, type: 'state', id: 'gs-v2', active: RID, waiting: null, installing: false, record: { content_hash: HASH, release_id: RID } },
  { type: 'version-mismatch', id: 'x', supported: [2, 3, 4, 5] },
];

// Replacement values that probe types, ranges, patterns and lengths.
const PROBES: unknown[] = [
  null,
  true,
  0,
  -1,
  1.5,
  99,
  60001,
  '',
  'x',
  'a'.repeat(65),
  '../etc',
  '/abs',
  'a//b',
  '.hidden',
  'a/./b',
  'ok/path.txt',
  'line',
  'token',
  'utf-8',
  'sab',
  'ok',
  [],
  ['assert True'],
  {},
  { kind: 'output', turtle: false },
  2,
  3,
  4,
  5,
  'editor',
  'array',
  { decimals: 13 },
  { digits: 0 },
  { functions: ['f'] },
  ['numpy'],
  ['numpy', 'matplotlib'],
  ['torch'],
  { kind: 'cases' },
  { n: 1 },
  [{ n: 1 }],
  'packages',
  'iVBORw0KGgo=',
  1601,
  'b'.repeat(64),
  'A'.repeat(64),
  ['/ok'],
  ['../x'],
  'python-projects',
];

/** Every single-point mutation of `value`: each key removed, a key added, each leaf replaced. */
function* mutations(value: unknown): Generator<unknown> {
  if (Array.isArray(value)) {
    for (let i = 0; i < value.length; i++) {
      for (const m of mutations(value[i])) yield value.map((v, j) => (j === i ? m : v));
      yield value.filter((_, j) => j !== i);
    }
    yield [...value, value[0] ?? 'extra'];
    for (const p of PROBES) yield p;
    return;
  }
  if (typeof value === 'object' && value !== null) {
    const obj = value as Record<string, unknown>;
    for (const key of Object.keys(obj)) {
      const { [key]: _, ...rest } = obj;
      yield rest;
      for (const m of mutations(obj[key])) yield { ...obj, [key]: m };
    }
    yield { ...obj, extra: 1 };
    for (const p of PROBES) yield p;
    return;
  }
  for (const p of PROBES) yield p;
}

function agree(parse: (v: unknown) => unknown, schema: (v: unknown) => boolean, samples: unknown[]) {
  let count = 0;
  const disagreements: string[] = [];
  for (const sample of samples) {
    for (const v of [sample, ...mutations(sample)]) {
      count++;
      const mine = parse(v) !== null;
      const theirs = schema(v);
      if (mine !== theirs) disagreements.push(`${JSON.stringify(v).slice(0, 300)}: hand=${mine} ajv=${theirs}`);
    }
  }
  return { count, disagreements };
}

describe('request envelopes', () => {
  it('accepts every valid request', () => {
    for (const r of VALID_REQUESTS) {
      expect(requestSchema(r), JSON.stringify(requestSchema.errors)).toBe(true);
      expect(parseRequest(r)).not.toBeNull();
    }
  });
  it('agrees with Ajv on every single-point mutation', () => {
    const { count, disagreements } = agree(parseRequest, requestSchema, VALID_REQUESTS);
    expect(count).toBeGreaterThan(1000);
    expect(disagreements).toEqual([]);
  });
  it('drops non-envelopes', () => {
    for (const v of [undefined, null, 'run', 42, [], new Map(), { type: 'eval', id: 'x' }]) expect(parseRequest(v)).toBeNull();
    // a non-plain object (class instance) is not an envelope
    class Fake {
      type = 'ping';
      id = 'x';
    }
    expect(parseRequest(new Fake())).toBeNull();
  });
  it('rejects unsafe file paths and out-of-range budgets', () => {
    const base = VALID_REQUESTS[1] as Record<string, unknown>;
    for (const path of ['../x', '/etc/passwd', 'a/../b', '.git/config', 'a\\b', 'a/', '']) {
      expect(parseRequest({ ...base, files: [{ path, data: '', encoding: 'utf-8' }] })).toBeNull();
    }
    for (const budget_ms of [99, 60001, 1000.5, Number.NaN]) expect(parseRequest({ ...base, budget_ms })).toBeNull();
  });
});

describe('reply envelopes', () => {
  it('accepts every valid reply', () => {
    for (const r of VALID_REPLIES) {
      expect(replySchema(r), JSON.stringify(replySchema.errors)).toBe(true);
      expect(parseReply(r)).not.toBeNull();
    }
  });
  it('agrees with Ajv on every single-point mutation', () => {
    const { count, disagreements } = agree(parseReply, replySchema, VALID_REPLIES);
    expect(count).toBeGreaterThan(1000);
    expect(disagreements).toEqual([]);
  });
  it('drops a request posing as a reply and a reply posing as a request', () => {
    for (const r of VALID_REQUESTS) expect(parseReply(r)).toBeNull();
    for (const r of VALID_REPLIES) expect(parseRequest(r)).toBeNull();
  });
});

describe('envelope versions (plans 105, cases-001, aio-005, aio-006)', () => {
  it('speaks version 5 and accepts 4, 3 and 2, which saved pages may speak; version 1 (no v) never was in one', () => {
    expect(ENVELOPE_VERSION).toBe(5);
    expect([...ACCEPTED_VERSIONS]).toEqual([2, 3, 4, 5]);
    for (const r of [...VALID_REQUESTS, ...VALID_REPLIES]) {
      if ((r as { type: string }).type === 'version-mismatch') continue;
      const { v: _, ...v1 } = r as Record<string, unknown>;
      expect(versionOf(v1)).toBe(1);
      for (const old of [v1, { ...v1, v: 1 }]) {
        expect(parseRequest(old) ?? parseReply(old), JSON.stringify(old)).toBeNull();
        expect(requestSchema(old) || replySchema(old)).toBe(false);
      }
    }
    for (const v of [2, 3, 4]) expect(VALID_REQUESTS.filter((r) => versionOf(r) === v).length).toBeGreaterThanOrEqual(8);
  });
  it('has the offline messages in every version it accepts, and refuses any other v', () => {
    const precache = VALID_REQUESTS.find((r) => (r as { type: string }).type === 'precache') as Record<string, unknown>;
    for (const v of [2, 3, 4, 5]) expect(parseRequest({ ...precache, v })).not.toBeNull();
    for (const v of [0, 1, 6, '2', '3', '4', '5', null]) {
      expect(parseRequest({ ...precache, v })).toBeNull();
      expect(parseRequest({ type: 'ping', id: 'p', v })).toBeNull();
      expect(requestSchema({ type: 'ping', id: 'p', v })).toBe(false);
    }
    expect(versionOf({ type: 'ping', id: 'p', v: 6 })).toBe(6);
    expect(versionOf({ type: 'ping', id: 'p' })).toBe(1);
  });
  it('takes every older message in the newer versions too', () => {
    for (const r of VALID_REQUESTS as Record<string, unknown>[]) if (r.v === 3) for (const v of [4, 5]) expect(parseRequest({ ...r, v }), JSON.stringify(r)).not.toBeNull();
    for (const r of VALID_REPLIES as Record<string, unknown>[]) if (r.v === 3) for (const v of [4, 5]) expect(parseReply({ ...r, v }), JSON.stringify(r)).not.toBeNull();
    for (const r of VALID_REQUESTS as Record<string, unknown>[]) if (r.v === 4) expect(parseRequest({ ...r, v: 5 }), JSON.stringify(r)).not.toBeNull();
    for (const r of VALID_REPLIES as Record<string, unknown>[]) if (r.v === 4) expect(parseReply({ ...r, v: 5 }), JSON.stringify(r)).not.toBeNull();
  });
  it('carries packages, folders, echo, figures, batches, plots and the boot replies only since version 4', () => {
    const plain = VALID_REQUESTS.find((r) => (r as { id: string }).id === 'o-2') as Record<string, unknown>;
    const precache = VALID_REQUESTS.find((r) => (r as { id: string }).id === 'o-5') as Record<string, unknown>;
    const since4 = [
      ...[{ packages: [] }, { cwd: 'units/x' }, { echo: true }, { figures: false }, { check: { kind: 'cases' }, cases: [{ n: 1 }] }].map((more) => ({ ...plain, ...more })),
      ...[{ type: 'ping', id: 'p' }, { type: 'reset', id: 'p', session: 's' }, precache].map((base) => ({ ...base, packages: ['numpy'] })),
    ];
    for (const r of since4) {
      expect([parseRequest({ ...r, v: 4 }) !== null, requestSchema({ ...r, v: 4 })], JSON.stringify(r)).toEqual([true, true]);
      expect([parseRequest({ ...r, v: 3 }) !== null, requestSchema({ ...r, v: 3 })], JSON.stringify(r)).toEqual([false, false]);
    }
    const replies = (VALID_REPLIES as Record<string, unknown>[]).filter((r) => ['case-result', 'boot-progress', 'boot-failed'].includes(r.type as string) || 'images' in r || 'ran' in r);
    expect(replies.length).toBeGreaterThan(4);
    for (const r of replies) expect([parseReply({ ...r, v: 3 }) !== null, replySchema({ ...r, v: 3 })], JSON.stringify(r)).toEqual([false, false]);
  });
  it('carries program, its cases and their answers only in version 5', () => {
    for (const id of ['pr-1', 'pr-2']) {
      const run = VALID_REQUESTS.find((r) => (r as { id: string }).id === id) as Record<string, unknown>;
      const { program: _, ...bare } = run;
      for (const bad of [{ ...run, v: 4 }, bare, { ...bare, v: 4 }]) {
        expect(parseRequest(bad)).toBeNull();
        expect(requestSchema(bad)).toBe(false);
      }
    }
    for (const r of VALID_REPLIES as Record<string, unknown>[]) {
      if (r.type !== 'part-result' && !('outcomes' in r) && !('problems' in r) && !('presence' in r)) continue;
      expect(parseReply({ ...r, v: 4 }), JSON.stringify(r)).toBeNull();
      expect(replySchema({ ...r, v: 4 })).toBe(false);
    }
  });
  it('pairs program with a cases check of program cases', () => {
    const run = VALID_REQUESTS.find((r) => (r as { id: string }).id === 'pr-1') as Record<string, unknown>;
    const { cases, ...none } = run;
    const list = cases as Record<string, unknown>[];
    const part = { index: 0, observe: 'x' };
    const bad: unknown[] = [
      none,
      { ...run, cases: [{ n: 1 }] },
      { ...run, cases: [list[0], { n: 1 }] },
      { ...run, check: null },
      { ...run, check: { kind: 'output', turtle: false } },
      { ...none, check: null },
      { ...run, case: { n: 1 } },
      { ...run, cases: Array.from({ length: 101 }, () => list[0]) },
      ...[{ set: 0 }, { parts: [] }, { replace: [] }, { arguments: [] }, { n: 1 }, { parts: Array.from({ length: 101 }, () => part) }].map((change) => ({ ...run, cases: [{ ...list[0], ...change }] })),
      ...[{ rounding: { decimals: 13 } }, { rounding: { decimals: 2, digits: 2 } }, { strict: 'Float' }, { container: 'list' }, { index: 1000 }, { expected: '3' }, { raises: '' }].map((change) => ({ ...run, cases: [{ set: 1, parts: [{ ...part, ...change }] }] })),
      ...[{ forbid: [{ banned: [], scope: 'editor' }] }, { forbid: [{ banned: ['for'], scope: 'cell' }] }, { presence: [{ name: 'x', kind: 'float' }] }, { hint: '' }, { given: 3 }].map((change) => ({ ...run, program: { given: '', ...change } })),
    ];
    for (const r of bad) {
      expect(parseRequest(r), JSON.stringify(r).slice(0, 400)).toBeNull();
      expect(requestSchema(r), JSON.stringify(r).slice(0, 400)).toBe(false);
    }
  });
  it('has test cases, and what a case adds to a result, only since version 3', () => {
    const { packages: _, ...bare } = VALID_REQUESTS.find((r) => (r as { id: string }).id === 'c-v3') as Record<string, unknown>;
    expect(parseRequest(bare)).not.toBeNull();
    for (const run of [{ ...bare, v: 2 }, { ...bare, v: 2, check: null }, { ...bare, v: 2, case: undefined }]) {
      expect(parseRequest(run)).toBeNull();
      expect(requestSchema(run)).toBe(false);
    }
    for (const field of [{ observation: { stdout: '', observed: false } }, { student_stdout: '' }, { redefines: [] }, { images: [] }, { ran: 1 }]) {
      const reply = { v: 2, ...RESULT, ...field };
      expect(parseReply(reply), JSON.stringify(field)).toBeNull();
      expect(replySchema(reply)).toBe(false);
    }
  });
  it('has the version-4 replies and result fields only since version 4', () => {
    for (const r of VALID_REPLIES as Record<string, unknown>[]) {
      if (!['case-result', 'boot-progress', 'boot-failed'].includes(r.type as string) && !('images' in r) && !('ran' in r)) continue;
      for (const v of [2, 3]) {
        expect(parseReply({ ...r, v }), JSON.stringify(r)).toBeNull();
        expect(replySchema({ ...r, v })).toBe(false);
      }
    }
  });
  it('takes only the closed package names, sorted and once each', () => {
    const list = JSON.parse(readFileSync(join(SCHEMA, '..', 'packages.json'), 'utf-8')) as Record<string, { provides: string[] }>;
    expect(Object.keys(list).sort()).toEqual([...PACKAGE_NAMES]);
    expect(packageSet(['scipy', 'numpy', 'torch', 'numpy'])).toEqual(['numpy', 'scipy']);
    for (const packages of [['torch'], ['numpy', 'numpy'], ['numpy', 'matplotlib'], ['Numpy'], 'numpy', [1], { 0: 'numpy' }]) {
      expect(parseRequest({ v: 5, type: 'ping', id: 'p', packages }), JSON.stringify(packages)).toBeNull();
      expect(requestSchema({ v: 5, type: 'ping', id: 'p', packages })).toBe(false);
    }
  });
  it('pairs the cases check with its cases, never with case', () => {
    const batch = VALID_REQUESTS.find((r) => (r as { id: string }).id === 'b-1') as Record<string, unknown>;
    const { cases, ...none } = batch;
    const bad: unknown[] = [
      none,
      { ...batch, cases: [] },
      { ...batch, cases: [{ given_block: '' }] },
      { ...batch, case: { n: 1 } },
      { ...batch, cases: Array.from({ length: 101 }, () => ({ n: 1 })) },
      { ...none, check: { kind: 'output', turtle: false }, cases },
      { ...none, check: { kind: 'case' }, case: { n: 1 }, cases },
      { ...none, check: null, cases },
    ];
    for (const r of bad) {
      expect(parseRequest(r), JSON.stringify(r).slice(0, 200)).toBeNull();
      expect(requestSchema(r)).toBe(false);
    }
  });
  it('refuses an unsafe working folder', () => {
    const base = VALID_REQUESTS.find((r) => (r as { id: string }).id === 'l-1') as Record<string, unknown>;
    for (const cwd of ['', '.', '..', '../x', '/units', 'units/', 'units/../x', 'units/.git', 'a'.repeat(201)]) {
      expect(parseRequest({ ...base, cwd }), cwd).toBeNull();
      expect(requestSchema({ ...base, cwd })).toBe(false);
    }
  });
  it('rejects an inconsistent observation, a bad given name and an out-of-range case number', () => {
    for (const observation of [
      { stdout: '', observed: true },
      { stdout: '', observed: false, canonical: '1' },
      { stdout: 1, observed: false },
      { observed: false },
    ]) {
      expect(parseReply({ v: 5, ...RESULT, observation }), JSON.stringify(observation)).toBeNull();
      expect(replySchema({ v: 5, ...RESULT, observation })).toBe(false);
    }
    const caseRun = VALID_REQUESTS.find((r) => (r as { id: string }).id === 'c-1') as Record<string, unknown>;
    for (const c of [{ n: 0 }, { n: 1001 }, { n: 1.5 }, { given_names: ['1x'] }, { given_names: ['a b'] }, { stdin_lines: [1] }, { extra: '' }, { files: [{ path: '../x', data: '', encoding: 'utf-8' }] }]) {
      expect(parseRequest({ ...caseRun, case: c }), JSON.stringify(c)).toBeNull();
      expect(requestSchema({ ...caseRun, case: c })).toBe(false);
    }
  });
  it('refuses a malformed release id, content hash, book or runner path', () => {
    const precache = VALID_REQUESTS.find((r) => (r as { type: string }).type === 'precache') as Record<string, unknown>;
    expect(parseRequest({ ...precache, release_id: 'A'.repeat(64) })).toBeNull();
    expect(parseRequest({ ...precache, content_hash: 'sha256:' + 'a'.repeat(64) })).toBeNull();
    expect(parseRequest({ ...precache, book: '../acsl' })).toBeNull();
    for (const path of ['x', '/../x', '/a/../b', '/.git', '//host/x', '/a?b', 'https://x/y']) {
      expect(parseRequest({ ...precache, files: [path] }), path).toBeNull();
    }
  });
});

describe('request to reply, end to end (cases-001: main.ts answers through versioned)', () => {
  const { v: _, ...unversioned } = { v: 5, ...RESULT, results: [], observation: { stdout: 'Gold\n', observed: false }, student_stdout: '', redefines: [], images: [{ png: 'aGk=', width: 1, height: 1 }], ran: 1, presence: [] };
  it('answers a version-5 request in version 5 with its observation, images and presence', () => {
    const req = parseRequest(VALID_REQUESTS.find((r) => (r as { id: string }).id === 'c-1'));
    expect(req?.v).toBe(5);
    const reply = versioned(unversioned as Unversioned, req!.v);
    expect(parseReply(reply)).not.toBeNull();
    expect(replySchema(reply)).toBe(true);
    expect(reply).toMatchObject({ v: 5, observation: { stdout: 'Gold\n', observed: false }, images: [{ width: 1 }], ran: 1, presence: [] });
  });
  it('answers a version-4 request in version 4, never with a version-5 field', () => {
    const req = parseRequest(VALID_REQUESTS.find((r) => (r as { id: string }).id === 'r-2'));
    expect(req?.v).toBe(4);
    const reply = versioned(unversioned as Unversioned, req!.v);
    expect(parseReply(reply)).not.toBeNull();
    expect(replySchema(reply)).toBe(true);
    expect(reply).toHaveProperty('v', 4);
    for (const key of ['observation', 'student_stdout', 'redefines', 'images', 'ran']) expect(reply).toHaveProperty(key);
    for (const key of ['problems', 'presence']) expect(reply).not.toHaveProperty(key);
    const ready = versioned({ type: 'ready', id: 'p', python: '3', pyodide: '0.27.8', isolated: true, boot_ms: 1 }, 4);
    expect(parseReply(ready)).toEqual({ v: 4, type: 'ready', id: 'p', python: '3', pyodide: '0.27.8', isolated: true, boot_ms: 1 });
  });
  it('answers a version-3 request in version 3, never with a newer field', () => {
    const req = parseRequest(VALID_REQUESTS.find((r) => (r as { id: string }).id === 'o-2'));
    const reply = versioned(unversioned as Unversioned, req!.v);
    expect([parseReply(reply) !== null, replySchema(reply)]).toEqual([true, true]);
    expect(reply).toHaveProperty('v', 3);
    for (const key of ['observation', 'student_stdout', 'redefines']) expect(reply).toHaveProperty(key);
    for (const key of ['images', 'ran', 'problems', 'presence']) expect(reply).not.toHaveProperty(key);
  });
  it('answers a version-2 request in version 2, never with a field of version 3 or 4', () => {
    const req = parseRequest(VALID_REQUESTS.find((r) => (r as { id: string }).id === 'r-v2'));
    expect(req?.v).toBe(2);
    const reply = versioned(unversioned as Unversioned, req!.v);
    expect(parseReply(reply)).toEqual({ v: 2, ...RESULT, results: [] });
    expect(replySchema(reply)).toBe(true);
  });
  it('passes version-mismatch through without a version', () => {
    const reply = versioned({ type: 'version-mismatch', id: 'x', supported: [...ACCEPTED_VERSIONS] } as Unversioned, 4);
    expect(reply).toEqual({ type: 'version-mismatch', id: 'x', supported: [2, 3, 4, 5] });
    expect(parseReply(reply)).not.toBeNull();
  });
});

describe('a case check needs its case and case number (cases-001 content review)', () => {
  const base = { v: 5, type: 'run', id: 'c-9', session: 'check-9', code: '', stdin: '', files: [], check: { kind: 'case' }, budget_ms: 5000 };
  it('rejects a case check with no case, or a case without n', () => {
    expect(parseRequest(base)).toBeNull();
    expect(parseRequest({ ...base, case: {} })).toBeNull();
    expect(parseRequest({ ...base, case: { given_block: 'x = 1\n' } })).toBeNull();
    expect(parseRequest({ ...base, case: { n: 1 } })).not.toBeNull();
  });
  it('still lets a Given-panel Run carry a case without n', () => {
    expect(parseRequest({ ...base, check: { kind: 'output', turtle: false }, case: { given_block: 'x = 1\n' } })).not.toBeNull();
  });
});
