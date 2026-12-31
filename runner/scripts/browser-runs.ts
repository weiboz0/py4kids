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
 *
 * `--write` writes the rows of tools/aio/browser_runs.json (key, digest, result); `--check` compares
 * with them, changes nothing and fails on a difference (scripts/browser-runs.sh runs both). Beside the job
 * file it leaves a report for review: the failures, and the blocks whose output or image count differs from the
 * notebook's stored one. An item's row and report line say `ok` or `failed`, never why.
 *
 * Usage: node runner/scripts/browser-runs.ts --write|--check <book>/build/browser-runs/<book>.jobs.json
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { loadPyodide } from 'pyodide';
import type { RunFile } from '../src/envelope.ts';
import type { HarnessOut } from '../src/worker.ts';
import { cacheDir, closeOver, fillCache, readLock, readPackageList } from './packages.ts';

const ROOT = join(import.meta.dirname, '..');
const LIB = '/home/pyodide/py4kids-runner';
/** The site's budget for a run with packages; this machine must stay well inside it. */
const SLOW_MS = 10_000;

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

/** The harness in a fresh Python holding exactly `packages`, prepared as src/worker.ts does. */
async function boot(packages: string[]): Promise<(request: object) => HarnessOut> {
  const lock = readLock();
  const list = readPackageList();
  const dir = cacheDir(lock.info.version);
  await fillCache(closeOver(lock, Object.keys(list)), { pin: lock.info.version, dir });
  const py = await loadPyodide({ indexURL: join(ROOT, 'node_modules', 'pyodide'), packageCacheDir: dir, stdout: () => {}, stderr: () => {} });
  if (packages.length > 0) await py.loadPackage(packages, { messageCallback: () => {} });
  py.FS.mkdirTree(LIB);
  for (const file of ['harness.py', 'fake_turtle.py', 'case_norm.py', 'process_state.py']) py.FS.writeFile(`${LIB}/${file}`, readFileSync(join(ROOT, 'py', file), 'utf-8'));
  py.runPython(`import sys\nsys.path.insert(0, "${LIB}")\nimport harness\nsys.path.remove("${LIB}")`);
  const harness = py.pyimport('harness');
  harness.prepare(JSON.stringify(packages.flatMap((name) => list[name]!.modules)));
  return (request) => JSON.parse(harness.handle(JSON.stringify(request)) as string) as HarnessOut;
}

const base = { stdin: '', case: null };
/** `ok`, or the class of the exception a program ended with. */
const resultOf = (out: HarnessOut, ms: number): string => {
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

async function main(write: boolean, path: string): Promise<boolean> {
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

  let session = 0;
  let slowest = 0;
  for (const [key, { parts, items }] of sets) {
    const packages = key === '' ? [] : key.split(',');
    const started = Date.now();
    const run = await boot(packages);
    for (const part of parts) {
      const failed = new Set<string>();
      // Again from the start after each failure, without the blocks that failed.
      for (let again = true; again; ) {
        again = false;
        session++;
        let first = true;
        for (const block of part.blocks) {
          if (failed.has(block.key)) continue;
          const at = performance.now();
          const out = run({ ...base, session: `p${session}`, code: block.code, files: part.files, check: null, packages, cwd: part.cwd, echo: true, ...(first ? { isolate: true } : {}) });
          const ms = performance.now() - at;
          slowest = Math.max(slowest, ms);
          first = false;
          const result = resultOf(out, ms);
          rows[block.key] = { digest: block.digest, result };
          if (result !== 'ok') {
            failed.add(block.key);
            report.push(`FAILED  ${block.key}: ${result}: ${out.stderr.trim().split('\n').filter((l) => !l.startsWith('This exercise')).at(-1) ?? ''}`);
            again = true;
            break;
          }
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
      const at = performance.now();
      const out = run({ ...base, session: `i${++session}`, code: item.code, files: item.files, check: { kind: 'output', turtle: false }, packages, cwd: item.cwd, isolate: true });
      const ms = performance.now() - at;
      slowest = Math.max(slowest, ms);
      const result = resultOf(out, ms) === 'ok' ? 'ok' : 'failed';
      rows[item.key] = { digest: item.digest, result };
      if (result !== 'ok') report.push(`FAILED  ${item.key} (an item)`);
    }
    console.log(`${jobs.book}: [${key || 'no packages'}] ${parts.reduce((n, p) => n + p.blocks.length, 0)} blocks, ${items.length} items, ${((Date.now() - started) / 1000).toFixed(0)} s`);
  }

  const old = existsSync(jobs.rows) ? (JSON.parse(readFileSync(jobs.rows, 'utf-8')) as { rows: Record<string, Row> }).rows : {};
  const mine = Object.fromEntries(Object.entries(old).filter(([key]) => key.startsWith(`${jobs.book}/`)));
  const changed = [...new Set([...Object.keys(mine), ...Object.keys(rows)])].sort().filter((key) => mine[key]?.digest !== rows[key]?.digest || mine[key]?.result !== rows[key]?.result);
  const all = { ...Object.fromEntries(Object.entries(old).filter(([key]) => !key.startsWith(`${jobs.book}/`))), ...rows };
  const sorted = Object.fromEntries(Object.entries(all).sort(([a], [b]) => (a < b ? -1 : 1)));
  // One row per line, so that a change reads well in review.
  const text = Object.entries(sorted).map(([key, row]) => `  ${JSON.stringify(key)}: ${JSON.stringify({ digest: row.digest, result: row.result })}`);
  if (write) writeFileSync(jobs.rows, `{"comment": "Written by runner/scripts/browser-runs.ts; see tools/aio/site_runnable.py.",\n "rows": {\n${text.join(',\n')}\n}}\n`);
  const ok = Object.values(rows).filter((r) => r.result === 'ok').length;
  const summary = `${jobs.book}: ${ok} of ${Object.keys(rows).length} ok; ${differs.length} blocks differ from the stored output; slowest ${(slowest / 1000).toFixed(1)} s`;
  const out = path.replace(/\.jobs\.json$/, '.report.txt');
  writeFileSync(out, `${summary}\n\n${report.join('\n')}\n\nDIFFERENT OUTPUT\n\n${differs.join('\n')}\n`);
  console.log(`${summary}\nreport: ${out}`);
  if (write || changed.length === 0) return true;
  const say = (row: Row | undefined) => row?.result ?? 'no row';
  for (const key of changed) {
    const stale = mine[key] && rows[key] && mine[key].digest !== rows[key].digest ? ', for code that has changed' : '';
    console.error(`FAIL: ${key}: ${say(rows[key])} here, ${say(mine[key])} in tools/aio/browser_runs.json${stale}`);
  }
  console.error('If that is meant: scripts/browser-runs.sh --write, then read the report');
  return false;
}

if (process.argv[1] && import.meta.filename === process.argv[1]) {
  const [mode, path] = process.argv.slice(2);
  if ((mode !== '--write' && mode !== '--check') || !path?.endsWith('.jobs.json')) {
    console.error('usage: node runner/scripts/browser-runs.ts --write|--check <book>/build/browser-runs/<book>.jobs.json');
    process.exit(2);
  }
  process.exit((await main(mode === '--write', path)) ? 0 : 1);
}
