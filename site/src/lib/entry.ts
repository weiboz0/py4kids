/**
 * View models for an entry's reading view (`/<book>/<entry>/`) and practice page
 * (`/<book>/<entry>/practice/`) (plan 103 Phase B). Pages read bundle data only through these
 * functions (the schema-key test runs them over a recording proxy).
 *
 * Hidden answers stay hidden: nothing here reads `answer_md`, `check.source`, `check.hash`,
 * `check.program` or a fixture's `out_file`. The checks' own projections (`checks.ts`) carry what
 * a check needs, in per-item JSON files fetched on Check; the poisoned-bundle leak test proves the
 * pages carry none of it and those files carry only their own item's.
 */

import type { LoadedBook, LoadedEntry } from './bundle';
import { bookHref, entryHref } from './catalog';
import { escapeHtml, focusableMath, highlightCode, renderInline, renderMarkdown, renderOutput } from './markdown';
import { ISSUES_URL, REPORT_LABEL, reportHref } from './report';
import { turtleSvg } from './turtle';
import { practiceHeading } from './page-context';
import { deckProjection } from './cards';
import { bookPage, glossaryView, notationView, referenceView } from './book-page';
import { slideDecks } from './slide-view';
import { buildLessonSlides } from './slides';
import { renderStatement, variantsFile, variantsUrl } from './answer-variants';
import { answerProjection, answerUrl, checkUrl, fileUrl, hasCases, isRunnable, itemAnchors, itemRoutes, lessonPackages, runUrl, shipsAnswer } from './checks';
import { eventKindOf, type CheckKind, type EventKind } from './check-model';
import { hasOtherSets, setCount } from './program-check';
import { wordList } from './words';
import { groupLabels, saysChallenge } from './pager';
import { lessonBlocks, lessonParts } from './lesson-blocks';
import { itemRevision } from './revision';
import { chips as conceptChips, contentModel, lessonTree, stepBadges, tocOf, type LessonTree, type SectionBand, type SectionCard, type TocTryit, type TocView } from './sections';
import { isTryit, TRYIT_LABEL, tryitAnchorsOf } from './tryits';
import { scoringOf, type Scoring } from './mastery-score';
import { packageSet, type PackageName } from '../../../runner/src/envelope';
import type { Block, Case, Check, ConceptRef, EntryKind, Item, ItemProgram } from './types';

export { ISSUES_URL, REPORT_LABEL, reportHref };

export { entryHref };
export const practiceHref = (book: string, entry: string) => `${entryHref(book, entry)}practice/`;
export const slidesHref = (book: string, entry: string) => `${entryHref(book, entry)}slides/`;
export const reviewHref = (book: string, entry: string) => `${entryHref(book, entry)}review/`;

/** Read-only code whose reason is not a missing package (plan aio-005 Phase D). */
export const READ_ONLY_LINE = "This code doesn't run on this site. Run it in Jupyter.";
/** The packages by the names their users know them. */
const PACKAGE_TITLES: Record<string, string> = { torch: 'PyTorch' };

/** Why code is read-only: the packages it `needs` that no browser Python has, or the plain line. */
export function readOnlyLine(needs: readonly string[] = []): string {
  if (needs.length === 0) return READ_ONLY_LINE;
  return `This code needs ${wordList(needs.map((name) => PACKAGE_TITLES[name] ?? name))}, which a browser can't run. Run it in Jupyter.`;
}

/** The mock-test view's line: nothing hidden ships (aio-003 Global constraints). */
export const MOCKTEST_LINE = 'Data files and solutions are not provided online.';
/** The alt text of an export-time output image. */
export const OUTPUT_IMAGE_ALT = 'Output of the code above';

// ---------------------------------------------------------------------------------------------
// Blocks

/** Panel labels, as the PDFs label each block type (null: no label). */
export const BLOCK_LABELS: Record<Block['type'], string | null> = {
  prose: null,
  opener: null,
  goals: 'You will learn',
  recap: 'Recap',
  notice: 'Notice',
  code: null,
  tryit: 'Try it yourself',
  'error-demo': 'Read the error',
  'hang-demo': 'Watch out: this never stops',
  'turtle-figure': null,
  program: 'Program',
  starter: 'Starter',
  'answer-reveal': null,
  // An in-class Try-it (schema 3.0.0; design 015 D7): its practice section (editor, Run, Check)
  // in the reading view (`tryitPanel`); this static form only when no item names the panel.
  'tryit-panel': TRYIT_LABEL,
};

const PANEL_TYPES = new Set<Block['type']>(['opener', 'goals', 'recap', 'notice', 'tryit', 'error-demo', 'hang-demo', 'program', 'starter', 'tryit-panel']);

/** The last heading in a block's Markdown, outside code fences, as plain text. */
export function lastHeading(md: string): string | undefined {
  const outside = md.replace(/^(```|~~~)[^\n]*\n[\s\S]*?^\1[^\n]*$/gm, '');
  const headings = [...outside.matchAll(/^#{1,6}[ \t]+(.+?)[ \t#]*$/gm)].map((m) =>
    m[1]!.replace(/[`*_]/g, '').trim(),
  );
  return headings.at(-1);
}

export interface RenderOptions {
  /** A lesson block a reader can run: the run island (src/scripts/lesson-run.ts) adds Run. */
  runnable?: boolean;
  /** The book id, for the URLs of a block's output images (aio). */
  book?: string;
  /** Say under each read-only code block why it does not run (a page that mixes them with runnable ones). */
  readOnlyLines?: boolean;
  /** Make display math keyboard-reachable (`focusableMath`; aio books). */
  focusMath?: boolean;
  /**
   * The entry's Try-its by panel block key (plan tryit-001 C.1): a `tryit-panel` named here renders
   * as its D7 panel holding a placeholder (`tryitMarker`) where the page puts its practice section.
   */
  tryits?: ReadonlyMap<string, TryitPanel>;
}

