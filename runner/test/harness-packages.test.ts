/**
 * The harness with the real packages (design 019 D1, D11; plan aio-005 Phase B), in Pyodide under
 * Node: one process prepared as the worker prepares it (every package, the listed modules), then
 * runs through `harness.handle`. The wheels come from the build's cache
 * (`node runner/scripts/packages.ts` fills it). What only a browser can prove (the separate
 * folder, the refused hash, the seal) is in site/e2e/packages.spec.ts.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { loadPyodide, type PyodideInterface } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import { PACKAGE_NAMES } from '../src/envelope';
import { cacheDir, closeOver, fillCache, readLock, readPackageList } from '../scripts/packages';
import type { HarnessOut } from '../src/worker';

const PY = join(import.meta.dirname, '..', 'py');
const LIB = '/home/pyodide/py4kids-runner';
let py: PyodideInterface;
let handle: (request: string) => string;
let cases: { index: number; out: HarnessOut }[] = [];
let sessions = 0;

beforeAll(async () => {
  const lock = readLock();
  const dir = cacheDir(lock.info.version);
  const list = readPackageList();
  await fillCache(closeOver(lock, [...PACKAGE_NAMES]), { pin: lock.info.version, dir });
  py = await loadPyodide({ indexURL: join(import.meta.dirname, '..', 'node_modules', 'pyodide'), packageCacheDir: dir, stdout: () => {}, stderr: () => {} });
  await py.loadPackage([...PACKAGE_NAMES], { messageCallback: () => {} });
  py.FS.mkdirTree(LIB);
  for (const file of ['harness.py', 'fake_turtle.py', 'case_norm.py', 'process_state.py']) py.FS.writeFile(`${LIB}/${file}`, readFileSync(join(PY, file), 'utf-8'));
  py.runPython(`import sys\nsys.path.insert(0, "${LIB}")\nimport harness\nsys.path.remove("${LIB}")`);
  const harness = py.pyimport('harness');
  harness.prepare(JSON.stringify(PACKAGE_NAMES.flatMap((name) => list[name]!.modules)));
  handle = (request) => harness.handle_cases(request, (text: string) => cases.push(JSON.parse(text))) as string;
}, 240_000);

const run = (code: string, extra: object = {}): HarnessOut =>
  JSON.parse(handle(JSON.stringify({ session: `s${++sessions}`, code, stdin: '', files: [], check: null, case: null, packages: [...PACKAGE_NAMES], ...extra })));
/** A practice Run on the kept worker. */
const kept = (code: string, extra: object = {}) => run(code, { check: { kind: 'output', turtle: false }, isolate: true, ...extra });
function batch(code: string, list: object[], extra: object = {}) {
  cases = [];
  const result = run(code, { check: { kind: 'cases' }, cases: list, ...extra });
  return { result, cases };
}
const observed = (list: { out: HarnessOut }[]) => list.map((c) => c.out.observation ?? c.out.stderr);

describe('packages and their modules', () => {
  it('runs all five, and a listed module costs a run nothing', () => {
    const out = run('import numpy, pandas, scipy, sklearn, matplotlib\nprint(numpy.__version__, pandas.__version__, scipy.__version__, sklearn.__version__, matplotlib.__version__)');
    expect(out).toMatchObject({ status: 'ok', stdout: '2.0.2 2.2.3 1.14.1 1.6.1 3.8.4\n', stderr: '' });
    const fresh = run('import sys\nbefore = set(sys.modules)\nimport numpy as np, pandas as pd, matplotlib.pyplot as plt\nfrom sklearn.neighbors import KNeighborsClassifier\nprint(len(set(sys.modules) - before))');
    expect(fresh.stdout).toBe('0\n');
  });
});

