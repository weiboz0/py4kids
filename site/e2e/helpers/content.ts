/**
 * The exported bundles, read by the browser tests at test time (plan 104 Phase B) to pick real
 * items and to build programs whose correct output is known: the test is the only reader of a
 * hidden fixture's `.out` here, never the page.
 */
import { spawnSync } from 'node:child_process';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { SITE } from './env';
import { itemAnchors } from '../../src/lib/checks';
import type { EntryFile, Item } from '../../src/lib/types';

export const CONTENT = join(SITE, 'content');
export const REPO = join(SITE, '..');

export interface Found {
  book: string;
  entry: string;
  item: Item;
  /** `/<book>/<entry>/practice/`. */
  page: string;
  /** The item's anchor on its practice page (`itemAnchors`): `page + '#' + anchor` shows it (plan 106). */
  anchor: string;
}

/** Is `book` an aio book (`book.content_model: aio`, plan aio-003)? */
export function isAioBook(book: string): boolean {
  const data = JSON.parse(readFileSync(join(CONTENT, book, 'book.json'), 'utf-8')) as { book: { content_model?: string } };
  return data.book.content_model === 'aio';
}

/**
 * Every item of every exported book. The aio books' items (read-only, self-checked or MC; plan
 * aio-003) are left out unless `aio` is set: the py4kids suites pick their items from here and test
 * py4kids behaviour (Run, asserts, odd answers); e2e/aio.spec.ts picks the aio items.
 * In-class Try-its (plan tryit-001) are left out unless `tryits` is set: they are in their lesson's
 * reading view, not on the practice page `page` names; e2e/tryit.spec.ts picks them.
 */
export function allItems(options: { aio?: boolean; tryits?: boolean } = {}): Found[] {
  const out: Found[] = [];
  for (const book of readdirSync(CONTENT).sort()) {
    if (!options.aio && isAioBook(book)) continue;
    const dir = join(CONTENT, book, 'entries');
    for (const file of readdirSync(dir).sort()) {
      const entry = JSON.parse(readFileSync(join(dir, file), 'utf-8')) as EntryFile;
      const anchors = itemAnchors(entry.items);
      entry.items.forEach((item, i) => {
        if (!options.tryits && item.kind === 'try-it') return;
        out.push({ book, entry: entry.entry.id, item, page: `/${book}/${entry.entry.id}/practice/`, anchor: anchors[i]! });
      });
    }
  }
  return out;
}

/** The first matching item, or with `rank`, the matching item that ranks lowest. */
export function findItem(pred: (f: Found) => boolean, what: string, rank?: (f: Found) => number): Found {
  const matches = allItems().filter(pred);
  const found = rank ? matches.sort((a, b) => rank(a) - rank(b))[0] : matches[0];
  if (!found) throw new Error(`no item: ${what}`);
  return found;
}

/** A bundle file's text (`files/<entry>/...` under the book's bundle). */
export const bundleText = (book: string, path: string) => readFileSync(join(CONTENT, book, path), 'utf-8');

/** The fixture pairs of a fixtures item, in bundle order. */
export function fixturePairs(found: Found): { n: number; sample: boolean; input: string; output: string }[] {
  const check = found.item.check;
  if (check.kind !== 'fixtures') throw new Error(`${found.item.key} is not a fixtures item`);
  return check.cases.map((c) => ({ n: c.n, sample: c.sample, input: bundleText(found.book, c.in_file), output: bundleText(found.book, c.out_file) }));
}

/**
 * A Python program that answers each of the item's inputs with `answer(expected)` (a lookup
 * table from each case's input to a function of its expected output). The JSON text is passed as
 * a JSON string literal, which is also a valid Python string literal.
 */
export function lookupProgram(table: Record<string, string>): string {
  return ['import json, sys', `T = json.loads(${JSON.stringify(JSON.stringify(table))})`, 'sys.stdout.write(T.get(sys.stdin.read(), ""))', ''].join('\n');
}

/** `tools/judge.py`'s own `outputs_match` verdict (CPython), for parity. */
export function judgeMatch(actual: string, expected: string, lineExact: boolean): boolean {
  const script = 'import json, sys\nfrom tools.judge import outputs_match\na = json.load(sys.stdin)\nprint(outputs_match(a[0], a[1], line_exact=a[2]))';
  const result = spawnSync('uv', ['run', '--quiet', 'python', '-c', script], {
    cwd: REPO,
    input: JSON.stringify([actual, expected, lineExact]),
    encoding: 'utf-8',
  });
  if (result.status !== 0) throw new Error(`judge parity failed: ${result.stderr}`);
  return result.stdout.trim() === 'True';
}

/** Run a Python program under CPython (a predict item's program, read from the bundle). */
export function cpython(code: string): string {
  const result = spawnSync('uv', ['run', '--quiet', 'python', '-c', code], { cwd: REPO, encoding: 'utf-8' });
  if (result.status !== 0) throw new Error(`python failed: ${result.stderr}`);
  return result.stdout;
}
