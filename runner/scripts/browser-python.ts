/**
 * The thread browser-runs.ts runs its programs in: one Python under Node with the runner's own
 * Pyodide, packages and harness, prepared as src/worker.ts prepares it. A thread of its own, so that
 * a program that never ends can be ended with it.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parentPort, workerData } from 'node:worker_threads';
import { loadPyodide } from 'pyodide';
import { cacheDir, readLock, readPackageList } from './packages.ts';

const ROOT = join(import.meta.dirname, '..');
const LIB = '/home/pyodide/py4kids-runner';

const { packages } = workerData as { packages: string[] };
const list = readPackageList();
const py = await loadPyodide({ indexURL: join(ROOT, 'node_modules', 'pyodide'), packageCacheDir: cacheDir(readLock().info.version), stdout: () => {}, stderr: () => {} });
if (packages.length > 0) await py.loadPackage(packages, { messageCallback: () => {} });
py.FS.mkdirTree(LIB);
for (const file of ['harness.py', 'fake_turtle.py', 'case_norm.py', 'process_state.py']) py.FS.writeFile(`${LIB}/${file}`, readFileSync(join(ROOT, 'py', file), 'utf-8'));
py.runPython(`import sys\nsys.path.insert(0, "${LIB}")\nimport harness\nsys.path.remove("${LIB}")`);
const harness = py.pyimport('harness');
harness.prepare(JSON.stringify(packages.flatMap((name) => list[name]!.modules)));

parentPort!.on('message', (request: string) => {
  const cases: unknown[] = [];
  const started = performance.now();
  const out = JSON.parse(harness.handle_cases(request, (text: string) => cases.push(JSON.parse(text))) as string) as unknown;
  parentPort!.postMessage({ out, cases, ms: performance.now() - started });
});
parentPort!.postMessage('booted');