describe('figures', () => {
  it('returns each open figure as PNG and closes it; plt.show() does nothing', () => {
    const out = run('import matplotlib.pyplot as plt\nplt.plot([1, 2])\nplt.show()\nfig, ax = plt.subplots(figsize=(3, 2))\nfig.show()\nprint("done")', { session: 'figs' });
    expect(out).toMatchObject({ status: 'ok', stdout: 'done\n', stderr: '' });
    expect(out.images).toHaveLength(2);
    for (const image of out.images!) {
      const png = Buffer.from(image.png, 'base64');
      expect(png.subarray(1, 4).toString()).toBe('PNG');
      expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([image.width, image.height]);
    }
    expect(out.images![0]!.width).toBeGreaterThan(out.images![1]!.width);
    // A figure left open by an earlier block is not shown again.
    const next = run('import matplotlib.pyplot as plt\nprint(plt.get_fignums())', { session: 'figs' });
    expect(next.stdout).toBe('[]\n');
    expect(next).not.toHaveProperty('images');
  });
  it('caps their number and their size, and counts the rest', () => {
    const many = run('import matplotlib.pyplot as plt\nfor i in range(8):\n    plt.figure(figsize=(1, 1))');
    expect(many.images).toHaveLength(6);
    expect(many).toMatchObject({ status: 'ok', stderr: '2 plots are not shown (a run shows at most 6 plots, 4 MB in all).\n' });
    const big = run('import matplotlib.pyplot as plt\nplt.subplots(figsize=(60, 20))[1].text(1.3, 0.5, "far outside", fontsize=99)');
    const { width, height } = big.images![0]!;
    expect(Math.max(width, height)).toBeLessThanOrEqual(1600);
    expect(Math.max(width, height)).toBeGreaterThan(1400);
    const heavy = run('import matplotlib.pyplot as plt, numpy as np\nfor i in range(2):\n    fig = plt.figure(figsize=(10, 10))\n    fig.figimage(np.random.rand(1000, 1000, 3))');
    expect(heavy.images).toHaveLength(1);
    expect(heavy.stderr).toMatch(/^1 plot is not shown/);
  });
  it('drops them for a silent replay, and reports an error while drawing', () => {
    const silent = run('import matplotlib.pyplot as plt\nplt.plot([1])', { figures: false, session: 'silent' });
    expect(silent).not.toHaveProperty('images');
    expect(run('print(plt.get_fignums())', { session: 'silent' }).stdout).toBe('[]\n');
    const broken = run('import matplotlib.pyplot as plt\nplt.title("$\\\\frac{$")');
    expect(broken.status).toBe('error');
    expect(broken.stderr).toContain('ValueError');
  });
  it('is interrupted while drawing, and closes them all the same', () => {
    const code = 'import matplotlib.figure, matplotlib.pyplot as plt\ndef stop(*args, **kwargs):\n    raise KeyboardInterrupt\nsaved = matplotlib.figure.Figure.savefig\nmatplotlib.figure.Figure.savefig = stop\nplt.plot([1])\nprint("ran")';
    const out = run(code, { session: 'stop' });
    expect(out).toMatchObject({ status: 'interrupted', stdout: 'ran\n' });
    expect(out).not.toHaveProperty('images');
    expect(run('matplotlib.figure.Figure.savefig = saved\nprint(plt.get_fignums())', { session: 'stop' }).stdout).toBe('[]\n');
  });
  it('shows the figures of a program that then failed', () => {
    const out = run('import matplotlib.pyplot as plt\nplt.plot([1])\n1 / 0');
    expect(out.status).toBe('error');
    expect(out.images).toHaveLength(1);
  });
});

