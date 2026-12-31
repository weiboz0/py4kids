/** The runner's harness in a Python under Node, prepared as src/worker.ts prepares it (plan aio-006 Phase E). */
import { join } from 'node:path';
import { loadPyodide } from 'pyodide';
import type { Outcome } from '../src/envelope.ts';
import type { HarnessOut } from '../src/worker.ts';
import { cacheDir, closeOver, fillCache, readLock, readPackageList } from './packages.ts';
import { pythonFiles } from './python-files.ts';

const LIB = '/home/pyodide/py4kids-runner';
export type CaseMessage = { index: number; outcome: Outcome } | { index: number; out: HarnessOut };

/** A fresh Python holding exactly `packages`; the function runs one `cases` check in it. */
export async function bootCases(packages: string[]): Promise<(request: object, seen: (message: CaseMessage) => void) => HarnessOut> {
  const lock = readLock();
  const list = readPackageList();
  const dir = cacheDir(lock.info.version);
  await fillCache(closeOver(lock, Object.keys(list)), { pin: lock.info.version, dir });
  const py = await loadPyodide({ indexURL: join(import.meta.dirname, '..', 'node_modules', 'pyodide'), packageCacheDir: dir, stdout: () => {}, stderr: () => {} });
  if (packages.length > 0) await py.loadPackage(packages, { messageCallback: () => {} });
  py.FS.mkdirTree(LIB);
  for (const [name, source] of pythonFiles()) py.FS.writeFile(`${LIB}/${name}`, source);
  py.runPython(`import sys\nsys.path.insert(0, "${LIB}")\nimport harness\nsys.path.remove("${LIB}")`);
  const harness = py.pyimport('harness');
  harness.prepare(JSON.stringify(packages.flatMap((name) => list[name]!.modules)));
  return (request, seen) => JSON.parse(harness.handle_cases(JSON.stringify(request), (text: string) => seen(JSON.parse(text) as CaseMessage)) as string) as HarnessOut;
}
