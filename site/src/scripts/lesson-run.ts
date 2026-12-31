/**
 * Run and Reset on a lesson's code (plan 104 Phase B; design 012 D6, the runnable reading view).
 *
 * Every runnable block (`[data-run]`, set by `renderBlock`) gets Run and Reset, and a block that
 * calls `input()` (`data-stdin`) gets an input box. Runs share one session per lesson (the entry
 * id), like the notebook's kernel (in an aio lesson one per part, each its own notebook, on the
 * same worker; plan aio-005): the first run of a block that needs earlier cells first replays
 * its prelude silently; Reset clears the session. If the runner restarts Python (a hang that
 * swallowed the interrupt), the session is gone, the page says so, and the next run replays the
 * prelude again. Each Run writes a `lesson-run` event (results only, never code).
 * The runner is connected on the first Run, never on page load.
 */

import type { LessonRun, RunBlock } from '../lib/check-model';
import { recordLessonRun, sharedProgress } from '../lib/progress';
import { cutShort, replay, replayFailed } from '../lib/replay';
import type { ResultReply, RunnerClient } from '../lib/runner-client';
import { el, fetchJson, fetchRunFiles, isUnavailable, runner, runnerBooted, runOutput, startingPanel, unavailable, workingPanel } from './run-support';

const contentHash = document.body.dataset.contentHash ?? '';
const article = document.querySelector<HTMLElement>('[data-run-href]');

function warn(error: unknown): void {
  console.warn('py4kids run:', error);
}

/** The blocks run in each session since it was last new (cleared by Reset or a restart). */
const sessions = new Map<string, Set<string>>();
const ranIn = (session: string): Set<string> => {
  let ran = sessions.get(session);
  if (!ran) sessions.set(session, (ran = new Set()));
  return ran;
};
let busy = false;
const CLEARED = 'Everything this lesson ran before was cleared.';

async function lesson(): Promise<LessonRun> {
  return fetchJson<LessonRun>(article!.dataset.runHref!);
}

/** Run a block in its session; `shown`: its own Run, not a silent replay before one. */
async function runCode(client: RunnerClient, data: LessonRun, block: RunBlock, stdin: string, shown: boolean): Promise<ResultReply> {
  const files = await fetchRunFiles(block.files);
  // An aio block: the whole lesson's packages (one worker serves it), its folder, and a trailing
  // expression shown as its notebook shows it. A replay's plots are dropped.
  const aio = data.packages !== undefined && block.cwd !== undefined ? { packages: data.packages, cwd: block.cwd, ...(shown ? { echo: true } : { figures: false }) } : {};
  return client.run({ session: block.session ?? data.session, code: block.code, stdin, files, check: null, budget_ms: data.budget_ms, ...aio }).result;
}


function setButtons(disabled: boolean): void {
  for (const button of document.querySelectorAll<HTMLButtonElement>('[data-lesson-run], [data-lesson-reset]')) button.disabled = disabled;
}

