/**
 * The concept map's island (plan 103 "Mastery map and cards (D8)"; plan site-ux-001 Phase F.5):
 * fills each concept's bar from `/<book>/mastery.json`, the on-device card boxes and the items'
 * current-revision bests (design 015 D5: 1/k weighting, box >= 3, an unreviewed card and an
 * unattempted item score 0; plan cases-001 D.5), or shows "not started" (evidence, none reviewed
 * or attempted) or "no practice yet" (nothing attributed). Opens the map once the reader has
 * reviewed a card or attempted an item of the book, and re-renders after a progress import. On
 * page load (and a back-forward cache restore) it skips `/<book>/mastery.json` when the device
 * holds nothing of the book (mastery-island.ts `hasBookProgress`); an import always fetches it.
 */

import { bindIsland, islandData, type IslandData } from '../lib/mastery-island';
import { bookEvidence, evidenceText, itemsProgress, type MasteryProjection } from '../lib/mastery-score';
import { sharedProgress } from '../lib/progress';

let projection: Promise<MasteryProjection> | null = null;

function loadProjection(book: string): Promise<MasteryProjection> {
  projection ??= fetch(`/${book}/mastery.json`).then((response) => {
    if (!response.ok) throw new Error(`mastery.json: HTTP ${response.status}`);
    return response.json() as Promise<MasteryProjection>;
  });
  return projection;
}

function fill(section: HTMLElement, { projection: proj, states, events }: IslandData): void {
  const progress = itemsProgress(proj, events);
  const details = section.querySelector<HTMLDetailsElement>('[data-mastery-details]');
  if (details && (states.size > 0 || [...progress.values()].some((p) => p.attempted))) details.open = true;
  const evidence = bookEvidence(proj, states, progress);
  for (const row of section.querySelectorAll<HTMLElement>('[data-concept]')) {
    const e = evidence.get(row.dataset.concept!);
    if (!e) continue;
    const { pct, text } = evidenceText(e);
    const bar = row.querySelector<HTMLProgressElement>('[data-mastery-bar]');
    const label = row.querySelector<HTMLElement>('[data-mastery-pct]');
    if (bar) {
      bar.hidden = pct === null;
      bar.value = pct ?? 0;
    }
    if (label) label.textContent = text;
    row.dataset.state = e.state;
  }
}

function main(): void {
  const section = document.querySelector<HTMLElement>('[data-mastery]');
  if (!section?.dataset.book) return;
  const book = section.dataset.book;
  bindIsland(document, window, {
    read: async (skipIfEmpty) => islandData(await sharedProgress(), book, loadProjection, skipIfEmpty),
    apply: (data) => {
      // null: nothing of this book on the device, and the build-time map is already exact (closed,
      // every row "not started" or "no practice yet").
      if (data) fill(section, data);
      section.dataset.ready = '';
    },
    fail: (error) => console.warn('py4kids mastery:', error),
  });
}

main();
