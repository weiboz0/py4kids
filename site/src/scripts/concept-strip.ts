/**
 * The concept strip's island (plan site-ux-001 Phase F.4; plan cases-001 D.5-D.6): fills each row
 * of the strip under the entry's title from `/<book>/mastery.json`, the on-device Leitner boxes
 * and the progress events, with design 015 D5's formula over the entry's own cards and items (an
 * unreviewed card and an unattempted item score 0; an item scores its current-revision best), and
 * the unit status line (done / in progress).
 *
 * - Card reviews happen on the deck page and most Checks and checklists on the practice page, so
 *   the strip reads the store on every page load (and on a back-forward cache restore), and skips
 *   `/<book>/mastery.json` then when the device holds nothing of the book (mastery-island.ts
 *   `hasBookProgress`); it re-renders, fetching it, after a progress import
 *   (`PROGRESS_IMPORTED_EVENT`), and after a Check or a checklist on this page (`CHECK_EVENT`,
 *   `CHECKLIST_EVENT`): an in-class Try-it is checked in the reading view (plan tryit-001, design
 *   015 D8).
 * - A link to a teaching marker on this page (`data-teaches-key`) is pointed at the section that
 *   holds the marked block, when the reading view renders one.
 */

import { CHECK_EVENT, CHECKLIST_EVENT } from '../lib/dom-events';
import { fillStrip } from '../lib/mastery-fill';
import { bindIsland, islandData } from '../lib/mastery-island';
import type { MasteryProjection } from '../lib/mastery-score';
import { sharedProgress } from '../lib/progress';

let projection: Promise<MasteryProjection> | null = null;

function loadProjection(book: string): Promise<MasteryProjection> {
  projection ??= fetch(`/${book}/mastery.json`).then((response) => {
    if (!response.ok) throw new Error(`mastery.json: HTTP ${response.status}`);
    return response.json() as Promise<MasteryProjection>;
  });
  return projection;
}

/** Point same-page teaching links at the band or card section holding the marked block. */
function resolveAnchors(strip: HTMLElement): void {
  for (const link of strip.querySelectorAll<HTMLAnchorElement>('a[data-teaches-key]')) {
    const key = link.dataset.teachesKey!;
    const block = [...document.querySelectorAll<HTMLElement>('[data-key]')].find((el) => el.dataset.key === key);
    if (!block) continue;
    // A flat lesson has no section: the link keeps the build-time href (the section anchor, or the page).
    const section = block.closest<HTMLElement>('section[id]');
    if (section) link.hash = section.id;
  }
}

function main(): void {
  const strip = document.querySelector<HTMLElement>('[data-concept-strip]');
  if (!strip) return;
  resolveAnchors(strip);
  const book = strip.dataset.book!;
  const entry = strip.dataset.entry!;
  const refresh = bindIsland(document, window, {
    read: async (skipIfEmpty) => islandData(await sharedProgress(), book, loadProjection, skipIfEmpty),
    apply: (data) => {
      // null: nothing of this book on the device, and the build-time rows are already exact.
      // Every value first, then the writes (fillStrip); bindIsland counts a read as shown once this returns.
      if (data) fillStrip(strip, entry, data);
      strip.dataset.ready = '';
    },
    fail: (error) => console.warn('py4kids concept strip:', error),
  });
  document.addEventListener(CHECK_EVENT, () => void refresh(false));
  document.addEventListener(CHECKLIST_EVENT, () => void refresh(false));
}

main();
