# Plan runner-001 — No lost stop signals

**v1** (2026-12-30) is the first draft.

**Origin:** the author, 2026-12-29: "fix the stop signal".
The fault was found during sav-001 and recorded in its post-execution report.
**Design:** design 012 (the isolated runner); plan 104.
**Autopilot** per AGENTS.md.

## The defect

The runner page stops a program by writing `SIGINT` (2) into a one-element shared `Int32Array` (`runner/src/main.ts`, `stop`).
Python polls that array while it runs.
Pyodide 0.27.8 polls it like this (`pyodide.asm.js`, `_Py_CheckEmscriptenSignals_Helper`):

```js
let result = Module.Py_EmscriptenSignalBuffer[0];
Module.Py_EmscriptenSignalBuffer[0] = 0;
return result;
```

The read and the clear are two steps, and the clear is unconditional.
A stop written between them is erased unseen.
Python runs on, the page's one-second grace period ends, and the page terminates the worker (`interrupts: "restart"`).
A lesson then loses every variable it had, and the student waits an extra second.

**Evidence:**

| Run | Stops | Lost |
|---|---|---|
| Browser, main's build (sav-001) | 1,969 | 22 (1.1%) |
| Node worker, the pinned Pyodide, the plain array | 3,160 | 147 (4.7%) |
| Node worker, the pinned Pyodide, the buffer below | 19,805 | 0 |

The rate depends on how often the loop polls; the cause is the same.
The fault also makes the offline suite's hang step fail now and then (`expected "sab", received "restart"`).

## Goal

A stop that is written while Python runs is always seen by Python.
A program that swallows the interrupt is still stopped by the grace restart, as today.

## Change (Phase A)

1. New `runner/src/interrupt.ts`, exporting `signalBuffer(shared: Int32Array)`. It returns an object with one accessor property, `0`, and a `reset()`:
   - **get** takes the shared value and clears it in one step (`Atomics.exchange(shared, 0, 0)`), keeps a non-zero value in a private `pending`, and returns `pending`;
   - **set** writes `pending` only. Pyodide's clear therefore clears the signal it has just read, and never one that arrived since;
   - **reset()** sets `pending` to 0.
   `pending` is needed because Pyodide also reads the array without clearing it: `checkInterrupt`, called in blocking file-system calls when Python's lock is not held, throws `EINTR` on a 2 and leaves it for the next poll. A getter that only took the value would lose the signal there.
2. `runner/src/worker.ts`:
   - `boot` passes `signalBuffer(interrupt)` to `pyodide.setInterruptBuffer`. Pyodide uses the argument only through `[0]` and as a truth value; its type says `TypedArray`, so the call has one cast with a comment.
   - `run` calls `reset()` before it starts the job, so a signal read but not acted on in one run cannot stop the next. The page already clears the shared value before it posts a job (`PyWorker.start`), and a stop for the new job that arrives before `run` stays in the shared array.
3. `main.ts`, the envelope, the harness and the site do not change. Pyodide's files are not patched.

**Inline:** about 30 lines, a "trivially-scoped edit" under AGENTS.md "Agent dispatch"; the active session writes it.

## Tests (Phase B, written first)

`runner/test/interrupt.test.ts`, each seen to fail with the plain array where marked (F):

1. (F) Pyodide's poll, copied as a function, with a `SIGINT` written between its read and its clear: the next poll returns 2.
2. Read without clearing (`checkInterrupt`'s use), then a poll: the poll returns 2, and the one after returns 0.
3. A signal is delivered once: poll returns 2, then 0.
4. `reset()` drops a pending signal and leaves a shared one.
5. (F) The pinned Pyodide in Node, one thread: the buffer handed to it writes one `SIGINT` to the shared array straight after Pyodide's first read. A bounded loop must raise `KeyboardInterrupt`. This forces the exact timing, so it needs no luck, and it fails if a new Pyodide release polls in some other way.

The existing browser tests cover the page: `runner.spec.ts` (a hang is stopped by `sab`, a swallowed interrupt by `restart`), `runner-unisolated.spec.ts`, and the offline suite's hang step.

## Verification (Phase C)

- `pnpm -C runner test`, `pnpm -C runner build` (with `tsc`).
- A browser stress run against the built runner: at least 1,900 stops of short endless loops, none answered `restart`. At main's rate of 1.1%, a run that size loses about 21. The script is not committed: it is a measurement, and tests 1 and 5 guard the fault.
- Full `scripts/ci-local.sh --all-books` before merge, because the runner serves every book.
- After merge: redeploy (runner, then site), `e2e:live`, and one stop in a live lesson that keeps its variables.

## Risks

- **Speed:** each poll now calls an accessor and one atomic exchange. Pyodide polls once every 50 checks. Phase C times a CPU-bound program on both builds; a slowdown above 2% stops the plan for a rethink.
- **Upstream:** if Pyodide makes its own poll atomic, or reads the array with `Atomics`, test 5 fails at the version bump and shows it.

## Out of scope

- Tooling only: no unit, project or checkpoint ships, so there is no content verification phase.
- The grace period's length, and programs that swallow the interrupt.
- A report upstream to Pyodide: the author's choice, since it is public.

## Plan Review

## Content Review

## Post-Execution Report
