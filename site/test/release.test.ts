/**
 * Release identity (plan 105 Global constraints "Release identity", Phase D): `release_id` is a
 * sha256 over the sorted (path, sha256) list of every file of both dists except each
 * `release.json`, so it is reproducible, recomputable from the emitted files, and changes with any
 * one file; the 25 MiB per-file check; the release descriptions.
 */
import { spawnSync } from 'node:child_process';
import { appendFileSync, cpSync, existsSync, mkdirSync, mkdtempSync, openSync, closeSync, ftruncateSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterAll, describe, expect, it } from 'vitest';
import {
  computeReleaseId,
  describeRunner,
  describeSite,
  fileDigests,
  MAX_FILE_BYTES,
  oversized,
  packageClosure,
  packageFiles,
  RELEASE_FILE,
  writeRelease,
} from '../../deploy/release.mjs';

const SITE = join(import.meta.dirname, '..');
const RUNNER = join(SITE, '..', 'runner');
const scratch = join(SITE, 'node_modules', '.cache');
mkdirSync(scratch, { recursive: true });
const work = mkdtempSync(join(scratch, 'py4kids-release-'));
afterAll(() => rmSync(work, { recursive: true, force: true }));

function fakeDists(name: string): { site: string; runner: string } {
  const site = join(work, name, 'site');
  const runner = join(work, name, 'runner');
  const put = (path: string, text: string) => {
    mkdirSync(join(path, '..'), { recursive: true });
    writeFileSync(path, text);
  };
  put(join(site, 'index.html'), '<!doctype html><title>py4kids</title>');
  put(join(site, 'about', 'index.html'), '<p>about</p>');
  put(join(site, '_astro', 'a.B1c2D3e4.js'), 'console.log(1)');
  put(join(site, '_headers'), '/*\n  X: y\n');
  put(join(site, 'sw.js'), '// sw');
  put(join(site, 'demo', 'index.html'), '<body data-content-hash="sha256:x">');
  put(join(site, '_offline', 'demo.0123456789abcdef.json'), JSON.stringify({ book: 'demo', content_hash: 'ab', bytes: 3, count: 1, files: [] }));
  put(join(runner, 'index.html'), '<p>runner</p>');
  put(join(runner, 'assets', 'worker-0123456789ab.js'), 'onmessage=()=>{}');
  put(join(runner, 'pyodide', '0.27.8', 'pyodide.asm.wasm'), 'wasm');
  put(join(runner, 'sw.js'), '// runner sw');
  return { site, runner };
}

describe('release_id', () => {
  it('is the same for the same inputs, wherever they are and whenever they were written', () => {
    const a = fakeDists('a');
    const b = fakeDists('b');
    expect(computeReleaseId(a)).toBe(computeReleaseId(b));
    expect(computeReleaseId(a)).toMatch(/^[0-9a-f]{64}$/);
  });

  it('leaves out release.json, the one file that carries it (no circularity)', () => {
    const a = fakeDists('c');
    const before = computeReleaseId(a);
    const id = writeRelease(a);
    expect(id).toBe(before);
    expect(computeReleaseId(a)).toBe(before);
    expect(fileDigests([{ name: 'site', dir: a.site }]).map((d) => d.path)).not.toContain(`site/${RELEASE_FILE}`);
    // ...but a release.json anywhere else is an ordinary file.
    writeFileSync(join(a.site, 'about', RELEASE_FILE), '{}');
    expect(computeReleaseId(a)).not.toBe(before);
  });

  it('is recomputed from the emitted files to the id in both release.json files', () => {
    const a = fakeDists('d');
    const id = writeRelease(a);
    for (const dir of [a.site, a.runner]) expect(JSON.parse(readFileSync(join(dir, RELEASE_FILE), 'utf-8')).release_id).toBe(id);
    expect(computeReleaseId(a)).toBe(id);
  });

  it('changes when one runner file changes, is renamed, is added, or moves between the dists', () => {
    const a = fakeDists('e');
    const base = computeReleaseId(a);
    appendFileSync(join(a.runner, 'assets', 'worker-0123456789ab.js'), ';');
    const changed = computeReleaseId(a);
    expect(changed).not.toBe(base);
    const b = fakeDists('f');
    writeFileSync(join(b.runner, 'extra.txt'), '');
    expect(computeReleaseId(b)).not.toBe(base);
    const c = fakeDists('g');
    // The same bytes under the other dist's name are a different file list.
    cpSync(join(c.runner, 'index.html'), join(c.site, 'runner-copy.html'));
    expect(computeReleaseId(c)).not.toBe(base);
  });
});

