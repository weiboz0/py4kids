/**
 * Schema 3.0.0 readers (design 015 D6; plan tryit-001 Phase B.6): the loader binds the 3.0.0 id,
 * an entry with a `try-it` item and its `tryit-panel` block validates, the item's anchor is
 * computed once over the full item list (so `itemRoutes` and the practice page agree), and the
 * practice page leaves Try-its off until Phase C renders them in the reading view.
 */
import { describe, expect, it } from 'vitest';
import { bundleValidator, SCHEMA_ID } from '../src/lib/bundle';
import { eventKindOf } from '../src/lib/check-model';
import { checkProjection, itemAnchors, itemRoutes, shipsAnswer } from '../src/lib/checks';
import { practicePaths, practiceView } from '../src/lib/entry';
import type { Block, EntryFile, Item } from '../src/lib/types';
import { fakeBook, item } from './helpers/fake-book';

const BOOK = 'tb';
const UNIT = 'unit-01-start';
const TRYIT = `${BOOK}/${UNIT}/lesson/u01t1`;

const panel: Block = {
  key: `${TRYIT}#panel`,
  type: 'tryit-panel',
  md: '#### Try it: Hot day\n\nPrint `hot` when `temp` is above 25.',
  code: 'temp = 30\n\n# Print hot.\n',
  needs_prelude: false,
  prelude: [],
  files: [],
  concepts: ['if-statement'],
  probe: null,
  tags: ['try-it'],
};

const tryit: Item = {
  ...item(TRYIT, ['if-statement']),
  kind: 'try-it',
  label: 'Try it: Hot day',
  title: 'Hot day',
  statement_md: 'Print `hot` when `temp` is above 25.',
  starter: 'temp = 30\n\n# Print hot.\n',
  check: { kind: 'self-check', requirements: ['Print hot.'], turtle: false, confirmed: true },
  block: `${TRYIT}#panel`,
};

const exercise: Item = { ...item(`${BOOK}/${UNIT}/exercises/e1`, ['if-statement']), label: 'Exercise 1' };

function book(items: Item[] = [exercise, tryit]) {
  return fakeBook(BOOK, [{ id: 'if-statement', name: 'if', category: 'x' }], [{ id: UNIT, blocks: [panel], items }]);
}

describe('schema 3.0.0', () => {
  it('binds the current schema id (3.1.0 since acsl-cases-001)', () => {
    expect(SCHEMA_ID).toBe('py4kids/bundle/3.1.0');
  });

  it('validates an entry with a try-it item and its panel, and rejects a 2.2.0 entry', () => {
    const { entry } = bundleValidator();
    const data: EntryFile = book().entries[0]!.data;
    expect(entry(data), JSON.stringify(entry.errors)).toBe(true);
    expect(entry({ ...data, schema_version: '2.2.0' as unknown as '3.1.0' })).toBe(false);
    const noBlock = { ...data, items: [exercise, { ...tryit, block: undefined }] };
    expect(entry(JSON.parse(JSON.stringify(noBlock)))).toBe(false);
    const released = { ...data, items: [exercise, { ...tryit, answer_visibility: 'after-attempt', answer_md: 'x' }] };
    expect(entry(released)).toBe(false);
    const noCode = { ...data, lesson: { blocks: [{ ...panel, code: undefined }] } };
    expect(entry(JSON.parse(JSON.stringify(noCode)))).toBe(false);
  });
});

describe('the Try-it item in the existing readers', () => {
  it('keeps one anchor per item over the full list, and never ships an answer', () => {
    const b = book();
    const anchors = itemAnchors(b.entries[0]!.data.items);
    expect(anchors).toEqual(['exercise-1', 'try-it-hot-day']);
    const routes = itemRoutes([b]);
    expect(routes.map((r) => r.anchor)).toEqual(anchors);
    expect(shipsAnswer(tryit)).toBe(false);
    expect(eventKindOf('try-it')).toBe('exercise');
    expect(checkProjection(BOOK, tryit).key).toBe(TRYIT);
  });

  it('leaves Try-its off the practice page, with the exercises’ anchors unchanged', () => {
    const b = book([tryit, exercise]); // even ahead of an exercise, the anchors stay the full list's
    const view = practiceView(b, UNIT);
    expect(view.items.map((i) => i.key)).toEqual([exercise.key]);
    const route = itemRoutes([b]).find((r) => r.item.key === exercise.key)!;
    expect(view.items[0]!.anchor).toBe(route.anchor);
    expect(practicePaths([book([tryit])])).toEqual([]);
  });
});
