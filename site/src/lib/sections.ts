/**
 * A lesson's section tree (plan site-ux-001 Phase D; design 015 D7): the reading view groups a
 * lesson's blocks into an opening, lesson bands and concept cards, so where one teaching point
 * ends and the next begins is visible. The tree is built from block data (each block's Markdown
 * and its `teaches` marker), never from rendered HTML. The reading view (`entry.ts`), the
 * on-page contents (`LessonToc.astro`, `lessonToc`) and the structure report
 * (`scripts/structure-report.ts`) all read it.
 *
 * The rules, per content model:
 * - **py4kids books** (one untitled part):
 *   - opening: every block before the first `## Lesson N` heading (the hook, acsl's
 *     `## The problem: …` with its `### Input` / `### Output`, `### You will learn`);
 *   - bands: a block that opens with `## Lesson N` followed by `:`, `—`, `–` or `-`, and after
 *     the first band any block opening with another `##` heading (`Final build`, `Project`);
 *   - cards: each block opening with a `###` heading inside a band; a band with no `###` gets
 *     one card holding its blocks after the heading block.
 * - **aio books**: each `lesson.parts[]` entry is a band, titled by the part; inside a part each
 *   block opening with a `##` heading starts a card (`###`, such as `### Checkpoint`, stays inside
 *   its card); a part with no `##` gets one card.
 * - A heading counts only when it opens its block (the first line that is not blank or an HTML
 *   comment, outside code fences); python-concepts splits its cells so every `###` opens one
 *   (plan site-ux-001 Phase A; `teaching-check`).
 * - Steps: a paragraph opening with `**Minimal:**`, `**One twist:**`, `**Realistic:**` or
 *   `**Real input:**` is a teaching step, rendered as a step badge (`stepBadges`).
 * - Chips: a card's `teaches` is its opening block's marker; a band's is its heading block's
 *   (a concept taught in a lesson's opening, before its first `###`). Names come from
 *   `book.concepts`.
 * - Anchors: a slug of the heading, with a numeric suffix on a collision; the reserved ids
 *   (`RESERVED_IDS`, `part-N` and the page chrome's) are never produced. An aio band's anchor is
 *   its part heading's existing `part-N`.
 * - A lesson with no band is flat: the reading view renders it as one run of blocks.
 *
 * Kept free of the Markdown pipeline (it reads Markdown source only), so the structure report
 * and the tests load it without Shiki or KaTeX.
 */

import type { LoadedBook } from './bundle';
import { lessonParts, type LessonPart } from './lesson-blocks.ts';
import type { Block, ConceptRef, Lesson } from './types';

export type ContentModel = 'py4kids' | 'aio';

/** One concept chip: the concept id and its registry name (the id when the registry has none). */
export interface Chip {
  id: ConceptRef;
  name: string;
}

export interface SectionCard {
  /** The card's anchor id. */
  id: string;
  /** The opening heading's plain text; null for a band's single implicit card. */
  title: string | null;
  blocks: Block[];
  /** The concepts whose teaching the card begins (its opening block's marker). */
  teaches: ConceptRef[];
  /** The teaching-step labels in the card, in order ("Minimal", "One twist", …). */
  steps: string[];
}

export interface SectionBand {
  /** The band's anchor id (an aio band: its part heading's `part-N`). */
  id: string;
  /** The heading's plain text (an aio band: its part title). */
  title: string;
  /**
   * The band's heading block (py4kids), rendered in the band's header; null for an aio part,
   * whose heading the reading view writes from `title`.
   */
  heading: Block | null;
  /** An aio band's 0-based part index (its heading's `part-N` is index + 1); null otherwise. */
  partIndex: number | null;
  /** Blocks after the heading and before the first card. */
  lead: Block[];
  cards: SectionCard[];
  /** The concepts taught in the band's opening (its heading block's marker). */
  teaches: ConceptRef[];
  /** Teaching-step labels in the band's heading and lead blocks. */
  steps: string[];
}

export interface LessonTree {
  model: ContentModel;
  /** The untitled opening section (py4kids); empty for aio. */
  opening: Block[];
  bands: SectionBand[];
  /** No band: the lesson renders flat. */
  flat: boolean;
  /** Why the lesson is flat; null when it is not. */
  flatReason: string | null;
}

// ---------------------------------------------------------------------------------------------
// Headings

/** `## Lesson N` and a separator (`:`, `—`, `–` or `-`) after the number. */
export const LESSON_BAND = /^Lesson\s+\d+\s*[:—–-]/;

/** The teaching-step labels (design 015 D7), as they open a paragraph in bold. */
export const STEP_LABELS = ['Minimal', 'One twist', 'Realistic', 'Real input'] as const;
const STEP_LINE = new RegExp(`^\\*\\*(${STEP_LABELS.join('|')}):\\*\\*`);

