/** The practice pager's pure rules (plan 106, src/lib/pager.ts) and its groups in the view. */
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadBook } from '../src/lib/bundle';
import { caseCount, tryitLinkScore } from '../src/lib/mastery-score';
import { jumpEntries, lastHeading, practiceView } from '../src/lib/entry';
import {
  announcement,
  groupLabels,
  hashId,
  neighbours,
  positionText,
  saysChallenge,
  stepForHash,
  statusText,
  stepStatus,
  type StatusEvent,
} from '../src/lib/pager';

/** A page of four steps; ids map to the step containing them, as `closest('[data-step]')` does. */
const steps = ['s1', 's2', 's3', 's4'] as const;
const ids: Record<string, (typeof steps)[number]> = {
  'exercise-1': 's1',
  'exercise-1-h': 's1',
  'exercise-2': 's2',
  'exercise-2-h': 's2',
  // An id inside a step's `before` block (a heading above the item, inside its step container).
  'milestone-2': 's3',
  'exercise-3': 's3',
  'exercise-4': 's4',
};
const stepOf = (id: string) => ids[id] ?? null;
const atLoad = { atLoad: true, current: 0 };
const later = (current: number) => ({ atLoad: false, current });

describe('hash resolution', () => {
  it('resolves an item anchor, its heading id, and an id inside a before block to the step', () => {
    expect(stepForHash('#exercise-2', steps, stepOf, atLoad)).toBe(1);
    expect(stepForHash('#exercise-2-h', steps, stepOf, atLoad)).toBe(1);
    expect(stepForHash('#milestone-2', steps, stepOf, later(0))).toBe(2);
    expect(stepForHash('#exercise-4', steps, stepOf, later(1))).toBe(3);
  });

  it('shows the first item at load for an empty or unknown hash', () => {
    expect(stepForHash('', steps, stepOf, atLoad)).toBe(0);
    expect(stepForHash('#', steps, stepOf, atLoad)).toBe(0);
    expect(stepForHash('#no-such-id', steps, stepOf, atLoad)).toBe(0);
    expect(stepForHash('#main', steps, stepOf, atLoad)).toBe(0);
  });

  it('leaves the current step unchanged for an unresolvable hash after load (the skip link)', () => {
    expect(stepForHash('#main', steps, stepOf, later(3))).toBe(3);
    expect(stepForHash('#no-such-id', steps, stepOf, later(2))).toBe(2);
    expect(stepForHash('', steps, stepOf, later(1))).toBe(1);
  });

  it('decodes a percent-encoded hash and tolerates a malformed one', () => {
    expect(hashId('#a%20b')).toBe('a b');
    expect(hashId('#%E0%A4%A')).toBe('%E0%A4%A');
    expect(hashId('')).toBe('');
  });
});

describe('Previous / Next', () => {
  it('has no Previous on the first step and no Next on the last', () => {
    expect(neighbours(0, 4)).toEqual({ prev: null, next: 1 });
    expect(neighbours(3, 4)).toEqual({ prev: 2, next: null });
    expect(neighbours(1, 4)).toEqual({ prev: 0, next: 2 });
  });

  it('writes the position as "4 of 12"', () => {
    expect(positionText(3, 12)).toBe('4 of 12');
  });
});

