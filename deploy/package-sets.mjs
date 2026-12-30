/**
 * The files of the scientific package sets in a runner's `release.json` (plan aio-005). Apart from
 * deploy/release.mjs, which needs Node, because the runner's service worker uses it too.
 */

/** The files of the package sets `names`, each once: `{ files, bytes }`. */
export function packageFiles(packages, names) {
  const byUrl = new Map();
  for (const name of names) {
    const set = packages && Object.hasOwn(packages.sets, name) ? packages.sets[name] : undefined;
    if (!set) throw new Error(`release: the runner has no package ${name}`);
    for (const file of set.files) byUrl.set(file.url, file);
  }
  const files = [...byUrl.values()];
  return { files, bytes: files.reduce((n, f) => n + f.bytes, 0) };
}
