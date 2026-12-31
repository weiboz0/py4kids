/**
 * Envelope versions across the real boundary (plans 105, cases-001, aio-005 and aio-006
 * "Compatibility"): the runner speaks version 5 and still serves version N−1 (4), answering each
 * request in its own version, which keeps a site page of the previous release working while the
 * update handshake has activated only the runner. A version-4 reply never carries the version-5
 * fields. Versions 1 (plan 104's, without `v`), 2 and 3 are dropped (the N−1 policy). A request newer
 * than the runner gets `version-mismatch`, and a newer page then speaks version N−1 to it.
 */
import { expect, test } from '@playwright/test';
import { RUNNER_URL } from './helpers/env';
import { openRunner } from './helpers/runner';

test('the runner answers version 4 in version 4 (runs, cases, offline messages), version 5 in version 5, drops versions 1 to 3, and answers a newer one with version-mismatch', async ({ page }) => {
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
    for (const v of [2, 3]) {
      send({ v, type: 'ping', id: `v${v}-ping` });
      send({ v, ...run, id: `v${v}-run`, session: `v${v}-session`, code: 'print(1)', check: null });
    }
    send({ v: 4, type: 'ping', id: 'v4-ping', packages: [] });
    send({ v: 4, ...run, id: 'v4-run', session: 'v4-session', code: 'print(6 * 7)\n5', check: null, echo: true });
    send({
      v: 4,
      ...run,
      id: 'v4-case',
      session: 'check-v4case',
      code: 'print("Gold" if score >= 90 else "Silver")',
      check: { kind: 'case' },
      case: { n: 2, given_names: ['score'], given_block: 'score = 85\n' },
    });
    send({ v: 4, type: 'get-state', id: 'v4-state', book: null });
    const program = { ...run, code: 'x = n', check: { kind: 'cases' }, program: { given: 'n = 3\n' }, cases: [{ set: 1, parts: [{ index: 0, observe: 'x' }] }] };
    // A version-4 message with a version-5 field is not an envelope.
    send({ v: 4, ...program, id: 'v4-program', session: 'v4-program' });
    send({ v: 5, type: 'ping', id: 'v5-ping' });
    send({ v: 5, ...program, id: 'v5-program', session: 'v5-program' });
    send({ v: 6, type: 'ping', id: 'v6-ping' });
    const deadline = Date.now() + 60_000;
    while (got.length < 9 && Date.now() < deadline) await new Promise((r) => setTimeout(r, 100));
    // Give a (wrong) answer to the dropped requests a moment to arrive.
    await new Promise((r) => setTimeout(r, 500));
    return got;
  }, RUNNER_URL);
  const byId = new Map(replies.map((r) => [r.id as string, r])); // the last answer of each
  for (const id of ['v1-ping', 'v2-ping', 'v2-run', 'v3-ping', 'v3-run', 'v4-program']) expect(byId.has(id), id).toBe(false);
  expect(byId.get('v4-ping')).toMatchObject({ v: 4, type: 'ready', isolated: true });
  expect(byId.get('v4-run')).toMatchObject({ v: 4, type: 'result', stdout: '42\n5\n', status: 'ok' });
  for (const key of ['problems', 'presence']) expect(byId.get('v4-run')).not.toHaveProperty(key);
  expect(byId.get('v4-case')).toMatchObject({ v: 4, type: 'result', status: 'ok', observation: { stdout: 'Silver\n', observed: false } });
  expect(byId.get('v4-state')).toMatchObject({ v: 4, type: 'state', record: null });
  expect(byId.get('v5-ping')).toMatchObject({ v: 5, type: 'ready' });
  expect(replies.filter((r) => r.id === 'v5-program').map((r) => r.type)).toEqual(['part-result', 'case-result', 'result']);
  expect(byId.get('v5-program')).toMatchObject({ v: 5, status: 'ok', ran: 1, presence: [] });
  expect(byId.get('v6-ping')).toEqual({ type: 'version-mismatch', id: 'v6-ping', supported: [4, 5] });
});
