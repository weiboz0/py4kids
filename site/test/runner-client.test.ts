/**
 * The runner client's message binding (plan 104 Phase A, D7): a reply is accepted only from the
 * runner origin, from the iframe's own window, as a valid envelope, for a pending id (of the
 * right type and session); every request is posted with the exact runner origin; requests time
 * out as "runner unavailable". The browser proofs are in e2e/runner.spec.ts.
 */
import { afterEach, describe, expect, it, vi } from 'vitest';
import { createRunnerFrame, RunnerBootError, RunnerClient, RunnerUnavailableError, RunnerVersionError, type CaseResultReply, type Incoming, type ResultReply, type RunOptions } from '../src/lib/runner-client';

const ORIGIN = 'http://localhost:4392';

function harness(timeouts = { bootMs: 1000, runSlackMs: 1000 }) {
  const posted: { message: any; targetOrigin: string }[] = [];
  const frame = { postMessage: (message: unknown, targetOrigin: string) => posted.push({ message, targetOrigin }) };
  let handler: ((event: Incoming) => void) | null = null;
  let current: typeof frame | null = frame;
  let n = 0;
  const client = new RunnerClient({
    runnerOrigin: ORIGIN,
    frame: () => current,
    listen: (h) => {
      handler = h;
      return () => {
        handler = null;
      };
    },
    timeouts,
    newId: () => `id-${++n}`,
  });
  const deliver = (event: Incoming) => handler?.(event);
  return { client, frame, posted, deliver, setFrame: (f: typeof frame | null) => (current = f), listening: () => handler !== null };
}

function resultFor(id: string, session: string, extra: Partial<ResultReply> = {}): ResultReply {
  return {
    v: 5,
    type: 'result',
    id,
    session,
    stdout: 'hi\n',
    stderr: '',
    results: [],
    timing: { boot_ms: 1, run_ms: 2, restart_ms: 0 },
    status: 'ok',
    interrupts: 'sab',
    session_new: true,
    truncated: false,
    segments: [],
    ...extra,
  };
}

const flush = () => new Promise((r) => setTimeout(r, 0));

afterEach(() => {
  vi.useRealTimers();
});

