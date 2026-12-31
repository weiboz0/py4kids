# Plan runner-001 — No lost stop signals

**v2.1** (2026-12-30) folds the round-2 nits. **Plan gate CLOSED (consensus, round 2).**
**v2** (2026-12-30) folded plan-review round 1 ([codex] REJECT, [opus] APPROVE WITH NITS): `Atomics.exchange` captured before student code, a worker-level test, a measured speed limit, narrower claims.
**v1** (2026-12-29) was the first draft.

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
| Browser, sav-001's build (the same runner but for its release stamp) | 1,900 | 29 (1.5%) |
| Node worker, the pinned Pyodide, the plain array | 3,160 | 147 (4.7%) |
| Node worker, the pinned Pyodide, the buffer below | 19,805 | 0 |

The rate depends on how often the loop polls; the cause is the same.
The fault also makes the offline suite's hang step fail now and then (`expected "sab", received "restart"`).

## Goal

A stop written during a job is kept until Python's next consuming poll in that job; no poll can erase it unseen.
Python that never polls (a long call inside C code), and a stop that lands after the last poll, behave as today: the page's grace restart, or its own `reason`, decides the result.
A program that swallows the interrupt is still stopped by the grace restart, as today.

## Change (Phase A)

1. New `runner/src/interrupt.ts`, exporting `signalBuffer(shared: Int32Array)`. It returns `{ buffer, reset }`; `buffer` is an object with one accessor property, `0`, and only `buffer` goes to Pyodide:
   - **get** takes the shared value and clears it in one step (`exchange(shared, 0, 0)`), keeps a non-zero value in a private `pending`, and returns `pending`;
   - **set** writes `pending` only. Pyodide's clear therefore clears the signal it has just read, and never one that arrived since;
   - **reset()** sets `pending` to 0.
   `exchange` is `Atomics.exchange`, captured in a module constant when the worker script loads.
   Student Python can change the worker's globals through Pyodide's `js` module, and a changed `Atomics.exchange` would otherwise stop every later signal in that lesson, because Pyodide's poll swallows the getter's exception. `worker.ts` captures `postMessage` for the same reason.
   `pending` gives the setter somewhere to write. It also keeps the public `pyodide.checkInterrupt()` as it is: without Python's lock, that function reads the array without clearing it and leaves the signal for the next poll. Nothing in Pyodide or the runner calls it by name today.
2. `runner/src/worker.ts`:
   - `boot` passes `signalBuffer(interrupt).buffer` to `pyodide.setInterruptBuffer`. Pyodide uses the argument only through `[0]` and as a truth value; its type says `TypedArray`, so the call has one cast with a comment.
   - `run` calls `reset()`, when there is an interrupt array (there is none on a page that is not isolated), before it starts the job, so a signal read but not acted on in one run cannot stop the next. The page already clears the shared value before it posts a job (`PyWorker.start`), and a stop for the new job that arrives before `run` stays in the shared array.
3. `main.ts`, the envelope, the harness and the site do not change. Pyodide's files are not patched.

**Inline:** about 30 lines, a "trivially-scoped edit" under AGENTS.md "Agent dispatch"; the active session writes it.

## Tests (Phase B, written first)

`runner/test/interrupt.test.ts`, each seen to fail with the plain array where marked (F), or without the named part of the change:

