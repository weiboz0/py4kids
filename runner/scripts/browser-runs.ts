#!/usr/bin/env node
/**
 * The browser-verified run (plan aio-005 Phases D and F; tools/aio/site_runnable.py writes its
 * jobs): every candidate lesson block and item solution of an aio book under Node with the runner's
 * own Pyodide, packages and harness.
 *
 * - A lesson part runs as the page runs it: its blocks in order in one session, in the part's folder,
 *   with a trailing expression shown. A block that fails is left out, as the page will leave it out,
 *   and the part starts again without it.
 * - An item's solution runs as a practice Run does, on a worker reset before each.
 * - One Python per package set, so that code using a package it does not declare fails here too.
 * - Each program has a deadline: one that does not end is a failure (`Timeout`), and Python starts
 *   afresh. A slow one is run once more before it counts as too slow.
 * - **Contamination** (Phase F): the solutions of the units in `MIXED` run as three cases in order, in
 *   reverse and alone, then each again after all the others. A difference fails the run, naming
 *   the items only.
 *
 * `--write` writes the rows of tools/aio/browser_runs.json (key, digest, result); `--check` compares
 * with them, writes nothing and fails on a difference (scripts/browser-runs.sh runs both). With `--write`, or
 * `--report`, it leaves a report beside the job file for review: the failures, and the blocks whose output or image count differs from the
 * notebook's stored one. An item's row and report line say `ok` or `failed`, never why.
 *
 * Usage: node runner/scripts/browser-runs.ts --write|--check [--report] <book>/build/browser-runs/<book>.jobs.json
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Worker } from 'node:worker_threads';
import type { Outcome, RunFile } from '../src/envelope.ts';
import type { HarnessOut } from '../src/worker.ts';
import { cacheDir, closeOver, fillCache, readLock, readPackageList } from './packages.ts';
import { splitRows } from './rows.ts';

/** The site's budget for a run with packages; this machine must stay well inside it. */
const SLOW_MS = 10_000;
/** A program that has not ended after this long never will. */
const DEADLINE_MS = 60_000;
/** The units whose solutions the contamination check mixes: plain numpy and plots, then every package and data files. */
const MIXED = /\/(01-F1|09-C4)-/;

interface Job {
  key: string;
  code: string;
  digest: string;
}
interface Block extends Job {
  stored: { output: string; images: number };
}
interface Jobs {
  book: string;
  rows: string;
  parts: { entry: string; cwd: string; packages: string[]; files: RunFile[]; blocks: Block[] }[];
  items: (Job & { cwd: string; packages: string[]; files: RunFile[] })[];
}
interface Row {
  digest: string;
  result: string;
}

/** One case of a `cases` request, as the harness gives it. */
interface CaseOut {
  index: number;
  out: HarnessOut;
}
export interface Answer {
  out: HarnessOut;
  /** Of a program check, each part's outcome as well. */
  cases: (CaseOut & { outcome?: Outcome })[];
  ms: number;
}

/** A Python holding exactly `packages`, in a thread (browser-python.ts) that ends with a program past its deadline. */
export class Python {
  private thread: Promise<Worker> | null = null;
  private readonly packages: string[];
  private readonly deadlineMs: number;
  constructor(packages: string[], deadlineMs = DEADLINE_MS) {
    this.packages = packages;
    this.deadlineMs = deadlineMs;
  }

  private async start(): Promise<Worker> {
    const thread = new Worker(join(import.meta.dirname, 'browser-python.ts'), { workerData: { packages: this.packages } });
    await new Promise<void>((resolve, reject) => {
      thread.once('message', () => resolve());
      thread.once('error', reject);
    });
    thread.removeAllListeners('error');
    return thread;
  }

  /** The answer to `request`; null when it did not end in time, or took Python with it (the next one gets a fresh Python). */
  async run(request: object): Promise<Answer | null> {
    const thread = await (this.thread ??= this.start());
    const answer = await new Promise<Answer | null>((resolve) => {
      const timer = setTimeout(() => resolve(null), this.deadlineMs);
      // (Not its message: it may quote a solution.)
      thread.once('error', () => (clearTimeout(timer), resolve(null)));
      thread.once('message', (message: Answer) => {
        clearTimeout(timer);
        thread.removeAllListeners('error');
        resolve(message);
      });
      thread.postMessage(JSON.stringify(request));
    });
    if (!answer) await this.end();
    return answer;
  }

  async end(): Promise<void> {
    const thread = this.thread;
    this.thread = null;
    await (await thread)?.terminate();
  }
}

