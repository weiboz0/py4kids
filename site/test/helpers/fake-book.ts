/** A hand-built LoadedBook for the deck and mastery tests (only the fields they read). */
import type { LoadedBook } from '../../src/lib/bundle';
import type { Block, Card, Concept, EntryConcepts, EntryKind, GlossaryTerm, Item } from '../../src/lib/types';

export function block(key: string, concepts: string[], code = 'print(1)', output = '1\n'): Block {
  return {
    key,
    type: 'code',
    code,
    output,
    needs_prelude: false,
    prelude: [],
    files: [],
    concepts,
    probe: 'standalone',
    tags: [],
  };
}

export function item(key: string, concepts: string[]): Item {
  return {
    key,
    kind: 'unit',
    number: 1,
    label: 'Exercise 1',
    title: 'Exercise 1',
    division: [],
    stretch: false,
    concepts,
    statement_md: 'Do it.',
    starter: '',
    files: [],
    check: { kind: 'self-check', requirements: ['It works.'], turtle: false, confirmed: true },
    answer_visibility: 'none',
    before: [],
  };
}

export function predict(blockKey: string, mode: 'typed' | 'flip' = 'typed', prelude: string[] = []): Card {
  return { key: `${blockKey}#predict`, kind: 'predict', block: blockKey, mode, prelude };
}

export function conceptCard(book: string, concept: string, term: string, distractors: string[] = ['a', 'b']): Card {
  return {
    key: `${book}/back-matter/glossary/${concept}`,
    kind: 'concept',
    concept,
    term,
    definition_md: `The \`${term}\` thing & <more>.`,
    mode: distractors.length ? 'choice' : 'flip',
    distractors,
  };
}

export interface FakeEntry {
  id: string;
  blocks?: Block[];
  cards?: Card[];
  items?: Item[];
  /** The entry's `concepts` (schema 2.1.0). */
  concepts?: EntryConcepts;
  kind?: EntryKind;
}

export interface FakeBookOptions {
  glossary?: GlossaryTerm[];
  content_model?: 'py4kids' | 'aio';
}

export function fakeBook(id: string, concepts: Concept[], entries: FakeEntry[], options: FakeBookOptions = {}): LoadedBook {
  const records = entries.map((e, i) => ({
    id: e.id,
    kind: e.kind ?? ('unit' as const),
    title: `Unit ${i + 1}`,
    number: i + 1,
    file: `entries/${e.id}.json`,
  }));
  return {
    id,
    dir: `/fake/${id}`,
    book: {
      schema_version: '3.0.0',
      book: {
        id,
        title: 'Fake',
        subtitle: 'A fake book',
        flags: { acsl: false, judge: false },
        ...(options.content_model ? { content_model: options.content_model } : {}),
      },
      release: { tag: 'unreleased', content_hash: `sha256:${'a'.repeat(64)}` },
      entries: records,
      concepts,
      glossary: options.glossary ?? [],
      reference_md: '',
      settings: { lesson_heading: '^## Lesson' },
      pdfs: null,
    },
    entries: entries.map((e, i) => ({
      record: records[i]!,
      data: {
        schema_version: '3.0.0',
        entry: { id: e.id, kind: records[i]!.kind, title: records[i]!.title, ...(e.concepts ? { concepts: e.concepts } : {}) },
        lesson: { blocks: e.blocks ?? [] },
        intro: [],
        items: e.items ?? [],
        outro: [],
        cards: e.cards ?? [],
        files: [],
      },
    })),
  };
}
