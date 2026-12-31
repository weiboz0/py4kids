/**
 * Envelope versions across the real boundary (plans 105, cases-001, aio-005 and aio-006
 * "Compatibility"): the runner speaks version 5 and still serves 4, 3 and 2, which the pages of a saved
 * book may speak until it is opened again online (runner/src/envelope.ts), each in its own version. An
 * older reply never carries a newer version's fields. A request of any other version, older (1, plan
 * 104's, has no `v`) or newer, gets `version-mismatch`; a page then speaks the highest version that both
 * know.
 */
import { expect, test } from '@playwright/test';
import { RUNNER_URL } from './helpers/env';
import { openRunner } from './helpers/runner';

test('the runner answers versions 2 to 5 each in its own (runs, Checks, cases, Reset, Stop, offline messages), and any other with version-mismatch', async ({ page }) => {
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
    send({ v: 2, ...run, id: 'v2-run', session: 'v2-session', code: 'print(6 * 7)\n5', check: null });
    send({ v: 2, type: 'reset', id: 'v2-reset', session: 'v2-session' });
    send({ v: 2, ...run, id: 'v2-check', session: 'check-v2', code: 'print(int(input()) * 2)', stdin: '21\n', check: { kind: 'fixture', expected: '42\n', match: 'token', turtle: false } });
    send({ v: 2, ...run, id: 'v2-stop', session: 'check-v2stop', code: 'while True: pass', check: { kind: 'output', turtle: false }, budget_ms: 60_000 });
    send({ v: 2, type: 'get-state', id: 'v2-state', book: null });
    // Version 2 has no test cases.
    send({ v: 2, ...run, id: 'v2-case', session: 'check-v2case', code: '', check: { kind: 'case' }, case: { n: 1 } });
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
    const answered = (id: string) => got.some((m) => m.id === id);
    // Stop, once the endless program has its turn: pressed until it is answered (it may still be booting).
    while (!answered('v2-check') && Date.now() < deadline) await new Promise((r) => setTimeout(r, 100));
    while (!answered('v2-stop') && Date.now() < deadline) {
      await new Promise((r) => setTimeout(r, 500));
      send({ v: 2, type: 'interrupt', id: 'v2-stop' });
    }
    while (got.length < 19 && Date.now() < deadline) await new Promise((r) => setTimeout(r, 100));
    // Give a (wrong) answer to the dropped requests a moment to arrive.
    await new Promise((r) => setTimeout(r, 500));
    return got;
  }, RUNNER_URL);
  const byId = new Map(replies.map((r) => [r.id as string, r])); // the last answer of each
  for (const id of ['v2-case', 'v3-packages', 'v4-program']) expect(byId.has(id), id).toBe(false);
  for (const id of ['v1-ping', 'v6-ping']) expect(byId.get(id)).toEqual({ type: 'version-mismatch', id, supported: [2, 3, 4, 5] });
  expect(byId.get('v2-ping')).toMatchObject({ v: 2, type: 'ready', isolated: true });
  expect(byId.get('v2-run')).toMatchObject({ v: 2, type: 'result', stdout: '42\n', status: 'ok' });
  expect(byId.get('v2-reset')).toMatchObject({ v: 2, type: 'restarted' });
  expect(byId.get('v2-check')).toMatchObject({ v: 2, type: 'result', status: 'ok', results: [{ name: 'case', pass: true }] });
  expect(byId.get('v2-stop')).toMatchObject({ v: 2, type: 'result', status: 'interrupted' });
  expect(byId.get('v2-state')).toMatchObject({ v: 2, type: 'state', record: null });
  for (const id of ['v2-run', 'v2-check', 'v2-stop']) for (const key of ['observation', 'student_stdout', 'redefines', 'images', 'ran', 'problems', 'presence']) expect(byId.get(id)).not.toHaveProperty(key);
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
