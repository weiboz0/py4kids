/**
 * An item's check revision (design 015 D5 "Revisions"; plan cases-001 Phase D.1), computed at
 * build time for every item, single-check items and unconverted units included:
 *
 *     revision = "sha256:" + sha256("py4kids/check-rev/1\n" + canonical JSON of the check data)
 *
 * The check data is the item's **own** check data in the bundle, never its client projection (so
 * a reshaped projection or a schema step cannot change it):
 * - `kind`: the check kind, or `cases` for an item with test cases (they are its check);
 * - `hash` (expected-output, answer, predict) or `asserts` (the asserts' source);
 * - `cases`: an item's test cases exactly as the bundle has them (their inputs, `observe` and
 *   hashes), or a fixtures check's cases (`n`, `in_file`, `out_file`, `sample`), with its `match`;
 * - `program`, `also_check` and `completion`, of an aio item with program cases (schema 3.5.0; plan
 *   aio-006; design 019 D12): everything its cases run, compare and forbid, its presence checks and its
 *   checklist, which it needs to be passed. Only what is shown stays out: the editor's starter, the
 *   bans in words and a part's own words;
 * - `files`: the item's files;
 * - `answer_format`: the check's format, its authored fields exactly as written (no default is
 *   filled in, so a format that omits `whitespace` keeps its revision when the default changes);
 *   a `stdin-cases` check's `lines` format (schema 3.1.0; plan acsl-cases-001) enters too, as the
 *   expected-output, answer and predict formats do.
 *
 * The canonical JSON has sorted keys and no insignificant whitespace. Absent or empty top-level
 * fields (`undefined`, `null`, `""`, `[]`, `{}`) are omitted, so a field a schema step adds but
 * an item does not use leaves the revision unchanged; values inside a field are kept exactly.
 *
 * Build-time only (it uses `node:crypto`); the islands read the result from the page
 * (`data-revision`), the check projection (`revision`) and `/<book>/mastery.json`.
 */

import { createHash } from 'node:crypto';
import type { Item } from './types';

export const REVISION_PREFIX = 'py4kids/check-rev/1\n';

/** JSON with every object's keys sorted and no insignificant whitespace. */
export function canonicalJson(value: unknown): string {
  if (value === null || typeof value !== 'object') {
    const text = JSON.stringify(value);
    if (text === undefined) throw new Error(`not JSON: ${String(value)}`);
    return text;
  }
  if (Array.isArray(value)) return `[${value.map(canonicalJson).join(',')}]`;
  const record = value as Record<string, unknown>;
  const keys = Object.keys(record)
    .filter((k) => record[k] !== undefined)
    .sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(record[k])}`).join(',')}}`;
}

const isEmpty = (v: unknown): boolean =>
  v === undefined ||
  v === null ||
  v === '' ||
  (Array.isArray(v) && v.length === 0) ||
  (typeof v === 'object' && v !== null && !Array.isArray(v) && Object.keys(v).length === 0);

/** The item's own check data (see the module comment), with empty top-level fields omitted. */
export function checkData(item: Item): Record<string, unknown> {
  // Narrow by kind, never with `in`: the schema-key test records every probe.
  const check = item.check;
  const data: Record<string, unknown> = { files: item.files };
  const typed =
    check.kind === 'expected-output' || check.kind === 'answer' || check.kind === 'predict' || check.kind === 'stdin-cases' ? check : null;
  if (typed) data.answer_format = typed.answer_format;
  if (item.cases !== undefined && item.cases.length > 0) {
    data.kind = 'cases';
    data.cases = item.cases;
    if (item.program !== undefined) {
      const { editor: _editor, bans: _bans, parts, ...program } = item.program;
      data.program = { ...program, parts: parts.map(({ what: _what, ...part }) => part) };
      data.also_check = item.also_check;
      data.completion = item.completion;
    }
  } else {
    data.kind = check.kind;
    if (typed && typed.kind !== 'stdin-cases') data.hash = typed.hash;
    if (check.kind === 'asserts') data.asserts = check.source;
    if (check.kind === 'fixtures') {
      data.cases = check.cases.map((c) => ({ n: c.n, in_file: c.in_file, out_file: c.out_file, sample: c.sample }));
      data.match = check.match;
    }
  }
  for (const key of Object.keys(data)) if (isEmpty(data[key])) delete data[key];
  return data;
}

/** The item's check revision: `sha256:` + 64 hex digits. */
export function itemRevision(item: Item): string {
  const digest = createHash('sha256').update(REVISION_PREFIX + canonicalJson(checkData(item)), 'utf8').digest('hex');
  return `sha256:${digest}`;
}