describe('the 25 MiB check', () => {
  it('names a file over the limit, and writeRelease refuses the build', () => {
    const a = fakeDists('h');
    const big = join(a.runner, 'pyodide', '0.27.8', 'huge.bin');
    const fd = openSync(big, 'w');
    ftruncateSync(fd, MAX_FILE_BYTES + 1); // sparse: no 25 MiB written
    closeSync(fd);
    expect(oversized([{ name: 'runner', dir: a.runner }])).toEqual([{ path: 'runner/pyodide/0.27.8/huge.bin', bytes: MAX_FILE_BYTES + 1 }]);
    expect(() => writeRelease(a)).toThrow(/25 MiB.*huge\.bin/);
    expect(existsSync(join(a.site, RELEASE_FILE))).toBe(false);
    expect(MAX_FILE_BYTES).toBe(25 * 1024 * 1024);
  });
});

describe('the release descriptions', () => {
  it('describes the site shell (no book, Pagefind, manifest, sw.js or _headers) and the books', () => {
    const a = fakeDists('i');
    const site = describeSite(a.site);
    expect(site.shell.files.map((f) => f.url).sort()).toEqual(['/', '/_astro/a.B1c2D3e4.js', '/about/']);
    expect(site.shell.bytes).toBe(site.shell.files.reduce((n, f) => n + f.bytes, 0));
    expect(site.books.demo).toEqual({ content_hash: 'ab', bytes: 3, count: 1, manifest: '/_offline/demo.0123456789abcdef.json' });
  });
  it('describes the runner shell and its versioned Pyodide', () => {
    const a = fakeDists('j');
    const runner = describeRunner(a.runner);
    expect(runner.shell.files.map((f) => f.url).sort()).toEqual(['/', '/assets/worker-0123456789ab.js']);
    expect(runner.pyodide).toMatchObject({ dir: '0.27.8', cache: 'pyodide2-0.27.8', files: [{ url: '/pyodide/0.27.8/pyodide.asm.wasm', bytes: 4 }], bytes: 4 });
  });
});

describe('the scientific packages (plan aio-005 Phase A)', () => {
  /** The five names, with sizes that make every sum its own. */
  const DEPENDS: Record<string, string[]> = { numpy: [], pandas: ['numpy'], openblas: [], scipy: ['numpy', 'openblas'], 'scikit-learn': ['scipy'], matplotlib: ['numpy'] };
  const BYTES: Record<string, number> = { numpy: 1, pandas: 10, openblas: 100, scipy: 1000, 'scikit-learn': 10_000, matplotlib: 100_000 };
  function withPackages(name: string) {
    const dists = fakeDists(name);
    const dir = join(dists.runner, 'pyodide-packages', '0.27.8');
    mkdirSync(dir, { recursive: true });
    for (const [key, bytes] of Object.entries(BYTES)) writeFileSync(join(dir, `${key}.whl`), 'x'.repeat(bytes));
    const packages = Object.fromEntries(Object.entries(DEPENDS).map(([key, depends]) => [key, { depends, file_name: `/pyodide-packages/0.27.8/${key}.whl` }]));
    const lock = JSON.stringify({ packages });
    writeFileSync(join(dir, 'lock-0123456789ab.json'), lock);
    return { ...dists, dir, lock: lock.length };
  }

  it('are a section of their own, one set per name with its dependencies and the lockfile', () => {
    const a = withPackages('k');
    const runner = describeRunner(a.runner);
    expect(runner.packages).toMatchObject({ dir: '0.27.8', cache: 'packages2-0.27.8' });
    expect(Object.keys(runner.packages!.sets).sort()).toEqual(['matplotlib', 'numpy', 'pandas', 'scikit-learn', 'scipy']);
    expect(runner.packages!.sets.numpy).toEqual({
      files: [
        { url: '/pyodide-packages/0.27.8/lock-0123456789ab.json', bytes: a.lock },
        { url: '/pyodide-packages/0.27.8/numpy.whl', bytes: 1 },
      ],
      bytes: a.lock + 1,
    });
    expect(runner.packages!.sets['scikit-learn']!.bytes).toBe(a.lock + 11_101);
    for (const set of [runner.shell, runner.pyodide]) expect(set.files.some((f) => f.url.includes('packages'))).toBe(false);
    // Shared files count once.
    expect(packageFiles(runner.packages, ['pandas', 'scipy']).bytes).toBe(a.lock + 1111);
    expect(() => packageFiles(runner.packages, ['torch'])).toThrow(/no package torch/);
    expect(packageClosure({ packages: Object.fromEntries(Object.entries(DEPENDS).map(([k, depends]) => [k, { depends }])) }, ['scikit-learn'])).toEqual(['numpy', 'openblas', 'scikit-learn', 'scipy']);
  });
  it('give their size to a book that names some, and to no other', () => {
    const a = withPackages('l');
    const manifest = { content_hash: 'cd', bytes: 3, count: 1, files: [] };
    writeFileSync(join(a.site, '_offline', 'aio.0123456789abcdef.json'), JSON.stringify({ ...manifest, book: 'aio', packages: ['numpy', 'pandas'] }));
    writeRelease(a);
    const release = JSON.parse(readFileSync(join(a.site, RELEASE_FILE), 'utf-8'));
    expect(release.books.aio).toMatchObject({ bytes: 3, packages: ['numpy', 'pandas'], package_bytes: a.lock + 11 });
    expect(release.books.demo).toEqual({ content_hash: 'ab', bytes: 3, count: 1, manifest: '/_offline/demo.0123456789abcdef.json' });
    // The runner's own total is what every book's download needs: no packages in it.
    expect(release.runner.bytes).toBe(describeRunner(a.runner).shell.bytes + 4);
  });
  it('are refused when a file belongs to no set, or there are two folders or lockfiles', () => {
    const a = withPackages('m');
    writeFileSync(join(a.dir, 'stray.whl'), '');
    expect(() => describeRunner(a.runner)).toThrow(/in no package set: .*stray\.whl/);
    const b = withPackages('n');
    writeFileSync(join(b.dir, 'lock-ffffffffffff.json'), '{}');
    expect(() => describeRunner(b.runner)).toThrow(/exactly one lockfile/);
    const c = withPackages('o');
    mkdirSync(join(c.runner, 'pyodide-packages', 'other'));
    writeFileSync(join(c.runner, 'pyodide-packages', 'other', 'x'), '');
    expect(() => describeRunner(c.runner)).toThrow(/exactly one versioned directory/);
  });
  const built = join(RUNNER, 'dist');
  it.skipIf(!existsSync(join(built, 'index.html')))('are in the built runner: 19 files under the limit, and a lockfile', () => {
    const { packages, shell } = describeRunner(built);
    const all = packageFiles(packages, Object.keys(packages!.sets));
    expect(all.files).toHaveLength(20);
    expect(all.bytes).toBeGreaterThan(40_000_000);
    expect(oversized([{ name: 'runner', dir: built }])).toEqual([]);
    expect(shell.files.some((f) => /\.whl$/.test(f.url))).toBe(false);
  });
});

