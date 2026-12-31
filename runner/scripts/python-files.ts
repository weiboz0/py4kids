/**
 * The Python files of the worker, by the name each has in its library folder (src/worker.ts writes the
 * same ones), for the scripts and tests that set up the harness in Pyodide under Node.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const PY = join(import.meta.dirname, '..', 'py');
const SHARED = join(import.meta.dirname, '..', '..', 'tools', 'aio');

export const pythonFiles = (): [name: string, source: string][] =>
  [
    ...['harness.py', 'fake_turtle.py', 'case_norm.py', 'process_state.py', 'program_runs.py', 'wide_ints.py'].map((name) => [name, PY] as const),
    ['case_program.py', SHARED] as const,
  ].map(([name, folder]) => [name, readFileSync(join(folder, name), 'utf-8')]);
