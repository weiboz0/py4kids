/**
 * The header's unit switcher (plan site-ux-002): every entry of the current book in syllabus
 * order, titled as the book titles it, each linking to its reading page. It reads only the
 * entries' `id`, `title` and `kind` from `book.json`.
 *
 * The current entry (from `pageContext`) names the summary and is marked: `aria-current="page"`
 * on its reading page (`isReadingPage`), where the link is the page, and `"true"` on its other
 * pages, where the link leads elsewhere. On a book-level page the summary reads "Units".
 */

import type { LoadedBook } from './bundle';
import { entryHref } from './entry';
import type { EntryKind } from './types';

/** The summary on a page that is no entry's (the book home, glossary, reference, cards). */
export const UNITS_LABEL = 'Units';

export interface UnitLink {
  id: string;
  href: string;
  title: string;
  kind: EntryKind;
  current: 'page' | 'true' | null;
}

export interface UnitSwitcherView {
  /** The summary: the current entry's title, else "Units". */
  label: string;
  links: UnitLink[];
}

export function unitLinks(book: LoadedBook, current?: { entry: string; reading: boolean }): UnitSwitcherView {
  const links = book.book.entries.map((e): UnitLink => ({
    id: e.id,
    href: entryHref(book.id, e.id),
    title: e.title,
    kind: e.kind,
    current: e.id === current?.entry ? (current.reading ? 'page' : 'true') : null,
  }));
  return { label: links.find((l) => l.current)?.title ?? UNITS_LABEL, links };
}
