/**
 * Program checks in Pyodide with the real packages (plan aio-006 Phase A2): one process prepared as the
 * worker prepares it, `harness.handle_cases`, and the same `case_program.py` that the exporter runs.
 * Its golden n1 vectors run here too, so a value's text cannot depend on the runtime. What needs no
 * package is in tests/test_runner_programs.py.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { loadPyodide, type PyodideInterface } from 'pyodide';
import { beforeAll, describe, expect, it } from 'vitest';
import { packageSet, type Outcome, type ProgramCase, type ProgramPart } from '../src/envelope';
import { cacheDir, closeOver, fillCache, readLock, readPackageList } from '../scripts/packages';
import { pythonFiles } from '../scripts/python-files';
import type { HarnessOut } from '../src/worker';

const ROOT = join(import.meta.dirname, '..', '..');
const LIB = '/home/pyodide/py4kids-runner';
const PACKAGES = packageSet(['numpy', 'pandas', 'matplotlib', 'scikit-learn']);
let py: PyodideInterface;
let handle: (request: string) => string;
let seen: ({ index: number; outcome: Outcome } | { index: number; out: HarnessOut })[] = [];

beforeAll(async () => {
  const lock = readLock();
  const dir = cacheDir(lock.info.version);
  const list = readPackageList();
  await fillCache(closeOver(lock, PACKAGES), { pin: lock.info.version, dir });
  py = await loadPyodide({ indexURL: join(ROOT, 'runner', 'node_modules', 'pyodide'), packageCacheDir: dir, stdout: () => {}, stderr: () => {} });
  await py.loadPackage(PACKAGES, { messageCallback: () => {} });
  py.FS.mkdirTree(LIB);
  for (const [name, source] of pythonFiles()) py.FS.writeFile(`${LIB}/${name}`, source);
  py.runPython(`import sys\nsys.path.insert(0, "${LIB}")\nimport harness\nsys.path.remove("${LIB}")`);
  const harness = py.pyimport('harness');
  harness.prepare(JSON.stringify(PACKAGES.flatMap((name) => list[name]!.modules)));
  handle = (request) => harness.handle_cases(request, (text: string) => seen.push(JSON.parse(text))) as string;
}, 240_000);

const part = (index: number, observe: string, extra: Partial<ProgramPart> = {}): ProgramPart => ({ index, observe, ...extra });
function check(code: string, cases: ProgramCase[], given = '', extra: object = {}) {
  seen = [];
  const reply = JSON.parse(
    handle(JSON.stringify({ session: 'p', code, stdin: '', files: [], check: { kind: 'cases' }, case: null, cases, packages: PACKAGES, budget_ms: 5000, program: { given, ...extra } })),
  ) as HarnessOut;
  const outs = seen.flatMap((s) => ('out' in s ? [s.out] : []));
  return { reply, outs, texts: outs.map((out) => out.outcomes!.map((o) => o.text)) };
}

const GIVEN = 'import numpy as np\nSEED = 7\nrng = np.random.default_rng(SEED)\na = rng.normal(size=(4, 3))\n';
const seed = (set: number, source: string, parts: ProgramPart[]): ProgramCase => ({ set, parts, replace: [{ target: 'SEED', expected: '7', source }] });

describe('program checks with the real packages', () => {
  it('grades arrays, tables and models on every input set', () => {
    const code = [
      'import pandas as pd',
      'from sklearn.linear_model import LinearRegression',
      'centred = a - a.mean(axis=0)',
      'table = pd.DataFrame({"m": a.mean(axis=0)})',
      'model = LinearRegression().fit(a, a @ [1.0, 2.0, 3.0])',
      'print(np.random.rand() == np.random.rand())',
    ].join('\n');
    const parts = [part(0, 'centred.sum(axis=0)'), part(1, 'table'), part(2, 'model.coef_', { rounding: { digits: 4 } }), part(3, 'centred.shape', { strict: 'tuple' })];
    const { reply, texts, outs } = check(code, [{ set: 1, parts }, seed(2, '11', parts), seed(3, '12', parts)], GIVEN);
    expect(reply).toMatchObject({ status: 'ok', presence: [] });
    expect(outs.map((o) => [o.status, o.stdout, o.stderr])).toEqual(Array(3).fill(['ok', 'False\n', '']));
    for (const [sums, table, coef, shape] of texts) {
      expect(sums).toBe('number[3] [0, 0, 0]');
      expect(table).toMatch(/^frame index=number\[3\] \[0, 1, 2\] columns=text\[1\] \["m"\] \{number\[3\]/);
      expect(coef).toBe('number[3] [1, 2, 3]');
      expect(shape).toBe('number[2] [4, 3]');
    }
    expect(new Set(texts.map((t) => t[1])).size).toBe(3);
  });

  it('gives the same outcomes in order, in reverse and alone, and undoes what a program did to numpy', () => {
    const code = 'before = np.geterr()["divide"], np.get_printoptions()["precision"]\nnp.seterr(all="raise")\nnp.set_printoptions(precision=2)\nx = np.random.rand(3) + SEED\ndef f():\n    return np.random.rand()';
    const parts = [part(0, 'before'), part(1, 'x'), part(2, 'f()')];
    const cases = [2, 3, 4].map((set) => seed(set, String(set), parts));
    const forward = check(code, cases, GIVEN).texts;
    expect(forward.map((t) => t[0])).toEqual(Array(3).fill('text[2] ["warn", 8]'.replace('text[2]', 'mixed[2]')));
    expect(check(code, [...cases].reverse(), GIVEN).texts.reverse()).toEqual(forward);
    expect(cases.map((c) => check(code, [c], GIVEN).texts[0])).toEqual(forward);
  });

  it('lets every set import what adds a name to another module', () => {
    const code = 'from sklearn.experimental import enable_halving_search_cv\nfrom sklearn.model_selection import HalvingGridSearchCV\nx = SEED';
    const { texts } = check(code, [2, 3, 4].map((set) => seed(set, String(set), [part(0, 'x')])), GIVEN);
    expect(texts).toEqual([['2'], ['3'], ['4']]);
  });

  it('drops a library\'s own object under a name of the student\'s, and keeps what a late import added', () => {
    const marks = ['seen = hasattr(np, "marker")', 'if SEED < 4:', '    np.marker = np.linalg if SEED == 2 else np.mean'];
    const code = ['import scipy', 'import scipy.signal', ...marks, 'def f():\n    np.marker = np.linalg\n    return scipy.signal.find_peaks.__name__', 'def g():\n    return hasattr(np, "marker")'].join('\n');
    const parts = [part(0, 'seen'), part(1, 'f()'), part(2, 'g()')];
    for (let check_ = 0; check_ < 2; check_++) {
      const { texts } = check(code, [2, 3, 4].map((set) => seed(set, String(set), parts)), GIVEN);
      expect(texts.map((t) => t[0])).toEqual([0, 1, 2].map(() => 'False'));
      expect(texts.map((t) => t.slice(1))).toEqual([['"find_peaks"', 'True'], ['"find_peaks"', 'True'], ['"find_peaks"', 'False']]);
    }
  });

  it('keeps one argument set apart from the next, and shares their run', () => {
    const code = 'np.set_printoptions(precision=3)\ndef f(v):\n    seen = np.get_printoptions()["precision"], np.geterr()["over"]\n    np.set_printoptions(precision=1)\n    np.seterr(over="ignore")\n    v += 1\n    return v.sum(), *seen';
    const args = (set: number): ProgramCase => ({ set, arguments: [{ target: 'v', source: `np.arange(${set})` }], parts: [part(0, 'f(v)[0]'), part(1, 'f(v)[1:]')] });
    expect(check(code, [args(2), args(3)], GIVEN).texts).toEqual([['3', 'mixed[2] [3, "warn"]'], ['6', 'mixed[2] [3, "warn"]']]);
  });

  it('closes a program\'s figures and says which package is missing', () => {
    const figures = check('import matplotlib.pyplot as plt\nplt.plot([1])\nx = 1', [{ set: 1, parts: [part(0, 'x')] }]);
    expect(figures.reply).toMatchObject({ status: 'ok' });
    expect(py.runPython('import matplotlib.pyplot as plt\nlen(plt.get_fignums())')).toBe(0);
    const missing = check('import scipy.spatial.no_such\nx = 1', [{ set: 1, parts: [part(0, 'x')] }]);
    expect(missing.outs[0]!.outcomes).toMatchObject([{ status: 'not-reached' }]);
    expect(missing.outs[0]!.stderr).toContain('ModuleNotFoundError');
  });

  it('runs five sets of a numpy item quickly once warm', () => {
    const cases = Array.from({ length: 5 }, (_, i) => seed(i + 2, String(i), [part(0, 'a.sum()'), part(1, 'np.sort(a, axis=0)')]));
    const start = performance.now();
    expect(check('b = 1', cases, GIVEN).outs).toHaveLength(5);
    const took = performance.now() - start;
    console.log(`five warm sets, two parts each (Node): ${Math.round(took)} ms`);
    expect(took).toBeLessThan(5000);
  });

  it('writes the golden values as CPython does', () => {
    py.FS.writeFile('/vectors.json', readFileSync(join(ROOT, 'tools', 'aio', 'tests', 'fixtures', 'case_program_vectors.json'), 'utf-8'));
    const bad = py.runPython(`
import json, sys
from fractions import Fraction
import numpy as np, pandas as pd
cp = sys.modules["case_program"]
data, names, bad = json.load(open("/vectors.json")), {"np": np, "pd": pd, "Fraction": Fraction}, []
for row in data["n1"]:
    if (got := cp.n1(eval(row["value"], names), row.get("rounding"))) != row["text"]:
        bad.append([row["value"], got])
for row in data["risks"]:
    if [risk.kind for risk in cp.rounding_risks(eval(row["value"], names), row.get("rounding"))] != row["kinds"]:
        bad.append(row["value"])
for row in data["types"]:
    if (cp.type_problem(eval(row["value"], names), row.get("strict"), row.get("container")) is None) != row["passes"]:
        bad.append(row["value"])
json.dumps([len(data["n1"]), bad])
`) as string;
    const [count, wrong] = JSON.parse(bad) as [number, unknown[]];
    expect(count).toBeGreaterThan(80);
    expect(wrong).toEqual([]);
  });
});