describe('RunnerClient', () => {
  it('posts a valid run envelope with the exact runner origin, and accepts the matching result', async () => {
    const { client, frame, posted, deliver } = harness();
    const { id, result } = client.run({ session: 'u01', code: 'print("hi")' });
    await flush();
    expect(posted).toEqual([
      {
        message: { v: 5, type: 'run', id, session: 'u01', code: 'print("hi")', stdin: '', files: [], check: null, budget_ms: 5000 },
        targetOrigin: ORIGIN,
      },
    ]);
    expect(client.receive({ origin: ORIGIN, source: frame, data: resultFor(id, 'u01') })).toBe('accepted');
    await expect(result).resolves.toMatchObject({ stdout: 'hi\n' });
    expect(client.isPending(id)).toBe(false);
    // the same reply again: the id is completed, so it is dropped
    expect(client.receive({ origin: ORIGIN, source: frame, data: resultFor(id, 'u01') })).toBe('unknown-id');
    void deliver;
  });

  it('drops a reply from the wrong origin', async () => {
    const { client, frame } = harness();
    const { id } = client.run({ session: 's', code: '' });
    for (const origin of ['http://127.0.0.1:4391', 'http://localhost:4393', 'https://localhost:4392', 'null', '']) {
      expect(client.receive({ origin, source: frame, data: resultFor(id, 's') })).toBe('wrong-origin');
    }
    expect(client.isPending(id)).toBe(true);
  });

  it('drops a reply from another window on the runner origin (wrong source)', async () => {
    const { client, setFrame } = harness();
    const { id, result } = client.run({ session: 's', code: '' });
    await flush();
    result.catch(() => {});
    const popup = { postMessage: () => {} };
    expect(client.receive({ origin: ORIGIN, source: popup, data: resultFor(id, 's') })).toBe('wrong-source');
    expect(client.receive({ origin: ORIGIN, source: null, data: resultFor(id, 's') })).toBe('wrong-source');
    setFrame(null);
    expect(client.receive({ origin: ORIGIN, source: popup, data: resultFor(id, 's') })).toBe('wrong-source');
    expect(client.isPending(id)).toBe(true);
  });

  it('drops a reply for an unknown id, the wrong reply type, or the wrong session', async () => {
    const { client, frame } = harness();
    const { id } = client.run({ session: 's', code: '' });
    expect(client.receive({ origin: ORIGIN, source: frame, data: resultFor('nobody', 's') })).toBe('unknown-id');
    expect(client.receive({ origin: ORIGIN, source: frame, data: resultFor(id, 'other') })).toBe('unknown-id');
    const ready = { v: 5, type: 'ready', id, python: '3.12', pyodide: '0.27.8', isolated: true, boot_ms: 1 };
    expect(client.receive({ origin: ORIGIN, source: frame, data: ready })).toBe('unknown-id');
    expect(client.isPending(id)).toBe(true);
  });

  it('drops an invalid envelope', async () => {
    const { client, frame } = harness();
    const { id } = client.run({ session: 's', code: '' });
    const bad: unknown[] = [
      null,
      'result',
      { ...resultFor(id, 's'), extra: 1 },
      { ...resultFor(id, 's'), status: 'passed' },
      { ...resultFor(id, 's'), stdout: 5 },
      { ...resultFor(id, 's'), id: '../x' },
      { v: 5, type: 'run', id, session: 's', code: '', stdin: '', files: [], check: null, budget_ms: 5000 },
    ];
    for (const data of bad) expect(client.receive({ origin: ORIGIN, source: frame, data })).toBe('invalid');
    expect(client.isPending(id)).toBe(true);
  });

  it('listens through the given subscription and stops on dispose, rejecting what is pending', async () => {
    const { client, frame, deliver, listening } = harness();
    const ping = client.ping();
    await flush();
    deliver({ origin: ORIGIN, source: frame, data: { v: 5, type: 'ready', id: 'id-1', python: '3.12.7', pyodide: '0.27.8', isolated: true, boot_ms: 900 } });
    await expect(ping).resolves.toMatchObject({ pyodide: '0.27.8' });
    const { result } = client.run({ session: 's', code: '' });
    client.dispose();
    expect(listening()).toBe(false);
    await expect(result).rejects.toBeInstanceOf(RunnerUnavailableError);
  });

  it('times out as "runner unavailable" (e.g. the iframe was navigated away)', async () => {
    vi.useFakeTimers();
    const { client } = harness({ bootMs: 500, runSlackMs: 100 });
    const ping = client.ping();
    const run = client.run({ session: 's', code: '', budget_ms: 200 });
    const pingDone = expect(ping).rejects.toBeInstanceOf(RunnerUnavailableError);
    const runDone = expect(run.result).rejects.toBeInstanceOf(RunnerUnavailableError);
    await vi.advanceTimersByTimeAsync(200 + 1000 + 100 + 1);
    await runDone;
    await vi.advanceTimersByTimeAsync(500);
    await pingDone;
    expect(client.isPending(run.id)).toBe(false);
  });

  it('sends reset, ping and interrupt envelopes; interrupt only for a pending run', async () => {
    const { client, frame, posted } = harness();
    const reset = client.reset('u02');
    const { id } = client.run({ session: 'c1', code: 'while True: pass', check: { kind: 'output', turtle: false }, budget_ms: 1000 });
    await flush();
    client.interrupt(id);
    client.interrupt('not-pending');
    await flush();
    expect(posted.map((p) => [p.message.type, p.message.id, p.targetOrigin])).toEqual([
      ['reset', 'id-1', ORIGIN],
      ['run', id, ORIGIN],
      ['interrupt', id, ORIGIN],
    ]);
    expect(client.receive({ origin: ORIGIN, source: frame, data: { v: 5, type: 'restarted', id: 'id-1', boot_ms: 1000 } })).toBe('accepted');
    await expect(reset).resolves.toMatchObject({ type: 'restarted' });
  });

  it('refuses to send an invalid request', async () => {
    const { client, posted } = harness();
    const { result } = client.run({ session: 'not a valid session!', code: '' });
    await expect(result).rejects.toBeInstanceOf(TypeError);
    expect(posted).toEqual([]);
  });

  it('refuses a non-origin runner origin', () => {
    expect(() => new RunnerClient({ runnerOrigin: 'http://localhost:4392/', frame: () => null, listen: () => () => {} })).toThrow();
    expect(() => new RunnerClient({ runnerOrigin: '', frame: () => null, listen: () => () => {} })).toThrow();
  });
});

