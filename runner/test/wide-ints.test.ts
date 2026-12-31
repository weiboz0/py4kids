/**
 * 64-bit counts and positions in the browser's 32-bit Python (runner/py/wide_ints.py): the five functions
 * that refuse them, in Pyodide and prepared as the worker is; what NumPy itself says elsewhere; the hint
 * where a function cannot be replaced; and that a Python book's worker has none of it.
 */
import { join } from 'node:path';
import { loadPyodide, type PyodideInterface } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import { cacheDir, closeOver, fillCache, readLock, readPackageList } from '../scripts/packages';
import { pythonFiles } from '../scripts/python-files';
import type { HarnessOut } from '../src/worker';

const LIB = '/home/pyodide/py4kids-runner';
const PACKAGES = ['numpy', 'pandas', 'scikit-learn'];
async function python(prepared: boolean): Promise<{ py: PyodideInterface; run: (code: string, more?: object) => HarnessOut }> {
  const lock = readLock();
  const dir = cacheDir(lock.info.version);
  const list = readPackageList();
  await fillCache(closeOver(lock, PACKAGES), { pin: lock.info.version, dir });
  const py = await loadPyodide({ indexURL: join(import.meta.dirname, '..', 'node_modules', 'pyodide'), packageCacheDir: dir, stdout: () => {}, stderr: () => {} });
  await py.loadPackage(PACKAGES, { messageCallback: () => {} });
  py.FS.mkdirTree(LIB);
  for (const [name, source] of pythonFiles()) py.FS.writeFile(`${LIB}/${name}`, source);
  py.runPython(`import sys\nsys.path.insert(0, "${LIB}")\nimport harness\nsys.path.remove("${LIB}")`);
  const harness = py.pyimport('harness');
  if (prepared) harness.prepare(JSON.stringify(PACKAGES.flatMap((name) => list[name]!.modules)));
  let n = 0;
  return {
    py,
    run: (code, more = {}) => JSON.parse(harness.handle(JSON.stringify({ session: `w${++n}`, code, stdin: '', files: [], check: { kind: 'output', turtle: false }, case: null, budget_ms: 5000, ...(prepared ? { packages: PACKAGES } : {}), ...more })) as string) as HarnessOut,
  };
}
let aio: Awaited<ReturnType<typeof python>>;
let plain: Awaited<ReturnType<typeof python>>;
beforeAll(async () => {
  aio = await python(true);
  plain = await python(false);
}, 240_000);

const HEAD = 'import numpy as np, pandas as pd\nw = np.array([1, 2, 3, 1], dtype=np.int64)\nx = np.arange(12.0)\nBIG = 2**40\n';
/** What an expression gives, or its error, in one line each. */
const values = (where: typeof aio, list: string[]): string[] => {
  const out = where.run(`${HEAD}def show(f):\n    try:\n        r = f()\n        return f"{type(r).__name__} {getattr(r, 'dtype', '')} {np.asarray(r).tolist()}"\n    except Exception as e:\n        return f"{type(e).__name__}: {e}"\n${list.map((e) => `print(show(lambda: ${e}))`).join('\n')}`);
  expect(out.stderr).toBe('');
  return out.stdout.trimEnd().split('\n');
};
const HINT = "The browser's Python counts with 32-bit numbers, and yours have 64: write .astype(int) after the counts or positions.";

