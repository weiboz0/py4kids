/**
 * What the run and check islands share (plan 104 Phase B): the page's one runner connection,
 * opened on the first Run or Check (never on page load), the lazy same-origin fetches, and the
 * output rendering. Nothing here sends anything anywhere but the runner iframe (by `postMessage`)
 * and this site's own origin (the projections and files).
 */

import { connectRunner, RunnerBootError, RunnerUnavailableError, RunnerVersionError, type PackageName, type ResultReply, type RunFile, type RunImage, type RunnerClient } from '../lib/runner-client';
import type { ClientFile, Segment } from '../lib/check-model';
import { turtleSvg } from '../lib/turtle';
import { wordList } from '../lib/words';

let connected: RunnerClient | null = null;
let connecting: Promise<RunnerClient> | null = null;
let booted = false;

/**
 * The scientific packages this page's code uses (plan aio-005 Phase E), from its markup: `[]` on an
 * aio page that uses none, null on a page that has nothing to say of them (a py4kids page).
 */
export const pagePackages = ((): PackageName[] | null => {
  const named = document.querySelector<HTMLElement>('[data-runner-packages]')?.dataset.runnerPackages;
  return named === undefined ? null : (named.split(',').filter(Boolean) as PackageName[]);
})();

/** Is Python already booted on this page? (The UI then says "Running…" and not "Starting…".) */
export const runnerBooted = () => booted;

/**
 * The page's one runner client, connected but not necessarily booted (plan 105: a download's
 * `precache` and the update handshake need the runner page, not Python).
 */
export function runnerConnection(): RunnerClient {
  if (!connected) {
    const holder = document.createElement('div');
    holder.className = 'runner-holder';
    holder.hidden = true;
    document.body.append(holder);
    // The page's packages in the runner's URL: it boots the right Python first.
    connected = connectRunner(holder, undefined, undefined, pagePackages ?? []).client;
  }
  return connected;
}

const loadingListeners = new Set<(loaded: number, total: number) => void>();
/** Package bytes loaded: told to every region that waits (`startingPanel`). */
function onLoading(loaded: number, total: number): void {
  for (const listener of loadingListeners) listener(loaded, total);
}

/**
 * Words over a bar that keeps moving, and the seconds so far (for the eye: no screen reader reads them).
 * `late`: the bar and the seconds show only after a moment, so a quick run does not flash them.
 */
function movingPanel(region: HTMLElement, words: string, late = false) {
  const text = el('p', 'check-status', words);
  text.dataset.loadingText = '';
  const bar = el('progress', 'loading-bar');
  bar.setAttribute('aria-label', 'Python is working');
  const clock = el('span', 'loading-clock');
  clock.setAttribute('aria-hidden', 'true');
  const box = el('div', `runner-starting${late ? ' is-late' : ''}`);
  box.append(text, bar, clock);
  region.replaceChildren(box);
  const started = Date.now();
  let before = '';
  const tick = (lead = before) => {
    before = lead;
    clock.textContent = `${lead}${Math.round((Date.now() - started) / 1000)} s`;
  };
  tick();
  const timer = setInterval(() => tick(), 1000);
  return { text, bar, tick, end: () => clearInterval(timer) };
}

/**
 * What a page with packages shows in `region` until its first Python is up, which takes ten seconds
 * and more: what is loading, in words, with a bar that fills and then keeps moving. Returns its end;
 * null when Python is up, or the page has no packages (its own "Starting Python" line does then).
 */
export function startingPanel(region: HTMLElement): (() => void) | null {
  if (booted || !pagePackages?.length) return null;
  const names = wordList(pagePackages);
  const { text, bar, tick, end } = movingPanel(region, `Loading ${names} (first time only)…`);
  const opening = `Starting Python with ${names}. This can take 10 to 20 seconds…`;
  const mb = (bytes: number) => (bytes / 1_000_000).toFixed(0);
  const listener = (loaded: number, total: number) => {
    if (loaded < total) {
      bar.max = total;
      bar.value = loaded;
      tick(`${mb(loaded)} of ${mb(total)} MB, `);
    } else {
      // Every byte is here; Python now opens the packages, which is most of the wait on a fast line.
      bar.removeAttribute('value');
      // (Told once for each module imported: a live region is not to be written again.)
      if (text.textContent !== opening) text.textContent = opening;
      tick('');
    }
  };
  loadingListeners.add(listener);
  return () => {
    end();
    loadingListeners.delete(listener);
  };
}

