/**
 * Replaying a lesson's earlier code before a block that needs it (src/scripts/lesson-run.ts). Pure, so
 * that it is tested without a browser.
 */
import type { ResultReply } from './runner-client';

type Outcome = Pick<ResultReply, 'status' | 'interrupts'>;

/** Did this run end before its code did? Then its session holds half of it, or nothing. */
export const cutShort = (r: Outcome): boolean => r.status === 'timeout' || r.status === 'interrupted' || r.interrupts === 'restart';

/** Run each key of `prelude` that has not been `ran`, in order, up to the first one cut short. */
export async function replay<R extends Outcome>(prelude: string[], ran: ReadonlySet<string>, exec: (key: string) => Promise<R>): Promise<{ count: number; failed: R | null }> {
  const missing = prelude.filter((key) => !ran.has(key));
  for (const key of missing) {
    const r = await exec(key);
    if (cutShort(r)) return { count: missing.length, failed: r };
  }
  return { count: missing.length, failed: null };
}

/** Why the block itself was not run. */
export const replayFailed = (r: Outcome): string =>
  `An earlier example this one needs ${r.status === 'timeout' ? 'ran out of time' : 'was stopped before it finished'}, so this one was not run. Run it again to try once more.`;

/**
 * What a student wrote in the scratch space of an exercise that could not run here, now that it can:
 * shown beside the editor until one of the `attempts` is a program of their own, not the untouched
 * starter. Null when there is nothing to show.
 */
export function earlierScratch(saved: string | null, starter: string, attempts: string[]): string | null {
  if (saved === null) return null;
  const text = (s: string) => s.replace(/\r\n?/g, '\n').trim();
  if (attempts.some((code) => text(code) !== text(starter))) return null;
  return text(saved) === '' || text(saved) === text(starter) ? null : saved;
}