describe('the kept worker (design 019 D11)', () => {
  const VANDAL = [
    'import os, sys, warnings, math, builtins, random',
    'import numpy as np, pandas as pd, matplotlib, matplotlib.pyplot as plt, sklearn',
    'os.environ["LEAK"] = "1"',
    'sys.path.insert(0, "/leak")',
    'sys.setrecursionlimit(500)',
    'np.seterr(all="raise")',
    'np.set_printoptions(precision=2)',
    'np.mean = lambda *a: "patched"',
    'np.linalg.norm = None',
    'math.pi = 3',
    'builtins.secret = 1',
    'pd.set_option("display.max_rows", 3)',
    'pd.DataFrame2 = 1',
    'matplotlib.rcParams["figure.figsize"] = (1, 1)',
    'matplotlib.rcParams["font.sans-serif"].append("Leak")',
    'warnings.simplefilter("error")',
    'sklearn.set_config(assume_finite=True)',
    'plt.figure()',
    'with open("leak.txt", "w") as f: f.write("x")',
    'import helper',
    'sys.modules["json"] = None',
  ].join('\n');
  const PROBE = [
    'import os, sys, warnings, math, builtins, json',
    'import numpy as np, pandas as pd, matplotlib, matplotlib.pyplot as plt, sklearn',
    'print("LEAK" in os.environ, "/leak" in sys.path, sys.getrecursionlimit() > 500)',
    'print(np.geterr()["divide"], np.get_printoptions()["precision"], np.mean([1, 3]), np.linalg.norm([3, 4]))',
    'print(math.pi > 3, hasattr(builtins, "secret"), pd.get_option("display.max_rows"), hasattr(pd, "DataFrame2"))',
    'print(matplotlib.rcParams["figure.figsize"], "Leak" in matplotlib.rcParams["font.sans-serif"], sklearn.get_config()["assume_finite"])',
    'print(warnings.filters[0][0] == "error", plt.get_fignums(), os.path.exists("leak.txt"), "helper" in sys.modules, json is not None)',
  ].join('\n');
  const CLEAN = 'False False True\nwarn 8 2.0 5.0\nTrue False 60 False\n[6.4, 4.8] False False\nFalse [] False False True\n';
  const helper = { path: 'helper.py', data: 'x = 1\n', encoding: 'utf-8' };

  it('undoes what a Run left behind before the next', () => {
    expect(kept(PROBE).stdout).toBe(CLEAN);
    expect(kept(VANDAL, { files: [helper] })).toMatchObject({ status: 'ok', stderr: '' });
    expect(kept(PROBE)).toMatchObject({ stdout: CLEAN, stderr: '', status: 'ok' });
  });
  it('undoes it between the cases of a check too, and reloads a module from each case\'s own folder', () => {
    const { result, cases: list } = batch(`if n == 1:\n${VANDAL.replace(/^/gm, '    ')}\nelse:\n${PROBE.replace(/^/gm, '    ')}`, [
      { n: 1, given_block: 'n = 1\n', files: [helper] },
      { n: 2, given_block: 'n = 2\n' },
    ]);
    expect(result.status).toBe('ok');
    expect(list.map((c) => [c.index, c.out.status, c.out.stderr])).toEqual([[0, 'ok', ''], [1, 'ok', '']]);
    expect(list[1]!.out.observation).toEqual({ stdout: CLEAN, observed: false });
    const two = batch('import helper\nprint(helper.x)', [1, 2].map((n) => ({ n, files: [{ ...helper, data: `x = ${n}\n` }] })));
    expect(two.cases.map((c) => c.out.stdout)).toEqual(['1\n', '2\n']);
  });
  it('seeds random and numpy.random with the case number, and otherwise afresh', () => {
    const code = 'import random\nimport numpy as np\nprint(random.random(), np.random.rand())';
    const { cases: one } = batch(code, [{ n: 7 }, { n: 8 }, { n: 7 }]);
    expect(one[0]!.out.stdout).toBe(one[2]!.out.stdout);
    expect(one[0]!.out.stdout).not.toBe(one[1]!.out.stdout);
    expect(one[0]!.out.stdout.trim()).toBe(run('import random\nimport numpy as np\nrandom.seed(7); np.random.seed(7)\nprint(random.random(), np.random.rand())').stdout.trim());
    expect(kept(code).stdout).not.toBe(kept(code).stdout);
  });
  it('puts back the contents of a library\'s own lists, dicts and sets, in the same objects', () => {
    const show = 'import numpy as np, scipy.constants as c, sklearn, matplotlib as mpl\nprint(len(np.__all__) > 400, "sin" in np.__all__, len(c.physical_constants) > 300, c.physical_constants["speed of light in vacuum"], "x" in c.physical_constants, len(np.sctypeDict) > 20)\nfrom numpy import *\nprint(float(sin(0.0)))';
    const clean = kept(show).stdout;
    expect(clean).toBe("True True True (299792458.0, 'm s^-1', 0.0) False True\n0.0\n");
    const spoil = 'import numpy as np, scipy.constants as c\nnp.__all__.clear()\nc.physical_constants.clear()\nc.physical_constants["x"] = 1\nnp.sctypeDict.clear()';
    expect(kept(spoil)).toMatchObject({ status: 'ok', stderr: '' });
    expect(kept(show)).toMatchObject({ stdout: clean, stderr: '' });
  });
  it('restores in little time', () => {
    const ms = Number(py.runPython('import time, harness\nt = time.perf_counter()\nfor _ in range(20): harness._HARNESS.state.restore("/nowhere")\n(time.perf_counter() - t) * 50'));
    console.log(`restore: ${ms.toFixed(1)} ms, ${py.runPython('len(harness._HARNESS.state.contents.saved)')} containers`);
    expect(ms).toBeLessThan(100);
  });
  it('gives the same observations in order, in reverse and alone', () => {
    const code = [
      'import numpy as np, pandas as pd, warnings',
      'from sklearn.linear_model import LinearRegression',
      'import scipy.stats',
      'np.set_printoptions(precision=n)',
      'X = np.random.rand(20, 2)',
      'model = LinearRegression().fit(X, X @ [n, 1.0])',
      'print(X[0], model.coef_.round(3), pd.Series([n]).sum(), round(scipy.stats.norm.cdf(n), 4))',
      'print(np.mean([]))',
    ].join('\n');
    const list = [1, 2, 3, 4].map((n) => ({ n, given_block: `n = ${n}\n`, observe: 'float(X.sum())' }));
    const forward = batch(code, list);
    expect(forward.cases.map((c) => c.out.status)).toEqual(['ok', 'ok', 'ok', 'ok']);
    const expected = observed(forward.cases);
    expect(observed(batch(code, [...list].reverse()).cases).reverse()).toEqual(expected);
    expect(list.map((c) => observed(batch(code, [c]).cases)[0])).toEqual(expected);
    // "Once per place" warnings come back for each case.
    expect(new Set(forward.cases.map((c) => c.out.stderr.includes('Mean of empty slice'))).size).toBe(1);
    expect(forward.cases[3]!.out.stderr).toContain('Mean of empty slice');
  });
  it('runs ten cases quickly once warm', () => {
    const start = performance.now();
    const { cases: list } = batch('import numpy as np\nprint(np.arange(n).sum())', Array.from({ length: 10 }, (_, i) => ({ n: i + 1, given_block: `n = ${i + 1}\n` })));
    const took = performance.now() - start;
    console.log(`ten warm numpy cases, all packages loaded (Node): ${Math.round(took)} ms`);
    expect(list).toHaveLength(10);
    expect(took).toBeLessThan(5000);
  });
});
