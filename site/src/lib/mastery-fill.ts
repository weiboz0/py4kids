/**
 * How the concept islands write a read into the page (plan site-ux-001 Phase F; plan cases-001
 * D.5-D.6): the strip's rows and unit status line, and the map's rows. Every value is computed
 * first (stripView / mapView, rowWrites), then written in one plain loop, so a read is shown whole
 * or (if computing it throws) not at all. Kept apart from the island scripts so a test drives it
 * with stand-in elements (site/test/mastery-island.test.ts).
 */

import { mapView, rowWrites, stripView, writeRows, type IslandData } from './mastery-island';
import { UNIT_STATUS_TEXT } from './mastery-score';

/** The strip under an entry's title: its rows and the unit status line. */
export function fillStrip(strip: HTMLElement, entry: string, data: IslandData): void {
  const { evidence, status: state } = stripView(data, entry);
  const writes = rowWrites(strip.querySelectorAll<HTMLElement>('[data-strip-concept]'), (row) => row.dataset.stripConcept, evidence);
  const statusText = UNIT_STATUS_TEXT[state];
  writeRows(writes, '[data-strip-bar]', '[data-strip-text]');
  const status = strip.querySelector<HTMLElement>('[data-unit-status]');
  if (status) {
    status.textContent = statusText;
    status.hidden = statusText === '';
    status.dataset.state = state;
  }
}

/** The book page's map: its rows; opens it once there is progress (it is never closed). */
export function fillMap(section: HTMLElement, data: IslandData): void {
  const { evidence, open } = mapView(data);
  const writes = rowWrites(section.querySelectorAll<HTMLElement>('[data-concept]'), (row) => row.dataset.concept, evidence);
  writeRows(writes, '[data-mastery-bar]', '[data-mastery-pct]');
  const details = section.querySelector<HTMLDetailsElement>('[data-mastery-details]');
  if (details && open) details.open = true;
}