/** The placeholder of a Try-it's practice section in a rendered panel (`readingSegments` splits on it). */
export const tryitMarker = (index: number): string => `<!--py4kids:try-it:${index}-->`;
const TRYIT_MARKER = /<!--py4kids:try-it:(\d+)-->/;

/**
 * A Try-it's D7 panel (design 015 D4, D7; plan tryit-001 C.1): its own colour token, the "Try it"
 * label and the panel's anchor (`data-tryit-anchor`; the practice section inside holds the id),
 * around the placeholder of its practice section.
 */
function renderTryitPanel(block: Block, panel: TryitPanel): string {
  return (
    `<div class="block block-tryit-panel panel panel-tryit-panel" data-key="${escapeHtml(block.key)}" data-kind="try-it" ` +
    `data-tryit-anchor="${escapeHtml(panel.anchor)}">\n` +
    `<p class="panel-label" aria-hidden="true">${escapeHtml(TRYIT_LABEL)}</p>\n${tryitMarker(panel.index)}\n</div>`
  );
}

/** Is the book an aio book (`book.content_model: aio`)? */
export const isAioBook = (book: LoadedBook): boolean => book.book.book.content_model === 'aio';

/**
 * An answer unit (aio): a native `<details>`, collapsed, labelled by its summary. The element comes
 * from the block type; the Markdown itself still renders with `html: false`.
 */
function renderReveal(block: Block, options: RenderOptions): string {
  const md = renderMarkdown(block.md ?? '');
  return (
    `<details class="block block-answer-reveal" data-key="${escapeHtml(block.key)}">\n` +
    `<summary>${escapeHtml(block.summary ?? 'Answers')}</summary>\n` +
    `<div class="reveal-body">\n${options.focusMath ? focusableMath(md) : md}\n</div>\n</details>`
  );
}

/** One block as HTML. `heading` names the nearest heading above it (for a figure's label). */
export function renderBlock(block: Block, heading: string, options: RenderOptions = {}): string {
  const type = block.type;
  if (type === 'answer-reveal') return renderReveal(block, options);
  const panel = type === 'tryit-panel' ? options.tryits?.get(block.key) : undefined;
  if (panel) return renderTryitPanel(block, panel);
  const label = BLOCK_LABELS[type];
  const parts: string[] = [];
  if (label) parts.push(`<p class="panel-label">${escapeHtml(label)}</p>`);
  if (block.md !== undefined) parts.push(options.focusMath ? focusableMath(renderMarkdown(block.md)) : renderMarkdown(block.md));
  if (block.code !== undefined) parts.push(highlightCode(block.code, 'python'));
  if (block.sample_input !== undefined && block.sample_input !== '') {
    parts.push(`<div class="io"><p class="io-label">Sample input</p>${renderOutput(block.sample_input)}</div>`);
  }
  if (block.output !== undefined && block.output !== '') {
    // Unseeded randomness: the stored output is one run's (plan 104, D6).
    const label = block.probe === 'mismatch' ? 'Output (may differ when you run it)' : 'Output';
    parts.push(`<div class="io io-output"><p class="io-label">${label}</p>${renderOutput(block.output)}</div>`);
  }
  if (type === 'turtle-figure' && block.figure && block.figure.length > 0) {
    parts.push(`<figure class="turtle">${turtleSvg(block.figure, `Drawing for ${heading}`)}</figure>`);
  }
  const images = block.images ?? [];
  if (images.length > 0 && options.book !== undefined) {
    const book = options.book;
    const imgs = images.map((path) => `<img class="output-image" src="${escapeHtml(fileUrl(book, path))}" alt="${OUTPUT_IMAGE_ALT}" loading="lazy">`);
    parts.push(`<div class="io io-images">${imgs.join('')}</div>`);
  }
  if (options.readOnlyLines && block.runnable === false && block.code !== undefined) {
    parts.push(`<p class="read-only-note" data-read-only>${escapeHtml(readOnlyLine(block.needs))}</p>`);
  }
  const classes = ['block', `block-${type}`];
  if (PANEL_TYPES.has(type)) classes.push('panel', `panel-${type}`);
  if (block.runnable === false) classes.push('block-read-only');
  const run = options.runnable && isRunnable(block) ? ` data-run${block.stdin ? ' data-stdin' : ''}` : '';
  return `<div class="${classes.join(' ')}" data-key="${escapeHtml(block.key)}"${run}>\n${parts.join('\n')}\n</div>`;
}

/** Blocks in order, each labelled for its figure by the nearest heading above it. */
export function renderBlocks(blocks: Block[], fallbackHeading: string, options: RenderOptions = {}): string[] {
  let heading = fallbackHeading;
  return blocks.map((block) => {
    const html = renderBlock(block, heading, options);
    // A Try-it's panel heading ("Try it: …") does not name the figures after it.
    if (block.md !== undefined && block.type !== 'tryit-panel') heading = lastHeading(block.md) ?? heading;
    return html;
  });
}

// ---------------------------------------------------------------------------------------------
// Navigation

export interface NavLink {
  href: string;
  title: string;
}

function neighbours(book: LoadedBook, entryId: string): { prev: NavLink | null; next: NavLink | null } {
  const records = book.book.entries;
  const i = records.findIndex((r) => r.id === entryId);
  const link = (j: number): NavLink | null => {
    const r = j >= 0 ? records[j] : undefined;
    return r ? { href: entryHref(book.id, r.id), title: r.title } : null;
  };
  return { prev: link(i - 1), next: link(i + 1) };
}

function findEntry(book: LoadedBook, entryId: string): LoadedEntry {
  const entry = book.entries.find((e) => e.record.id === entryId);
  if (!entry) throw new Error(`no entry ${entryId} in ${book.id}`);
  return entry;
}