async function onRun(holder: HTMLElement, out: HTMLElement, stdinBox: HTMLTextAreaElement | null): Promise<void> {
  if (busy) return;
  busy = true;
  setButtons(true);
  const key = holder.dataset.key!;
  const started = performance.now();
  const loaded = startingPanel(out);
  let working = () => {};
  if (!loaded) out.replaceChildren(el('p', 'check-status', runnerBooted() ? 'Running…' : 'Starting Python (the first run takes a few seconds)…'));
  try {
    const [data, client] = await Promise.all([lesson(), runner()]).finally(() => loaded?.());
    const block = data.blocks[key];
    if (!block) throw new Error(`no run data for ${key}`);
    working = workingPanel(out, 'Running…');
    const stdin = stdinBox ? stdinBox.value : '';
    const notes: string[] = [];
    const ran = ranIn(block.session ?? data.session);
    const hadState = ran.size > 0;
    let first: ResultReply | null = null;
    const exec = async (runKey: string, runBlock: RunBlock, input: string) => {
      const r = await runCode(client, data, runBlock, input, runKey === key);
      first ??= r;
      // Code cut short left half its names behind: what needs it must run it again.
      if (cutShort(r)) ran.delete(runKey);
      else ran.add(runKey);
      // The worker is gone, and every session with it.
      if (r.interrupts === 'restart') for (const each of sessions.values()) each.clear();
      return r;
    };
    /** Replay, silently, the prelude blocks this session has not run: how many, or null when one was cut short (and the page says so). */
    const replayed = async (note: string): Promise<number | null> => {
      const { count, failed } = await replay(block.prelude.filter((k) => data.blocks[k]), ran, (k) => exec(k, data.blocks[k]!, data.blocks[k]!.sample_input));
      if (count > 0) notes.push(note);
      if (!failed) return count;
      const said = [el('p', 'check-status', replayFailed(failed))];
      if (failed.interrupts === 'restart') said.push(el('p', 'run-note', CLEARED));
      out.replaceChildren(...said);
      return null;
    };
    if ((await replayed('First, the earlier code this example needs was run for you.')) === null) return;
    let result = await exec(key, block, stdin);
    if (hadState && (first as ResultReply | null)?.session_new) {
      // The session was lost (Python restarted): rebuild what this block needs and run it again.
      ran.clear();
      const count = await replayed('Python had started fresh, so the earlier code this example needs was run again first.');
      if (count === null) return;
      if (count > 0) result = await exec(key, block, stdin);
    }
    const parts = runOutput(result, { drawingLabel: `Your drawing for this example` });
    if (result.interrupts === 'restart') parts.push(el('p', 'run-note', CLEARED));
    out.replaceChildren(...notes.map((n) => el('p', 'run-note', n)), ...parts);
    const ok = result.status === 'ok';
    sharedProgress()
      .then((store) => recordLessonRun(store, key, ok, performance.now() - started, contentHash))
      .catch(warn);
  } catch (error) {
    if (isUnavailable(error)) unavailable(out, error);
    else {
      warn(error);
      out.replaceChildren(el('p', 'check-status', 'Something went wrong while running. Try again, or reload the page.'));
    }
  } finally {
    working();
    busy = false;
    setButtons(false);
  }
}

async function onReset(out: HTMLElement): Promise<void> {
  if (busy) return;
  busy = true;
  setButtons(true);
  const working = workingPanel(out, 'Resetting…');
  try {
    const [data, client] = await Promise.all([lesson(), runner()]);
    await client.reset(data.session, data.packages !== undefined ? { packages: data.packages } : {});
    sessions.clear();
    for (const region of document.querySelectorAll<HTMLElement>('[data-run-output]')) region.replaceChildren();
    out.replaceChildren(el('p', 'run-note', 'Reset: Python starts fresh for this lesson.'));
  } catch (error) {
    if (isUnavailable(error)) unavailable(out, error);
    else warn(error);
  } finally {
    working();
    busy = false;
    setButtons(false);
  }
}

function wire(holder: HTMLElement, index: number): void {
  const controls = el('div', 'run-controls');
  let stdinBox: HTMLTextAreaElement | null = null;
  if (holder.dataset.stdin !== undefined) {
    const id = `run-stdin-${index}`;
    const label = el('label', 'work-label', 'Input for input() (one answer per line)');
    label.htmlFor = id;
    stdinBox = el('textarea', 'stdin-input');
    stdinBox.id = id;
    stdinBox.rows = 3;
    stdinBox.spellcheck = false;
    controls.append(label, stdinBox);
    // The sample input, when the lesson has one, fills the box.
    lesson()
      .then((data) => {
        const sample = data.blocks[holder.dataset.key!]?.sample_input ?? '';
        if (stdinBox && stdinBox.value === '' && sample !== '') stdinBox.value = sample;
      })
      .catch(warn);
  }
  const buttons = el('div', 'work-actions');
  const run = el('button', 'button button-primary', 'Run');
  run.type = 'button';
  run.dataset.lessonRun = '';
  const reset = el('button', 'button', 'Reset');
  reset.type = 'button';
  reset.dataset.lessonReset = '';
  reset.title = 'Clear everything this lesson’s runs have made';
  buttons.append(run, reset);
  controls.append(buttons);
  const out = el('div', 'run-output');
  out.dataset.runOutput = '';
  out.setAttribute('aria-live', 'polite');
  controls.append(out);
  holder.append(controls);
  run.addEventListener('click', () => void onRun(holder, out, stdinBox));
  reset.addEventListener('click', () => void onReset(out));
}

if (article) {
  [...article.querySelectorAll<HTMLElement>('[data-run][data-key]')].forEach(wire);
}
