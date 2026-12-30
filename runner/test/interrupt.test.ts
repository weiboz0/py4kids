/** The interrupt buffer (src/interrupt.ts, plan runner-001): no stop signal is lost. */
import { join } from 'node:path';
import { loadPyodide } from 'pyodide';
import { afterEach, describe, expect, it } from 'vitest';
import { signalBuffer } from '../src/interrupt';

const SIGINT = 2;
const shared = () => new Int32Array(new SharedArrayBuffer(4));

/** Pyodide 0.27.8's `_Py_CheckEmscriptenSignals_Helper`; `between` runs inside its gap. */
function poll(buffer: { 0: number }, between: () => void = () => {}): number {
  try {
    const result = buffer[0];
    between();
    buffer[0] = 0;
    return result;
  } catch {
    return 0;
  }
}

describe('signalBuffer', () => {
  const exchange = Atomics.exchange;
  afterEach(() => {
    Atomics.exchange = exchange;
  });

  it('keeps a signal written between the read and the clear', () => {
    const array = shared();
    const { buffer } = signalBuffer(array);
    expect(poll(buffer, () => Atomics.store(array, 0, SIGINT))).toBe(0);
    expect(poll(buffer)).toBe(SIGINT);
    expect(poll(buffer)).toBe(0);
  });

  it('delivers a signal once', () => {
    const array = shared();
    const { buffer } = signalBuffer(array);
    Atomics.store(array, 0, SIGINT);
    expect([poll(buffer), poll(buffer)]).toEqual([SIGINT, 0]);
  });

  it('keeps a signal that was read without being cleared for the next poll', () => {
    const array = shared();
    const { buffer } = signalBuffer(array);
    Atomics.store(array, 0, SIGINT);
    expect(buffer[0]).toBe(SIGINT);
    expect([poll(buffer), poll(buffer)]).toEqual([SIGINT, 0]);
  });

  it('reset drops a signal already read, not one still in the shared array', () => {
    const array = shared();
    const { buffer, reset } = signalBuffer(array);
    Atomics.store(array, 0, SIGINT);
    expect(buffer[0]).toBe(SIGINT);
    reset();
    expect(poll(buffer)).toBe(0);
    Atomics.store(array, 0, SIGINT);
    reset();
    expect(poll(buffer)).toBe(SIGINT);
  });

  it('still delivers after student code replaces Atomics.exchange', () => {
    const array = shared();
    const { buffer } = signalBuffer(array);
    Atomics.exchange = (() => {
      throw new Error('replaced');
    }) as typeof Atomics.exchange;
    Atomics.store(array, 0, SIGINT);
    expect(poll(buffer)).toBe(SIGINT);
  });

  it('the pinned Pyodide sees a signal written straight after it reads the buffer', async () => {
    const pyodide = await loadPyodide({ indexURL: join(import.meta.dirname, '..', 'node_modules', 'pyodide') });
    const array = shared();
    const { buffer } = signalBuffer(array);
    let written = false;
    pyodide.setInterruptBuffer({
      get 0() {
        const value = buffer[0];
        if (!written) {
          written = true;
          Atomics.store(array, 0, SIGINT);
        }
        return value;
      },
      set 0(value: number) {
        buffer[0] = value;
      },
    } as unknown as Int32Array);
    expect(() => pyodide.runPython('for i in range(1_000_000):\n    pass')).toThrow(/KeyboardInterrupt/);
    expect(written).toBe(true);
  });
});
