/**
 * Envelope versions across the real boundary (plans 105, cases-001, aio-005 and aio-006
 * "Compatibility"): the runner speaks version 5 and still serves 4 and 3, answering each request in its own
 * version, which keeps older site pages working: those of a saved book stay until it is opened again
 * online. An older reply never carries a newer version's fields. A request of any other version, older
 * (1, plan 104's, has no `v`) or newer, gets `version-mismatch`; a page then speaks the highest version
 * that both know.
 */
import { expect, test } from '@playwright/test';
import { RUNNER_URL } from './helpers/env';
import { openRunner } from './helpers/runner';

test('the runner answers versions 3, 4 and 5 each in its own version (runs, cases, offline messages), and any other with version-mismatch', async ({ page }) => {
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
    send({ v: 2, ...run, id: 'v2-run', session: 'v2-session', code: 'print(1)', check: null });
    send({ v: 3, type: 'ping', id: 'v3-ping' });
    send({ v: 3, ...run, id: 'v3-run', session: 'v3-session', code: 'print(1)', check: null });
    send({ v: 3, ...run, id: 'v3-case', session: 'check-v3case', code: 'print(int(input()) + 1)', check: { kind: 'case' }, case: { n: 2, stdin_lines: ['4'] } });
    // A version-3 message with a version-4 field is not an envelope.
    send({ v: 3, type: 'ping', id: 'v3-packages', packages: [] });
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
    while (got.length < 14 && Date.now() < deadline) await new Promise((r) => setTimeout(r, 100));
    // Give a (wrong) answer to the dropped requests a moment to arrive.
    await new Promise((r) => setTimeout(r, 500));
    return got;
  }, RUNNER_URL);
  const byId = new Map(replies.map((r) => [r.id as string, r])); // the last answer of each
  for (const id of ['v3-packages', 'v4-program']) expect(byId.has(id), id).toBe(false);
  for (const id of ['v1-ping', 'v2-run', 'v6-ping']) expect(byId.get(id)).toEqual({ type: 'version-mismatch', id, supported: [3, 4, 5] });
  expect(byId.get('v3-ping')).toMatchObject({ v: 3, type: 'ready', isolated: true });
  expect(byId.get('v3-run')).toMatchObject({ v: 3, type: 'result', stdout: '1\n', status: 'ok' });
  expect(byId.get('v3-case')).toMatchObject({ v: 3, type: 'result', status: 'ok', observation: { stdout: '5\n', observed: false } });
  for (const key of ['images', 'ran', 'problems', 'presence']) expect(byId.get('v3-run')).not.toHaveProperty(key);
  expect(byId.get('v4-ping')).toMatchObject({ v: 4, type: 'ready', isolated: true });
  expect(byId.get('v4-run')).toMatchObject({ v: 4, type: 'result', stdout: '42\n5\n', status: 'ok' });
  for (const key of ['problems', 'presence']) expect(byId.get('v4-run')).not.toHaveProperty(key);
  expect(byId.get('v4-case')).toMatchObject({ v: 4, type: 'result', status: 'ok', observation: { stdout: 'Silver\n', observed: false } });
  expect(byId.get('v4-state')).toMatchObject({ v: 4, type: 'state', record: null });
  expect(byId.get('v5-ping')).toMatchObject({ v: 5, type: 'ready' });
  expect(replies.filter((r) => r.id === 'v5-program').map((r) => r.type)).toEqual(['part-result', 'case-result', 'result']);
  expect(byId.get('v5-program')).toMatchObject({ v: 5, status: 'ok', ran: 1, presence: [] });
});