describe('RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006)', () => {
  const RID = 'f'.repeat(64);
  const HASH = '0'.repeat(64);

  it('drops an older reply, version 4 included (this page speaks only version 5)', async () => {
    const { client, frame, deliver } = harness();
    const ping = client.ping();
    await flush();
    const v1 = { type: 'ready', id: 'id-1', python: '3.12', pyodide: '0.27.8', isolated: true, boot_ms: 1 };
    expect(client.receive({ origin: ORIGIN, source: frame, data: v1 })).toBe('invalid');
    expect(client.receive({ origin: ORIGIN, source: frame, data: { ...v1, v: 4 } })).toBe('invalid');
    expect(client.isPending('id-1')).toBe(true);
    deliver({ origin: ORIGIN, source: frame, data: { ...v1, v: 5 } });
    await expect(ping).resolves.toMatchObject({ type: 'ready' });
  });

  it('rejects with RunnerVersionError when the runner speaks no version that this page knows', async () => {
    const { client, frame } = harness();
    const ping = client.ping();
    await flush();
    expect(client.receive({ origin: ORIGIN, source: frame, data: { type: 'version-mismatch', id: 'id-1', supported: [1] } })).toBe('accepted');
    await expect(ping).rejects.toBeInstanceOf(RunnerVersionError);
    await expect(ping).rejects.toBeInstanceOf(RunnerUnavailableError);
  });

  // [3, 4] is aio-005's runner; [2, 3] the one before it, on a device that has not visited since.
  describe.each([{ supported: [3, 4], v: 4 }, { supported: [2, 3], v: 3 }])('with an older runner that speaks $supported (a device whose update is not finished)', ({ supported, v }) => {
    const mismatch = (id: string) => ({ type: 'version-mismatch', id, supported });
    it('asks again in the highest version both speak, and goes on in it', async () => {
      const { client, frame, posted } = harness();
      const first = client.run({ session: 's', code: 'print(1)', check: { kind: 'case' }, case: { n: 1, stdin_lines: ['1'] } });
      await flush();
      expect(client.receive({ origin: ORIGIN, source: frame, data: mismatch('id-1') })).toBe('accepted');
      await flush();
      expect(posted[1]).toEqual({ ...posted[0]!, message: { ...posted[0]!.message, v } });
      // Stop reaches it too.
      client.interrupt(first.id);
      await flush();
      expect(posted[2]!.message).toEqual({ v, type: 'interrupt', id: 'id-1' });
      expect(client.receive({ origin: ORIGIN, source: frame, data: resultFor('id-1', 's') })).toBe('invalid');
      expect(client.receive({ origin: ORIGIN, source: frame, data: { ...resultFor('id-1', 's'), v } })).toBe('accepted');
      await expect(first.result).resolves.toMatchObject({ v, stdout: 'hi\n' });
      void client.reset('s').catch(() => {});
      await flush();
      expect(posted[3]!.message).toMatchObject({ v, type: 'reset' });
      client.dispose();
    });
    it('a Stop pressed before the first refusal does not fail the run, and reaches the runner', async () => {
      const { client, frame, posted } = harness();
      const run = client.run({ session: 's', code: 'while True: pass' });
      await flush();
      client.interrupt(run.id);
      await flush();
      // The runner refuses both, by the same id.
      for (let n = 0; n < 2; n++) client.receive({ origin: ORIGIN, source: frame, data: mismatch('id-1') });
      await flush();
      expect(posted.map((p) => [p.message.type, p.message.v])).toEqual([['run', 5], ['interrupt', 5], ['run', v], ['interrupt', v]]);
      client.receive({ origin: ORIGIN, source: frame, data: { ...resultFor('id-1', 's', { status: 'interrupted' }), v } });
      await expect(run.result).resolves.toMatchObject({ status: 'interrupted' });
    });
    it('a Stop pressed after another request was refused, and before the run itself was, reaches the run', async () => {
      const { client, frame, posted } = harness();
      const refuse = async (id: string) => {
        expect(client.receive({ origin: ORIGIN, source: frame, data: mismatch(id) })).toBe('accepted');
        await flush();
      };
      client.state(null, 1000).catch(() => {});
      const run = client.run({ session: 's', code: 'while True: pass' });
      const other = client.run({ session: 't', code: 'print(1)' });
      await flush();
      await refuse('id-1'); // the client speaks the older version now, and the runner has no run yet
      client.interrupt(run.id);
      await flush();
      const before = posted.length;
      await refuse(run.id);
      expect(posted.slice(before).map((p) => [p.message.type, p.message.id, p.message.v])).toEqual([['run', run.id, v], ['interrupt', run.id, v]]);
      await refuse(other.id); // nobody stopped this one
      expect(posted.slice(before + 2).map((p) => [p.message.type, p.message.id, p.message.v])).toEqual([['run', other.id, v]]);
      client.receive({ origin: ORIGIN, source: frame, data: { ...resultFor(run.id, 's', { status: 'interrupted' }), v } });
      await expect(run.result).resolves.toMatchObject({ status: 'interrupted' });
      other.result.catch(() => {});
      client.dispose();
    });
    it('a stopped run that the older version cannot say is refused, and no Stop is sent for it', async () => {
      const { client, frame, posted } = harness();
      const run = client.run({ session: 's', code: 'x', check: { kind: 'cases' }, cases: [{ set: 1, parts: [{ index: 0, observe: 'x' }] }], program: { given: '' } });
      await flush();
      client.interrupt(run.id);
      await flush();
      client.receive({ origin: ORIGIN, source: frame, data: mismatch(run.id) });
      await expect(run.result).rejects.toBeInstanceOf(RunnerVersionError);
      await flush();
      expect(posted.map((p) => [p.message.type, p.message.v])).toEqual([['run', 5], ['interrupt', 5]]);
    });
    it('speaks version 2 to a runner from before test cases, which cannot be asked for one', async () => {
      const { client, frame, posted } = harness();
      const run = client.run({ session: 's', code: 'print(1)', check: { kind: 'fixture', expected: '1', match: 'line', turtle: false } }).result;
      await flush();
      client.receive({ origin: ORIGIN, source: frame, data: { type: 'version-mismatch', id: 'id-1', supported: [1, 2] } });
      await flush();
      expect(posted[1]!.message).toEqual({ ...posted[0]!.message, v: 2 });
      client.receive({ origin: ORIGIN, source: frame, data: { ...resultFor('id-1', 's'), v: 2 } });
      await expect(run).resolves.toMatchObject({ v: 2, status: 'ok' });
      await expect(client.run({ session: 's', code: '1', check: { kind: 'case' }, case: { n: 1 } }).result).rejects.toBeInstanceOf(RunnerVersionError);
    });
    it('sends again each request that was on its way', async () => {
      const { client, frame, posted } = harness();
      const both = [client.ping(), client.state(null, 1000)];
      await flush();
      for (const id of ['id-1', 'id-2']) client.receive({ origin: ORIGIN, source: frame, data: mismatch(id) });
      await flush();
      expect(posted.map((p) => [p.message.id, p.message.v])).toEqual([['id-1', 5], ['id-2', 5], ['id-1', v], ['id-2', v]]);
      for (const p of both) p.catch(() => {});
      client.dispose();
    });
    it('runs a Python book and an ACSL answer: a lesson block, a Check of given values, one of input lines', async () => {
      const { client, frame, posted } = harness();
      const cases = [{ n: 2, given_names: ['score'], given_block: 'score = 85\n', observe: 'score' }, { n: 3, stdin_lines: ['4', '5'] }];
      const runs = [
        client.run({ session: 'u01', code: 'print(1)' }),
        ...cases.map((c) => client.run({ session: `check-${c.n}`, code: 'x', check: { kind: 'case' }, case: c })),
      ];
      await flush();
      expect(posted).toHaveLength(3);
      for (const r of runs) client.receive({ origin: ORIGIN, source: frame, data: mismatch(r.id) });
      await flush();
      expect(posted.slice(3).map((p) => p.message)).toEqual(posted.slice(0, 3).map((p) => ({ ...p.message, v })));
      const observation = { stdout: '9\n', observed: false as const };
      const sessions = ['u01', 'check-2', 'check-3'];
      runs.forEach((r, i) => expect(client.receive({ origin: ORIGIN, source: frame, data: { ...resultFor(r.id, sessions[i]!, { observation }), v } })).toBe('accepted'));
      for (const r of runs) await expect(r.result).resolves.toMatchObject({ v, observation });
      // The next one is said in that version at once.
      client.run({ session: 'check-4', code: 'x', check: { kind: 'case' }, case: cases[1]! }).result.catch(() => {});
      await flush();
      expect(posted.at(-1)!.message).toMatchObject({ v, case: cases[1] });
      client.dispose();
    });
    it('refuses in the page what that version cannot say', async () => {
      const { client, frame, posted } = harness();
      const program: Partial<RunOptions> = { check: { kind: 'cases' }, cases: [{ set: 1, parts: [{ index: 0, observe: 'x' }] }], program: { given: 'n = 3\n' }, packages: ['numpy'], cwd: 'units/x' };
      const newer: Partial<RunOptions>[] = [program];
      const since4: Partial<RunOptions>[] = [{ packages: ['numpy'] }, { packages: [] }, { cwd: 'units/x' }, { echo: true }, { figures: false }, { check: { kind: 'cases' }, cases: [{ n: 1 }] }];
      const ask = (more: Partial<RunOptions>) => client.run({ session: 's', code: 'x', ...more }).result;
      const first = ask(program);
      await flush();
      client.receive({ origin: ORIGIN, source: frame, data: mismatch('id-1') });
      await expect(first).rejects.toBeInstanceOf(RunnerVersionError);
      for (const more of [...newer, ...(v < 4 ? since4 : [])]) await expect(ask(more), JSON.stringify(more)).rejects.toBeInstanceOf(RunnerVersionError);
      if (v < 4) await expect(client.ping({ packages: ['numpy'] })).rejects.toBeInstanceOf(RunnerVersionError);
      expect(posted).toHaveLength(1); // nothing of it was sent
      if (v === 4) {
        for (const more of since4) ask(more).catch(() => {});
        await flush();
        expect(posted.slice(1).map((p) => p.message.v)).toEqual(since4.map(() => 4));
      }
      client.dispose();
    });
    it('takes only what that version may answer', async () => {
      const { client, frame } = harness();
      const run = client.run({ session: 's', code: 'x', check: { kind: 'case' }, case: { n: 1 } });
      await flush();
      client.receive({ origin: ORIGIN, source: frame, data: mismatch(run.id) });
      await flush();
      const got = (data: object) => client.receive({ origin: ORIGIN, source: frame, data });
      expect(got({ ...resultFor(run.id, 's', { presence: [] } as never), v })).toBe('invalid');
      expect(got({ ...resultFor(run.id, 's', { ran: 1 } as never), v })).toBe(v < 4 ? 'invalid' : 'accepted');
      run.result.catch(() => {});
      client.dispose();
    });
  });

  it('precaches with progress, and resolves on precached', async () => {
    const { client, frame, posted } = harness();
    const seen: [number, number][] = [];
    const done = client.precache({ book: 'acsl', content_hash: HASH, release_id: RID }, (b, t) => seen.push([b, t]));
    await flush();
    expect(posted[0]!.message).toEqual({ v: 5, type: 'precache', id: 'id-1', book: 'acsl', content_hash: HASH, files: [], release_id: RID });
    expect(client.receive({ origin: ORIGIN, source: frame, data: { v: 5, type: 'precache-progress', id: 'id-1', bytes: 5, total: 10 } })).toBe('accepted');
    expect(client.isPending('id-1')).toBe(true);
    expect(client.receive({ origin: ORIGIN, source: frame, data: { v: 5, type: 'precached', id: 'id-1', ok: true, bytes: 10, persisted: false } })).toBe('accepted');
    await expect(done).resolves.toMatchObject({ ok: true, bytes: 10 });
    expect(seen).toEqual([[5, 10]]);
  });

  it('sends prepare-activate and resolves on runner-activated; progress for another request is dropped', async () => {
    const { client, frame, posted } = harness();
    const activated = client.prepareActivate(RID, 1000);
    await flush();
    expect(posted[0]!.message).toEqual({ v: 5, type: 'prepare-activate', id: 'id-1', release_id: RID });
    expect(client.receive({ origin: ORIGIN, source: frame, data: { v: 5, type: 'precache-progress', id: 'id-1', bytes: 1, total: 2 } })).toBe('unknown-id');
    expect(client.receive({ origin: ORIGIN, source: frame, data: { v: 5, type: 'runner-activated', id: 'id-1', release_id: RID } })).toBe('accepted');
    await expect(activated).resolves.toMatchObject({ release_id: RID });
  });

  it("asks the runner for its own state (record and workers), and binds the state reply to that request", async () => {
    const { client, frame, posted } = harness();
    const asked = client.state('acsl', 1000);
    await flush();
    expect(posted[0]!.message).toEqual({ v: 5, type: 'get-state', id: 'id-1', book: 'acsl' });
    // A record that is not the right shape is no record: dropped as invalid.
    expect(client.receive({ origin: ORIGIN, source: frame, data: { v: 5, type: 'state', id: 'id-1', active: RID, waiting: null, installing: false, record: { content_hash: HASH } } })).toBe('invalid');
    expect(client.receive({ origin: ORIGIN, source: frame, data: { v: 5, type: 'runner-activated', id: 'id-1', release_id: RID } })).toBe('unknown-id');
    const reply = { v: 5, type: 'state', id: 'id-1', active: RID, waiting: null, installing: false, record: null };
    expect(client.receive({ origin: ORIGIN, source: frame, data: reply })).toBe('accepted');
    await expect(asked).resolves.toEqual(reply);
  });

  it('times out a prepare-activate the runner never answers', async () => {
    vi.useFakeTimers();
    const { client } = harness();
    const activated = client.prepareActivate(RID, 10_000);
    const caught = activated.catch((e: unknown) => e);
    await vi.advanceTimersByTimeAsync(10_001);
    expect(await caught).toBeInstanceOf(RunnerUnavailableError);
  });
});