export interface OpeningHeading {
  level: number;
  /** Plain text: Markdown emphasis, code ticks and link targets removed. */
  text: string;
}

/** A heading's plain text: no emphasis, code ticks, link targets or trailing `#`s. */
export function plainHeading(raw: string): string {
  return raw
    .replace(/[ \t#]*$/, '')
    .replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/[`*_]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

/** The block's lines outside code fences, without HTML comment lines. */
function proseLines(md: string): string[] {
  const out: string[] = [];
  let fence: string | null = null;
  let comment = false;
  for (const line of md.replace(/\r\n?/g, '\n').split('\n')) {
    const m = /^ {0,3}(`{3,}|~{3,})/.exec(line);
    if (fence !== null) {
      if (m && m[1]![0] === fence[0] && m[1]!.length >= fence.length && line.trim() === m[1]) fence = null;
      continue;
    }
    if (m) {
      fence = m[1]!;
      out.push('```'); // a fence is content, never a heading
      continue;
    }
    if (comment || line.trimStart().startsWith('<!--')) {
      comment = !line.includes('-->');
      continue;
    }
    out.push(line);
  }
  return out;
}

/** The heading a block opens with: its first line that is not blank or a comment. */
export function openingHeading(block: Block): OpeningHeading | null {
  if (block.md === undefined) return null;
  const first = proseLines(block.md).find((l) => l.trim() !== '');
  const m = first === undefined ? null : /^(#{1,6})[ \t]+(.+)$/.exec(first);
  return m ? { level: m[1]!.length, text: plainHeading(m[2]!) } : null;
}

/** Headings of a given level that do not open their block (outside fences). */
export function innerHeadings(block: Block, level: number): string[] {
  if (block.md === undefined) return [];
  const lines = proseLines(block.md);
  const firstIndex = lines.findIndex((l) => l.trim() !== '');
  const prefix = '#'.repeat(level);
  return lines
    .map((l, i) => ({ l, i }))
    .filter(({ l, i }) => i !== firstIndex && new RegExp(`^${prefix}[ \\t]+`).test(l))
    .map(({ l }) => plainHeading(l.replace(/^#+[ \t]+/, '')));
}

/** The teaching-step labels in a block's Markdown, in order. */
export function stepLabels(block: Block): string[] {
  if (block.md === undefined) return [];
  return proseLines(block.md)
    .map((l) => STEP_LINE.exec(l)?.[1])
    .filter((label): label is string => label !== undefined);
}

const STEP_HTML = new RegExp(`<p><strong>(${STEP_LABELS.join('|')}):</strong>\\s*`, 'g');

/**
 * Turn rendered step paragraphs (`<p><strong>Minimal:</strong> …`) into step-badge paragraphs.
 * Only the exact rendering of a paragraph that opens with a step label matches.
 */
export function stepBadges(html: string): string {
  return html.replace(STEP_HTML, (_, label: string) => `<p class="step"><span class="step-badge">${label}</span> `);
}

// ---------------------------------------------------------------------------------------------
// Anchors

/** Ids the page already uses: the skip target, the page chrome and the other islands' anchors. */
export const RESERVED_IDS: ReadonlySet<string> = new Set([
  'main',
  'theme-toggle',
  'your-progress',
  'transfer-heading',
  'transfer-attempts',
  'transfer-attempts-help',
  'transfer-file',
  'transfer-file-help',
  'offline-heading',
  'mastery-heading',
  'problems-h',
  'mocktest-instructions-h',
  'lesson-toc',
  'lesson-toc-list',
  'concept-strip',
]);
/** Reserved id patterns: aio part headings, mock-test days, jump-list groups, TOC band lists. */
export const RESERVED_PATTERNS: readonly RegExp[] = [/^part-\d+$/, /^day-\d+$/, /^jump-group-\d+$/, /^toc-band-\d+$/];

export const isReserved = (id: string): boolean => RESERVED_IDS.has(id) || RESERVED_PATTERNS.some((p) => p.test(id));

/** A heading's slug: lower case ASCII letters and digits joined by `-`; `section` when empty. */
export function slugify(text: string): string {
  const slug = text
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60)
    .replace(/-+$/, '');
  return slug === '' ? 'section' : /^[a-z]/.test(slug) ? slug : `s-${slug}`;
}

/** Hands out unique, unreserved anchors: `slug`, then `slug-2`, `slug-3`, … */
export class Anchors {
  private used = new Set<string>();

  /** Mark an id as taken (an aio part heading's `part-N`). */
  take(id: string): string {
    this.used.add(id);
    return id;
  }

  next(text: string): string {
    const base = slugify(text);
    let id = base;
    for (let n = 2; this.used.has(id) || isReserved(id); n += 1) id = `${base}-${n}`;
    return this.take(id);
  }
}

// ---------------------------------------------------------------------------------------------
// The tree

const teachesOf = (block: Block | null | undefined): ConceptRef[] => block?.teaches ?? [];

function card(anchors: Anchors, blocks: Block[], title: string | null, fallback: string): SectionCard {
  return {
    id: anchors.next(title ?? fallback),
    title,
    blocks,
    teaches: title === null ? [] : teachesOf(blocks[0]),
    steps: blocks.flatMap(stepLabels),
  };
}

/** Split a band's blocks into its lead and cards at blocks opening with a heading of `level`. */
function fillBand(band: SectionBand, rest: Block[], level: number, anchors: Anchors): void {
  const starts = rest.map((b, i) => (openingHeading(b)?.level === level ? i : -1)).filter((i) => i >= 0);
  if (starts.length === 0) {
    if (rest.length > 0) band.cards.push(card(anchors, rest, null, `${band.title} notes`));
    return;
  }
  band.lead = rest.slice(0, starts[0]);
  band.steps.push(...band.lead.flatMap(stepLabels));
  starts.forEach((start, k) => {
    const blocks = rest.slice(start, starts[k + 1] ?? rest.length);
    band.cards.push(card(anchors, blocks, openingHeading(blocks[0]!)!.text, band.title));
  });
}

function py4kidsTree(blocks: Block[]): LessonTree {
  const anchors = new Anchors();
  const opening: Block[] = [];
  const bands: SectionBand[] = [];
  let current: { band: SectionBand; rest: Block[] } | null = null;
  const close = () => {
    if (current) fillBand(current.band, current.rest, 3, anchors);
  };
  for (const block of blocks) {
    const h = openingHeading(block);
    const opensBand = h !== null && h.level === 2 && (LESSON_BAND.test(h.text) || bands.length > 0);
    if (opensBand) {
      close();
      const band: SectionBand = {
        id: anchors.next(h.text),
        title: h.text,
        heading: block,
        partIndex: null,
        lead: [],
        cards: [],
        teaches: teachesOf(block),
        steps: stepLabels(block),
      };
      bands.push(band);
      current = { band, rest: [] };
    } else if (current) {
      current.rest.push(block);
    } else {
      opening.push(block);
    }
  }
  close();
  const flat = bands.length === 0;
  return {
    model: 'py4kids',
    opening: flat ? blocks : opening,
    bands,
    flat,
    flatReason: flat ? (blocks.length === 0 ? 'no blocks' : 'no `## Lesson N` heading') : null,
  };
}

function aioTree(parts: LessonPart[]): LessonTree {
  const anchors = new Anchors();
  const bands: SectionBand[] = [];
  parts.forEach((part, i) => {
    const title = part.title ?? `Part ${i + 1}`;
    const band: SectionBand = {
      id: anchors.take(`part-${i + 1}`),
      title,
      heading: null,
      partIndex: i,
      lead: [],
      cards: [],
      teaches: [],
      steps: [],
    };
    fillBand(band, part.blocks, 2, anchors);
    bands.push(band);
  });
  const flat = bands.length === 0;
  return { model: 'aio', opening: [], bands, flat, flatReason: flat ? 'no parts' : null };
}

/** A lesson's section tree under its book's content model. */
export function lessonTree(lesson: Lesson | null | undefined, model: ContentModel): LessonTree {
  const parts = lessonParts(lesson);
  if (model === 'aio') return aioTree(parts);
  return py4kidsTree(parts.flatMap((p) => p.blocks));
}

export const contentModel = (book: LoadedBook): ContentModel => (book.book.book.content_model === 'aio' ? 'aio' : 'py4kids');

/** Concept chips for a list of ids, named from the book's registry. */
export function chips(book: LoadedBook, ids: readonly ConceptRef[]): Chip[] {
  if (ids.length === 0) return [];
  const names = new Map(book.book.concepts.map((c) => [c.id, c.name]));
  return ids.map((id) => ({ id, name: names.get(id) ?? id }));
}

// ---------------------------------------------------------------------------------------------
// The on-page contents (LessonToc.astro)

/**
 * An in-class Try-it in the contents (design 015 D8; plan tryit-001 C.3): a link to its panel,
 * with its best score once attempted (filled on the device by src/scripts/toc.ts).
 */
export interface TocTryit {
  /** The panel's anchor on the reading view. */
  id: string;
  /** "Try it: <title>". */
  title: string;
  /** The item key, its current check revision and how it is scored (the score's inputs). */
  key: string;
  revision: string;
  scoring: 'cases' | 'check' | 'self';
  /** A case item's number of cases (plan acsl-cases-002); absent for every other item. */
  cases?: number;
  /** It declares fewer than ten cases (plan aio-006). */
  singleSet?: boolean;
}

export interface TocCard {
  id: string;
  title: string;
  /** The card begins a concept's teaching (it carries chips). */
  concept: boolean;
  /** The Try-its in the card, in order. */
  tryits: TocTryit[];
}

export interface TocBand {
  id: string;
  title: string;
  cards: TocCard[];
  /** The Try-its in the band outside a titled card (its lead, or its single untitled card). */
  tryits: TocTryit[];
}

export interface TocView {
  bands: TocBand[];
}

/**
 * The reading view's contents: every band, and under it every titled card (a band's single
 * implicit card is reached through the band). Null for a flat lesson or an entry with no lesson.
 */
export function lessonToc(book: LoadedBook, entryId: string): TocView | null {
  const entry = book.entries.find((e) => e.record.id === entryId);
  if (!entry || entry.data.lesson === null) return null;
  return tocOf(lessonTree(entry.data.lesson, contentModel(book)));
}

export function tocOf(tree: LessonTree, tryits: ReadonlyMap<string, TocTryit> = new Map()): TocView | null {
  if (tree.flat) return null;
  const of = (blocks: readonly Block[]) => blocks.flatMap((b) => (b.type === 'tryit-panel' && tryits.has(b.key) ? [tryits.get(b.key)!] : []));
  return {
    bands: tree.bands.map((band) => ({
      id: band.id,
      title: band.title,
      cards: band.cards
        .filter((c): c is SectionCard & { title: string } => c.title !== null)
        .map((c) => ({ id: c.id, title: c.title, concept: c.teaches.length > 0, tryits: of(c.blocks) })),
      tryits: [...of(band.lead), ...band.cards.filter((c) => c.title === null).flatMap((c) => of(c.blocks))],
    })),
  };
}

// ---------------------------------------------------------------------------------------------
// The structure report (scripts/structure-report.ts, test/structure.test.ts)

export interface LessonStructure {
  entry: string;
  bands: number;
  cards: number;
  /** Cards and bands that carry concept chips. */
  chips: number;
  steps: number;
  flat: boolean;
  reason: string | null;
  /** Headings at the card level inside a band that do not open their block (they start no card). */
  innerCardHeadings: string[];
}

export interface BookStructure {
  book: string;
  lessons: LessonStructure[];
  bands: number;
  cards: number;
  chips: number;
  steps: number;
  flat: number;
}

/** The structure of every lesson of a book (entries without a lesson are not lessons). */
export function bookStructure(book: LoadedBook): BookStructure {
  const model = contentModel(book);
  const level = model === 'aio' ? 2 : 3;
  const lessons: LessonStructure[] = [];
  for (const { record, data } of book.entries) {
    if (data.lesson === null) continue;
    const tree = lessonTree(data.lesson, model);
    const all = lessonParts(data.lesson).flatMap((p) => p.blocks);
    lessons.push({
      entry: record.id,
      bands: tree.bands.length,
      cards: tree.bands.reduce((n, b) => n + b.cards.length, 0),
      chips: tree.bands.reduce((n, b) => n + (b.teaches.length > 0 ? 1 : 0) + b.cards.filter((c) => c.teaches.length > 0).length, 0),
      steps: all.reduce((n, b) => n + stepLabels(b).length, 0),
      flat: tree.flat,
      reason: tree.flatReason,
      innerCardHeadings: tree.bands
        .flatMap((b) => [...(b.heading ? [b.heading] : []), ...b.lead, ...b.cards.flatMap((c) => c.blocks)])
        .flatMap((b) => innerHeadings(b, level)),
    });
  }
  const sum = (f: (l: LessonStructure) => number) => lessons.reduce((n, l) => n + f(l), 0);
  return {
    book: book.id,
    lessons,
    bands: sum((l) => l.bands),
    cards: sum((l) => l.cards),
    chips: sum((l) => l.chips),
    steps: sum((l) => l.steps),
    flat: sum((l) => (l.flat ? 1 : 0)),
  };
}

/** One summary line per book. */
export function formatStructure(s: BookStructure): string {
  const inner = s.lessons.reduce((n, l) => n + l.innerCardHeadings.length, 0);
  return (
    `structure-report: ${s.book}: ${s.lessons.length} lessons; ${s.bands} bands, ${s.cards} cards, ` +
    `${s.chips} with chips, ${s.steps} step badges; ${s.flat} flat` +
    (inner > 0 ? `; ${inner} card-level heading(s) inside a block` : '')
  );
}
