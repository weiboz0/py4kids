/**
 * The interrupt buffer handed to Pyodide (plan runner-001).
 *
 * The page stops a program by writing a signal into a shared array. Pyodide's poll reads element 0
 * and then sets it to 0, in two steps, so a signal written between them would be erased unseen.
 * This buffer takes the signal out of the shared array in one atomic step; Pyodide's clear then
 * reaches only the private copy it has just read.
 */

// Captured before any student code runs: Python can change this scope's globals through `js`.
const exchange = Atomics.exchange;

export interface SignalBuffer {
  /** For `pyodide.setInterruptBuffer`, which uses only `[0]` and whether there is a buffer. */
  buffer: { 0: number };
  /** Drop a signal that was read but not cleared; one still in the shared array stays. */
  reset(): void;
}

export function signalBuffer(shared: Int32Array): SignalBuffer {
  let pending = 0;
  return {
    buffer: {
      get 0() {
        return (pending = exchange(shared, 0, 0) || pending);
      },
      set 0(value: number) {
        pending = value;
      },
    },
    reset() {
      pending = 0;
    },
  };
}