/** Every entry page's route parameters, in book then syllabus order. */
export function entryPaths(books: LoadedBook[]): { book: string; entry: string }[] {
  return books.flatMap((b) => b.book.entries.map((r) => ({ book: b.id, entry: r.id })));
}

/**
 * An in-class Try-it (schema 3.0.0) is practice inside the lesson, never on the practice page
 * (design 015 D4): its panel in the reading view holds its editor, Run and Check (`tryitPanel`).
 */
export { isTryit };

/** The practice pages: every entry that has items (Try-its aside). */
export function practicePaths(books: LoadedBook[]): { book: string; entry: string }[] {
  return books.flatMap((b) =>
    b.entries.filter((e) => e.data.items.some((item) => !isTryit(item))).map((e) => ({ book: b.id, entry: e.record.id })),
  );
}

// ---------------------------------------------------------------------------------------------
// The reading view

export interface ReadingView {
  bookId: string;
  bookTitle: string;
  bookHref: string;
  entryId: string;
  kind: EntryKind;
  title: string;
  /**
   * A lesson's sections (plan site-ux-001 D; `sections.ts`): its opening, then a band per lesson
   * (an aio band per titled part, under its `part-N` heading) holding its concept cards. A flat
   * lesson (no band) is its blocks in order; a checkpoint or project with no lesson, its intro.
   */
  blocks: string[];
  /**
   * The same page as segments (plan tryit-001 C.1): HTML runs, and each Try-it's practice section
   * where its panel's placeholder sits (the page renders it with PracticeItem). Without Try-its,
   * one HTML segment per entry of `blocks`.
   */
  segments: ReadingSegment[];
  /** The entry's Try-its in item order, each with its panel's anchor (design 015 D7). */
  tryits: TryitPanel[];
  /** The on-page contents (bands, their cards and Try-its); null for a flat lesson or no lesson. */
  toc: TocView | null;
  hasLesson: boolean;
  /**
   * All the lesson's code is read-only (aio): why, said once for the page. Null when some of it runs
   * (each read-only block then says why itself), or there is none.
   */
  readOnlyNote: string | null;
  /** The runner's packages the lesson uses (aio; `[]`: none); null for a py4kids lesson. */
  packages: PackageName[] | null;
  /** `/<book>/<entry>/review/` when the unit has a review (aio). */
  reviewHref: string | null;
  /** The lesson's run data (`run.json`) when it has a runnable block; null otherwise. */
  runHref: string | null;
  /** `/<book>/<entry>/slides/` when the lesson has slides (exactly the slide player's routes). */
  slidesHref: string | null;
  practiceHref: string | null;
  practiceCount: number;
  prev: NavLink | null;
  next: NavLink | null;
  reportHref: string;
}

/** One piece of the reading view: HTML, or a Try-it's practice section (rendered by the page). */
export type ReadingSegment = { kind: 'html'; html: string } | { kind: 'tryit'; tryit: TryitPanel };

/** A Try-it in the reading view (plan tryit-001 C.1, C.3; design 015 D7, D8). */
export interface TryitPanel {
  /** Its position among the entry's Try-its (its placeholder's number). */
  index: number;
  /** The item key and its panel block's key. */
  key: string;
  blockKey: string;
  /** The panel's anchor on the reading view: the practice section's id (`tryitAnchorsOf`). */
  anchor: string;
  /** "Try it: <title>". */
  label: string;
  /** The practice section's view model (the Given panel, the editor, Run, Check, result rows). */
  item: PracticeItem;
  /** The item's check revision, scoring and case count, for the contents' best score (D8). */
  revision: string;
  scoring: Scoring;
  cases: number | null;
}

/** The entry's Try-its with their practice sections, in item order. */
export function tryitPanels(book: LoadedBook, entryId: string): TryitPanel[] {
  const entry = findEntry(book, entryId);
  const items = entry.data.items;
  const routes = itemAnchors(items);
  const anchors = tryitAnchorsOf(book, entryId, routes);
  const aio = isAioBook(book);
  const out: TryitPanel[] = [];
  items.forEach((item, i) => {
    if (!isTryit(item) || item.block === undefined) return;
    const anchor = anchors.get(item.key)!;
    const view = practiceItem(book.id, entryId, item, routes[i]!, book.book.release.content_hash, aio);
    out.push({
      index: out.length,
      key: item.key,
      blockKey: item.block,
      anchor,
      label: item.label,
      // The panel's heading is the label alone ("Try it: <title>"); the check route keeps the route anchor.
      item: { ...view, anchor, title: item.label },
      revision: view.revision,
      scoring: scoringOf(view.checkKind),
      cases: view.cases,
    });
  });
  return out;
}

/** Split rendered blocks at the Try-it placeholders into the page's segments. */
export function readingSegments(blocks: readonly string[], tryits: readonly TryitPanel[]): ReadingSegment[] {
  if (tryits.length === 0) return blocks.map((html) => ({ kind: 'html', html }));
  const out: ReadingSegment[] = [];
  const pieces = blocks.join('\n').split(new RegExp(TRYIT_MARKER.source));
  pieces.forEach((piece, i) => {
    if (i % 2 === 0) {
      if (piece !== '') out.push({ kind: 'html', html: piece });
    } else {
      out.push({ kind: 'tryit', tryit: tryits[Number(piece)]! });
    }
  });
  return out;
}

