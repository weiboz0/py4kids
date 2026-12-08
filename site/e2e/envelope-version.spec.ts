/**
 * Envelope versions across the real boundary (plans 105 and cases-001 "Version skew"): the runner
 * speaks version 3 and still serves version N−1 (2), answering each request in its own version,
 * which keeps a site page of the previous release working while the update handshake has
 * activated only the runner. A version-2 reply never carries the version-3 fields. Version 1
 * (plan 104's, without `v`) is dropped (the N−1 policy). A request newer than the runner gets
 * `version-mismatch`, so a newer page asks for a reload.
 */
import { expect, test } from '@playwright/test';
import { RUNNER_URL } from './helpers/env';
import { openRunner } from './helpers/runner';

test('the runner answers version 2 in version 2, version 3 in version 3 (with a case), drops version 1, and answers a newer one with version-mismatch', async ({ page }) => {
  await openRunner(page, '/');
  const replies = await page.evaluate(async (runner) => {
    const iframe = document.querySelector<HTMLIFrameElement>('iframe')!;
    const got: Record<string, unknown>[] = [];
    window.addEventListener('message', (e: MessageEvent) => {
      if (e.origin === runner && e.source === iframe.contentWindow) got.push(e.data as Record<string, unknown>);
    });
    const send = (m: object) => iframe.contentWindow!.postMessage(m, runner);
    send({ type: 'ping', id: 'v1-ping' });
    send({ v: 2, type: 'ping', id: 'v2-ping' });
    send({ v: 2, type: 'run', id: 'v2-run', session: 'v2-session', code: 'print(6 * 7)', stdin: '', files: [], check: null, budget_ms: 5000 });
    send({ v: 3, type: 'ping', id: 'v3-ping' });
    send({
      v: 3,
      type: 'run',
      id: 'v3-case',
      session: 'check-v3case',
      code: 'print("Gold" if score >= 90 else "Silver")',
      stdin: '',
      files: [],
      check: { kind: 'case' },
      budget_ms: 5000,
      case: { n: 2, given_names: ['score'], given_block: 'score = 85\n' },
    });
    send({ v: 4, type: 'ping', id: 'v4-ping' });
    const deadline = Date.now() + 60_000;
    while (got.length < 5 && Date.now() < deadline) await new Promise((r) => setTimeout(r, 100));
    // Give a (wrong) answer to the version-1 ping a moment to arrive.
    await new Promise((r) => setTimeout(r, 500));
    return got;
  }, RUNNER_URL);
  const byId = new Map(replies.map((r) => [r.id as string, r]));
  expect(byId.has('v1-ping')).toBe(false);
  expect(byId.get('v2-ping')).toMatchObject({ v: 2, type: 'ready', isolated: true });
  expect(byId.get('v2-run')).toMatchObject({ v: 2, type: 'result', stdout: '42\n', status: 'ok' });
  for (const key of ['observation', 'student_stdout', 'redefines']) expect(byId.get('v2-run')).not.toHaveProperty(key);
  expect(byId.get('v3-ping')).toMatchObject({ v: 3, type: 'ready' });
  expect(byId.get('v3-case')).toMatchObject({ v: 3, type: 'result', status: 'ok', observation: { stdout: 'Silver\n', observed: false } });
  expect(byId.get('v4-ping')).toEqual({ type: 'version-mismatch', id: 'v4-ping', supported: [2, 3] });
});