/**
 * `words` in `region` while Python works: a plain line, or on a page with packages, where a run may
 * wait ten seconds for a fresh Python (after a Reset or a program that had to be stopped), the
 * moving panel. Returns its end.
 */
export function workingPanel(region: HTMLElement, words: string): () => void {
  if (pagePackages?.length) return movingPanel(region, words, true).end;
  region.replaceChildren(el('p', 'check-status', words));
  return () => {};
}

/** The page's runner client, connected and booted; rejects with `RunnerUnavailableError`. */
export function runner(): Promise<RunnerClient> {
  connecting ??= (async () => {
    const client = runnerConnection();
    await client.ping(pagePackages?.length ? { packages: pagePackages, onLoading } : {});
    booted = true;
    return client;
  })().catch((error: unknown) => {
    connecting = null;
    throw error instanceof Error ? error : new RunnerUnavailableError(String(error));
  });
  return connecting;
}

/** A fresh, unique session id for one check run (the envelope's id pattern). */
export function freshSession(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(12));
  return `check-${[...bytes].map((b) => b.toString(16).padStart(2, '0')).join('')}`;
}

// ---------------------------------------------------------------------------------------------
// Fetching

const cache = new Map<string, Promise<unknown>>();

/** The site has no such file, as after a deploy that replaced a versioned one. */
export class MissingFileError extends Error {}

/**
 * Is it a missing file? A 404, or a page served in its place: Cloudflare Pages answers a missing
 * path with the home page and status 200 when the site has no `404.html`.
 */
const isMissing = (r: Response): boolean => r.status === 404 || (r.headers.get('content-type') ?? '').startsWith('text/html');

/** A same-origin JSON projection, fetched once per page; rejects with `MissingFileError` when there is none. */
export function fetchJson<T>(url: string): Promise<T> {
  if (!url.startsWith('/') || url.startsWith('//')) return Promise.reject(new Error(`not a site path: ${url}`));
  let promise = cache.get(url) as Promise<T> | undefined;
  if (!promise) {
    promise = fetch(url, { credentials: 'same-origin' }).then((r) => {
      if (isMissing(r)) throw new MissingFileError(`${url}: missing (${r.status})`);
      if (!r.ok) throw new Error(`${url}: ${r.status}`);
      return r.json() as Promise<T>;
    });
    promise.catch(() => cache.delete(url));
    cache.set(url, promise);
  }
  return promise;
}

async function fetchBytes(url: string): Promise<Uint8Array> {
  if (!url.startsWith('/') || url.startsWith('//')) throw new Error(`not a site path: ${url}`);
  const response = await fetch(url, { credentials: 'same-origin' });
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return new Uint8Array(await response.arrayBuffer());
}

/** A same-origin text file (a fixture's input or expected output). */
export async function fetchText(url: string): Promise<string> {
  return new TextDecoder().decode(await fetchBytes(url));
}

/** A file to mount: UTF-8 text as is, anything else base64. */
export async function fetchRunFile(file: ClientFile): Promise<RunFile> {
  const bytes = await fetchBytes(file.url);
  try {
    return { path: file.path, data: new TextDecoder('utf-8', { fatal: true }).decode(bytes), encoding: 'utf-8' };
  } catch {
    let binary = '';
    for (const b of bytes) binary += String.fromCharCode(b);
    return { path: file.path, data: btoa(binary), encoding: 'base64' };
  }
}

export const fetchRunFiles = (files: ClientFile[]): Promise<RunFile[]> => Promise.all(files.map(fetchRunFile));

// ---------------------------------------------------------------------------------------------
// Output

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, className?: string, text?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

/** A labelled `<pre>` block of program text (stdout, stderr, input). */
export function textBlock(label: string, text: string, className = ''): HTMLElement {
  const box = el('div', `io ${className}`.trim());
  box.append(el('p', 'io-label', label));
  const pre = el('pre', 'output-text');
  pre.tabIndex = 0;
  pre.append(el('code', undefined, text));
  box.append(pre);
  return box;
}