export function readingView(book: LoadedBook, entryId: string): ReadingView {
  const entry = findEntry(book, entryId);
  const data = entry.data;
  const title = entry.record.title;
  const lesson = data.lesson;
  const parts = lessonParts(lesson);
  const all = lessonBlocks(lesson);
  const itemCount = data.items.filter((item) => !isTryit(item)).length;
  const tryits = lesson === null ? [] : tryitPanels(book, entryId);
  const byPanel = new Map(tryits.map((t) => [t.blockKey, t]));
  const runs = all.some(isRunnable);
  // A Try-it that runs makes the page a mixed one, though the lesson's own code has nothing to fetch (`runHref`).
  const mixed = runs || tryits.some((t) => t.item.editor);
  const options: RenderOptions = { runnable: lesson !== null, book: book.id, focusMath: isAioBook(book), tryits: byPanel, readOnlyLines: mixed };
  const tree = lesson === null ? null : lessonTree(lesson, contentModel(book));
  const blocks =
    lesson === null || tree === null
      ? renderBlocks(data.intro, title, options)
      : tree.flat
        ? parts.flatMap((part, i) => {
            const html = renderBlocks(part.blocks, part.title ?? title, options).map(stepBadges);
            return part.title === null ? html : [partHeading(part.title, i), ...html];
          })
        : renderTree(book, tree, title, options);
  return {
    bookId: book.id,
    bookTitle: book.book.book.title,
    bookHref: bookHref(book.id),
    entryId,
    kind: entry.record.kind,
    title,
    blocks,
    segments: readingSegments(blocks, tryits),
    tryits,
    toc: tree === null ? null : tocOf(tree, tocTryits(tryits)),
    hasLesson: lesson !== null,
    readOnlyNote: mixed ? null : readOnlyNote(all),
    packages: readingPackages(lessonPackages(entry), tryits),
    reviewHref: data.review !== undefined ? reviewHref(book.id, entryId) : null,
    runHref: lesson !== null && runs ? runUrl(book.id, entryId) : null,
    // Exactly the entries `slideDecks` builds a deck for (the slide route set).
    slidesHref: lesson !== null && buildLessonSlides(parts).length > 0 ? slidesHref(book.id, entryId) : null,
    practiceHref: itemCount > 0 ? practiceHref(book.id, entryId) : null,
    practiceCount: itemCount,
    ...neighbours(book, entryId),
    reportHref: reportHref(`${book.id}/${entryId}`, book.book.release.content_hash),
  };
}

/** The packages that the page's Python starts with: the lesson's and its Try-its'; null when neither says. */
function readingPackages(lesson: PackageName[] | undefined, tryits: readonly TryitPanel[]): PackageName[] | null {
  const named = [lesson, ...tryits.map((t) => t.item.packages)].filter((one) => one !== undefined && one !== null);
  return named.length === 0 ? null : packageSet(named.flat());
}

/** The one line for a page whose code is all read-only: what it needs between it; null without code. */
function readOnlyNote(blocks: readonly Block[]): string | null {
  const code = blocks.filter((b) => b.runnable === false && b.code !== undefined);
  return code.length === 0 ? null : readOnlyLine([...new Set(code.flatMap((b) => b.needs ?? []))].sort());
}

/** The contents' Try-it entries by panel block key (design 015 D8). */
function tocTryits(tryits: readonly TryitPanel[]): Map<string, TocTryit> {
  return new Map(tryits.map((t) => [t.blockKey, { id: t.anchor, title: t.label, key: t.key, revision: t.revision, scoring: t.scoring, ...(t.cases !== null ? { cases: t.cases } : {}), ...(t.item.singleSet ? { singleSet: true } : {}) }]));
}

/** A lesson part's heading in the reading view (aio). */
function partHeading(title: string, index: number): string {
  return `<h2 class="lesson-part-title" id="part-${index + 1}">${escapeHtml(title)}</h2>`;
}

/** The "Concept" label and chips of a marked card or band; empty when unmarked. */
function conceptMeta(book: LoadedBook, ids: readonly ConceptRef[]): string {
  const list = conceptChips(book, ids);
  if (list.length === 0) return '';
  const items = list.map((c) => `<li class="concept-chip" data-concept="${escapeHtml(c.id)}">${escapeHtml(c.name)}</li>`).join('');
  return (
    `<div class="card-meta"><span class="card-label">Concept</span>` +
    `<ul class="concept-chips" aria-label="Concepts taught here">${items}</ul></div>`
  );
}

/**
 * The section tree as HTML (design 015 D7): `section.lesson-opening`, then each
 * `section.lesson-band` with its header, lead blocks and `section.concept-card`s. Blocks render
 * in document order through `renderBlocks` (a py4kids lesson as one run, an aio lesson per part),
 * so each figure keeps the nearest heading above it as its label.
 */
function renderTree(book: LoadedBook, tree: LessonTree, title: string, options: RenderOptions): string[] {
  const html = new Map<Block, string>();
  const add = (blocks: Block[], fallback: string) =>
    renderBlocks(blocks, fallback, options).forEach((h, i) => html.set(blocks[i]!, blocks[i]!.md === undefined ? h : stepBadges(h)));
  const bandBlocks = (band: SectionBand) => [...(band.heading ? [band.heading] : []), ...band.lead, ...band.cards.flatMap((c) => c.blocks)];
  if (tree.model === 'aio') for (const band of tree.bands) add(bandBlocks(band), band.title);
  else add([...tree.opening, ...tree.bands.flatMap(bandBlocks)], title);
  const of = (blocks: Block[]) => blocks.map((b) => html.get(b)!).join('\n');

  const out: string[] = [];
  if (tree.opening.length > 0) out.push(`<section class="lesson-opening">\n${of(tree.opening)}\n</section>`);
  for (const band of tree.bands) {
    const heading = band.heading ? html.get(band.heading)! : partHeading(band.title, band.partIndex ?? 0);
    const card = (c: SectionCard) => {
      const concept = c.teaches.length > 0;
      const attrs = c.title === null ? ` data-toc-band="${escapeHtml(band.id)}"` : '';
      return (
        `<section class="concept-card${concept ? ' is-concept' : ''}${c.title === null ? ' is-implicit' : ''}" id="${escapeHtml(c.id)}"${attrs}>\n` +
        `${concept ? `${conceptMeta(book, c.teaches)}\n` : ''}${of(c.blocks)}\n</section>`
      );
    };
    // An aio band's anchor is its heading's `part-N`; a py4kids band's is the section's own id.
    const id = band.heading ? ` id="${escapeHtml(band.id)}"` : '';
    out.push(
      `<section class="lesson-band${band.heading ? '' : ' lesson-band-part'}"${id}>\n` +
        `<div class="band-header">\n${conceptMeta(book, band.teaches)}${heading}\n</div>\n` +
        `${band.lead.length > 0 ? `${of(band.lead)}\n` : ''}${band.cards.map(card).join('\n')}\n</section>`,
    );
  }
  return out;
}

