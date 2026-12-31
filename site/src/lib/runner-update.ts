/**
 * Bringing the runner to the site's release before a download (plan aio-005). The browser activates
 * each origin's service worker by itself, so after an update that was cut off the site can be ahead:
 * the old runner refuses a download for the new release, and would until every tab is closed. When
 * its new worker is there and this is the only tab, the page has it take over (the update
 * handshake's step for the runner).
 */
import { STEP_TIMEOUT_MS } from '../../../runner/src/offline';
import type { RunnerClient } from './runner-client';

const LIMITS = { stepMs: STEP_TIMEOUT_MS, capMs: 5 * 60_000, pauseMs: 1000 };

/** `old`: the runner is of another release, and stays so while this tab is open. */
export async function runnerFor(
  release: string,
  client: Pick<RunnerClient, 'state' | 'prepareActivate'>,
  alone: () => Promise<boolean>,
  { stepMs, capMs, pauseMs } = LIMITS,
): Promise<'ready' | 'old'> {
  const deadline = Date.now() + capMs;
  for (;;) {
    const state = await client.state(null, stepMs).catch(() => null);
    // It cannot say: the download decides.
    if (!state?.active || state.active === release) return 'ready';
    if (state.waiting === release && !state.installing) {
      if (!(await alone())) return 'old';
      return client.prepareActivate(release, stepMs).then(() => 'ready' as const, () => 'old' as const);
    }
    if (!state.installing || Date.now() >= deadline) return 'old';
    await new Promise((r) => setTimeout(r, pauseMs));
  }
}
