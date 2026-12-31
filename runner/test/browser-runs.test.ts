/** The two-runtime run's own guards (scripts/browser-runs.ts): the deadline and the contamination check. */
import { afterAll, beforeAll, expect, it } from 'vitest';
import { contaminated, Python } from '../scripts/browser-runs';

const python = new Python([], 3000);
const request = (code: string) => ({ stdin: '', case: null, session: 's', code, files: [], check: { kind: 'output', turtle: false }, packages: [], cwd: 'units/x', isolate: true });
beforeAll(async () => void (await python.run(request('1'))), 60_000);
afterAll(() => python.end());

it('ends a program that does not end, and runs the next one in a fresh Python', async () => {
  expect(await python.run(request('try:\n    while True: pass\nexcept BaseException:\n    pass'))).toBeNull();
  expect((await python.run(request('print(6 * 7)')))?.out).toMatchObject({ status: 'ok', stdout: '42\n' });
}, 60_000);

it('names the items whose cases are not the same in every order', async () => {
  const item = (key: string, code: string) => ({ key, code, cwd: 'units/x', packages: [], files: [] });
  const clean = item('clean', 'import random\nkept = globals().get("kept", 0) + 1\nprint(kept, random.random())');
  // What no reset undoes: an attribute of a class deep in the standard library.
  const leaks = item('leaks', 'import json.decoder as d\nd.JSONDecoder.count = getattr(d.JSONDecoder, "count", 0) + 1\nprint(d.JSONDecoder.count)');
  expect(await contaminated(python, [clean, leaks])).toEqual(['leaks']);
}, 60_000);