// ---------------------------------------------------------------------------------------------
// The review page (aio)

export interface ReviewView {
  bookId: string;
  bookTitle: string;
  bookHref: string;
  entryId: string;
  /** The unit's title. */
  unitTitle: string;
  readingHref: string;
  /** The review's own title ("Unit Review"). */
  title: string;
  blocks: string[];
  /** Why the review's code is read-only (it always is); null without code. */
  readOnlyNote: string | null;
  reportHref: string;
}

/** Every review page's route parameters: units with a review (aio). */
export function reviewPaths(books: LoadedBook[]): { book: string; entry: string }[] {
  return books.flatMap((b) =>
    b.entries.filter((e) => e.data.review !== undefined).map((e) => ({ book: b.id, entry: e.record.id })),
  );
}

export function reviewView(book: LoadedBook, entryId: string): ReviewView {
  const entry = findEntry(book, entryId);
  const review = entry.data.review;
  if (review === undefined) throw new Error(`${book.id}/${entryId} has no review`);
  return {
    bookId: book.id,
    bookTitle: book.book.book.title,
    bookHref: bookHref(book.id),
    entryId,
    unitTitle: entry.record.title,
    readingHref: entryHref(book.id, entryId),
    title: review.title,
    blocks: renderBlocks(review.blocks, review.title, { runnable: false, book: book.id, focusMath: true }),
    readOnlyNote: readOnlyNote(review.blocks),
    reportHref: reportHref(`${book.id}/${entryId}/review`, book.book.release.content_hash),
  };
}

// ---------------------------------------------------------------------------------------------
// The practice page

export interface Requirement {
  id: string;
  index: number;
  html: string;
}

export interface PracticeItem {
  key: string;
  anchor: string;
  label: string;
  title: string;
  stretch: boolean;
  /** Show the Challenge tag on the item: a stretch item whose group kicker does not say it. */
  stretchTag: boolean;
  divisions: string[];
  before: string[];
  /**
   * The group the item belongs to (plan 106): the heading of the last `before` block with a
   * heading at or above it, shown as a kicker above the heading of each item after the group's
   * first (whose `before` heading is right above it); null before any group.
   */
  group: string | null;
  /** The item opens its group (its `before` blocks hold the heading). */
  groupStart: boolean;
  statement: string;
  /** Read-only starter code, highlighted; null when the item has none or it opens in the editor. */
  starter: string | null;
  /** "How this is checked". */
  checkLine: string;
  /** The answer format hint ("one line"), for typed answers. */
  formatHint: string | null;
  /** A self-check item's requirements, as a checklist; null for every other kind. */
  selfCheck: Requirement[] | null;
  /** `also_check`: what the automatic check cannot see, as a self-check list beside it. */
  alsoCheck: Requirement[] | null;
  /** The check kind (the island's controls follow it). */
  checkKind: CheckKind;
  /** An in-class Try-it: its panel stands in the lesson, and its statement does not show its Given code. */
  tryit: boolean;
  /** The student writes code (an editor prefilled with `starterCode`, Run and Check). */
  editor: boolean;
  /** The editor's initial text: the item's starter (below its Given block, when it has one). */
  starterCode: string;
  /**
   * The item's locked Given block (plan cases-001, design 015 D2): the starter's given lines,
   * case 1's values, shown above the editor and sent as the Run's prelude; null without givens.
   * An aio case item's Given code (plan aio-006): everything above its editor's first line.
   */
  givenBlock: string | null;
  /** A typed answer (answer, predict); `exact`: whitespace is kept, Tab types a tab. */
  typed: boolean;
  exact: boolean;
  /** The turtle rule applies. */
  turtle: boolean;
  /**
   * Run runs the statement's sample input (a fixtures item's sample, or a `stdin-cases` item's
   * case 1, which is the sample): the button says "Run on the sample".
   */
  sampleRun: boolean;
  /** The check projection's URL (fetched when Check is pressed). */
  checkHref: string;
  /** The item's check revision (`revision.ts`, plan cases-001 D.1): status and checklist events read it. */
  revision: string;
  /** A case item's number of cases (plan acsl-cases-002), for the scores read from the page; null otherwise. */
  cases: number | null;
  /** An aio case item whose data cannot vary: it may have fewer than ten cases (plan aio-006). */
  singleSet: boolean;
  /** Passed only with its checklist and required answers too: aio case items alone (plan aio-006). */
  completion: Item['completion'] | null;
  /** An aio case item's bans in words, shown beside the editor before any Check; `[]` without. */
  bans: string[];
  /**
   * A case item's form (design 017 D2), from its case 1: `given` (given-values), `stdin` or
   * `expr` (expression), or `program` (an aio item); it picks the variant panel. Null for an item
   * without cases.
   */
  caseForm: 'given' | 'stdin' | 'expr' | 'program' | null;
  /** The variants' count, the worked example included: its cases, or an aio item's input sets. */
  variantTotal: number;
  /**
   * The item offers its other cases as variants (design 017 D1): a case exercise or Try-it with an
   * editor; never a checkpoint or project item.
   */
  variants: boolean;
  /**
   * A short answer's generated variants (design 018 D4-D5): the file to fetch, its version and the
   * number of versions, the authored one included; null without them, and always on a checkpoint.
   */
  answerVariants: { href: string; version: string; total: number } | null;
  /** The answer projection's URL: an odd unit exercise only, fetched after a genuine attempt. */
  answerHref: string | null;
  /** The D11 event kind its checks write. */
  eventKind: EventKind;
  reportHref: string;
  /** An aio practice item's label: "Set B · proof · core"; null for every other item. */
  practiceLabel: string | null;
  /** A mock-test problem's points ("50 points"); null for every other item. */
  points: string | null;
  /** A mock-test problem's day; null otherwise. */
  day: number | null;
  /** `runnable: false` (aio): no Run or Check of code. */
  readOnly: boolean;
  /** Why a read-only item's code does not run; null when it has none to run (multiple choice, a proof). */
  readOnlyNote: string | null;
  /** A runnable aio item's packages (the island sends them with each run); null for a py4kids item. */
  packages: PackageName[] | null;
  /** A read-only item's scratch editor (its starter; kept on this device, never run). */
  scratch: boolean;
  /** A self-check whose answer unlocks on the checklist alone (`unlock: checklist`). */
  unlock: 'checklist' | null;
}