/** A turtle drawing from returned segments (no style attribute: an SVG string we built). */
export function drawing(segments: Segment[], label: string): HTMLElement | null {
  if (segments.length === 0) return null;
  const figure = el('figure', 'turtle');
  figure.innerHTML = turtleSvg(segments, label);
  return figure;
}

/** The "Python restarted" note when a run cost a worker restart. */
export function restartNote(result: ResultReply): string | null {
  if (result.interrupts !== 'restart') return null;
  const seconds = Math.max(1, Math.round(result.timing.restart_ms / 1000));
  return `Python had to restart to stop your program (about ${seconds} s).`;
}

/** The harness's own line about plots beyond its limits (runner/py/harness.py `_figures`). */
const PLOTS_NOTE = /(?:^|\n)(\d+ plots? (?:is|are) not shown \([^\n]*\)\.)\n?$/;

/** A run's plots, each drawn on a canvas (the CSP allows no image made on the page) with its label. */
export function plots(images: RunImage[]): HTMLElement {
  const box = el('div', 'run-plots');
  images.forEach((image, i) => {
    const canvas = el('canvas', 'run-plot');
    canvas.width = image.width;
    canvas.height = image.height;
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', `Plot ${i + 1} of ${images.length} from your code`);
    box.append(canvas);
    const bytes = Uint8Array.from(atob(image.png), (c) => c.charCodeAt(0));
    createImageBitmap(new Blob([bytes], { type: 'image/png' }))
      .then((bitmap) => canvas.getContext('2d')!.drawImage(bitmap, 0, 0))
      .catch((error: unknown) => {
        console.warn('py4kids plot:', error);
        canvas.replaceWith(el('p', 'run-note', `Plot ${i + 1} could not be drawn.`));
      });
  });
  return box;
}

/** What a run's stdout, stderr and status say, as output blocks. */
export function runOutput(result: ResultReply, options: { drawingLabel: string }): HTMLElement[] {
  const out: HTMLElement[] = [];
  if (result.stdout !== '') out.push(textBlock('Output', result.stdout, 'io-output'));
  const images = result.images ?? [];
  const note = PLOTS_NOTE.exec(result.stderr)?.[1];
  const stderr = note === undefined ? result.stderr : result.stderr.replace(PLOTS_NOTE, '\n').replace(/^\n$/, '');
  if (stderr !== '') {
    // A program with packages that finished may still have been warned: that is no error.
    const warned = pagePackages !== null && result.status === 'ok';
    out.push(textBlock(result.status === 'timeout' ? 'Stopped' : warned ? 'Warnings' : 'Error', stderr, warned ? 'io-warning' : 'io-error'));
  }
  if (images.length > 0) out.push(plots(images));
  if (note !== undefined) out.push(el('p', 'run-note', note));
  if (result.stdout === '' && stderr === '' && images.length === 0 && result.status === 'ok' && result.segments.length === 0) {
    out.push(el('p', 'run-note', 'Your program ran and printed nothing.'));
  }
  if (result.status === 'interrupted') out.push(el('p', 'run-note', 'Stopped.'));
  if (result.truncated) out.push(el('p', 'run-note', 'The output was long, so only the start is shown.'));
  const restarted = restartNote(result);
  if (restarted) out.push(el('p', 'run-note', restarted));
  const svg = drawing(result.segments, options.drawingLabel);
  if (svg) out.push(svg);
  return out;
}

/** The "Python is unavailable" message, with a reload button. */
export function unavailable(region: HTMLElement, error?: unknown): void {
  region.replaceChildren();
  const box = el('div', 'runner-unavailable');
  box.setAttribute('role', 'alert');
  // The device holds this page and an older release's Python: an update that was cut off (plan aio-005).
  const text =
    error instanceof RunnerVersionError
      ? 'The update of this site is not finished on this device: its Python is still the earlier one, which cannot run this. Connect to the internet and open this page, then close every tab of this site and open it again.'
      : error instanceof RunnerBootError && error.reason === 'packages'
        ? error.message
        : 'Python is not available right now, so this cannot run. Reloading the page usually fixes it.';
  box.append(el('p', undefined, text));
  const reload = el('button', 'button', 'Reload the page');
  reload.type = 'button';
  reload.addEventListener('click', () => location.reload());
  box.append(reload);
  region.append(box);
}

export const isUnavailable = (error: unknown) => error instanceof RunnerUnavailableError;
