/**
 * The aio fixture bundle with code that runs (schema 3.4.0; plan aio-005 Phases D and E), written to
 * a folder of its own and loaded as any bundle is, schema check included:
 * - part 1: a numpy block, then a numpy and matplotlib one that replays it, both with a data file;
 * - part 2: a runnable block with no package, and a torch block, read-only;
 * - F1-p02 runs in its notebook's folder; F1-p04 is code that cannot, for no reason that may be said;
 *   F1-p05 needs torch.
 */
import { cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import type { EntryFile, Item, LessonPartData } from '../../src/lib/types';

export const RUN_UNIT = '01-F1-demo';
export const DATA = `files/${RUN_UNIT}/practice/data/rows.csv`;

export function runnableBundle(): string {
  const dir = join(mkdtempSync(join(tmpdir(), 'py4kids-aio-runs-')), 'aio-demo');
  cpSync(join(import.meta.dirname, '..', 'fixtures', 'bundles', 'aio-demo'), dir, { recursive: true });
  const path = join(dir, 'entries', `${RUN_UNIT}.json`);
  const entry = JSON.parse(readFileSync(path, 'utf-8')) as EntryFile;
  const [one, two] = (entry.lesson as { parts: LessonPartData[] }).parts as [LessonPartData, LessonPartData];
  const numpy = one.blocks[1]!;
  Object.assign(numpy, { runnable: true, packages: ['numpy'], files: [DATA] });
  one.blocks.push({ ...structuredClone(numpy), key: `aio-demo/${RUN_UNIT}/lesson/ov3`, code: 'import matplotlib.pyplot as plt\nplt.plot([1])\n', packages: ['matplotlib', 'numpy'], prelude: [numpy.key], needs_prelude: true });
  Object.assign(one, { cwd: `units/${RUN_UNIT}`, session: `${RUN_UNIT}-p1` });
  const plain = { ...structuredClone(numpy), key: `aio-demo/${RUN_UNIT}/01-arrays/s0`, code: 'x = 1\n', packages: [], files: [] };
  two.blocks.unshift(plain);
  Object.assign(two, { cwd: `units/${RUN_UNIT}/lessons`, session: `${RUN_UNIT}-p2` });
  two.blocks.find((b) => b.key.endsWith('/s2'))!.needs = ['torch'];
  const code = entry.items.find((i) => i.label === 'F1-p02')!;
  const readOnly = (label: string, needs: string[]): Item => ({ ...structuredClone(code), key: `aio-demo/${RUN_UNIT}/${label.slice(3)}/x1`, label, number: Number(label.slice(-1)), runnable: false, needs });
  entry.items.push(readOnly('F1-p04', []), readOnly('F1-p05', ['torch', 'torchvision']));
  Object.assign(code, { runnable: true, packages: ['numpy'], cwd: `units/${RUN_UNIT}/practice`, files: [DATA] });
  entry.packages = ['matplotlib', 'numpy'];
  entry.files = [DATA];
  writeFileSync(path, JSON.stringify(entry));
  mkdirSync(join(dir, 'files', RUN_UNIT, 'practice', 'data'), { recursive: true });
  writeFileSync(join(dir, DATA), 'a\n1\n');
  return dir;
}
