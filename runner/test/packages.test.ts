/** The packages in the build (plan aio-005 Phase A) and their loading in the worker (Phase B), without a network. */
import { createHash } from 'node:crypto';
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterAll, describe, expect, it } from 'vitest';
import { PACKAGE_NAMES, type PackageName } from '../src/envelope';
import { countingFetch, loadPackages, lockReachable, PackageError, progressCounter, type PackageTable } from '../src/packages';
import { closeOver, FILL_COMMAND, fillCache, readLock, readPackageList, rewriteLock, type LockPackage } from '../scripts/packages';

const work = mkdtempSync(join(tmpdir(), 'py4kids-packages-'));
afterAll(() => rmSync(work, { recursive: true, force: true }));
const sha = (text: string) => createHash('sha256').update(text).digest('hex');
const lock = readLock();

describe('the closed set', () => {
  it('is the five packages and what they depend on, from the pinned lockfile', () => {
    const list = readPackageList();
    expect(Object.keys(list).sort()).toEqual([...PACKAGE_NAMES]);
    const all = closeOver(lock, [...PACKAGE_NAMES]);
    expect(Object.keys(all)).toHaveLength(19);
    expect(Object.keys(closeOver(lock, ['numpy']))).toEqual(['numpy']);
    expect(Object.keys(closeOver(lock, ['scikit-learn']))).toEqual(['joblib', 'numpy', 'openblas', 'scikit-learn', 'scipy', 'threadpoolctl']);
    for (const [name, { provides, modules }] of Object.entries(list)) {
      expect([...lock.packages[name]!.imports].sort(), name).toEqual([...provides].sort());
      for (const module of modules) expect(provides, module).toContain(module.split('.')[0]);
    }
    expect(() => closeOver(lock, ['torch'])).toThrow(/no package torch/);
  });
  it('is what the harness names when one is missing', () => {
    const harness = readFileSync(join(import.meta.dirname, '..', 'py', 'harness.py'), 'utf-8');
    const table = /^PROVIDED_BY = \{\n([\s\S]*?)^\}/m.exec(harness)![1]!;
    const pairs = [...table.matchAll(/"([^"]+)": "([^"]+)"/g)].map((m) => [m[1], m[2]]);
    const expected = Object.entries(readPackageList()).flatMap(([name, { provides }]) => provides.map((p) => [p, name]));
    expect(pairs.sort()).toEqual(expected.sort());
  });
  it('has a lockfile of its own: only our packages, each at its absolute path, named by its content', () => {
    const packages = closeOver(lock, ['numpy']);
    const one = rewriteLock(lock, packages, '/pyodide-packages/0.27.8/');
    const text = JSON.parse(one.text);
    expect(Object.keys(text.packages)).toEqual(['numpy']);
    expect(text.packages.numpy).toEqual({ ...packages.numpy, file_name: `/pyodide-packages/0.27.8/${packages.numpy!.file_name}` });
    expect(text.info).toEqual(lock.info);
    expect(one.name).toBe(`lock-${sha(one.text).slice(0, 12)}.json`);
    expect(rewriteLock(lock, packages, '/pyodide-packages/0.27.8-b/').name).not.toBe(one.name);
  });
});

describe('the build cache', () => {
  const pkg = (name: string, data: string): LockPackage => ({ name, file_name: `${name}.whl`, sha256: sha(data), depends: [], imports: [name] });
  const packages = { a: pkg('a', 'AAA'), b: pkg('b', 'BBB') };
  const served = async (url: string) => new TextEncoder().encode(url.endsWith('/a.whl') ? 'AAA' : 'BBB');

  it('downloads each file once from the pinned distribution; a complete cache needs no network', async () => {
    const dir = join(work, 'one');
    const urls: string[] = [];
    const fetchFile = (url: string) => (urls.push(url), served(url));
    await fillCache(packages, { pin: '9.9.9', dir, fetchFile });
    expect(urls).toEqual(['a', 'b'].map((n) => `https://cdn.jsdelivr.net/pyodide/v9.9.9/full/${n}.whl`));
    await fillCache(packages, { pin: '9.9.9', dir, fetchFile: () => Promise.reject(new Error('no network')) });
    // A damaged file is fetched again.
    writeFileSync(join(dir, 'b.whl'), 'BB');
    await fillCache(packages, { pin: '9.9.9', dir, fetchFile });
    expect(urls).toHaveLength(3);
    expect(readFileSync(join(dir, 'b.whl'), 'utf-8')).toBe('BBB');
  });
  it('fails on a wrong sha256 and keeps nothing of it', async () => {
    const dir = join(work, 'two');
    await expect(fillCache({ a: packages.a }, { pin: '9', dir, fetchFile: async () => new TextEncoder().encode('evil') })).rejects.toThrow(/a\.whl: sha256 .* pyodide-lock\.json has/);
    expect(readdirSync(dir)).toEqual([]);
  });
  it('names the missing files and the command that fills it, without a network', async () => {
    const dir = join(work, 'three');
    const fetchFile = (url: string) => (url.endsWith('/a.whl') ? served(url) : Promise.reject(new Error('offline')));
    await expect(fillCache(packages, { pin: '9', dir, fetchFile })).rejects.toThrow(new RegExp(`lacks b\\.whl .*offline.*${FILL_COMMAND}`));
    expect(existsSync(join(dir, 'a.whl'))).toBe(true);
  });
});

