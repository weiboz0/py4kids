/**
 * An origin in memory, for running the real service workers (runner/src/sw.ts, site/src/sw.ts) under
 * vitest with every interleaving under the test's control: Cache Storage, IndexedDB
 * (fake-indexeddb), Web Locks in request order, a registration with its installing, waiting and
 * active workers, and a server whose files a test can hold back or take away.
 */
import { IDBFactory } from 'fake-indexeddb';
import { spawnSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { build } from 'esbuild';
import { join } from 'node:path';

const ROOT = join(import.meta.dirname, '..', '..', '..');
export const HEX = (c: string) => c.repeat(64);

/** The release that was live before plan aio-005; its workers know nothing of retention.ts. */
export const DEPLOYED = '2187c82d';
type Entry = 'runner/src/sw.ts' | 'site/src/sw.ts';
/** That release's own worker source, taken from git. */
function deployedSource(entry: Entry): string {
  const dir = join(ROOT, 'site', 'node_modules', '.cache', `py4kids-sources-${DEPLOYED}`);
  mkdirSync(dir, { recursive: true });
  const tar = spawnSync('bash', ['-c', `set -o pipefail; git -C "${ROOT}" archive ${DEPLOYED} runner/src site/src | tar x -C "${dir}"`], { encoding: 'utf-8' });
  if (tar.status !== 0) throw new Error(`the deployed release's source: ${tar.stderr}`);
  return join(dir, entry);
}

const bundles = new Map<string, Promise<string>>();
/** The worker's script, bundled as the build does, with the test points built in. */
function bundled(entry: string): Promise<string> {
  let text = bundles.get(entry);
  if (!text) {
    text = build({ entryPoints: [entry], bundle: true, format: 'iife', target: 'es2023', write: false, define: { __PY4KIDS_TEST_HOOKS__: 'true' } }).then((o) => o.outputFiles[0]!.text);
    bundles.set(entry, text);
  }
  return text;
}

class FakeCache {
  readonly files = new Map<string, Response>();
  private key = (r: Request | string) => new URL(typeof r === 'string' ? r : r.url, 'http://x').pathname;
  match = async (r: Request | string) => this.files.get(this.key(r))?.clone();
  put = async (r: Request | string, response: Response) => void this.files.set(this.key(r), response);
}

type LockTask = () => unknown;
/** Web Locks: exclusive and shared, granted in request order. */
class FakeLocks {
  private readonly held = new Map<string, { mode: string; count: number }>();
  private queue: { name: string; mode: string; grant: () => void }[] = [];
  request = (name: string, a: LockTask | { mode?: string }, b?: LockTask): Promise<unknown> => {
    const task = (b ?? a) as LockTask;
    const mode = b ? ((a as { mode?: string }).mode ?? 'exclusive') : 'exclusive';
    return new Promise((resolve, reject) => {
      this.queue.push({
        name,
        mode,
        grant: () => {
          const h = this.held.get(name) ?? { mode, count: 0 };
          h.count++;
          this.held.set(name, h);
          void Promise.resolve()
            .then(task)
            .then(resolve, reject)
            .finally(() => {
              if (--h.count === 0) this.held.delete(name);
              this.pump();
            });
        },
      });
      this.pump();
    });
  };
  private pump() {
    const blocked = new Set<string>();
    this.queue = this.queue.filter((q) => {
      const h = this.held.get(q.name);
      if (blocked.has(q.name) || (h && !(h.mode === 'shared' && q.mode === 'shared'))) {
        blocked.add(q.name);
        return true;
      }
      q.grant();
      return false;
    });
  }
  waitingFor = (name: string) => this.queue.filter((q) => q.name === name).length;
  /** Hold `name`; resolves with its release. */
  hold(name: string): Promise<() => void> {
    return new Promise((ready) => void this.request(name, () => new Promise<void>((release) => ready(release))));
  }
}

type Handler = (event: Record<string, unknown>) => void;
export class FakeWorker {
  state = 'installing';
  readonly handlers = new Map<string, Handler>();
  readonly origin: FakeOrigin;
  readonly release: string;
  readonly scriptURL: string;
  /** The script of its release's own page. */
  script?: string;
  installed: Promise<boolean> = Promise.resolve(false);
  constructor(origin: FakeOrigin, release: string) {
    this.origin = origin;
    this.release = release;
    this.scriptURL = `http://x/sw.js?r=${release}`;
  }
  /** `source`: a page unless said otherwise. */
  postMessage = (data: unknown, ports: MessagePort[] = [], source: object = new this.origin.Client()) => void this.dispatch('message', { data, ports, source });
  async dispatch(type: string, extra: object = {}): Promise<void> {
    const waits: Promise<unknown>[] = [];
    this.handlers.get(type)?.({ ...extra, waitUntil: (p: Promise<unknown>) => waits.push(p) });
    await Promise.all(waits);
  }
  /** Send `data` and resolve with the first answer that is not progress, and the progress. */
  ask(data: object): Promise<{ answer: Record<string, unknown>; progress: { bytes: number; total: number }[] }> {
    return new Promise((resolve) => {
      const channel = new MessageChannel();
      const progress: { bytes: number; total: number }[] = [];
      channel.port1.onmessage = (event) => {
        if (event.data.type === 'progress') return void progress.push(event.data);
        channel.port1.close();
        resolve({ answer: event.data, progress });
      };
      this.postMessage(data, [channel.port2]);
    });
  }
}

export interface Server {
  /** `/release.json` and every file's body (its URL is its body). */
  release: { release_id: string } & Record<string, unknown>;
  files: Set<string>;
  /** A file's body, when not its URL. */
  bodies?: Record<string, string>;
}

export class FakeOrigin {
  readonly Client = class {};
  readonly stores = new Map<string, FakeCache>();
  readonly locks = new FakeLocks();
  readonly indexedDB = new IDBFactory();
  readonly fetched: string[] = [];
  readonly registration = { installing: null as FakeWorker | null, waiting: null as FakeWorker | null, active: null as FakeWorker | null };
  /** What the open windows answer `which-release` with. */
  windows: { release_id: string; script?: string }[] = [];
  server!: Server;
  /** Awaited before a file is served. */
  delay: (url: string) => Promise<void> = async () => {};
  offline = false;
  private readonly entry: Entry;
  constructor(entry: Entry) {
    this.entry = entry;
  }

  readonly caches = {
    open: async (name: string) => {
      if (!this.stores.has(name)) this.stores.set(name, new FakeCache());
      return this.stores.get(name)!;
    },
    has: async (name: string) => this.stores.has(name),
    keys: async () => [...this.stores.keys()],
    delete: async (name: string) => this.stores.delete(name),
  };
  /** Put `urls` in the cache `name`, as an earlier release left them. */
  seed(name: string, urls: string[]): void {
    const cache = new FakeCache();
    for (const url of urls) cache.files.set(url, new Response(`old ${url}`));
    this.stores.set(name, cache);
  }
  names = () => [...this.stores.keys()].sort();
  has = (name: string, urls: string[]) => urls.every((u) => this.stores.get(name)?.files.has(u));

  private fetch = async (input: string | Request) => {
    const url = new URL(typeof input === 'string' ? input : input.url, 'http://x').pathname;
    if (this.offline) throw new TypeError('offline');
    const { release, files, bodies = {} } = this.server;
    if (url === '/release.json') return new Response(JSON.stringify(release));
    this.fetched.push(url);
    await this.delay(url);
    return files.has(url) ? new Response(Object.hasOwn(bodies, url) ? bodies[url] : url) : new Response('', { status: 404 });
  };

  /** What the active worker answers a page's request with: its body, or null when it fails. */
  async get(url: string, mode = 'cors'): Promise<string | null> {
    let answer: Promise<Response> | undefined;
    await this.registration.active!.dispatch('fetch', { request: { method: 'GET', url: `http://x${url}`, mode, cache: 'default' }, respondWith: (p: Promise<Response>) => (answer = p) });
    try {
      return await (await answer!).text();
    } catch {
      return null;
    }
  }

  /** Register the server's release: its worker starts installing (`deployed`: with that release's own script). Resolves once the script has run. */
  async register(deployed = false): Promise<FakeWorker> {
    const code = await bundled(deployed ? deployedSource(this.entry) : join(ROOT, this.entry));
    const worker = new FakeWorker(this, this.server.release.release_id);
    worker.script = (this.server.release.shell as { files: { url: string }[] }).files.find((f) => f.url.endsWith('.js'))?.url;
    // What a worker posts to another arrives with the sender as its source, not a Client.
    const seen = (w: FakeWorker | null) =>
      w && Object.assign(Object.create(w), { postMessage: (data: unknown, ports: MessagePort[]) => w.postMessage(data, ports, worker) });
    const views = new Map<FakeWorker, FakeWorker>();
    const view = (w: FakeWorker | null) => {
      if (!w) return null;
      if (!views.has(w)) {
        const v = seen(w)!;
        Object.defineProperty(v, 'state', { get: () => w.state });
        views.set(w, v);
      }
      return views.get(w)!;
    };
    const registration = this.registration;
    const self = {
      location: new URL(worker.scriptURL),
      serviceWorker: worker,
      registration: {
        get installing() {
          return view(registration.installing);
        },
        get waiting() {
          return view(registration.waiting);
        },
        get active() {
          return view(registration.active);
        },
      },
      addEventListener: (type: string, handler: Handler) => worker.handlers.set(type, handler),
      clients: {
        matchAll: async () => this.windows.map((answer) => ({ postMessage: (_m: unknown, ports: MessagePort[]) => ports[0]!.postMessage(answer) })),
      },
      skipWaiting: async () => this.activate(worker),
    };
    registration.installing = worker;
    new Function('self', 'caches', 'navigator', 'indexedDB', 'fetch', 'Client', code)(self, this.caches, { locks: this.locks }, this.indexedDB, this.fetch, this.Client);
    worker.installed = worker.dispatch('install').then(
      () => {
        worker.state = 'installed';
        registration.installing = null;
        registration.waiting = worker;
        return true;
      },
      () => {
        worker.state = 'redundant';
        registration.installing = null;
        return false;
      },
    );
    return worker;
  }
  async activate(worker: FakeWorker): Promise<void> {
    if (this.registration.active) this.registration.active.state = 'redundant';
    this.registration.active = worker;
    this.registration.waiting = null;
    worker.state = 'activating';
    await worker.dispatch('activate');
    worker.state = 'activated';
    this.windows = [{ release_id: worker.release, script: worker.script }];
  }
}
