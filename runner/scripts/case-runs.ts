#!/usr/bin/env node
/**
 * The two-runtime run of the aio items' test cases (plan aio-006 Phase E; tools/aio/case_runs.py writes
 * its jobs and says what is in them): every program under Node with the runner's own Pyodide, packages
 * and harness. An item is `ok` when each case of each program has the verdict that it has in CPython,
 * and its reference passes with its sets in order, in reverse and each alone.
 *
 * `--write` writes the items' rows (`<key>#cases`) into tools/aio/browser_runs.json; `--check` compares with
 * them and changes nothing. Both fail when an item is not `ok`. The report beside the job file says
 * which program and which cases; it may name an authored mistake, so it stays in build/.
 *
 * Usage: node runner/scripts/case-runs.ts --write|--check build/browser-runs/<book>.cases.json
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import type { Outcome, ProgramCase, ProgramPart, RunFile } from '../src/envelope.ts';
import { bootCases } from './boot.ts';

/** Design 019 D11's target for a Check on a warm page. */
const SLOW_MS = 10_000;

interface Program {
  name: string;
  /** Typed below the item's own Given code, as a student's; else a whole program. */
  own: boolean;
  code: string;
  /** Per case: its status, and whether its value is the right one. */
  verdicts: [string, 'right' | 'wrong'][];
}
interface Item {
  key: string;
  salt: string;
  digest: string;
  packages: string[];
  cwd: string;
  files: RunFile[];
  program: {
    given: string;
    placeholders: object[];
    sets: Omit<ProgramCase, 'parts'>[];
    parts: (ProgramPart & { what?: string })[];
    forbid?: object[];
    presence?: object[];
  };
  cases: { n: number; set: number; part: number; hash: string }[];
  programs: Program[];
}
interface Jobs {
  book: string;
  rows: string;
  items: Item[];
}
interface Row {
  digest: string;
  result: string;
}

type Run = Awaited<ReturnType<typeof bootCases>>;
/** The site's own `caseHash` of a value's text. */
export type Hash = (salt: string, n: number, text: string) => string | Promise<string>;

/** What of one item differs from CPython, a line each; and the time of its reference's whole Check. */
export async function runItem(run: Run, item: Item, session: () => string, hash: Hash): Promise<{ wrong: string[]; ms: number }> {
  const parts = new Map(item.program.parts.map(({ what: _what, ...part }) => [part.index, part]));
  const all = item.program.sets.map((one) => ({ ...one, parts: item.cases.filter((c) => c.set === one.set).map((c) => parts.get(c.part)!) }));
  const wrong: string[] = [];
  let ms = 0;
  const check = async (program: Program, sets: ProgramCase[], how = ''): Promise<void> => {
    const found = new Map<string, Outcome>();
    let stopped = '';
    const { given, placeholders, forbid, presence } = item.program;
    const out = run(
      {
        session: session(), code: program.code, stdin: '', files: item.files, check: { kind: 'cases' }, case: null, cases: sets, packages: item.packages, cwd: item.cwd, budget_ms: 20_000, isolate: true,
        program: program.own ? { given, placeholders, ...(forbid ? { forbid } : {}), ...(presence ? { presence } : {}) } : { given: '' },
      },
      (message) => {
        if ('outcome' in message) found.set(`${sets[message.index]!.set} ${message.outcome.index}`, message.outcome);
        // A change at the program's end that did not happen would look like the reference.
        else if (message.out.status !== 'ok' && !program.name.startsWith('mistake')) stopped ||= message.out.stderr.trim().split('\n').at(-1) ?? 'an error';
      },
    );
    const say = (what: string) => wrong.push(`${program.name}${how}: ${what}`);
    if (out.status !== 'ok') return void say(`ended with ${out.status}`);
    if (out.problems?.length) return void say(`was not run: ${out.problems.map((p) => `${p.kind} ${p.name}`).join(', ')}`);
    if (stopped !== '') return void say(`did not finish: ${stopped}`);
    const missing = (out.presence ?? []).filter((p) => p.status !== 'value').length;
    if (missing > 0) say(`${missing} required answers are not there`);
    for (const [at, c] of item.cases.entries()) {
      if (!sets.some((one) => one.set === c.set)) continue;
      const outcome = found.get(`${c.set} ${c.part}`);
      const same = outcome?.status === 'value' && (await hash(item.salt, c.n, outcome.text)) === c.hash;
      const here = `${outcome?.status ?? 'none'} ${same ? 'right' : 'wrong'}`;
      const there = program.verdicts[at]!.join(' ');
      if (here !== there) say(`case ${c.n} (set ${c.set}): ${here} here, ${there} in CPython`);
    }
  };
  for (const [at, program] of item.programs.entries()) {
    const started = performance.now();
    await check(program, all);
    if (at > 0) continue;
    ms = performance.now() - started;
    if (all.length > 1) {
      await check(program, [...all].reverse(), ', in reverse');
      for (const one of all) await check(program, [one], `, set ${one.set} alone`);
    }
  }
  return { wrong, ms };
}

