/**
 * What the two-runtime run calls the same (scripts/case-runs.ts, plan aio-006 Phase E), with a stand-in for
 * Python: verdicts case by case, the sets in every order, and a program that did not finish.
 */
import { describe, expect, it } from 'vitest';
import type { Answer } from '../scripts/browser-runs';
import { runItem, sameWords } from '../scripts/case-runs';
import { splitRows } from '../scripts/rows';
import type { ProgramCase } from '../src/envelope';
import type { HarnessOut } from '../src/worker';

const OUT: HarnessOut = { stdout: '', stderr: '', status: 'ok', results: [], session_new: true, truncated: false, segments: [] };
const verdict = (...rights: boolean[]) => rights.map((r): [string, 'right' | 'wrong', string] => ['value', r ? 'right' : 'wrong', '']);
const item = {
  key: 'b/u/p01/x#cases', salt: 'b/u/p01/x', digest: 'd', packages: ['numpy'], cwd: 'units/u/practice', files: [],
  program: { given: 'n = 1\n', placeholders: [], forbid: [{ banned: ['for'], scope: 'editor' }], sets: [{ set: 1 }, { set: 2 }], parts: [{ index: 0, observe: 'x', what: 'x' }] },
  cases: [{ n: 1, set: 1, part: 0, hash: '1:one' }, { n: 2, set: 2, part: 0, hash: '2:two' }],
  programs: [
    { name: 'reference', own: false, code: 'right', verdicts: verdict(true, true) },
    { name: 'zeros', own: false, code: 'zeros', verdicts: verdict(false, false) },
    { name: 'independent 1: us', own: true, code: 'right', verdicts: verdict(true, true) },
  ],
};
interface Asked { code: string; cases: ProgramCase[]; program: Record<string, unknown> }
/** Python that answers `right` programs with each set's word, others with a zero. */
const python = (asked: Asked[], change: (request: Asked, texts: string[]) => string[] = (_r, t) => t, out: Partial<HarnessOut> = {}) =>
  async (request: object): Promise<Answer> => {
    const r = request as Asked;
    asked.push(r);
    const texts = change(r, r.cases.map((c) => (r.code === 'right' ? ['', 'one', 'two'][c.set]! : '0')));
    const cases = texts.flatMap((text, index) => [{ index, outcome: { index: 0, status: 'value', text, detail: '' } }, { index, out: { ...OUT, ...out } }]);
    return { out: OUT, cases: cases as Answer['cases'], ms: 1 };
  };
const hash = (_salt: string, n: number, text: string) => `${n}:${text}`;
const wrongOf = async (run: ReturnType<typeof python>) => (await runItem(run, item, () => 's', hash)).wrong;

it('keeps the rows of the test cases apart from the blocks and solutions', () => {
  const row = { digest: 'd', result: 'ok' };
  expect(splitRows({ 'b/u/lesson/x': row, 'b/u/p01/x': row, 'b/u/p01/x#cases': row })).toEqual({ blocks: { 'b/u/lesson/x': row, 'b/u/p01/x': row }, cases: { 'b/u/p01/x#cases': row } });
});

it('excuses the reviewed differences in words, and no other', () => {
  const said = (type: string) => `This answer must be a plain Python \`int\`. Yours is \`${type}\`.`;
  expect(sameWords(said('numpy.int32'), said('numpy.int64'))).toBe(true);
  expect(sameWords(said('array of int32'), said('array of int64'))).toBe(true);
  expect(sameWords(said('numpy.int64'), said('numpy.int32'))).toBe(false); // never the other way round
  expect(sameWords(said('numpy.float32'), said('numpy.float64'))).toBe(false);
  expect(sameWords('', said('numpy.int64'))).toBe(false);
});

describe('one item in the browser\'s Python', () => {
  it('agrees when every case has its verdict; the reference also runs in reverse and set by set', async () => {
    const asked: Asked[] = [];
    expect(await wrongOf(python(asked))).toEqual([]);
    expect(asked.map((r) => [r.code, r.cases.map((c) => c.set).join()])).toEqual([['right', '1,2'], ['right', '2,1'], ['right', '1'], ['right', '2'], ['zeros', '1,2'], ['right', '1,2']]);
    // Only a student's own program runs under the Given code and the bans.
    expect(asked.map((r) => 'forbid' in r.program)).toEqual([false, false, false, false, false, true]);
  });

  it('differs when a wrong program passes, or a set depends on the one before', async () => {
    expect(await wrongOf(python([], (r, t) => (r.code === 'zeros' ? ['one', '0'] : t)))).toEqual(['zeros: case 1 (set 1): value right here, value wrong in CPython']);
    expect(await wrongOf(python([], (r, t) => (r.code === 'right' && r.cases[0]!.set === 2 ? t.map(() => 'other') : t)))).toEqual([
      'reference, in reverse: case 1 (set 1): value wrong here, value right in CPython',
      'reference, in reverse: case 2 (set 2): value wrong here, value right in CPython',
      'reference, set 2 alone: case 2 (set 2): value wrong here, value right in CPython',
    ]);
  });

  it('differs when the student is told something else, though the value and the verdict agree', async () => {
    const say = (detail: string): typeof item => ({ ...item, programs: item.programs.map((p) => (p.name === 'zeros' ? { ...p, verdicts: p.verdicts.map(([s, v]) => [s, v, detail]) } : p)) as typeof item.programs });
    const message = 'This answer must be a decimal number (`float`). Yours is `int`.';
    expect((await runItem(python([]), say(message), () => 's', hash)).wrong).toEqual([
      `zeros: case 1 (set 1): says "" here, "${message}" in CPython`,
      `zeros: case 2 (set 2): says "" here, "${message}" in CPython`,
    ]);
    expect((await runItem(python([]), say(''), () => 's', hash)).wrong).toEqual([]);
  });

  it('differs when a program did not finish, however right its answers were', async () => {
    const wrong = await wrongOf(python([], undefined, { status: 'error', stderr: 'Traceback\nNameError: x\n' }));
    expect(wrong[0]).toBe('reference: did not finish: NameError: x');
    expect((await runItem(async () => null, item, () => 's', hash)).wrong[0]).toBe('reference: did not end in time');
  });
});