describe('loading in the worker', () => {
  const NUMPY = 'n'.repeat(10);
  const table: PackageTable = {
    lock: '/p/lock-1.json',
    modules: Object.fromEntries(PACKAGE_NAMES.map((n) => [n, [n]])) as Record<PackageName, string[]>,
    closure: { ...(Object.fromEntries(PACKAGE_NAMES.map((n) => [n, [n]])) as Record<PackageName, string[]>), pandas: ['numpy', 'pandas'], numpy: ['numpy'] },
    files: { numpy: { name: 'numpy', url: '/p/numpy.whl', bytes: 10 }, pandas: { name: 'pandas', url: '/p/pandas.whl', bytes: 5 } },
  };
  const integrity = (text: string) => `sha256-${createHash('sha256').update(text).digest('base64')}`;
  /** As Pyodide's loadPackage: fetches with an integrity value, and only reports a failure. */
  function pyodide(scope: { fetch: typeof fetch }, expected: Record<string, string>) {
    const loadedPackages: Record<string, string> = {};
    return {
      loadedPackages,
      loadPackage: async (names: string[], options: { checkIntegrity: boolean; errorCallback: (m: string) => void }) => {
        expect(options.checkIntegrity).toBe(true);
        for (const name of new Set(names.flatMap((n) => table.closure[n as PackageName]))) {
          try {
            await (await scope.fetch(`/p/${name}.whl`, { integrity: integrity(expected[name]!) })).arrayBuffer();
            loadedPackages[name] = 'default channel';
          } catch (e) {
            options.errorCallback(String(e));
          }
        }
        return [];
      },
    } as never;
  }
  const scopeOf = (files: Record<string, string>) => ({
    fetch: (async (url: string) => (files[url] === undefined ? Promise.reject(new TypeError('Failed to fetch')) : new Response(files[url]))) as unknown as typeof fetch,
  });

  it('counts the bytes, dependencies included, and puts fetch back', async () => {
    const scope = scopeOf({ '/p/numpy.whl': NUMPY, '/p/pandas.whl': 'ppppp' });
    const native = scope.fetch;
    const seen: number[][] = [];
    await loadPackages(pyodide(scope, { numpy: NUMPY, pandas: 'ppppp' }), table, ['pandas'], scope, (...p) => seen.push(p));
    expect(seen[0]).toEqual([10, 15]);
    expect(seen.at(-1)).toEqual([15, 15]);
    expect(scope.fetch).toBe(native);
  });
  it('fails when a package is not in loadedPackages afterwards: loadPackage itself never throws', async () => {
    const lost = scopeOf({ '/p/numpy.whl': NUMPY });
    await expect(loadPackages(pyodide(lost, { numpy: NUMPY, pandas: 'p' }), table, ['pandas'], lost, () => {})).rejects.toThrow(/not loaded: pandas: .*Failed to fetch/);
    const wrong = scopeOf({ '/p/numpy.whl': 'tampered!!' });
    const loading = loadPackages(pyodide(wrong, { numpy: NUMPY }), table, ['numpy'], wrong, () => {});
    await expect(loading).rejects.toBeInstanceOf(PackageError);
    await expect(loading).rejects.toThrow(/integrity: \/p\/numpy\.whl/);
  });
  it('passes a failed response through, and never sends the integrity value to fetch', async () => {
    const seen: unknown[] = [];
    const counting = countingFetch(async (_url, init) => (seen.push(init), new Response('gone', { status: 404 })), () => {});
    expect((await counting('/x', { integrity: 'sha256-x', cache: 'no-store' })).status).toBe(404);
    expect(seen).toEqual([{ cache: 'no-store' }]);
  });
  it('fetches a file that does not match once more, past the cache, and counts it once', async () => {
    const modes: unknown[] = [];
    let counted = 0;
    const fetcher = async (_url: unknown, init?: RequestInit) => (modes.push(init?.cache), new Response(init?.cache === 'reload' ? NUMPY : 'damaged!!!'));
    const response = await countingFetch(fetcher, (n) => (counted += n))('/p/numpy.whl', { integrity: integrity(NUMPY) });
    expect(await response.text()).toBe(NUMPY);
    expect([modes, counted]).toEqual([[undefined, 'reload'], 10]);
  });
  it('reports growth only, at most every half second, and always the end', () => {
    let now = 0;
    const seen: number[] = [];
    const add = progressCounter(100, (loaded) => seen.push(loaded), () => now);
    add(10);
    now = 100;
    add(10);
    add(0);
    now = 600;
    add(10);
    now = 5000;
    add(0);
    add(70);
    expect(seen).toEqual([10, 30, 100]);
  });
  it('knows whether the lockfile is there', async () => {
    expect(await lockReachable(table, async () => new Response('{}'))).toBe(true);
    expect(await lockReachable(table, async () => new Response('', { status: 404 }))).toBe(false);
    expect(await lockReachable(table, () => Promise.reject(new TypeError('offline')))).toBe(false);
  });
});