/** The items of `items` whose cases are not the same in order, in reverse, alone, and after all the others. */
export async function contaminated(python: Python, items: Pick<Jobs['items'][number], 'key' | 'code' | 'cwd' | 'packages' | 'files'>[]): Promise<string[]> {
  let session = 0;
  const cases = async (item: (typeof items)[number], order: number[]): Promise<Record<number, string>> => {
    const { key: _key, ...rest } = item;
    const answer = await python.run({ ...base, ...rest, session: `c${++session}`, check: { kind: 'cases' }, cases: order.map((n) => ({ n })) });
    return Object.fromEntries((answer?.cases ?? []).map(({ index, out }) => [order[index]!, JSON.stringify([out.status, out.observation, out.stderr])]));
  };
  const bad = new Set<string>();
  const first: string[] = [];
  for (const item of items) {
    const inOrder = await cases(item, [1, 2, 3]);
    const reversed = await cases(item, [3, 2, 1]);
    for (const n of [1, 2, 3]) {
      const alone = (await cases(item, [n]))[n];
      if (alone === undefined || alone !== inOrder[n] || alone !== reversed[n]) bad.add(item.key);
      if (n === 1) first.push(alone ?? '');
    }
  }
  for (const [at, item] of [...items.entries()].reverse()) if ((await cases(item, [1]))[1] !== first[at]) bad.add(item.key);
  return [...bad].sort();
}

const base = { stdin: '', case: null };
/** `ok`, or the class of the exception a program ended with. */
const resultOf = (answer: Answer | null): string => {
  if (!answer) return 'Timeout';
  const { out, ms } = answer;
  if (out.status !== 'ok') return /^(\w+(?:\.\w+)*)(?::|$)/.exec(out.stderr.trim().split('\n').filter((l) => /^\S/.test(l) && !l.startsWith('This exercise')).at(-1) ?? '')?.[1] ?? 'Error';
  return ms > SLOW_MS ? 'TooSlow' : 'ok';
};
const lines = (text: string) =>
  text
    .replace(/\r\n?/g, '\n')
    .split('\n')
    .map((l) => l.trimEnd())
    .join('\n')
    .trim();

