/**
 * The concept strip's island (plan site-ux-001 Phase F.4): fills each row of the strip under the
 * entry's title from `/<book>/mastery.json` and the on-device Leitner boxes, with design 015 D5's
 * formula over the entry's own cards (an unreviewed card scores 0).
 *
 * - Card reviews happen on the deck page, so the strip reads the store on every page load (and
 *   on a back-forward cache restore); it re-renders after a progress import
 *   (`PROGRESS_IMPORTED_EVENT`). cases-001 adds `CHECK_EVENT`.
 * - A link to a teaching marker on this page (`data-teaches-key`) is pointed at the section that
 *   holds the marked block, when the reading view renders one.
 */

import { PROGRESS_IMPORTED_EVENT } from '../lib/dom-events';
import { evidenceText, hasBookProgress, unitEvidence, type MasteryProjection } from '../lib/mastery-score';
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

async function render(strip: HTMLElement, onLoad = false): Promise<void> {
  const book = strip.dataset.book!;
  const entry = strip.dataset.entry!;
  const store = await sharedProgress();
  const [states, events] = await Promise.all([store.cards(book), store.events()]);
  // Nothing of this book on the device: the build-time rows are already exact, so the page load
  // skips the projection (hasBookProgress).
  if (onLoad && !hasBookProgress(book, states, events)) {
    strip.dataset.ready = '';
    return;
  }
  const proj = await loadProjection(book);
  const evidence = unitEvidence(proj, entry, states);
  for (const row of strip.querySelectorAll<HTMLElement>('[data-strip-concept]')) {
    const e = evidence.get(row.dataset.stripConcept!);
    if (!e) continue;
    const { pct, text } = evidenceText(e);
    const bar = row.querySelector<HTMLProgressElement>('[data-strip-bar]');
    const label = row.querySelector<HTMLElement>('[data-strip-text]');
    if (bar) {
      bar.hidden = pct === null;
      bar.value = pct ?? 0;
    }
    if (label) label.textContent = text;
    row.dataset.state = e.state;
  }
  strip.dataset.ready = '';
}

function main(): void {
  const strip = document.querySelector<HTMLElement>('[data-concept-strip]');
  if (!strip) return;
  resolveAnchors(strip);
  const refresh = (onLoad = false) => render(strip, onLoad).catch((error: unknown) => console.warn('py4kids concept strip:', error));
  void refresh(true);
  document.addEventListener(PROGRESS_IMPORTED_EVENT, () => void refresh());
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) void refresh();
  });
}

main();