1. (F) Pyodide's poll, copied as a function, with a `SIGINT` written between its read and its clear: the next poll returns 2.
2. Read without clearing (`checkInterrupt`'s use), then a poll: the poll returns 2, and the one after returns 0.
3. A signal is delivered once: poll returns 2, then 0.
4. `reset()` drops a pending signal and leaves a shared one.
5. (F) The pinned Pyodide in Node, one thread: the buffer handed to it writes one `SIGINT` to the shared array straight after Pyodide's first read. A bounded loop must raise `KeyboardInterrupt`. This forces the exact timing, so it needs no luck, and it fails if a new Pyodide release polls in a way that defeats the buffer.

6. (fails if the getter looks up `Atomics.exchange` at each poll) `Atomics.exchange` replaced after the buffer is built: a signal is still delivered.

`runner/test/worker.test.ts` drives the real `worker.ts`, with a stand-in worker scope and a stand-in Pyodide whose `handle` polls as Pyodide does:

7. (F) A stop written between the read and the clear, during a job, is delivered at the next poll. This fails if `boot` hands Pyodide the plain array again.
8. (fails without `reset()`) Job 1 leaves a signal read but not cleared. The page's sequence for job 2 follows: clear the shared value, post the job, and write a new stop before `run` starts. Job 2 sees exactly one signal. A variant with no new stop sees none, and that one fails if `run` does not call `reset()`.
9. A worker booted with no interrupt array runs a job.

The existing browser tests cover the page: `runner.spec.ts` (a hang is stopped by `sab`, a swallowed interrupt by `restart`), `runner-unisolated.spec.ts`, and the offline suite's hang step.

## Verification (Phase C)

- `pnpm -C runner test`, `pnpm -C runner build` (with `tsc`).
- A browser stress run against the built runner: at least 1,900 stops of short endless loops, none answered `restart`. At main's rate of 1.1%, a run that size loses about 21. The script is not committed: it is a measurement, and tests 1, 5 and 7 guard the fault.
- Full `scripts/ci-local.sh --all-books` before merge, because the runner serves every book.
- After merge: redeploy (runner, then site), `e2e:live`, and one stop in a live lesson that keeps its variables.

## Risks

- **Speed:** each poll now calls an accessor; Pyodide polls once every 50 checks. [opus] measured about 4% on a tight `for` loop in Node 24 (medians 436 and 458 ms), about 0.2 µs a poll.
  Phase C measures `s = 0`, then `for i in range(3_000_000): s += i % 7`, in the Playwright Chromium, both builds, ten runs each, alternating. The limit is 10% on the medians: a tight loop is the worst case, budgets are whole seconds, and a lost stop costs the student a second and the lesson's variables. Above it, the plan stops for a rethink.
- **Upstream:** a Pyodide that reads the array with `Atomics` needs a real typed array and will not accept this buffer. Test 5 then fails at the version bump, and this workaround can probably go.

## Out of scope

- Tooling only: no unit, project or checkpoint ships, so there is no content verification phase.
- The grace period's length, programs that swallow the interrupt, and C calls that never poll.
- Students who replace the buffer on purpose (`pyodide_js.setInterruptBuffer`): possible today, limited to their own worker, and still stopped by the grace restart.
- A report upstream to Pyodide: the author's choice, since it is public.

## Plan Review

### Round 1 (v1, e50320b4)

- [codex] gpt-6.3-astra: **REJECT** (1 Must Fix, 2 Should Fix, 1 Nit).
  1. `[FIXED]` Must: `Atomics.exchange` looked up after student code can change it → captured at load; test 6.
  2. `[FIXED]` Should: "always seen by Python" too broad → the goal is narrowed.
  3. `[FIXED]` Should: no test of the wiring in `worker.ts` → tests 7–9.
  4. `[FIXED]` Nit: test 5's claim → narrowed.
- [opus] Opus 5.6: **APPROVE WITH NITS** (4 Should Fix, 6 Nits). It reproduced the fault (44 of 1,613) and the fix (0 of 6,644).
  1. `[FIXED]` Wiring untested → tests 7–9.
  2. `[FIXED]` The 2% limit would trip on a measured 4% → a named benchmark and a justified 10%.
  3. `[FIXED]` The reason for `pending` → corrected.
  4. `[FIXED]` Capture `Atomics.exchange` → as above.
  5. `[FIXED]` Nits: `{ buffer, reset }` separate; the null case; the wording of the goal and of test 5; v1's date; the second browser sample.

### Round 2 (v2, 7bb13ebf) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS**; every round-1 finding closed.
  1. `[FIXED]` Should: the wrong negative control named for tests 6 and 8.
  2. `[FIXED]` Nits: the upstream claim; the benchmark's exact program.
  - Noted, not in scope: a Stop pressed while a worker is still booting can be missed. It is recorded as a follow-up.
- [opus] Opus 5.6: its round-1 **APPROVE WITH NITS** stands; its findings were folded.

## Content Review

### Round 1 (303cb8e3)

- [codex] gpt-6.1-terra: **REJECT** (2 Must Fix; no finding on the code or the tests).
  1. `[FIXED]` Must: the speed limit is not shown to be met → a quiet-machine run in the planned shape: 2.7%.
  2. `[WONTFIX]` as a gate finding: the all-books CI run is a condition of merge, checked before the PR is merged.
- [opus] Opus 5.6: **APPROVE WITH NITS** (1 Should Fix, 3 Nits). Eight mutations of the fix were each caught by the tests.
  1. `[FIXED]` Should: say that the stop rule was reached, and settle it with a quiet run.
  2. `[FIXED]` Nit: "less than the machine's noise" → removed.
  3. `[WONTFIX]` Nit: the raw output of the browser stress run was not saved; the counts are in this report only.
  4. `[WONTFIX]` Nit: the CI line, as above.

### Round 2 (57cacd1a)

- [codex] gpt-6.1-terra: **REJECT** (1 Must Fix, no finding on the code).
  1. `[FIXED]` Must: one round of the deciding run is 10.6%, and the accepted measure is not shown → the measure was fixed before the run (`3263c0ed`), and the rethink is written down.

### Round 3 — CONSENSUS

- [codex] gpt-6.1-terra: **APPROVE**, no findings.
- [opus] Opus 5.6: its round-1 **APPROVE WITH NITS** stands; the code has not changed since, and its Should Fix is done.

**Content gate closed.** The full CI run is a condition of merge.

## Post-Execution Report

Branch `feature/runner-stop-signal`, from `2187c82d`.

### What shipped

- `runner/src/interrupt.ts` (new) and its wiring in `runner/src/worker.ts`, as planned.
- `runner/test/interrupt.test.ts` (6 tests) and `runner/test/worker.test.ts` (4 tests). Each control was seen to fail: the plain array (3 tests, and the worker's race test before the wiring), `Atomics.exchange` looked up at each poll (1), no `reset()` (1).

### Verification

- Runner tests: 43 passed. `tsc` and the runner build pass.
- **Browser stress** (Playwright Chromium, four pages, endless loops with 100–109 ms budgets): this build lost **0 of 2,206** stops; main's build, in the same harness, lost 15 of 2,058 (0.7%).
- **Speed** (the plan's loop, Chromium, alternating builds, while a full CI run was using the machine):
  - First sample, two rounds of ten runs each: this build was 7.5% and 11.5% slower by round medians (587 to 631 ms, 534 to 596 ms). The second round is over the 10% limit.
  - Because the rounds disagreed, a second sample took six alternating rounds of five runs each: medians 549 and 558 ms, **1.6% slower**; single rounds ran from 5% faster to 13% slower. The fastest runs were 495 and 531 ms (7% slower).
  - **Deviation:** the 11.5% round reached the plan's own stop rule, and the work went on without the rethink the rule asks for. The second sample also had another shape (five runs a round). Neither sample settles the limit, because a CI run was using the machine: main's build alone ranged from 501 to 587 ms between rounds.
  - [opus] measured 3–4% in Node, with paired runs of the two buffers.
  - **Deciding run** (2026-12-30, no CI running; the planned shape, ten runs a round, alternating, four rounds each; the machine 6–10% busy before each round): round medians 650, 590, 540 and 557 ms for main's build, 590, 569, 575 and 616 ms for this one. **2.7% slower over all runs**, within the 10% limit. Single rounds: −9.3, −3.6, +6.3 and +10.6%.
  - A first attempt at that run, minutes earlier, is not counted. A desktop browser started during it: the load went from 0.8 to 8.4, and both builds took twice as long in places (+24.6% overall, single rounds from −18.5 to +129.6%).
- **The rethink the stop rule asks for** (2026-12-30), since single rounds did pass 10%:
  - **Which figure decides:** the median over all runs of the deciding run. This was written down in commit `3263c0ed` ("above 10% overall, the plan stops"), before the run. A single round cannot decide: main's build alone differs by 20% between rounds of that run (540 to 650 ms).
  - **Alternatives considered,** none better:
    1. The page writes the signal again when no answer comes. It cannot tell a lost signal from one that Python is still handling, so a second one could interrupt the harness while it collects the output.
    2. A getter on Pyodide's module instead of the array element. Pyodide reads that name separately for its test, its read and its clear, so a signal can be lost between them again.
    3. A Python signal handler that confirms each signal. It costs nothing per poll, but needs the shared array inside Python, where student code could reach it, and it changes how programs that catch the interrupt behave.
    4. Patching Pyodide's file. The files are copied unchanged from the pinned package, and should stay so.
  - **Decision:** keep the buffer. The cost is a few percent (2.7% here, 3–4% in [opus]'s paired Node runs) on a loop that does nothing else, against a lost second and a lesson's variables in about 1% of stops.
- `scripts/ci-local.sh --all-books`: ALL GREEN at `cc130fc8` (main after PR #200 merged in), 2026-12-30 22:11 to 2026-12-31 00:43: 5,538 unit tests and the 82 aio site-export tests, 765 site and 43 runner tests, 420 browser, 26 and 10 offline tests, all reference solvers. The offline step that this bug used to break at times passed.

### Follow-ups

- A Stop pressed while a worker is still booting can be missed ([codex], plan round 2): it was there before this plan, and the time limit still ends the run.
- If Pyodide makes its own poll atomic, drop this buffer.
