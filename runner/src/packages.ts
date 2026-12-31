/**
 * Loading the scientific packages in a worker, before it is sealed (design 019 D1, plan aio-005
 * Phase B).
 *
 * `loadPackage` never throws: it reports a failed file through `errorCallback` and carries on, so
 * success is read from `loadedPackages`. For true byte progress the worker streams each package
 * file itself. A browser hands over a response with an `integrity` value only once it is complete,
 * so the value Pyodide passes (`checkIntegrity`, the lockfile's sha256) is checked here, over the
 * received bytes, instead of by `fetch`; a file that does not match is refused either way. It is
 * fetched once more first, past the service worker's cache, which may hold a damaged copy.
 */
import type { PyodideInterface } from 'pyodide';
import type { PackageName } from './envelope';

/** What scripts/build.ts knows about the packages it ships. */
export interface PackageTable {
  /** The rewritten lockfile's path. */
  lock: string;
  /** Per package: the modules imported before the seal. */
  modules: Record<PackageName, string[]>;
  /** Per package: the lock keys of it and everything it depends on. */
  closure: Record<PackageName, string[]>;
  /** Per lock key: the name in `loadedPackages`, the file and its size. */
  files: Record<string, { name: string; url: string; bytes: number }>;
}

/** The packages could not be loaded (their files are missing, refused, or do not import). */
export class PackageError extends Error {}

/** Progress is reported at most this often. */
export const PROGRESS_MS = 500;

export type Fetch = (input: string | URL | Request, init?: RequestInit) => Promise<Response>;

const base64 = (bytes: Uint8Array): string => btoa(String.fromCharCode(...bytes));

/** `fetch`, reading the body itself: `onBytes` counts each chunk, and an `integrity` is checked at the end. */
export function countingFetch(fetcher: Fetch, onBytes: (n: number) => void): Fetch {
  return async (input, init = {}) => {
    const { integrity, ...rest } = init;
    const first = await read(fetcher, input, rest, onBytes);
    if (first instanceof Response) return first;
    if (!integrity || (await digestOf(first.data)) === integrity) return first.response();
    // (Its bytes were counted already.)
    const again = await read(fetcher, input, { ...rest, cache: 'reload' }, () => {});
    if (again instanceof Response) return again;
    const digest = await digestOf(again.data);
    if (digest !== integrity) throw new TypeError(`integrity: ${String(input)} is ${digest}, expected ${integrity}`);
    return again.response();
  };
}

const digestOf = async (data: Uint8Array<ArrayBuffer>): Promise<string> => `sha256-${base64(new Uint8Array(await crypto.subtle.digest('SHA-256', data)))}`;

/** The whole body, with each chunk counted; a response without one is returned as it is. */
async function read(fetcher: Fetch, input: string | URL | Request, init: RequestInit, onBytes: (n: number) => void) {
  const response = await fetcher(input, init);
  if (!response.ok || !response.body) return response;
  const chunks: Uint8Array[] = [];
  let size = 0;
  const reader = response.body.getReader();
  for (let read = await reader.read(); !read.done; read = await reader.read()) {
    chunks.push(read.value);
    size += read.value.length;
    onBytes(read.value.length);
  }
  const data = new Uint8Array(size);
  let at = 0;
  for (const chunk of chunks) {
    data.set(chunk, at);
    at += chunk.length;
  }
  return { data, response: () => new Response(data, { status: response.status, headers: response.headers }) };
}

/** Calls `report(loaded, total)` when `add` has grown the count, at most every PROGRESS_MS. */
export function progressCounter(total: number, report: (loaded: number, total: number) => void, now: () => number = () => performance.now()) {
  let loaded = 0;
  let last = -Infinity;
  return (n: number): void => {
    if (n <= 0) return;
    loaded += n;
    if (now() - last < PROGRESS_MS && loaded < total) return;
    last = now();
    report(Math.min(loaded, total), total);
  };
}

/** Load `names` and their dependencies, verified; throws a `PackageError` unless every one is there. */
export async function loadPackages(
  pyodide: Pick<PyodideInterface, 'loadPackage' | 'loadedPackages'>,
  table: PackageTable,
  names: PackageName[],
  scope: { fetch: Fetch },
  onProgress: (loaded: number, total: number) => void,
): Promise<void> {
  const files = [...new Set(names.flatMap((name) => table.closure[name]))].map((key) => table.files[key]!);
  const errors: string[] = [];
  const native = scope.fetch;
  const count = progressCounter(files.reduce((n, f) => n + f.bytes, 0), onProgress);
  scope.fetch = countingFetch((input, init) => native.call(scope, input, init), count);
  try {
    await pyodide.loadPackage(names, { checkIntegrity: true, messageCallback: () => {}, errorCallback: (message) => errors.push(message) });
  } catch (error) {
    errors.push(String(error));
  } finally {
    scope.fetch = native;
  }
  const missing = files.filter((f) => !Object.hasOwn(pyodide.loadedPackages, f.name)).map((f) => f.name);
  if (missing.length > 0) throw new PackageError(`packages not loaded: ${missing.join(', ')}: ${errors.join('; ')}`);
}

/** Can the packages' lockfile be fetched? (Asked only after a failed boot, to name the cause.) */
export async function lockReachable(table: PackageTable, fetcher: Fetch = fetch): Promise<boolean> {
  try {
    return (await fetcher(table.lock)).ok;
  } catch {
    return false;
  }
}
