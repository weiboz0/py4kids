/**
 * The Python files of the worker, by the name each has in its library folder (src/worker.ts writes the
 * same ones), for the scripts and tests that set up the harness in Pyodide under Node.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const PY = join(import.meta.dirname, '..', 'py');

export const pythonFiles = (): [name: string, source: string][] =>
  ['harness.py', 'fake_turtle.py', 'case_norm.py', 'process_state.py', 'program_runs.py', 'wide_ints.py', 'case_program.py'].map((name) => [
    name,
    readFileSync(join(PY, name), 'utf-8'),
  ]);