describe('RunnerClient: test cases (envelope version 3, plan cases-001)', () => {
  it('posts a case request (check kind case) and accepts its observation', async () => {
    const { client, frame, posted } = harness();
    const c = { n: 2, given_names: ['score'], given_block: 'score = 85\n' };
    const { id, result } = client.run({ session: 'check-1', code: 'print("Gold")', check: { kind: 'case' }, case: c });
    await flush();
    expect(posted[0]!.message).toEqual({ v: 5, type: 'run', id, session: 'check-1', code: 'print("Gold")', stdin: '', files: [], check: { kind: 'case' }, budget_ms: 5000, case: c });
    const reply = resultFor(id, 'check-1', { stdout: 'Gold\n', observation: { stdout: 'Gold\n', observed: false } });
    expect(client.receive({ origin: ORIGIN, source: frame, data: reply })).toBe('accepted');
    await expect(result).resolves.toMatchObject({ observation: { stdout: 'Gold\n', observed: false } });
  });

  it('omits case when there is none, and refuses a case with a bad given name', async () => {
    const { client, posted } = harness();
    client.run({ session: 's', code: '' });
    await flush();
    expect(posted[0]!.message).not.toHaveProperty('case');
    const { result } = client.run({ session: 's', code: '', check: { kind: 'case' }, case: { given_names: ['1x'] } });
    await expect(result).rejects.toBeInstanceOf(TypeError);
  });

  it('drops a version-2 result even when it carries an observation', async () => {
    const { client, frame } = harness();
    const { id } = client.run({ session: 's', code: '', check: { kind: 'case' }, case: { n: 1 } });
    await flush();
    const v2 = { ...resultFor(id, 's'), v: 2 };
    expect(client.receive({ origin: ORIGIN, source: frame, data: v2 })).toBe('invalid');
    expect(client.receive({ origin: ORIGIN, source: frame, data: { ...v2, observation: { stdout: '', observed: false } } })).toBe('invalid');
    expect(client.isPending(id)).toBe(true);
  });
});