describe('status (plan cases-001 D.4: on the current check revision)', () => {
  const REV = `sha256:${'1'.repeat(64)}`;
  const OLD = `sha256:${'2'.repeat(64)}`;
  /** `revision` null: a legacy event, written before revisions existed. */
  const ev = (kind: string, result: string, revision: string | null = REV, cases?: boolean[]): StatusEvent => ({
    kind,
    result,
    ...(revision !== null ? { revision } : {}),
    ...(cases ? { detail: { cases: cases.map((pass) => ({ pass })) } } : {}),
  });
  const check = { revision: REV, scoring: 'check' as const };
  const self = { revision: REV, scoring: 'self' as const };
  const cased = { revision: REV, scoring: 'cases' as const };
  const state = (events: StatusEvent[], item: { revision: string; scoring: 'check' | 'self' | 'cases' }) => stepStatus(events, item).state;
  const run = (passes: number, total = 10) => Array.from({ length: total }, (_, i) => i < passes);

  it('is passed after any current-revision pass, even after a later failed check', () => {
    expect(state([ev('exercise', 'pass'), ev('exercise', 'fail')], check)).toBe('passed');
    expect(state([ev('checkpoint', 'fail'), ev('checkpoint', 'pass'), ev('checkpoint', 'partial')], check)).toBe('passed');
    expect(state([ev('project', 'pass')], check)).toBe('passed');
  });

  it('never counts a partial assert or fixtures run as passed', () => {
    expect(state([ev('exercise', 'partial')], check)).toBe('tried');
  });

  it('is passed for a self-check item whose latest current-revision checklist is done', () => {
    expect(state([ev('self-check', 'partial'), ev('self-check', 'done')], self)).toBe('passed');
    expect(state([ev('self-check', 'done'), ev('self-check', 'partial')], self)).toBe('tried');
  });

  it('is only tried for an automatic item whose also_check list is done but whose check failed', () => {
    expect(state([ev('exercise', 'fail'), ev('self-check', 'done')], check)).toBe('tried');
    expect(state([ev('self-check', 'done')], check)).toBe('tried');
    expect(state([ev('exercise', 'error')], check)).toBe('tried');
  });

  it('is nothing without events', () => {
    expect(state([], check)).toBe('none');
    expect(state([], self)).toBe('none');
    expect(state([], cased)).toBe('none');
  });

  it('shows a legacy (revisionless) pass as "earlier version", beside new single-check events', () => {
    expect(state([ev('exercise', 'pass', null)], check)).toBe('earlier');
    expect(state([ev('exercise', 'pass', OLD)], check)).toBe('earlier');
    expect(state([ev('self-check', 'done', null)], self)).toBe('earlier');
    // A current-revision failure beside an old pass: the old pass is still named.
    expect(state([ev('exercise', 'pass', null), ev('exercise', 'fail')], check)).toBe('earlier');
    // A new single-check pass beside a legacy one: passed.
    expect(state([ev('exercise', 'pass', null), ev('exercise', 'pass')], check)).toBe('passed');
    // A legacy failure only: tried, not earlier.
    expect(state([ev('exercise', 'fail', null)], check)).toBe('tried');
  });

  it('shows a case item’s partial best as its percentage, and 10/10 as passed', () => {
    expect(stepStatus([ev('exercise', 'partial', REV, run(7))], cased)).toEqual({ state: 'percent', pct: 70 });
    expect(stepStatus([ev('exercise', 'partial', REV, run(7)), ev('exercise', 'partial', REV, run(3))], cased)).toEqual({ state: 'percent', pct: 70 });
    expect(stepStatus([ev('exercise', 'pass', REV, run(10))], cased)).toEqual({ state: 'passed', pct: 100 });
    expect(state([ev('exercise', 'fail', REV, run(0))], cased)).toBe('tried');
  });

  it('scores an item with more than ten cases over its own count, as the page data-cases gives it (plan acsl-cases-002)', () => {
    const eleven = { ...cased, cases: caseCount('11') };
    expect(stepStatus([ev('exercise', 'partial', REV, run(10, 11))], eleven)).toEqual({ state: 'percent', pct: 91 });
    expect(stepStatus([ev('exercise', 'pass', REV, run(11, 11))], eleven)).toEqual({ state: 'passed', pct: 100 });
    // A stopped Check of it (10 results, all passed) is never scored.
    expect(stepStatus([ev('exercise', 'partial', REV, run(10, 10))], eleven).state).toBe('tried');
    // Without data-cases (a page built before the plan), ten cases, as before.
    expect(stepStatus([ev('exercise', 'partial', REV, run(7))], { ...cased, cases: caseCount(undefined) })).toEqual({ state: 'percent', pct: 70 });
  });

  it('scores a Try-it contents link over its data-cases count (the lesson contents, plan acsl-cases-002)', () => {
    const link = { revision: REV, scoring: 'cases', cases: '11' };
    expect(tryitLinkScore([], link)).toBeNull();
    expect(tryitLinkScore([ev('exercise', 'partial', REV, run(10, 11))], link)).toBe('best 91%');
    expect(tryitLinkScore([ev('exercise', 'pass', REV, run(11, 11))], link)).toBe('best 100%');
    // A stopped Check (10 of its 11 results): attempted, never scored.
    expect(tryitLinkScore([ev('exercise', 'partial', REV, run(10, 10))], link)).toBe('best 0%');
    // No data-cases (a page built before the plan): ten cases, as before.
    expect(tryitLinkScore([ev('exercise', 'partial', REV, run(7))], { revision: REV, scoring: 'cases' })).toBe('best 70%');
    // Another revision's run is history only: not attempted on the current revision.
    expect(tryitLinkScore([ev('exercise', 'pass', OLD, run(11, 11))], link)).toBeNull();
  });

  it('never scores a stopped Check (fewer than 10 results)', () => {
    expect(state([ev('exercise', 'partial', REV, run(4, 4))], cased)).toBe('tried');
    expect(state([ev('exercise', 'pass', null, [true])], cased)).toBe('earlier');
  });

  it('writes each state as a glyph and its text', () => {
    expect(statusText({ state: 'passed', pct: 100 })).toEqual({ glyph: '✓', text: 'passed' });
    expect(statusText({ state: 'percent', pct: 70 })).toEqual({ glyph: '70%', text: '70% of the test cases passed' });
    expect(statusText({ state: 'earlier', pct: 0 })!.text).toBe('passed an earlier version');
    expect(statusText({ state: 'tried', pct: 0 })).toEqual({ glyph: '•', text: 'tried' });
    expect(statusText({ state: 'none', pct: 0 })).toBeNull();
    expect(statusText('checking')!.text).toBe('checking…');
  });
});