describe('the five functions with int64 counts or positions', () => {
  // Each beside the same call with NumPy's own integers, which was always right.
  const PAIRS = [
    'np.bincount(W)', 'np.bincount(W, weights=W)', 'np.bincount(W, [1.0, 2, 3, 4])', 'np.bincount(W, minlength=7)',
    'np.repeat(x[:4], W)', 'np.repeat([[1, 2], [3, 4]], W[:2], axis=1)', 'np.repeat("ab", W[1])', 'np.repeat(a=x[:4], repeats=W)', 'np.repeat(pd.Series([5, 6]), W[:2])',
    'np.take(x, W)', 'np.take(x, W[0])', 'np.take(x, -W)', 'np.take(x.reshape(3, 4), W, axis=1)', 'np.take([5, 6, 7, 8], indices=W)', 'np.take(x, W.reshape(2, 2))', 'np.take(x, W * 9, mode="wrap")', 'np.take(x, W * 9, mode="clip")',
    'np.choose(W - 1, [x[:4], x[4:8], x[8:]])', 'np.choose(W, [x[:4], -x[:4]], mode="wrap")', 'np.choose(W[0], [[1, 2], [3, 4]])',
    '(lambda y: (np.put(y, W, 7), y)[1])(x.copy())', '(lambda y: (np.put(y, -W, [7, 8]), y)[1])(x.copy())', '(lambda y: (np.put(y, W * 9, 7, mode="clip"), y)[1])(x.copy())',
  ];
  it('give what they give with the machine\'s own integers', () => {
    const own = values(aio, PAIRS.map((e) => e.replaceAll('W', 'w.astype(int)')));
    expect(own.filter((line) => /Error/.test(line))).toEqual([]);
    expect(values(aio, PAIRS.map((e) => e.replaceAll('W', 'w')))).toEqual(own);
    expect(values(aio, PAIRS.map((e) => e.replaceAll('W', 'w.astype(np.uint32)').replaceAll('-w.', '-w.astype(int).')))).toHaveLength(PAIRS.length);
  });

  it('take lists, single numbers and what rng.integers and pandas give', () => {
    expect(values(aio, ['np.bincount([1, 2, 2])', 'np.bincount([np.int64(1), np.int64(3)])', 'np.repeat(x[:2], [np.int64(2), 1])', 'np.repeat(x[:2], np.int64(2))', 'np.bincount(np.random.default_rng(1).integers(0, 3, 50)).sum()', 'np.bincount(pd.Series([0, 1, 1]))', 'np.bincount([])'])).toEqual([
      'ndarray int32 [0, 1, 2]', 'ndarray int32 [0, 1, 0, 1]', 'ndarray float64 [0.0, 0.0, 1.0]', 'ndarray float64 [0.0, 0.0, 1.0, 1.0]', 'int32 int32 50', 'ndarray int32 [1, 2]', 'ndarray int32 []',
    ]);
  });

  // The texts are NumPy's own on a 64-bit machine (2.5.3, checked by hand).
  it('say of a value beyond 32 bits, or below zero, what a 64-bit machine says', () => {
    const said: Record<string, string> = {
      'np.bincount([1, BIG])': 'MemoryError: Unable to allocate 8.00 TiB for an array with shape (1099511627777,) and data type int64',
      'np.bincount([1, BIG], weights=[1, 2])': 'MemoryError: Unable to allocate 8.00 TiB for an array with shape (1099511627777,) and data type float64',
      'np.bincount([1, BIG], weights=[1.0])': "ValueError: The weights and list don't have the same length.",
      'np.bincount([BIG, -BIG])': "ValueError: 'list' argument must have no negative elements",
      'np.bincount(-w)': "ValueError: 'list' argument must have no negative elements",
      'np.take(x, [1, 20, BIG])': 'IndexError: index 20 is out of bounds for axis 0 with size 12',
      'np.take(x, [1, BIG, 20])': 'IndexError: index 1099511627776 is out of bounds for axis 0 with size 12',
      'np.take(x, np.int64(-BIG))': 'IndexError: index -1099511627776 is out of bounds for axis 0 with size 12',
      'np.take(x.reshape(3, 4), [BIG], axis=-1)': 'IndexError: index 1099511627776 is out of bounds for axis 1 with size 4',
      'np.take(x, [BIG, -BIG], mode="clip")': 'ndarray float64 [11.0, 0.0]',
      'np.take(x, [BIG, -BIG], mode="wrap")': `ndarray float64 [${2 ** 40 % 12}.0, ${12 - (2 ** 40 % 12)}.0]`,
      '(lambda y: np.put(y, [1, BIG, 2], 7))(x.copy())': 'IndexError: index 1099511627776 is out of bounds for axis 0 with size 12',
      '(lambda y: (np.put(y, [BIG], 7, mode="clip"), y)[1])(x[:3].copy())': 'ndarray float64 [0.0, 1.0, 7.0]',
      'np.choose([0, BIG], [[1, 2], [3, 4]])': 'ValueError: invalid entry in choice array',
      'np.choose([0, -BIG], [[1, 2], [3, 4]], mode="clip")': 'ndarray int32 [1, 2]',
      'np.repeat(x[:2], [BIG, 1])': 'MemoryError: Unable to allocate 8.00 TiB for an array with shape (1099511627777,) and data type float64',
      'np.repeat(x, np.int64(BIG))': 'MemoryError: Unable to allocate 96.0 TiB for an array with shape (13194139533312,) and data type float64',
      'np.take(x, BIG)': 'IndexError: index 1099511627776 is out of bounds for axis 0 with size 12',
      'np.take(x, [np.int64(BIG)])': 'IndexError: index 1099511627776 is out of bounds for axis 0 with size 12',
      '(lambda y: np.put(y, np.int64(BIG), 7))(x.copy())': 'IndexError: index 1099511627776 is out of bounds for axis 0 with size 12',
      'np.choose(BIG, [1, 2])': 'ValueError: invalid entry in choice array',
      'np.take(x, [2**70])': 'OverflowError: Python int too large to convert to C long',
      'np.repeat(x[:2], [BIG, -1])': 'ValueError: repeats may not contain negative values.',
      'np.repeat(x[:2], [BIG, 1, 1])': 'ValueError: operands could not be broadcast together with shape (2,) (3,)',
    };
    expect(values(aio, Object.keys(said))).toEqual(Object.values(said));
    const put = aio.run(`${HEAD}try:\n    np.put(x, [1, BIG, 2], 7)\nexcept IndexError:\n    print(x[:3])`);
    expect(put.stdout).toBe('[0. 7. 2.]\n'); // up to the bad position, as elsewhere
  });

  it('say of an axis that is not there what NumPy says', () => {
    const none = (call: string) => [`${call}, axis=1)`, `${call}, axis=1, mode="clip")`, `${call}, axis=-2, mode="wrap")`];
    const list = [...none('np.take(np.arange(5.0), 35184372088839'), ...none('np.take(np.arange(5.0), np.int64(35184372088839)'), ...none('np.take(np.arange(5.0), np.uint64(BIG)'), ...none('np.take(np.arange(5.0), w * BIG')];
    expect(values(aio, list)).toEqual(list.map((e) => `AxisError: axis ${e.includes('-2') ? -2 : 1} is out of bounds for array of dimension 1`));
  });

  // As on a 64-bit machine (NumPy 2.5.3), which reads a single one as int64 or refuses it.
  // An array of them is refused by NumPy itself, there (`np.put`, `np.repeat`) and here.
  it('take a single unsigned 64-bit number as a 64-bit machine does', () => {
    const far = 'IndexError: index 1099511627776 is out of bounds for axis 0 with size 3';
    const said: Record<string, string> = {
      'np.take(x[:3], np.uint64(1))': 'float64 float64 1.0',
      'np.take(x[:3], np.uint64(BIG), mode="clip")': 'float64 float64 2.0',
      'np.take(x[:3], np.uint64(BIG), mode="wrap")': 'float64 float64 1.0',
      'np.take(x[:3], np.uint64(BIG))': far,
      'np.take(x[:3], np.uint64(2**63 + 5), mode="clip")': 'float64 float64 0.0',
      'np.take(x[:3], np.uint64(2**63 + 5))': 'IndexError: index -9223372036854775803 is out of bounds for axis 0 with size 3',
      '(lambda y: np.put(y, np.uint64(BIG), 7))(x[:3].copy())': far,
      '(lambda y: (np.put(y, np.uint64(BIG), 7, mode="clip"), y)[1])(x[:3].copy())': 'ndarray float64 [0.0, 1.0, 7.0]',
      'np.repeat(x[:3], np.uint64(BIG))': 'MemoryError: Unable to allocate 24.0 TiB for an array with shape (3298534883328,) and data type float64',
      'np.repeat(x[:3], np.uint64(2**63 + 5))': 'ValueError: negative dimensions are not allowed',
      'np.bincount(np.uint64(BIG))': 'ValueError: object of too small depth for desired array',
    };
    expect(values(aio, Object.keys(said))).toEqual(Object.values(said));
    expect(values(aio, ['np.choose(np.uint64(BIG), [1, 2])'])[0]).toMatch(/^TypeError: Cannot cast scalar from dtype\('uint64'\)/);
  });

  it('leave every other error, the name, the words and the signature as NumPy\'s', () => {
    const errors = ['np.bincount([1.5])', 'np.bincount()', 'np.take(x, 99)', 'np.take(x, "a")', 'np.repeat(x, 1, 2, 3, 4)', 'np.put([1], 0, 1)', 'np.choose(5, [1, 2])', 'np.repeat(x, 1.5)', 'np.bincount(np.array([1], dtype=np.uint64))'];
    expect(values(aio, errors)).toEqual(values(plain, errors));
    const about = ['bincount', 'repeat', 'take', 'choose', 'put'].map((f) => `(np.${f}.__name__, np.${f}.__module__, np.${f}.__doc__ is not None, str(inspect.signature(np.${f})) if "${f}" != "bincount" else "")`);
    const text = `import inspect\n${HEAD}${about.map((e) => `print(${e})`).join('\n')}`;
    expect(aio.run(text).stdout).toBe(plain.run(text).stdout);
  });

  it('do not show in a traceback, which is NumPy\'s own', () => {
    for (const line of ['np.take(x, 99)', 'np.bincount([[1, 2]])']) {
      const [a, b] = [aio, plain].map((where) => where.run(`${HEAD}def f():\n    return ${line}\nf()\n`).stderr);
      expect(a).toBe(b);
      expect(a).toContain('main.py", line 7');
    }
    const far = aio.run(`${HEAD}np.take(x, w * BIG)\n`).stderr;
    expect(far).toContain('index 1099511627776 is out of bounds');
    expect(far).not.toMatch(/wide_ints|During handling/);
  });

  it('are the worker\'s own NumPy: kept by every restore, and a student\'s change to them undone', () => {
    const run = (code: string) => aio.run(HEAD + code, { isolate: true }).stdout;
    expect(run('np.bincount = np.take = None\nprint(np.bincount)')).toBe('None\n');
    expect(run('print(np.bincount(w), np.take(x, w))')).toBe('[0 2 1 1] [1. 2. 3. 1.]\n');
    const seen: { outcome?: { text: string; detail: string } }[] = [];
    const harness = aio.py.pyimport('harness');
    const program = { given: 'import numpy as np\nw = np.array([1, 2, 1], dtype=np.int64)\n' };
    const parts = ['np.bincount(w)', 'f()', 'np.bincount(w)', 'w.repeat(w)'].map((observe, index) => ({ index, observe }));
    harness.handle_cases(JSON.stringify({ session: 'p', code: 'def f():\n    np.bincount = None\n    return 1\n', stdin: '', files: [], check: { kind: 'cases' }, case: null, cases: [{ set: 1, parts }], program, packages: PACKAGES, budget_ms: 5000 }), (text: string) => seen.push(JSON.parse(text)));
    const outcomes = seen.flatMap((s) => (s.outcome ? [s.outcome] : []));
    expect(outcomes.map((o) => o.text)).toEqual(['number[3] [0, 2, 1]', '1', 'number[3] [0, 2, 1]', '']);
    expect(outcomes[3]!.detail).toMatch(/^TypeError: Cannot cast .*'safe'.*\. The browser's Python counts/);
  });
});

describe('where NumPy cannot be replaced', () => {
  it('the one error gets a hint, whose advice works; no other error does', () => {
    for (const [bad, good] of [['x[:4].repeat(w)', 'x[:4].repeat(w.astype(int))'], ['x.take(w)', 'x.take(w.astype(int))'], ['np.add.reduceat(x, w)', 'np.add.reduceat(x, w.astype(int))'], ['pd.Series(x[:4]).repeat(w)', 'pd.Series(x[:4]).repeat(w.astype(int))']]) {
      const out = aio.run(`${HEAD}${bad}\n`);
      expect(out.stderr, bad).toMatch(/TypeError: Cannot cast array data from dtype\('int64'\) to dtype\('int32'\) according to the rule 'safe'\n/);
      expect(out.stderr.endsWith(`${HINT}\n`), bad).toBe(true);
      expect(aio.run(`${HEAD}${good}\n`).status, good).toBe('ok');
    }
    for (const other of ['np.array([1.5]).astype(int).repeat("a")', 'raise TypeError("no")', 'x[1.5]']) expect(aio.run(`${HEAD}${other}\n`).stderr).not.toContain('32-bit');
  });
});

describe('a Python book', () => {
  it('has a worker without any of it, and the same results to the byte', () => {
    expect(plain.py.runPython('import sys, harness\n("wide_ints" in sys.modules, sorted(harness._LIBRARY))').toString()).toBe('(False, [])');
    for (const code of ['print(sum([1, 2]))\nx = [1, 2][5]\n', 'def f(:\n', 'import nothing\n', 'raise ValueError("a") from KeyError("b")\n', 'try:\n    1 / 0\nexcept ZeroDivisionError:\n    raise TypeError("again")\n']) {
      const [a, b] = [aio, plain].map((where) => where.run(code));
      expect([a!.stdout, a!.stderr, a!.status], code).toEqual([b!.stdout, b!.stderr, b!.status]);
    }
  });
});
