/**
 * The on-page contents island (plan site-ux-001 E.2; design 015 D8), over LessonToc.astro:
 *
 * - An `IntersectionObserver` watches every band and card the list links to and marks the link
 *   of the card in view with `aria-current="location"`: the first card (in page order) crossing
 *   the top part of the viewport, else the first such band. A band's single untitled card
 *   (`data-toc-band`) marks its band. No scroll polling.
 * - Bands collapse to their cards: each band's toggle button (`aria-expanded`) shows or hides its
 *   card list; at start every band but the one in view (or the first, when none is) is collapsed,
 *   and the band in view opens whenever it changes.
 * - Below 1100 px the list is a disclosure under a "Contents" button (`aria-expanded`), closed at
 *   start and after a link is followed; at 1100 px and over it is always shown.
 * Without JavaScript the list shows in full and every link works.
 * - Plan tryit-001 C.3 (design 015 D8): each in-class Try-it's link (`data-toc-tryit`) shows its
 *   best score on its current check revision (`itemProgress`, as the strip and the map score it)
 *   once attempted, on load, after a Check, a checklist and a progress import.
 */

import { CHECK_EVENT, CHECKLIST_EVENT, PROGRESS_IMPORTED_EVENT } from '../lib/dom-events';
import { caseCount, itemProgress, type Scoring } from '../lib/mastery-score';
import { sharedProgress } from '../lib/progress';

const WIDE = '(min-width: 1100px)';

const nav = document.querySelector<HTMLElement>('[data-lesson-toc]');
if (nav) {
  try {
    start(nav);
  } catch (error) {
    console.warn('py4kids toc:', error);
  }
  tryitScores(nav);
}

/** The text beside an attempted Try-it: its best score on the current revision. */
export const tryitScoreText = (best: number): string => `best ${Math.round(best * 100)}%`;

/** Fill each Try-it link's best score from the store, now and after every recorded attempt. */
function tryitScores(nav: HTMLElement): void {
  const links = [...nav.querySelectorAll<HTMLAnchorElement>('a[data-toc-tryit]')];
  if (links.length === 0) return;
  const render = async () => {
    const events = await (await sharedProgress()).events();
    for (const link of links) {
      const key = link.dataset.tocTryit!;
      const progress = itemProgress(
        events.filter((e) => e.item_key === key).sort((a, b) => a.timestamp.localeCompare(b.timestamp)),
        { revision: link.dataset.revision ?? '', scoring: (link.dataset.scoring ?? 'check') as Scoring, cases: caseCount(link.dataset.cases) },
      );
      const score = link.querySelector<HTMLElement>('[data-toc-score]');
      if (!score) continue;
      score.hidden = !progress.attempted;
      score.textContent = progress.attempted ? tryitScoreText(progress.best) : '';
      link.dataset.state = progress.attempted ? 'attempted' : 'not-started';
    }
    nav.dataset.tocScoresReady = '';
  };
  const refresh = () => void render().catch((error: unknown) => console.warn('py4kids toc scores:', error));
  refresh();
  document.addEventListener(CHECK_EVENT, refresh);
  document.addEventListener(CHECKLIST_EVENT, refresh);
  document.addEventListener(PROGRESS_IMPORTED_EVENT, refresh);
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) refresh();
  });
}

interface Target {
  el: Element;
  /** The link it marks. */
  link: HTMLAnchorElement;
  /** A card (or a band's untitled card) rather than a band. */
  card: boolean;
}

function start(nav: HTMLElement): void {
  const list = nav.querySelector<HTMLElement>('#lesson-toc-list');
  const disclosure = nav.querySelector<HTMLButtonElement>('[data-toc-disclosure]');
  if (!list || !disclosure) return;
  const links = [...nav.querySelectorAll<HTMLAnchorElement>('a[data-toc-link]')];
  const linkFor = new Map(links.map((a) => [a.dataset.tocLink!, a]));

  // The disclosure (narrow screens).
  const wide = window.matchMedia(WIDE);
  let open = false;
  const apply = () => {
    const shown = wide.matches || open;
    list.hidden = !shown;
    disclosure.setAttribute('aria-expanded', String(shown));
  };
  disclosure.hidden = false;
  disclosure.addEventListener('click', () => {
    open = !open;
    apply();
  });
  wide.addEventListener('change', apply);
  apply();

  // Band toggles.
  const toggles = [...nav.querySelectorAll<HTMLButtonElement>('[data-toc-toggle]')];
  const setBand = (toggle: HTMLButtonElement, expanded: boolean) => {
    const cards = document.getElementById(toggle.getAttribute('aria-controls') ?? '');
    toggle.setAttribute('aria-expanded', String(expanded));
    if (cards) cards.hidden = !expanded;
  };
  for (const toggle of toggles) {
    toggle.hidden = false;
    toggle.addEventListener('click', () => setBand(toggle, toggle.getAttribute('aria-expanded') !== 'true'));
  }
  const toggleOf = (link: HTMLAnchorElement) =>
    link.closest('.toc-band')?.querySelector<HTMLButtonElement>('[data-toc-toggle]') ?? null;

  nav.addEventListener('click', (event) => {
    const link = (event.target as Element | null)?.closest<HTMLAnchorElement>('a[data-toc-link]');
    if (link && !wide.matches) {
      open = false;
      apply();
    }
  });

  // What the links point at, in page order.
  const targets: Target[] = [];
  for (const link of links) {
    const el = document.getElementById(link.dataset.tocLink!);
    if (!el) continue;
    // A band's anchor may be its heading (an aio part's `part-N`): watch the band itself.
    const section = el.closest('section.lesson-band, section.concept-card') ?? el;
    targets.push({ el: section, link, card: section.classList.contains('concept-card') });
  }
  for (const card of document.querySelectorAll<HTMLElement>('section.concept-card[data-toc-band]')) {
    const link = linkFor.get(card.dataset.tocBand!);
    if (link) targets.push({ el: card, link, card: true });
  }
  targets.sort((a, b) => (a.el.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
  const byEl = new Map(targets.map((t) => [t.el, t]));

  let current: HTMLAnchorElement | null = null;
  let currentBand: HTMLButtonElement | null = null;
  const mark = (link: HTMLAnchorElement) => {
    if (link === current) return;
    current?.removeAttribute('aria-current');
    link.setAttribute('aria-current', 'location');
    current = link;
    const toggle = toggleOf(link);
    if (toggle && toggle !== currentBand) setBand(toggle, true);
    currentBand = toggle;
  };

  // Every band starts collapsed; the band in view opens when it is marked.
  for (const toggle of toggles) setBand(toggle, false);

  const visible = new Set<Element>();
  let first = true;
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) visible.add(entry.target);
        else visible.delete(entry.target);
      }
      const inView = targets.filter((t) => visible.has(t.el));
      const pick = inView.find((t) => t.card) ?? inView[0];
      if (pick) mark(pick.link);
      // Nothing in view yet (the opening fills the top): the first band starts open.
      if (first && current === null && toggles[0]) setBand(toggles[0], true);
      first = false;
    },
    // The top 40% of the viewport.
    { rootMargin: '0px 0px -60% 0px', threshold: 0 },
  );
  for (const el of byEl.keys()) observer.observe(el);
  nav.dataset.tocReady = '';
}

