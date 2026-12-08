/**
 * The concept map's island (plan 103 "Mastery map and cards (D8)"; plan site-ux-001 Phase F.5):
 * fills each concept's bar from `/<book>/mastery.json` and the on-device card boxes (design 015
 * D5: 1/k weighting, box >= 3, an unreviewed card scores 0), or shows "not started" (cards, none
 * reviewed) or "no practice yet" (no attributed card). Opens the map once the reader has reviewed
 * at least one card of the book, and re-renders after a progress import.
 */

import { PROGRESS_IMPORTED_EVENT } from '../lib/dom-events';
import { bookEvidence, evidenceText, hasBookProgress, type MasteryProjection } from '../lib/mastery-score';
import { sharedProgress } from '../lib/progress';

let projection: Promise<MasteryProjection> | null = null;

function loadProjection(book: string): Promise<MasteryProjection> {
  projection ??= fetch(`/${book}/mastery.json`).then((response) => {
    if (!response.ok) throw new Error(`mastery.json: HTTP ${response.status}`);
    return response.json() as Promise<MasteryProjection>;
  });
  return projection;
}

async function render(section: HTMLElement, onLoad = false): Promise<void> {
  const book = section.dataset.book!;
  const store = await sharedProgress();
  const [states, events] = await Promise.all([store.cards(book), store.events()]);
  // Nothing of this book on the device: the build-time map is already exact (closed, every row
  // "not started" or "no practice yet"), so the page load skips the projection (hasBookProgress).
  if (onLoad && !hasBookProgress(book, states, events)) {
    section.dataset.ready = '';
    return;
  }
  const proj = await loadProjection(book);
  const details = section.querySelector<HTMLDetailsElement>('[data-mastery-details]');
  if (details && states.size > 0) details.open = true;
  const evidence = bookEvidence(proj, states);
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
  section.dataset.ready = '';
}

function main(): void {
  const section = document.querySelector<HTMLElement>('[data-mastery]');
  if (!section?.dataset.book) return;
  const refresh = (onLoad = false) => render(section, onLoad).catch((error: unknown) => console.warn('py4kids mastery:', error));
  void refresh(true);
  document.addEventListener(PROGRESS_IMPORTED_EVENT, () => void refresh());
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) void refresh();
  });
}

main();