async function main(write: boolean, path: string): Promise<boolean> {
  const { caseHash, frameObservation } = await import('../../site/src/lib/normalise.ts');
  const hash: Hash = (salt, n, text) => caseHash(salt, n, frameObservation('', true, text));
  const jobs = JSON.parse(readFileSync(path, 'utf-8')) as Jobs;
  const rows: Record<string, Row> = {};
  const report: string[] = [];
  let slowest = { key: '', ms: 0 };
  let sessions = 0;
  for (const packages of new Set(jobs.items.map((item) => item.packages.join(',')))) {
    const items = jobs.items.filter((item) => item.packages.join(',') === packages);
    const started = Date.now();
    const run = await bootCases(packages === '' ? [] : packages.split(','));
    for (const item of items) {
      const { wrong, ms } = await runItem(run, item, () => `c${++sessions}`, hash);
      if (ms > slowest.ms) slowest = { key: item.key, ms };
      rows[item.key] = { digest: item.digest, result: wrong.length === 0 ? 'ok' : 'failed' };
      if (wrong.length > 0) report.push(`FAILED  ${item.key}`, ...wrong.map((line) => `  ${line}`));
      if (ms > SLOW_MS) report.push(`SLOW    ${item.key}: a Check takes ${(ms / 1000).toFixed(1)} s`);
    }
    console.log(`${jobs.book}: [${packages || 'no packages'}] ${items.length} items, ${items.reduce((n, item) => n + item.programs.length, 0)} programs, ${((Date.now() - started) / 1000).toFixed(0)} s`);
  }

  const isMine = (key: string) => key.startsWith(`${jobs.book}/`) && key.endsWith('#cases');
  const old = existsSync(jobs.rows) ? (JSON.parse(readFileSync(jobs.rows, 'utf-8')) as { comment: string; rows: Record<string, Row> }) : { comment: '', rows: {} };
  const mine = Object.fromEntries(Object.entries(old.rows).filter(([key]) => isMine(key)));
  if (write) {
    const kept = { ...Object.fromEntries(Object.entries(old.rows).filter(([key]) => !isMine(key))), ...rows };
    const text = Object.entries(kept).sort(([a], [b]) => (a < b ? -1 : 1)).map(([key, row]) => `  ${JSON.stringify(key)}: ${JSON.stringify({ digest: row.digest, result: row.result })}`);
    writeFileSync(jobs.rows, `{"comment": ${JSON.stringify(old.comment)},\n "rows": {\n${text.join(',\n')}\n}}\n`);
  }
  const failed = Object.keys(rows).filter((key) => rows[key]!.result !== 'ok');
  const summary = `${jobs.book}: ${Object.keys(rows).length - failed.length} of ${Object.keys(rows).length} items with cases ok; the slowest Check ${(slowest.ms / 1000).toFixed(1)} s ${slowest.key}`;
  const out = path.replace(/\.json$/, '.report.txt');
  writeFileSync(out, `${summary}\n\n${report.join('\n')}\n`);
  console.log(`${summary}\nreport: ${out}`);
  for (const key of failed) console.error(`FAIL: ${key}: a program's verdicts differ from CPython's`);
  const stale = write ? [] : [...new Set([...Object.keys(mine), ...Object.keys(rows)])].filter((key) => mine[key]?.digest !== rows[key]?.digest || mine[key]?.result !== rows[key]?.result);
  for (const key of stale) console.error(`FAIL: ${key}: its row in tools/aio/browser_runs.json is ${mine[key] ? 'stale' : 'missing'}`);
  return failed.length === 0 && stale.length === 0;
}

if (process.argv[1] && import.meta.filename === process.argv[1]) {
  const [mode, path] = process.argv.slice(2);
  if ((mode !== '--write' && mode !== '--check') || !path?.endsWith('.cases.json')) {
    console.error('usage: node runner/scripts/case-runs.ts --write|--check build/browser-runs/<book>.cases.json');
    process.exit(2);
  }
  process.exit((await main(mode === '--write', path)) ? 0 : 1);
}
