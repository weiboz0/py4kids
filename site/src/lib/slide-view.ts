/**
 * The slide player's view model (plan 103 Phase C): one lesson's slides, built by
 * `buildSlides` (the audit's own rules) and turned into render-ready parts. Pages read bundle
 * data only through `slideDecks`, which `test/schema-keys.test.ts` runs over a recording proxy.
 *
 * Markdown renders through Phase B's pipeline (`markdown.ts`: containers, Shiki, KaTeX), code
 * through its highlighter and turtle figures through `turtle.ts`: one implementation each, shared
 * with the reading view.
 */

import type { LoadedBook } from './bundle';
import { buildLessonSlides, slideKeys, type MdUnit, type SlideKind } from './slides';
import { lessonParts } from './lesson-blocks';
import { chips as conceptChips, type Chip } from './sections';
import { fileUrl } from './checks';
import { focusableMath, highlightCode, renderMarkdown } from './markdown';
import { turtleSvg } from './turtle';
import { TRYIT_LABEL } from './tryits';
import type { BlockType } from './types';

export interface DeckMdPart {
  kind: 'md';
  /** The source block's type (prose, opener, goals, recap, notice). */
  type: BlockType;
  html: string;
}

export interface DeckCodePart {
  kind: 'code';
  type: BlockType;
  /** A heading for blocks the PDFs label (try-it, demos, drawings, program listings). */
  label: string | null;
  code: string;
  /** The code highlighted at build time (classes only; `/code.css` styles them). */
  codeHtml: string;
  output: string | null;
  /** An inline SVG drawing for a turtle figure, else null. */
  svg: string | null;
  /** Same-origin URLs of the block's export-time output images (aio), in order. */
  images: string[];
}

/**
 * An in-class Try-it's slide (plan tryit-001 C.4; design 015 D4): its label and its statement (the
 * panel's Markdown, its `#### Try it:` heading included), with no editor and no starter.
 */
export interface DeckTryitPart {
  kind: 'tryit';
  label: string;
  html: string;
}

/** A lesson part's title slide (aio lessons in titled parts). */
export interface DeckTitlePart {
  kind: 'title';
  title: string;
}

export type DeckPart = DeckMdPart | DeckCodePart | DeckTitlePart | DeckTryitPart;

export interface DeckSlide {
  kind: SlideKind;
  /** A marked section's first slide: its concept chips (plan site-ux-001 D.5); absent otherwise. */
  chips?: Chip[];
  /** The first block key on the slide: the `item_key` of its progress event. */
  key: string;
  parts: DeckPart[];
}

export interface Deck {
  book: string;
  entry: string;
  title: string;
  /** The reading view this deck returns to. */
  readingHref: string;
  slidesHref: string;
  slides: DeckSlide[];
}

/**
 * Render slide Markdown (the units of one block on one slide) as HTML with the site's one
 * Markdown pipeline (`markdown.ts`): units rejoin as paragraphs, so a run of list items forms one
 * list, and raw HTML is escaped, never interpreted.
 */
export function renderSlideMarkdown(units: readonly MdUnit[], focusMath = false): string {
  const html = renderMarkdown(units.map((u) => u.md).join('\n\n'));
  return focusMath ? focusableMath(html) : html;
}

const LABELS: Partial<Record<BlockType, string>> = {
  tryit: 'Try it yourself',
  'error-demo': 'Error demo: this code stops with an error',
  'hang-demo': 'Hang demo: this code never finishes',
  'turtle-figure': 'Drawing',
  program: 'Program',
};

/** The entries of a book that have lesson slides, in syllabus order. */
export function slideDecks(book: LoadedBook): Deck[] {
  const decks: Deck[] = [];
  for (const { record, data } of book.entries) {
    const slides = buildLessonSlides(lessonParts(data.lesson));
    const aio = book.book.book.content_model === 'aio';
    if (slides.length === 0) continue;
    const keys = slideKeys(slides);
    const readingHref = `/${book.id}/${record.id}/`;
    decks.push({
      book: book.id,
      entry: record.id,
      title: record.title,
      readingHref,
      slidesHref: `${readingHref}slides/`,
      slides: slides.map((slide, i) => ({
        kind: slide.kind,
        ...(slide.teaches ? { chips: conceptChips(book, slide.teaches) } : {}),
        key: keys[i]!,
        parts: slide.parts.map((part): DeckPart => {
          if (part.kind === 'md') return { kind: 'md', type: part.type, html: renderSlideMarkdown(part.units, aio) };
          if (part.kind === 'title') return { kind: 'title', title: part.title };
          const b = part.block;
          if (b.type === 'tryit-panel') {
            const html = renderMarkdown(b.md ?? '');
            return { kind: 'tryit', label: TRYIT_LABEL, html: aio ? focusableMath(html) : html };
          }
          return {
            kind: 'code',
            type: b.type,
            label: LABELS[b.type] ?? null,
            code: b.code ?? '',
            codeHtml: highlightCode(b.code ?? '', 'python'),
            output: b.output ?? null,
            svg: b.figure ? turtleSvg(b.figure, `Drawing for ${record.title}, slide ${i + 1}`) : null,
            images: (b.images ?? []).map((path) => fileUrl(book.id, path)),
          };
        }),
      })),
    });
  }
  return decks;
}
