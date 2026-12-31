/** Bringing the runner to the site's release before a download (src/lib/runner-update.ts). */
import { expect, it, vi } from 'vitest';
import { afterRefusal, runnerFor } from '../src/lib/runner-update';

const A = 'a'.repeat(64);
const B = 'b'.repeat(64);
const state = (active: string | null, waiting: string | null, installing = false) => ({ active, waiting, installing });
function client(...states: ReturnType<typeof state>[]) {
  let at = 0;
  return {
    state: vi.fn(async () => states[Math.min(at++, states.length - 1)]!),
    prepareActivate: vi.fn(async () => ({})),
  };
}
const run = (c: ReturnType<typeof client>, alone = true) => runnerFor(B, c as never, async () => alone, { stateMs: 2000, stepMs: 1000, capMs: 1000, pauseMs: 1 });

it('goes on when the runner is of this release', async () => {
  const c = client(state(B, null));
  expect(await run(c)).toBe('ready');
  expect(c.prepareActivate).not.toHaveBeenCalled();
});
it('has a waiting runner of this release take over when this is the only tab', async () => {
  const c = client(state(A, B), state(B, null));
  expect(await run(c)).toBe('ready');
  expect(c.prepareActivate).toHaveBeenCalledWith(B, 1000);
});
it('waits for one that is still installing', async () => {
  const c = client(state(A, null, true), state(A, null, true), state(A, B), state(B, null));
  expect(await run(c)).toBe('ready');
});
it('leaves it when another tab is open, when it does not take over, or when there is none', async () => {
  const other = client(state(A, B));
  expect(await run(other, false)).toBe('old');
  expect(other.prepareActivate).not.toHaveBeenCalled();
  const stuck = client(state(A, B));
  stuck.prepareActivate.mockRejectedValue(new Error('no answer'));
  expect(await run(stuck)).toBe('old');
  expect(await run(client(state(A, null)))).toBe('old');
});
it('lets the download itself decide when the runner cannot say', async () => {
  const c = client(state(null, null));
  expect(await run(c)).toBe('unsure');
  expect(c.state).toHaveBeenCalledWith(null, 2000);
  c.state.mockRejectedValue(new Error('no answer'));
  expect(await run(c)).toBe('unsure');
});
it('asks for a reload only when the runner is known to be of this release now', () => {
  expect((['ready', 'unsure', 'old'] as const).map(afterRefusal)).toEqual(['reload', 'tabs', 'tabs']);
});
