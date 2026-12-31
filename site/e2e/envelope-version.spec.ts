/**
 * Envelope versions across the real boundary (plans 105, cases-001 and aio-005 "Compatibility"):
 * the runner speaks version 4 and still serves version N−1 (3), answering each request in its own
 * version, which keeps a site page of the previous release working while the update handshake has
 * activated only the runner. A version-3 reply never carries the version-4 fields. Versions 1
 * (plan 104's, without `v`) and 2 (plan 105's) are dropped (the N−1 policy). A request newer than
 * the runner gets `version-mismatch`, and a newer page then speaks version N−1 to it.
 */
import { expect, test } from '@playwright/test';
import { RUNNER_URL } from './helpers/env';
import { openRunner } from './helpers/runner';

test('the runner answers version 3 in version 3 (runs, cases, offline messages), version 4 in version 4, drops versions 1 and 2, and answers a newer one with version-mismatch', async ({ page }) => {
  await openRunner(page, '/');
  const replies = await page.evaluate(async (runner) => {
    const iframe = document.querySelector<HTMLIFrameElement>('iframe')!;
    const got: Record<string, unknown>[] = [];
    window.addEventListener('message', (e: MessageEvent) => {
      if (e.origin === runner && e.source === iframe.contentWindow) got.push(e.data as Record<string, unknown>);
    });
    const send = (m: object) => iframe.contentWindow!.postMessage(m, runner);
    const run = { type: 'run', stdin: '', files: [], budget_ms: 5000 };
    send({ type: 'ping', id: 'v1-ping' });
    send({ v: 2, type: 'ping', id: 'v2-ping' });
    send({ v: 2, ...run, id: 'v2-run', session: 'v2-session', code: 'print(1)', check: null });
    send({ v: 3, type: 'ping', id: 'v3-ping' });
    send({ v: 3, ...run, id: 'v3-run', session: 'v3-session', code: 'print(6 * 7)\n5', check: null });
    send({
      v: 3,
      ...run,
      id: 'v3-case',
      session: 'check-v3case',
      code: 'print("Gold" if score >= 90 else "Silver")',
      check: { kind: 'case' },
      case: { n: 2, given_names: ['score'], given_block: 'score = 85\n' },
    });
    send({ v: 3, type: 'get-state', id: 'v3-state', book: null });
    // A version-3 message with a version-4 field is not an envelope.
    send({ v: 3, type: 'ping', id: 'v3-packages', packages: [] });
    send({ v: 4, type: 'ping', id: 'v4-ping', packages: [] });
    send({ v: 4, ...run, id: 'v4-run', session: 'v4-session', code: 'print(6 * 7)\n5', check: null, echo: true });
    send({ v: 5, type: 'ping', id: 'v5-ping' });
    const deadline = Date.now() + 60_000;
    while (got.length < 7 && Date.now() < deadline) await new Promise((r) => setTimeout(r, 100));
    // Give a (wrong) answer to the dropped requests a moment to arrive.
    await new Promise((r) => setTimeout(r, 500));
    return got;
  }, RUNNER_URL);
  const byId = new Map(replies.map((r) => [r.id as string, r]));
  for (const id of ['v1-ping', 'v2-ping', 'v2-run', 'v3-packages']) expect(byId.has(id), id).toBe(false);
  expect(byId.get('v3-ping')).toMatchObject({ v: 3, type: 'ready', isolated: true });
  expect(byId.get('v3-run')).toMatchObject({ v: 3, type: 'result', stdout: '42\n', status: 'ok' });
  for (const key of ['images', 'ran']) expect(byId.get('v3-run')).not.toHaveProperty(key);
  expect(byId.get('v3-case')).toMatchObject({ v: 3, type: 'result', status: 'ok', observation: { stdout: 'Silver\n', observed: false } });
  expect(byId.get('v3-state')).toMatchObject({ v: 3, type: 'state', record: null });
  expect(byId.get('v4-ping')).toMatchObject({ v: 4, type: 'ready' });
  expect(byId.get('v4-run')).toMatchObject({ v: 4, type: 'result', stdout: '42\n5\n' });
  expect(byId.get('v5-ping')).toEqual({ type: 'version-mismatch', id: 'v5-ping', supported: [3, 4] });
});