async function main(write: boolean, wantsReport: boolean, path: string): Promise<boolean> {
  const jobs = JSON.parse(readFileSync(path, 'utf-8')) as Jobs;
  const rows: Record<string, Row> = {};
  const report: string[] = [];
  const differs: string[] = [];
  const sets = new Map<string, { parts: Jobs['parts']; items: Jobs['items'] }>();
  const setOf = (packages: string[]) => {
    const key = packages.join(',');
    if (!sets.has(key)) sets.set(key, { parts: [], items: [] });
    return sets.get(key)!;
  };
  for (const part of jobs.parts) setOf(part.packages).parts.push(part);
  for (const item of jobs.items) setOf(item.packages).items.push(item);

  const lock = readLock();
  await fillCache(closeOver(lock, Object.keys(readPackageList())), { pin: lock.info.version, dir: cacheDir(lock.info.version) });
  let session = 0;
  let slowest = 0;
  for (const [key, { parts, items }] of sets) {
    const packages = key === '' ? [] : key.split(',');
    const started = Date.now();
    const python = new Python(packages);
    for (const part of parts) {
      const failed = new Set<string>();
      const slow = new Set<string>();
      // Again from the start after each failure, without the blocks that failed.
      for (let again = true; again; ) {
        again = false;
        session++;
        let first = true;
        for (const block of part.blocks) {
          if (failed.has(block.key)) continue;
          const answer = await python.run({ ...base, session: `p${session}`, code: block.code, files: part.files, check: null, packages, cwd: part.cwd, echo: true, ...(first ? { isolate: true } : {}) });
          first = false;
          const result = resultOf(answer);
          if (result === 'TooSlow' && !slow.has(block.key)) {
            slow.add(block.key);
            again = true;
            break;
          }
          slowest = Math.max(slowest, answer?.ms ?? 0);
          rows[block.key] = { digest: block.digest, result };
          if (!answer || result !== 'ok') {
            failed.add(block.key);
            report.push(`FAILED  ${block.key}: ${result}: ${(answer?.out.stderr ?? '').trim().split('\n').filter((l) => !l.startsWith('This exercise')).at(-1) ?? ''}`);
            again = true;
            break;
          }
          const { out } = answer;
          const images = out.images?.length ?? 0;
          const same = [out.stdout, out.stdout + out.stderr, out.stderr + out.stdout].some((text) => lines(text) === lines(block.stored.output));
          const at2 = differs.findIndex((d) => d.startsWith(`${block.key}\n`));
          if (at2 >= 0) differs.splice(at2, 1);
          if (!same || images !== block.stored.images) {
            differs.push(`${block.key}\n  images: ${images} here, ${block.stored.images} stored\n${same ? '' : `--- stored\n${block.stored.output.trimEnd()}\n--- here\n${out.stdout.trimEnd()}${out.stderr ? `\n--- here (stderr)\n${out.stderr.trimEnd()}` : ''}\n`}`);
          }
        }
      }
    }
    for (const item of items) {
      const request = () => ({ ...base, session: `i${++session}`, code: item.code, files: item.files, check: { kind: 'output', turtle: false }, packages, cwd: item.cwd, isolate: true });
      let answer = await python.run(request());
      if (resultOf(answer) === 'TooSlow') answer = await python.run(request());
      slowest = Math.max(slowest, answer?.ms ?? 0);
      const result = resultOf(answer) === 'ok' ? 'ok' : 'failed';
      rows[item.key] = { digest: item.digest, result };
      if (result !== 'ok') report.push(`FAILED  ${item.key} (an item)`);
    }
    await python.end();
    console.log(`${jobs.book}: [${key || 'no packages'}] ${parts.reduce((n, p) => n + p.blocks.length, 0)} blocks, ${items.length} items, ${((Date.now() - started) / 1000).toFixed(0)} s`);
  }

  // Only what passed: a solution that fails here is read-only on the site.
  const mixed = jobs.items.filter((item) => MIXED.test(item.key) && rows[item.key]!.result === 'ok');
  let contamination: string[] = [];
  if (mixed.length > 0) {
    const python = new Python([...new Set(mixed.flatMap((item) => item.packages))].sort());
    contamination = await contaminated(python, mixed);
    await python.end();
    console.log(`${jobs.book}: contamination: ${mixed.length} solutions in order, reversed and alone; ${contamination.length} differ`);
    for (const key of contamination) console.error(`FAIL: ${key}: its cases or Runs affect one another`);
  }

  // The test cases' rows are case-runs.ts's: they are kept as they are.
  const { blocks: old, cases } = splitRows(existsSync(jobs.rows) ? (JSON.parse(readFileSync(jobs.rows, 'utf-8')) as { rows: Record<string, Row> }).rows : {});
  const mine = Object.fromEntries(Object.entries(old).filter(([key]) => key.startsWith(`${jobs.book}/`)));
  const changed = [...new Set([...Object.keys(mine), ...Object.keys(rows)])].sort().filter((key) => mine[key]?.digest !== rows[key]?.digest || mine[key]?.result !== rows[key]?.result);
  const all = { ...Object.fromEntries(Object.entries(old).filter(([key]) => !key.startsWith(`${jobs.book}/`))), ...cases, ...rows };
  const sorted = Object.fromEntries(Object.entries(all).sort(([a], [b]) => (a < b ? -1 : 1)));
  // One row per line, so that a change reads well in review.
  const text = Object.entries(sorted).map(([key, row]) => `  ${JSON.stringify(key)}: ${JSON.stringify({ digest: row.digest, result: row.result })}`);
  if (write) writeFileSync(jobs.rows, `{"comment": "Written by runner/scripts/browser-runs.ts; see tools/aio/site_runnable.py.",\n "rows": {\n${text.join(',\n')}\n}}\n`);
  const ok = Object.values(rows).filter((r) => r.result === 'ok').length;
  const summary = `${jobs.book}: ${ok} of ${Object.keys(rows).length} ok; ${differs.length} blocks differ from the stored output; slowest ${(slowest / 1000).toFixed(1)} s`;
  console.log(summary);
  const out = path.replace(/\.jobs\.json$/, '.report.txt');
  if (wantsReport) writeFileSync(out, `${summary}\n\n${report.join('\n')}\n\nDIFFERENT OUTPUT\n\n${differs.join('\n')}\n`);
  if (wantsReport) console.log(`report: ${out}`);
  if (write || changed.length === 0) return contamination.length === 0;
  const say = (row: Row | undefined) => row?.result ?? 'no row';
  for (const key of changed) {
    const stale = mine[key] && rows[key] && mine[key].digest !== rows[key].digest ? ', for code that has changed' : '';
    console.error(`FAIL: ${key}: ${say(rows[key])} here, ${say(mine[key])} in tools/aio/browser_runs.json${stale}`);
  }
  console.error('If that is meant: scripts/browser-runs.sh --write, then read the report');
  return false;
}

if (process.argv[1] && import.meta.filename === process.argv[1]) {
  const [mode, ...rest] = process.argv.slice(2);
  const path = rest.at(-1);
  const report = rest.length === 2 && rest[0] === '--report';
  if ((mode !== '--write' && mode !== '--check') || (rest.length !== 1 && !report) || !path || !/(^|\/)build\/.*\.jobs\.json$/.test(path)) {
    console.error('usage: node runner/scripts/browser-runs.ts --write|--check [--report] <book>/build/browser-runs/<book>.jobs.json');
    process.exit(2);
  }
  process.exit((await main(mode === '--write', mode === '--write' || report, path)) ? 0 : 1);
}