describe('announcements', () => {
  it('names the item and the outcome, and says when it was not saved', () => {
    expect(announcement('Exercise 2', 'pass', true)).toBe('Exercise 2: Passed');
    expect(announcement('Exercise 2', 'fail', true)).toBe('Exercise 2: Not yet');
    expect(announcement('Exercise 2', 'partial', true)).toBe('Exercise 2: Not yet');
    expect(announcement('Exercise 2', 'error', true)).toBe('Exercise 2: Could not check');
    expect(announcement('Exercise 2', 'stopped', true)).toBe('Exercise 2: Stopped');
    expect(announcement('Exercise 2', 'pass', false)).toBe('Exercise 2: Passed, but not saved');
  });
});

describe('groups from before blocks', () => {
  it('starts a group only at a before block with a heading; it lasts until the next', () => {
    const befores = [
      [],
      ['### Milestone 1\n\nNumber algorithms'],
      [],
      ['<!-- pattern: running-total -->'],
      ['### Milestone 2', 'Lists and searching'],
      [],
    ];
    expect(groupLabels(befores, lastHeading)).toEqual([
      { label: null, start: false },
      { label: 'Milestone 1', start: true },
      { label: 'Milestone 1', start: false },
      // A marker comment starts no group: the item stays in the group above.
      { label: 'Milestone 1', start: false },
      { label: 'Milestone 2', start: true },
      { label: 'Milestone 2', start: false },
    ]);
  });

  it('takes the label from the heading only (a heading plus a marker comment, or a paragraph)', () => {
    const quiz = ['### Algorithm Extension\n\n*Extra loop practice — optional enrichment*', '<!-- pattern: running-total -->'];
    const factory = ['### Challenge', 'Try these after the earlier exercises.'];
    expect(groupLabels([quiz, factory], lastHeading)).toEqual([
      { label: 'Algorithm Extension', start: true },
      { label: 'Challenge', start: true },
    ]);
  });

  it('ignores a heading inside a code fence and blocks without Markdown', () => {
    expect(groupLabels([['```\n# not a heading\n```'], [undefined]], lastHeading)).toEqual([
      { label: null, start: false },
      { label: null, start: false },
    ]);
  });

  it('builds the grouped jump list in item order', () => {
    const items = [
      { group: null, groupStart: false },
      { group: 'Milestone 1', groupStart: true },
      { group: 'Milestone 1', groupStart: false },
      { group: 'Milestone 2', groupStart: true },
    ];
    expect(jumpEntries(items)).toEqual([
      { kind: 'item', index: 0 },
      { kind: 'group', label: 'Milestone 1', indexes: [1, 2] },
      { kind: 'group', label: 'Milestone 2', indexes: [3] },
    ]);
  });

  it('does not repeat the Challenge tag under a kicker that says Challenge', () => {
    expect(saysChallenge('Challenge — Exercises 25–28 combine file skills')).toBe(true);
    expect(saysChallenge('Milestone 2')).toBe(false);
    expect(saysChallenge(null)).toBe(false);
  });

  it('gives every practice item of the demo book a group field and a jump entry', () => {
    const book = loadBook(join(import.meta.dirname, 'fixtures', 'bundles', 'demo'));
    const view = practiceView(book, 'unit-01-demo');
    const listed = view.jump.flatMap((e) => (e.kind === 'item' ? [e.index] : e.indexes));
    expect(listed).toEqual(view.items.map((_, i) => i));
    for (const item of view.items) {
      expect(item).toHaveProperty('group');
      expect(item.stretchTag).toBe(item.stretch && !saysChallenge(item.group));
    }
  });
});