export interface PracticeView {
  bookId: string;
  bookTitle: string;
  bookHref: string;
  entryId: string;
  kind: EntryKind;
  title: string;
  heading: string;
  readingHref: string;
  intro: string[];
  items: PracticeItem[];
  outro: string[];
  /** The runner's packages the page's items use (aio; `[]`: none); null when no item says. */
  packages: PackageName[] | null;
  /** The pager's jump list (plan 106), in item order: ungrouped items and groups of items. */
  jump: JumpEntry[];
}

/** One entry of the jump list: an ungrouped item, or a group of items (indexes into `items`). */
export type JumpEntry = { kind: 'item'; index: number } | { kind: 'group'; label: string; indexes: number[] };

/** The jump list's entries, from each item's group. */
export function jumpEntries(items: Pick<PracticeItem, 'group' | 'groupStart'>[]): JumpEntry[] {
  const out: JumpEntry[] = [];
  items.forEach((item, index) => {
    const last = out.at(-1);
    if (item.group === null) out.push({ kind: 'item', index });
    else if (!item.groupStart && last?.kind === 'group') last.indexes.push(index);
    else out.push({ kind: 'group', label: item.group, indexes: [index] });
  });
  return out;
}

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`;

/**
 * The "How this is checked" line for an item with test cases (plan cases-001): "N cases", by
 * form. Reads no hidden field (only the cases' count and forms).
 */
export function casesCheckLine(item: Item): string {
  const cases = item.cases ?? [];
  const count = plural(cases.length, 'case');
  const first = cases[0];
  if (item.check.kind === 'stdin-cases') return checkLine(item.check, cases.length);
  if (item.program !== undefined) return programCheckLine(item.program, cases.length);
  const names = (item.given?.names ?? []).map((n) => `\`${n}\``);
  if (first?.expr !== undefined)
    return `Checked by running your code, then trying it on ${count} and comparing what comes back with the expected results.`;
  if (first?.stdin !== undefined)
    return `Checked by running your program on ${count}, each with its own typed input, and comparing what it prints with the expected output.`;
  const given = names.length === 0 ? 'its own given values' : `its own value${names.length === 1 ? '' : 's'} for ${names.join(', ')}`;
  return `Checked by running your code on ${count}, each with ${given} in the Given panel's place, and comparing what it prints with the expected output.`;
}

/** An aio case item's line (plan aio-006): its answers, its sets, and what the student ticks. */
export function programCheckLine(program: ItemProgram, cases: number): string {
  const compares = `comparing ${plural(cases, 'answer')} with the expected ${cases === 1 ? 'one' : 'ones'}`;
  return program.sets.length > 1
    ? `Checked by running your program on ${plural(program.sets.length, 'set')} of values, and ${compares}. What it prints is not checked.`
    : `Checked by running your program and ${compares}. What it prints is not checked.`;
}

/** The "How this is checked" line for a check kind. Reads no hidden field. */
export function checkLine(check: Check, caseCount = 0): string {
  const turtle = check.turtle ? ' The turtle drawing is checked from the moves your program makes.' : '';
  switch (check.kind) {
    case 'fixtures': {
      const samples = check.cases.filter((c) => c.sample).length;
      const hidden = check.cases.length - samples;
      const how = check.match === 'line' ? 'line by line' : 'word by word';
      return `Checked by running your program on ${plural(check.cases.length, 'test input')} (${samples} sample, ${hidden} hidden) and comparing its output ${how}.${turtle}`;
    }
    case 'stdin-cases':
      return `Checked by running your program on ${plural(caseCount, 'test input')}, each with its own input, and comparing its output with the expected output line by line.${turtle}`;
    case 'program-cases':
      return `Checked by running your program on ${plural(caseCount, 'test case')}.`;
    case 'answer':
      return `Checked by comparing your answer with the expected answer${check.answer_format.case === 'insensitive' ? ', ignoring capital letters' : ''}.${turtle}`;
    case 'expected-output':
      return `Checked by comparing what your program prints with the expected output${check.answer_format.case === 'insensitive' ? ', ignoring capital letters' : ''}.${turtle}`;
    case 'predict':
      return `Checked by comparing your prediction with what the program really prints.${turtle}`;
    case 'asserts': {
      const fns = check.functions.map((f) => `\`${f}\``);
      const what = fns.length === 0 ? 'your code' : `your ${fns.length === 1 ? 'function' : 'functions'} ${fns.join(', ')}`;
      return `Checked by tests that run ${what}.${turtle}`;
    }
    case 'self-check':
      return `You check this one yourself, against the list below.${turtle}`;
  }
}

