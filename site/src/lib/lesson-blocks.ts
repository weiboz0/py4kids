/**
 * Lesson blocks by key, shared by the card deck (`cards.ts`, build time) and the mastery map
 * (`mastery.ts`, which a client island imports). Kept dependency-free so the island never pulls
 * the build-time Markdown pipeline (Shiki, KaTeX) into the browser bundle.
 *
 * `lessonParts` is the only reader of `lesson.blocks` / `lesson.parts` (plan aio-003 F.2): a
 * py4kids lesson is one untitled part, an aio lesson its titled parts.
 */

import type { LoadedBook } from './bundle';
import type { Block, Lesson, LessonPartData } from './types';

/** One part of a lesson: an aio part has its title; a py4kids lesson is one part titled null. */
export interface LessonPart {
  title: string | null;
  blocks: Block[];
  /** An aio part with runnable code: the folder it runs in and its own session. */
  cwd?: string;
  session?: string;
}

/**
 * A lesson's parts, in order. `Object.hasOwn` tells the two shapes apart without a property
 * read, so the schema-key test (which records reads) sees only the branch's own key.
 */
export function lessonParts(lesson: Lesson | null | undefined): LessonPart[] {
  if (lesson === null || lesson === undefined) return [];
  if (Object.hasOwn(lesson, 'parts')) {
    return (lesson as { parts: LessonPartData[] }).parts.map((p) => ({ title: p.title, blocks: p.blocks, ...(p.cwd !== undefined ? { cwd: p.cwd, session: p.session } : {}) }));
  }
  return [{ title: null, blocks: (lesson as { blocks: Block[] }).blocks }];
}

/** Every block of a lesson, parts flattened in order. */
export const lessonBlocks = (lesson: Lesson | null | undefined): Block[] => lessonParts(lesson).flatMap((p) => p.blocks);

/** Every lesson block of the book by key (predict cards and preludes reference them). */
export function blocksByKey(book: LoadedBook): Map<string, Block> {
  const map = new Map<string, Block>();
  for (const { data } of book.entries) for (const block of lessonBlocks(data.lesson)) map.set(block.key, block);
  return map;
}