describe('RunnerClient: packages, streamed cases and failed boots (plan aio-005)', () => {
  const from = (frame: unknown) => (data: unknown): Incoming => ({ origin: ORIGIN, source: frame, data });
  const progress = (id: string, loaded: number) => ({ v: 5, type: 'boot-progress', id, loaded, total: 100 });
  const caseResult = (id: string, index: number): CaseResultReply => ({ v: 5, type: 'case-result', id, index, stdout: `${index}\n`, stderr: '', status: 'ok', run_ms: 1, truncated: false, segments: [] });

  it('sends the packages sorted, and the version-4 run fields only when given', async () => {
    const { client, posted } = harness();
    void client.ping({ packages: ['pandas', 'numpy'] }).catch(() => {});
    void client.reset('u1', { packages: ['numpy'] }).catch(() => {});
    void client.run({ session: 'u1', code: 'x', packages: ['scipy', 'numpy'], cwd: 'units/u1', echo: true, figures: false }).result.catch(() => {});
    void client.ping().catch(() => {});
    await flush();
    expect(posted.map((p) => p.message)).toEqual([
      { v: 5, type: 'ping', id: 'id-1', packages: ['numpy', 'pandas'] },
      { v: 5, type: 'reset', id: 'id-2', session: 'u1', packages: ['numpy'] },
      { v: 5, type: 'run', id: 'id-3', session: 'u1', code: 'x', stdin: '', files: [], check: null, budget_ms: 5000, packages: ['numpy', 'scipy'], cwd: 'units/u1', echo: true, figures: false },
      { v: 5, type: 'ping', id: 'id-4' },
    ]);
    client.dispose();
  });

  it('waits as long as packages keep arriving, and gives up a stall limit after the last progress', async () => {
    vi.useFakeTimers();
    const { client, frame } = harness({ bootMs: 1000, runSlackMs: 1000 });
    const message = from(frame);
    const seen: number[] = [];
    const ping = client.ping({ packages: ['numpy'], onLoading: (loaded) => seen.push(loaded) });
    const failed = expect(ping).rejects.toBeInstanceOf(RunnerUnavailableError);
    for (let i = 1; i <= 5; i++) {
      await vi.advanceTimersByTimeAsync(900);
      expect(client.receive(message(progress('id-1', i)))).toBe('accepted');
    }
    expect(seen).toEqual([1, 2, 3, 4, 5]);
    await vi.advanceTimersByTimeAsync(999);
    expect(client.isPending('id-1')).toBe(true);
    await vi.advanceTimersByTimeAsync(2);
    await failed;
  });

  it("precaches a book's packages, and waits while its download makes progress", async () => {
    vi.useFakeTimers();
    const { client, frame, posted } = harness();
    const options = { book: 'aio-ml', content_hash: '0'.repeat(64), release_id: 'f'.repeat(64) };
    const done = client.precache({ ...options, packages: ['pandas', 'numpy'] }, undefined, 1000);
    void client.precache(options, undefined, 1000).catch(() => {});
    await vi.advanceTimersByTimeAsync(900);
    expect(posted[0]!.message).toMatchObject({ v: 5, type: 'precache', packages: ['numpy', 'pandas'] });
    expect(posted[1]!.message).not.toHaveProperty('packages');
    client.receive(from(frame)({ v: 5, type: 'precache-progress', id: 'id-1', bytes: 1, total: 2 }));
    await vi.advanceTimersByTimeAsync(900);
    expect([client.isPending('id-1'), client.isPending('id-2')]).toEqual([true, false]);
    client.receive(from(frame)({ v: 5, type: 'precached', id: 'id-1', ok: true, bytes: 2, persisted: false }));
    await expect(done).resolves.toMatchObject({ ok: true });
  });

  it('keeps the fixed limit for a request without packages', async () => {
    vi.useFakeTimers();
    const { client, frame } = harness({ bootMs: 1000, runSlackMs: 1000 });
    const failed = expect(client.ping({ packages: [] })).rejects.toBeInstanceOf(RunnerUnavailableError);
    await vi.advanceTimersByTimeAsync(900);
    expect(client.receive(from(frame)(progress('id-1', 1)))).toBe('unknown-id');
    await vi.advanceTimersByTimeAsync(101);
    await failed;
  });

  it('rejects at once when Python cannot start, saying why', async () => {
    const { client, frame } = harness();
    const message = from(frame);
    const ping = client.ping({ packages: ['numpy'] });
    const { id, result } = client.run({ session: 's', code: '' });
    expect(client.receive(message({ v: 5, type: 'boot-failed', id: 'id-1', reason: 'packages' }))).toBe('accepted');
    expect(client.receive(message({ v: 5, type: 'boot-failed', id, reason: 'python' }))).toBe('accepted');
    await expect(ping).rejects.toMatchObject({ name: 'RunnerBootError', reason: 'packages', message: expect.stringContaining('Connect once, or download the book again.') });
    await expect(result).rejects.toBeInstanceOf(RunnerBootError);
    // The pages' "Python is not available" path takes it.
    await expect(result).rejects.toBeInstanceOf(RunnerUnavailableError);
    void client.state(null, 1000).catch(() => {});
    expect(client.receive(message({ v: 5, type: 'boot-failed', id: 'id-3', reason: 'python' }))).toBe('unknown-id');
    client.dispose();
  });

  it('passes each finished case on, and settles only on the result', async () => {
    const { client, frame, posted } = harness();
    const message = from(frame);
    const seen: number[] = [];
    const cases = [{ n: 1 }, { n: 2 }, { n: 3 }];
    const { id, result } = client.run({ session: 'c', code: '', check: { kind: 'cases' }, cases, packages: ['numpy'], onCase: (c) => seen.push(c.index) });
    await flush();
    expect(posted[0]!.message).toMatchObject({ check: { kind: 'cases' }, cases, packages: ['numpy'] });
    expect(client.receive(message(caseResult(id, 0)))).toBe('accepted');
    expect(client.receive(message(caseResult(id, 1)))).toBe('accepted');
    expect(client.receive(message(caseResult(id, 3)))).toBe('unknown-id');
    expect(client.isPending(id)).toBe(true);
    client.receive(message(resultFor(id, 'c', { v: 5, status: 'timeout', ran: 2 })));
    await expect(result).resolves.toMatchObject({ status: 'timeout', ran: 2 });
    expect(seen).toEqual([0, 1]);
    expect(client.receive(message(caseResult(id, 2)))).toBe('unknown-id');
    // A run that sent no cases takes none.
    const plain = client.run({ session: 'p', code: '' });
    expect(client.receive(message(caseResult(plain.id, 0)))).toBe('unknown-id');
    plain.result.catch(() => {});
    client.dispose();
  });

  it('passes each part of a program check on before its case, with its problems and presence at the end (plan aio-006)', async () => {
    const { client, frame, posted } = harness();
    const message = from(frame);
    const seen: string[] = [];
    const program = { given: 'n = 3\n', presence: [{ name: 'x', kind: 'number' as const }] };
    const cases = [{ set: 1, parts: [{ index: 0, observe: 'x' }] }];
    const outcome = { index: 0, status: 'value' as const, text: '3', detail: '' };
    const { id, result } = client.run({ session: 'c', code: 'x = n', check: { kind: 'cases' }, cases, program, onPart: (p) => seen.push(`part ${p.index}.${p.outcome.index}`), onCase: (c) => seen.push(`case ${c.index} ${c.outcomes?.length}`) });
    await flush();
    expect(posted[0]!.message).toMatchObject({ v: 5, code: 'x = n', program, cases });
    const part = (index: number, request = id) => message({ v: 5, type: 'part-result', id: request, index, outcome });
    expect(client.receive(part(0))).toBe('accepted');
    expect(client.receive(part(1))).toBe('unknown-id');
    expect(client.receive(message({ v: 4, type: 'part-result', id, index: 0, outcome }))).toBe('invalid');
    expect(client.receive(message({ ...caseResult(id, 0), outcomes: [outcome] }))).toBe('accepted');
    expect(seen).toEqual(['part 0.0', 'case 0 1']);
    client.receive(message(resultFor(id, 'c', { v: 5, ran: 1, results: [], presence: [outcome] })));
    await expect(result).resolves.toMatchObject({ ran: 1, presence: [outcome] });
    // A cases check without a program takes no parts.
    const plain = client.run({ session: 'p', code: '', check: { kind: 'cases' }, cases: [{ n: 1 }] });
    expect(client.receive(part(0, plain.id))).toBe('unknown-id');
    plain.result.catch(() => {});
    client.dispose();
  });

  it('allows a program its presence checks beside its sets', async () => {
    vi.useFakeTimers();
    const { client } = harness({ bootMs: 1, runSlackMs: 100 });
    const cases = [1, 2].map((set) => ({ set, parts: [{ index: 0, observe: 'x' }] }));
    const { id, result } = client.run({ session: 'c', code: '', check: { kind: 'cases' }, cases, program: { given: '' }, budget_ms: 1000 });
    const failed = expect(result).rejects.toBeInstanceOf(RunnerUnavailableError);
    await vi.advanceTimersByTimeAsync(4099);
    expect(client.isPending(id)).toBe(true);
    await vi.advanceTimersByTimeAsync(2);
    await failed;
  });

  it('allows every case its budget', async () => {
    vi.useFakeTimers();
    const { client } = harness({ bootMs: 1, runSlackMs: 100 });
    const { id, result } = client.run({ session: 'c', code: '', check: { kind: 'cases' }, cases: [{ n: 1 }, { n: 2 }, { n: 3 }], budget_ms: 1000 });
    const failed = expect(result).rejects.toBeInstanceOf(RunnerUnavailableError);
    await vi.advanceTimersByTimeAsync(3 * 1000 + 1000 + 99);
    expect(client.isPending(id)).toBe(true);
    await vi.advanceTimersByTimeAsync(2);
    await failed;
  });

  it("names the page's packages in the runner's URL, to prewarm the right worker", () => {
    const parent = () => {
      const iframe = { setAttribute: () => {}, src: '' };
      return { ownerDocument: { createElement: () => iframe }, append: () => {} } as unknown as HTMLElement;
    };
    expect(createRunnerFrame(parent(), ORIGIN).src).toBe(`${ORIGIN}/`);
    expect(createRunnerFrame(parent(), ORIGIN, ['pandas', 'numpy']).src).toBe(`${ORIGIN}/?packages=numpy,pandas`);
  });
});