const divisionName = (id: string) => id.charAt(0).toUpperCase() + id.slice(1);

const EDITOR_KINDS = new Set<CheckKind>(['fixtures', 'stdin-cases', 'asserts', 'expected-output', 'self-check', 'cases']);

/**
 * An aio statement without its code blocks that hold only the "YOUR CODE HERE" comment: the editor has
 * the same line, and is where the code goes. A block whose line the editor lacks stays.
 */
export function withoutPlaceholders(md: string, editorCode: string): string {
  const kept = new Set(editorCode.split('\n').map((line) => line.trim()));
  return md.replace(/^```[\w-]*\n([ \t]*#[ \t]*YOUR CODE HERE[^\n]*)\n```[ \t]*(?:\n+|$)/gm, (block, line: string) => (kept.has(line.trim()) ? '' : block));
}

function practiceItem(book: string, entry: string, item: Item, anchor: string, contentHash: string, aio = false): PracticeItem {
  const check = item.check;
  const requirements = (texts: string[], prefix: string) =>
    texts.map((text, index) => ({ id: `${anchor}-${prefix}-${index}`, index, html: renderInline(text) }));
  const selfCheck = check.kind === 'self-check' ? requirements(check.requirements, 'req') : null;
  const also = item.also_check;
  const alsoCheck = check.kind !== 'self-check' && also !== undefined && also.length > 0 ? requirements(also, 'also') : null;
  const readOnly = item.runnable === false;
  // Test cases (plan cases-001) take precedence over the item's single check.
  const cased = hasCases(item);
  const checkKind: CheckKind = cased || check.kind === 'program-cases' ? 'cases' : check.kind;
  const program = item.program;
  const given = cased && item.given !== undefined && item.given.names.length > 0 ? item.given : null;
  // A read-only item has no Run: its starter opens in a scratch editor instead (when it has one).
  const editor = !readOnly && EDITOR_KINDS.has(checkKind);
  const scratch = readOnly && item.starter.trim() !== '';
  const generated = variantsFile(item);
  const starterCode = editor && program ? program.editor : editor && given ? given.body : editor || scratch ? item.starter : '';
  const typedFormat = check.kind === 'answer' || check.kind === 'predict' ? check.answer_format : null;
  // Narrow by kind, never with `in`: the schema-key test records every probe.
  const hint =
    check.kind === 'answer' || check.kind === 'expected-output' || check.kind === 'predict' || check.kind === 'stdin-cases'
      ? check.answer_format.hint
      : null;
  return {
    key: item.key,
    anchor,
    label: item.label,
    title: item.title,
    stretch: item.stretch,
    stretchTag: item.stretch,
    divisions: item.division.map(divisionName),
    before: renderBlocks(item.before, item.label, { focusMath: aio }),
    group: null,
    groupStart: false,
    statement: renderStatement(aio && editor ? withoutPlaceholders(item.statement_md, starterCode) : item.statement_md, aio),
    starter: editor || scratch || item.starter.trim() === '' ? null : highlightCode(item.starter, 'python'),
    checkLine: renderInline(cased ? casesCheckLine(item) : checkLine(check)),
    formatHint: hint || null,
    selfCheck,
    alsoCheck,
    checkKind,
    tryit: isTryit(item),
    editor,
    starterCode,
    givenBlock: editor && program ? program.given || null : editor && given ? given.block : null,
    typed: typedFormat !== null,
    exact: typedFormat?.whitespace === 'exact',
    turtle: check.turtle,
    sampleRun: checkKind === 'fixtures' || check.kind === 'stdin-cases',
    checkHref: checkUrl(book, entry, anchor),
    revision: itemRevision(item),
    cases: cased ? item.cases!.length : null,
    singleSet: item.single_set === true,
    completion: item.completion ?? null,
    bans: (program?.bans ?? []).map((text) => renderInline(text)),
    caseForm: program ? 'program' : cased ? caseFormOf(item.cases![0]!) : null,
    variantTotal: program ? setCount(program.sets) : (item.cases ?? []).length,
    variants: editor && checkKind === 'cases' && eventKindOf(item.kind) === 'exercise' && (program === undefined || hasOtherSets(program.sets)),
    answerVariants: generated && {
      href: variantsUrl(book, entry, anchor, generated.version),
      version: generated.version,
      total: generated.variants.length + 1,
    },
    answerHref: shipsAnswer(item) ? answerUrl(book, entry, anchor) : null,
    eventKind: eventKindOf(item.kind),
    reportHref: reportHref(item.key, contentHash),
    practiceLabel: practiceLabel(item),
    points: item.kind === 'mocktest' && item.points !== undefined ? plural(item.points, 'point') : null,
    day: item.kind === 'mocktest' ? (item.day ?? null) : null,
    readOnly,
    readOnlyNote: readOnly && item.needs !== undefined ? readOnlyLine(item.needs) : null,
    packages: item.packages ?? null,
    scratch,
    unlock: check.kind === 'self-check' && check.unlock === 'checklist' ? 'checklist' : null,
  };
}

/** A case's form (design 017 D2): given-values, stdin, else expression. */
function caseFormOf(c: Case): 'given' | 'stdin' | 'expr' {
  if (c.given !== undefined) return 'given';
  if (c.stdin !== undefined) return 'stdin';
  return 'expr';
}

/** An aio practice item's label from its set, type and difficulty: "Set B · proof · core". */
export function practiceLabel(item: Item): string | null {
  if (item.kind !== 'practice') return null;
  return [item.set !== undefined ? `Set ${item.set}` : null, item.type ?? null, item.difficulty ?? null]
    .filter((part) => part !== null && part !== '')
    .join(' · ') || null;
}

