/**
 * Bringing the runner to the site's release before a download (plan aio-005). The browser activates
 * each origin's service worker by itself, so after an update that was cut off the site can be ahead:
 * the old runner refuses a download for the new release, and would until every tab is closed. When
 * its new worker is there and this is the only tab, the page has it take over (the update
 * handshake's step for the runner).
 */
import { STEP_TIMEOUT_MS } from '../../../runner/src/offline';
import type { RunnerClient } from './runner-client';

/** `stateMs`: the runner may have to load first, then read its own store. */
const LIMITS = { stateMs: 2 * STEP_TIMEOUT_MS, stepMs: STEP_TIMEOUT_MS, capMs: 5 * 60_000, pauseMs: 1000 };

/**
 * `ready`: the runner is of `release` now. `old`: it is of another one, and stays so while this tab is
 * open. `unsure`: it could not say, and the download decides.
 */
export type RunnerRelease = 'ready' | 'old' | 'unsure';

/**
 * What to ask of the student when the runner then does not understand the page: this page's connection
 * is still to the old runner page (a reload renews it), or the runner itself is old.
 */
export const afterRefusal = (runner: RunnerRelease): 'reload' | 'tabs' => (runner === 'ready' ? 'reload' : 'tabs');

export async function runnerFor(
  release: string,
  client: Pick<RunnerClient, 'state' | 'prepareActivate'>,
  alone: () => Promise<boolean>,
  { stateMs, stepMs, capMs, pauseMs } = LIMITS,
): Promise<RunnerRelease> {
  const deadline = Date.now() + capMs;
  for (;;) {
    const state = await client.state(null, stateMs).catch(() => null);
    if (!state?.active) return 'unsure';
    if (state.active === release) return 'ready';
    if (state.waiting === release && !state.installing) {
      if (!(await alone())) return 'old';
      return client.prepareActivate(release, stepMs).then(() => 'ready' as const, () => 'old' as const);
    }
    if (!state.installing || Date.now() >= deadline) return 'old';
    await new Promise((r) => setTimeout(r, pauseMs));
  }
}
