#!/usr/bin/env node
/**
 * The scientific packages the runner serves (design 019 D1, plan aio-005 Phase A): the five names
 * of runner/packages.json, closed over the npm-pinned `pyodide-lock.json`.
 *
 * - Each file is downloaded once from Pyodide's official jsDelivr distribution, checked against the
 *   sha256 in the pinned lockfile (a mismatch fails the build) and kept in the git-ignored
 *   `build/pyodide-packages/<pin>/`. They are never committed. A complete cache needs no network.
 * - They are served from `/pyodide-packages/<pin>/`, beside a rewritten lockfile
 *   (`lock-<hash>.json`): only our packages, each `file_name` the absolute path of our copy, so
 *   `loadPyodide({indexURL, lockFileURL})` takes the core from one folder and wheels from the other.
 *
 * Usage (fill the cache): node runner/scripts/packages.ts
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { packageClosure } from '../../deploy/release.mjs';

const ROOT = join(import.meta.dirname, '..');
/** The command that fills the cache (named by the error of an incomplete one). */
export const FILL_COMMAND = 'node runner/scripts/packages.ts';

export interface LockPackage {
  name: string;
  file_name: string;
  sha256: string;
  depends: string[];
  imports: string[];
  [key: string]: unknown;
}
export interface Lock {
  info: { version: string; [key: string]: unknown };
  packages: Record<string, LockPackage>;
}
/** runner/packages.json: per name, the import names it provides and the modules a worker imports before it is sealed. */
export type PackageList = Record<string, { provides: string[]; modules: string[] }>;

export const readPackageList = (): PackageList => JSON.parse(readFileSync(join(ROOT, 'packages.json'), 'utf-8')) as PackageList;
export const readLock = (): Lock => JSON.parse(readFileSync(join(ROOT, 'node_modules', 'pyodide', 'pyodide-lock.json'), 'utf-8')) as Lock;
export const cacheDir = (pin: string): string => join(ROOT, '..', 'build', 'pyodide-packages', pin);

const sha256 = (data: Uint8Array | string) => createHash('sha256').update(data).digest('hex');

/** The lock entries of `names` and everything they depend on, by lock key, sorted. */
export function closeOver(lock: Lock, names: string[]): Record<string, LockPackage> {
  return Object.fromEntries(packageClosure(lock, names).map((key) => [key, lock.packages[key]!]));
}

/** `lock` with only `packages`, each file at `<base><file>`; and the name it is served under. */
export function rewriteLock(lock: Lock, packages: Record<string, LockPackage>, base: string): { name: string; text: string } {
  if (!/^\/.*\/$/.test(base)) throw new Error(`not an absolute folder: ${base}`);
  const rewritten = Object.fromEntries(Object.entries(packages).map(([key, p]) => [key, { ...p, file_name: `${base}${p.file_name}` }]));
  const text = `${JSON.stringify({ ...lock, packages: rewritten })}\n`;
  return { name: `lock-${sha256(text).slice(0, 12)}.json`, text };
}

export interface FillOptions {
  pin: string;
  dir: string;
  fetchFile?: (url: string) => Promise<Uint8Array>;
}

async function download(url: string): Promise<Uint8Array> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return new Uint8Array(await response.arrayBuffer());
}

/** Put every file of `packages` in the cache, verified; a file already there and correct is not fetched. */
export async function fillCache(packages: Record<string, LockPackage>, { pin, dir, fetchFile = download }: FillOptions): Promise<void> {
  const missing = Object.values(packages).filter((p) => {
    const file = join(dir, p.file_name);
    return !existsSync(file) || sha256(readFileSync(file)) !== p.sha256;
  });
  if (missing.length === 0) return;
  mkdirSync(dir, { recursive: true });
  const failed: string[] = [];
  let reason = '';
  for (const p of missing) {
    let data: Uint8Array;
    try {
      data = await fetchFile(`https://cdn.jsdelivr.net/pyodide/v${pin}/full/${p.file_name}`);
    } catch (error) {
      failed.push(p.file_name);
      reason = String(error instanceof Error ? error.message : error);
      continue;
    }
    const got = sha256(data);
    if (got !== p.sha256) throw new Error(`${p.file_name}: sha256 ${got}, but pyodide-lock.json has ${p.sha256}`);
    // Renamed into place, so an interrupted build leaves no partial file under the real name.
    const file = join(dir, p.file_name);
    writeFileSync(`${file}.part-${process.pid}`, data);
    renameSync(`${file}.part-${process.pid}`, file);
  }
  if (failed.length > 0) {
    throw new Error(`the Pyodide package cache ${dir} lacks ${failed.join(', ')} and they could not be downloaded (${reason}); with a network, run: ${FILL_COMMAND}`);
  }
}

if (process.argv[1] && import.meta.filename === process.argv[1]) {
  const lock = readLock();
  const packages = closeOver(lock, Object.keys(readPackageList()));
  const dir = cacheDir(lock.info.version);
  await fillCache(packages, { pin: lock.info.version, dir });
  console.log(`packages: ${Object.keys(packages).length} files verified in ${dir}`);
}