export function practiceView(book: LoadedBook, entryId: string): PracticeView {
  const aio = isAioBook(book);
  const entry = findEntry(book, entryId);
  const data = entry.data;
  const kind = entry.record.kind;
  const contentHash = book.book.release.content_hash;
  // Anchors over the full item list, as `itemRoutes` computes them, so a check route and its page
  // anchor agree; the Try-its (after the exercises) are then left off the practice page.
  const anchors = itemAnchors(data.items);
  const shown = data.items.flatMap((item, i) => (isTryit(item) ? [] : [{ item, anchor: anchors[i]! }]));
  const groups = groupLabels(
    shown.map(({ item }) => item.before.map((b) => b.md)),
    lastHeading,
  );
  const items = shown.map(({ item, anchor }, i) => {
    const view = practiceItem(book.id, entryId, item, anchor, contentHash, aio);
    const { label, start } = groups[i]!;
    return { ...view, group: label, groupStart: start, stretchTag: view.stretch && !saysChallenge(label) };
  });
  return {
    bookId: book.id,
    bookTitle: book.book.book.title,
    bookHref: bookHref(book.id),
    entryId,
    kind,
    title: entry.record.title,
    heading: practiceHeading(kind),
    readingHref: entryHref(book.id, entryId),
    intro: renderBlocks(data.intro, entry.record.title, { focusMath: aio }),
    items,
    outro: renderBlocks(data.outro, entry.record.title, { focusMath: aio }),
    packages: items.some((item) => item.packages !== null) ? packageSet(items.flatMap((item) => item.packages ?? [])) : null,
    jump: jumpEntries(items),
  };
}

// ---------------------------------------------------------------------------------------------
// The mock-test view (aio)

export interface MocktestDayView {
  day: number;
  /** "Day 1 (240 minutes)"; null for a one-day test, which has no day headings. */
  heading: string | null;
  items: PracticeItem[];
}

export interface MocktestView {
  bookId: string;
  bookTitle: string;
  bookHref: string;
  entryId: string;
  title: string;
  /** "300 points". */
  totalPoints: string;
  /** "180 minutes" or "2 days, 240 minutes each". */
  time: string;
  /** The front matter's instructions, rendered inline. */
  instructions: string[];
  /** The test's own introduction (the `test.md` body), rendered. */
  intro: string[];
  /** The problems, by day (one group for a one-day test). */
  days: MocktestDayView[];
  problemCount: number;
  reportHref: string;
}

/**
 * A mock test's page: points, time and instructions, then every problem (statement, points and
 * its self-check list) grouped by day. No reveal: a mock-test item never ships an answer.
 */
export function mocktestView(book: LoadedBook, entryId: string): MocktestView {
  const entry = findEntry(book, entryId);
  const info = entry.data.mocktest;
  if (entry.record.kind !== 'mocktest' || info === undefined) throw new Error(`${book.id}/${entryId} is not a mock test`);
  const practice = practiceView(book, entryId);
  const days = info.days;
  const minutes = (n: number) => plural(n, 'minute');
  const same = days.every((d) => d.duration_minutes === days[0]!.duration_minutes);
  const time =
    days.length === 1
      ? minutes(days[0]!.duration_minutes)
      : same
        ? `${days.length} days, ${minutes(days[0]!.duration_minutes)} each`
        : `${days.length} days (${days.map((d) => minutes(d.duration_minutes)).join(', ')})`;
  let groups: MocktestDayView[];
  if (days.length === 1) {
    groups = [{ day: days[0]!.day, heading: null, items: practice.items }];
  } else {
    groups = days.map((d) => ({
      day: d.day,
      heading: `Day ${d.day} (${minutes(d.duration_minutes)})`,
      items: practice.items.filter((item) => item.day === d.day),
    }));
    const placed = new Set(groups.flatMap((g) => g.items.map((item) => item.key)));
    const rest = practice.items.filter((item) => !placed.has(item.key));
    if (rest.length > 0) groups.push({ day: 0, heading: 'Other problems', items: rest });
  }
  return {
    bookId: book.id,
    bookTitle: book.book.book.title,
    bookHref: bookHref(book.id),
    entryId,
    title: entry.record.title,
    totalPoints: plural(info.total_points, 'point'),
    time,
    instructions: info.instructions.map((text) => renderInline(text)),
    intro: practice.intro,
    days: groups,
    problemCount: practice.items.length,
    reportHref: reportHref(`${book.id}/${entryId}`, book.book.release.content_hash),
  };
}

// ---------------------------------------------------------------------------------------------
// The code stylesheet

/**
 * Render every Markdown and code string any page shows, so the highlighter's class registry is
 * complete before `/code.css` is written (pages and the stylesheet may build in any order).
 * Covers the reading and practice pages, the slides, the glossary, the reference, the cards and
 * the odd answers' projections (plan 104).
 */
export function warmPipeline(books: LoadedBook[]): void {
  for (const path of entryPaths(books)) readingView(bookOf(books, path.book), path.entry);
  for (const path of reviewPaths(books)) reviewView(bookOf(books, path.book), path.entry);
  for (const path of practicePaths(books)) practiceView(bookOf(books, path.book), path.entry);
  for (const route of itemRoutes(books)) answerProjection(route.item);
  for (const book of books) {
    bookPage(book);
    glossaryView(book);
    referenceView(book);
    deckProjection(book);
    slideDecks(book);
    notationView(book);
  }
}

function bookOf(books: LoadedBook[], id: string): LoadedBook {
  const book = books.find((b) => b.id === id);
  if (!book) throw new Error(`no book ${id}`);
  return book;
}
