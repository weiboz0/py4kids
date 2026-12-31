/**
 * Envelope versions across the real boundary (plans 105, cases-001 and aio-005 "Compatibility"):
 * the runner speaks version 4 and still serves 3 and 2, which the pages of a saved book may speak
 * until it is opened again online (runner/src/envelope.ts), each in its own version. An older reply
 * never carries a newer version's fields. A request of any other version, older or newer, gets
 * `version-mismatch`; a newer page then speaks the highest version that both know.
 */
import { expect, test } from '@playwright/test';
import { RUNNER_URL } from './helpers/env';
import { openRunner } from './helpers/runner';

test('the runner answers versions 2, 3 and 4 each in its own (runs, Checks, Reset, Stop, offline messages), and any other with version-mismatch', async ({ page }) => {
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
    const answered = (id: string) => got.some((m) => m.id === id);
    // Stop, once the endless program has its turn: pressed until it is answered (it may still be booting).
    while (!answered('v2-check') && Date.now() < deadline) await new Promise((r) => setTimeout(r, 100));
    while (!answered('v2-stop') && Date.now() < deadline) {
      await new Promise((r) => setTimeout(r, 500));
      send({ v: 2, type: 'interrupt', id: 'v2-stop' });
    }
    while (got.length < 14 && Date.now() < deadline) await new Promise((r) => setTimeout(r, 100));
    // Give a (wrong) answer to the dropped requests a moment to arrive.
    await new Promise((r) => setTimeout(r, 500));
    return got;
  }, RUNNER_URL);
  const byId = new Map(replies.map((r) => [r.id as string, r]));
  for (const id of ['v2-case', 'v3-packages']) expect(byId.has(id), id).toBe(false);
  expect(byId.get('v2-ping')).toMatchObject({ v: 2, type: 'ready', isolated: true });
  expect(byId.get('v2-run')).toMatchObject({ v: 2, type: 'result', stdout: '42\n', status: 'ok' });
  expect(byId.get('v2-reset')).toMatchObject({ v: 2, type: 'restarted' });
  expect(byId.get('v2-check')).toMatchObject({ v: 2, type: 'result', status: 'ok', results: [{ name: 'case', pass: true }] });
  expect(byId.get('v2-stop')).toMatchObject({ v: 2, type: 'result', status: 'interrupted' });
  expect(byId.get('v2-state')).toMatchObject({ v: 2, type: 'state', record: null });
  for (const id of ['v2-run', 'v2-check', 'v2-stop']) for (const key of ['observation', 'student_stdout', 'redefines', 'images', 'ran']) expect(byId.get(id)).not.toHaveProperty(key);
  expect(byId.get('v3-ping')).toMatchObject({ v: 3, type: 'ready', isolated: true });
  expect(byId.get('v3-run')).toMatchObject({ v: 3, type: 'result', stdout: '42\n', status: 'ok' });
  for (const key of ['images', 'ran']) expect(byId.get('v3-run')).not.toHaveProperty(key);
  expect(byId.get('v3-case')).toMatchObject({ v: 3, type: 'result', status: 'ok', observation: { stdout: 'Silver\n', observed: false } });
  expect(byId.get('v3-state')).toMatchObject({ v: 3, type: 'state', record: null });
  expect(byId.get('v4-ping')).toMatchObject({ v: 4, type: 'ready' });
  expect(byId.get('v4-run')).toMatchObject({ v: 4, type: 'result', stdout: '42\n5\n' });
  for (const id of ['v1-ping', 'v5-ping']) expect(byId.get(id)).toEqual({ type: 'version-mismatch', id, supported: [2, 3, 4] });
});