// The real build: the runner rebuilt twice from unchanged inputs gives the same id with the built
// site; one changed runner file gives another. Needs the runner's dependencies and a built site.
const realSite = join(SITE, 'dist');
const canBuildRunner = existsSync(join(RUNNER, 'node_modules', 'pyodide')) && existsSync(join(realSite, 'index.html'));

describe.skipIf(!canBuildRunner)('the real release (rebuilt runner)', () => {
  const build = (out: string) => {
    const run = spawnSync(process.execPath, [join(RUNNER, 'scripts', 'build.ts')], {
      cwd: RUNNER,
      env: { ...process.env, PY4KIDS_RUNNER_OUT: out },
      encoding: 'utf-8',
    });
    if (run.status !== 0) throw new Error(`runner build failed:\n${run.stdout}\n${run.stderr}`);
  };

  it('rebuilds to the same id, and one changed runner file changes it', () => {
    const one = join(work, 'runner-1');
    const two = join(work, 'runner-2');
    build(one);
    build(two);
    const id1 = computeReleaseId({ site: realSite, runner: one });
    expect(computeReleaseId({ site: realSite, runner: two })).toBe(id1);
    const worker = readdirSync(join(two, 'assets')).find((f) => f.startsWith('worker-'))!;
    appendFileSync(join(two, 'assets', worker), '\n');
    expect(computeReleaseId({ site: realSite, runner: two })).not.toBe(id1);
  }, 120_000);

  it.skipIf(!existsSync(join(realSite, RELEASE_FILE)) || !existsSync(join(RUNNER, 'dist', RELEASE_FILE)))(
    'recomputes the built release_id from site/dist and runner/dist',
    () => {
      const id = computeReleaseId({ site: realSite, runner: join(RUNNER, 'dist') });
      expect(JSON.parse(readFileSync(join(realSite, RELEASE_FILE), 'utf-8')).release_id).toBe(id);
      expect(JSON.parse(readFileSync(join(RUNNER, 'dist', RELEASE_FILE), 'utf-8')).release_id).toBe(id);
    },
  );
});
