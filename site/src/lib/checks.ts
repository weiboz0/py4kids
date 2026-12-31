/**
 * The practice checks' build-time projections (plan 104 Phase B). Each is a small same-origin
 * JSON file the check island fetches only when it needs it, never bundle JSON:
 *
 * - `/<book>/<entry>/practice/check/<anchor>.json` (every item): what its check needs
 *   (`check-model.ts` `ClientCheck`): a salted hash and the answer format, the shipped asserts
 *   (for the runner only), or the fixture cases' file URLs. Never `answer_md`, never a predict
 *   item's `program`, never a fixture's expected output (only its URL). An item with test cases
 *   (plan cases-001) projects the `cases` kind only (its cases' inputs and hashes, its format,
 *   budget and files); its own single check (asserts, sample hash) is never projected.
 *   Every projection carries the item's check `revision` (`revision.ts`, plan cases-001 D.1), which
 *   the island records on each attempt's progress event.
 * - `/<book>/<entry>/practice/answer/<anchor>.json`: only for an odd unit exercise or an aio Set A
 *   practice item (`answer_visibility: after-attempt`), `answer_md` rendered (`{=latex}` dropped) with its
 *   turtle drawings; fetched only after a genuine attempt, so it is never in the DOM before one.
 * - `/<book>/<entry>/run.json` (every lesson): each runnable block's code, prelude and files.
 * - `/<book>/files/<entry>/...`: the bundle's files (lesson assets, fixture pairs), fetched one
 *   at a time, per check or per run.
 *
 * None of these files is a page, so Pagefind never indexes them.
 */

import type { LoadedBook, LoadedEntry } from './bundle';
import {
  caseBudget,
  DEFAULT_BUDGET_MS,
  orderCases,
  PACKAGES_BUDGET_MS,
  type CasesCheck,
  type ClientAnswer,
  type ClientCheck,
  type ClientFile,
  type ClientFormat,
  type ClientTestCase,
  type LessonRun,
  type RunBlock,
} from './check-model';
import { packageSet, type PackageName } from '../../../runner/src/envelope';
import { lessonBlocks, lessonParts } from './lesson-blocks';
import { itemRevision } from './revision';
import { focusableMath, renderInline, renderMarkdown } from './markdown';
import type { ProgramCheck } from './program-check';
import { turtleSvg } from './turtle';
import type { AnswerFormat, Block, BundlePath, Case, Item } from './types';

// ---------------------------------------------------------------------------------------------
// Anchors and URLs

const slug = (text: string) =>
  text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '') || 'item';

/** Each item's anchor on its practice page (unique per page); also its projections' file name. */
export function itemAnchors(items: Item[]): string[] {
  const used = new Set<string>();
  return items.map((item, i) => {
    let anchor = slug(item.label || `item ${i + 1}`);
    if (used.has(anchor)) anchor = `${anchor}-${i + 1}`;
    used.add(anchor);
    return anchor;
  });
}

export const checkUrl = (book: string, entry: string, anchor: string) => `/${book}/${entry}/practice/check/${anchor}.json`;
export const answerUrl = (book: string, entry: string, anchor: string) => `/${book}/${entry}/practice/answer/${anchor}.json`;
export const runUrl = (book: string, entry: string) => `/${book}/${entry}/run.json`;

/** A bundle file's same-origin URL: `files/<entry>/<path>` is served at `/<book>/files/<entry>/<path>`. */
export const fileUrl = (book: string, path: BundlePath) => `/${book}/${path}`;

/**
 * A bundle file mounted in a run's working directory, at its path inside the entry directory; for
 * code that runs in a folder of the book (`cwd`, aio), at its path from the book's root.
 */
export function clientFile(book: string, path: BundlePath, cwd?: string): ClientFile {
  const parts = path.split('/');
  if (parts[0] !== 'files' || parts.length < 3) throw new Error(`not a bundle file path: ${path}`);
  const root = cwd === undefined ? [] : ['units', parts[1]!];
  return { path: [...root, ...parts.slice(2)].join('/'), url: fileUrl(book, path) };
}

/**
 * Does an item ship its answer (an odd unit exercise, or an aio Set A practice item)? Only these
 * get an answer projection. The schema allows `after-attempt` on no other kind or set.
 */
export const shipsAnswer = (item: Item): boolean =>
  (item.kind === 'unit' || (item.kind === 'practice' && item.set === 'A')) &&
  item.answer_visibility === 'after-attempt' &&
  item.answer_md !== undefined;

// ---------------------------------------------------------------------------------------------
// Asserts

/**
 * Split an asserts check's source into top-level statements, one per runner verdict: a statement
 * starts at column 0 outside any bracket or string; indented or bracketed lines continue it.
 * Blank lines and whole-line comments between statements are dropped.
 */
export function splitAsserts(source: string): string[] {
  const out: string[] = [];
  let current: string[] = [];
  let depth = 0;
  let triple: string | null = null;
  const flush = () => {
    // Blank and comment lines after a statement belong to no statement.
    while (current.length > 0 && /^\s*(#.*)?$/.test(current[current.length - 1]!)) current.pop();
    const text = current.join('\n').trim();
    if (text !== '') out.push(text);
    current = [];
  };
  for (const line of source.replace(/\r\n?/g, '\n').split('\n')) {
    const starts = depth === 0 && triple === null && /^\S/.test(line) && !line.startsWith('#');
    const continuation = current.length > 0 && current[current.length - 1]!.endsWith('\\');
    if (starts && !continuation) flush();
    if (depth === 0 && triple === null && current.length === 0 && (line.trim() === '' || line.trimStart().startsWith('#'))) continue;
    current.push(line);
    // Track brackets and strings to know whether the statement goes on.
    for (let i = 0; i < line.length; i++) {
      const ch = line[i]!;
      if (triple !== null) {
        if (line.startsWith(triple, i)) {
          triple = null;
          i += 2;
        }
        continue;
      }
      if (ch === '#') break;
      if (ch === '"' || ch === "'") {
        if (line.startsWith(ch.repeat(3), i)) {
          triple = ch.repeat(3);
          i += 2;
          continue;
        }
        // A one-line string: skip to its closing quote.
        let j = i + 1;
        while (j < line.length && line[j] !== ch) j += line[j] === '\\' ? 2 : 1;
        i = j;
        continue;
      }
      if ('([{'.includes(ch)) depth++;
      else if (')]}'.includes(ch)) depth = Math.max(0, depth - 1);
    }
  }
  flush();
  return out;
}

// ---------------------------------------------------------------------------------------------
// The check projection

function clientFormat(format: AnswerFormat): ClientFormat {
  const out: ClientFormat = { case: format.case, hint: format.hint };
  // Plan 102's optional fields, when the bundle carries them.
  if (format.whitespace !== undefined) out.whitespace = format.whitespace;
  if (format.aliases !== undefined) out.aliases = { ...format.aliases };
  return out;
}

/** The format a case's stdout is normalised with when the item's check has none (asserts items). */
export const DEFAULT_CASE_FORMAT: ClientFormat = { case: 'sensitive', hint: '' };

/** Does the item carry test cases (plan cases-001)? Then they are its check. */
export const hasCases = (item: Item): boolean => item.cases !== undefined && item.cases.length > 0;

/** One case as the client gets it: only its form's inputs and its hash, givens in declared order. */
function clientCase(c: Case, names: string[]): ClientTestCase {
  const out: ClientTestCase = { n: c.n, hash: c.hash };
  if (c.given !== undefined) {
    const given: Record<string, string> = {};
    const order = [...names.filter((n) => Object.hasOwn(c.given!, n)), ...Object.keys(c.given).filter((n) => !names.includes(n))];
    for (const name of order) given[name] = c.given[name]!;
    out.given = given;
  }
  if (c.setup !== undefined) out.setup = c.setup;
  if (c.expr !== undefined) out.expr = c.expr;
  if (c.stdin !== undefined) out.stdin = [...c.stdin];
  if (c.files !== undefined) out.files = { ...c.files };
  if (c.observe !== undefined) out.observe = c.observe;
  return out;
}

/**
 * A converted item's projection (design 015 D3): exactly `kind`, `key`, `cases`, `format`,
 * `budget_ms` and `files`. The item's own check (its asserts or sample hash) stays in the bundle.
 * A `stdin-cases` item (schema 3.1.0; plan acsl-cases-001) takes its `lines` format from its
 * check (never a silent `collapse`) and its per-case budget from its `cpu_ms` (`caseBudget`).
 */
export function casesProjection(book: string, item: Item): CasesCheck {
  const check = item.check;
  // A `stdin-cases` format is exactly {case, whitespace, hint} (the schema has no aliases on it).
  const format: ClientFormat =
    check.kind === 'stdin-cases'
      ? { case: check.answer_format.case, hint: check.answer_format.hint, whitespace: check.answer_format.whitespace }
      : check.kind === 'expected-output' || check.kind === 'answer' || check.kind === 'predict'
        ? clientFormat(check.answer_format)
        : { ...DEFAULT_CASE_FORMAT };
  return {
    kind: 'cases',
    key: item.key,
    cases: (item.cases ?? []).map((c) => clientCase(c, item.given?.names ?? [])),
    format,
    budget_ms: check.kind === 'stdin-cases' ? caseBudget(check.cpu_ms) : DEFAULT_BUDGET_MS,
    files: item.files.map((f) => clientFile(book, f)),
    revision: itemRevision(item),
  };
}

/**
 * An aio item's program check (plan aio-006): what runs and each case's hash. A value's source is under
 * `value` here, since no projection has a `source`, an `answer_md` or a `program` (the dist test).
 */
export function programProjection(book: string, item: Item): ProgramCheck {
  const program = item.program!;
  const bound = (list: readonly { target: string; source: string }[]) => list.map(({ target, source }) => ({ target, value: source }));
  return {
    kind: 'program-cases',
    key: item.key,
    revision: itemRevision(item),
    given: program.given,
    placeholders: bound(program.placeholders),
    sets: program.sets.map((one) => ({
      set: one.set,
      ...(one.replace !== undefined ? { replace: one.replace.map(({ target, expected, source }) => ({ target, expected, value: source })) } : {}),
      ...(one.arguments !== undefined ? { arguments: bound(one.arguments) } : {}),
      ...(one.setup !== undefined ? { setup: one.setup } : {}),
    })),
    parts: program.parts.map((part) => ({
      index: part.index,
      what: renderInline(part.what),
      observe: part.observe,
      ...(part.rounding !== undefined ? { rounding: part.rounding } : {}),
      ...(part.strict !== undefined ? { strict: part.strict } : {}),
      ...(part.container !== undefined ? { container: part.container } : {}),
      ...(part.raises !== undefined ? { raises: part.raises } : {}),
    })),
    cases: item.cases!.map((c) => ({ n: c.n, set: c.set!, part: c.part!, hash: c.hash })),
    ...(program.forbid !== undefined ? { forbid: program.forbid } : {}),
    ...(program.presence !== undefined ? { presence: program.presence } : {}),
    budget_ms: budgetFor(item.packages),
    files: item.files.map((f) => clientFile(book, f, item.cwd)),
    packages: item.packages ?? [],
    ...(item.cwd !== undefined ? { cwd: item.cwd } : {}),
  };
}

/** An aio item's or block's run fields and budget; none of them for a py4kids one. */
const budgetFor = (packages: PackageName[] | undefined): number => (packages !== undefined && packages.length > 0 ? PACKAGES_BUDGET_MS : DEFAULT_BUDGET_MS);

/** What the item's check island needs (see the module comment). Cases take precedence. */
export function checkProjection(book: string, item: Item): ClientCheck {
  if (item.check.kind === 'program-cases') return programProjection(book, item);
  if (hasCases(item)) return casesProjection(book, item);
  const check = item.check;
  const files = item.files.map((f) => clientFile(book, f, item.cwd));
  const base = { key: item.key, turtle: check.turtle, revision: itemRevision(item) };
  switch (check.kind) {
    case 'fixtures': {
      const skipped = new Set(check.over_budget);
      return {
        ...base,
        kind: 'fixtures',
        match: check.match,
        cases: orderCases(
          check.cases.map((c) => ({
            n: c.n,
            sample: c.sample,
            input: fileUrl(book, c.in_file),
            expected: fileUrl(book, c.out_file),
            skipped: skipped.has(c.n),
          })),
        ),
        budget_ms: caseBudget(check.cpu_ms),
        files,
      };
    }
    case 'asserts':
      return { ...base, kind: 'asserts', asserts: splitAsserts(check.source), budget_ms: DEFAULT_BUDGET_MS, files };
    case 'expected-output':
      return { ...base, kind: 'expected-output', hash: check.hash, format: clientFormat(check.answer_format), budget_ms: DEFAULT_BUDGET_MS, files };
    case 'answer':
    case 'predict':
      return { ...base, kind: check.kind, hash: check.hash, format: clientFormat(check.answer_format) };
    case 'self-check':
      return {
        ...base,
        kind: 'self-check',
        budget_ms: budgetFor(item.packages),
        files,
        ...(item.packages !== undefined && item.cwd !== undefined ? { packages: item.packages, cwd: item.cwd } : {}),
      };
    case 'stdin-cases':
      // The schema requires its cases, so `hasCases` has already taken it.
      return casesProjection(book, item);
  }
}

/** An odd unit item's (or an aio Set A item's) answer, rendered; null for every other item. */
export function answerProjection(item: Item): ClientAnswer | null {
  if (!shipsAnswer(item)) return null;
  const label = item.title ? `${item.label}: ${item.title}` : item.label;
  return {
    key: item.key,
    html: item.kind === 'practice' ? focusableMath(renderMarkdown(item.answer_md!)) : renderMarkdown(item.answer_md!),
    figures: (item.answer_figures ?? [])
      .filter((figure) => figure.segments.length > 0)
      .map((figure) => ({
        caption: figure.caption,
        svg: turtleSvg(figure.segments, `Answer drawing for ${label}: ${figure.caption}`),
      })),
  };
}

// ---------------------------------------------------------------------------------------------
// Lesson runs

/** The block types a reader can run (a starter is scaffolding, not a program). */
export const RUNNABLE = new Set<Block['type']>(['code', 'tryit', 'error-demo', 'hang-demo', 'turtle-figure', 'program']);

/** A block a reader can run: a runnable type with code, and not read-only (`runnable: false`, aio). */
export const isRunnable = (block: Block): boolean =>
  block.runnable !== false && RUNNABLE.has(block.type) && (block.code ?? '').trim() !== '';

/** Replay the block's prelude first when its session is new. */
export const needsPrelude = (block: Block): boolean => (block.needs_prelude || block.probe === 'prelude') && block.prelude.length > 0;

/** The lesson's run data: every runnable block, and every block a prelude names. */
export function lessonRunProjection(book: LoadedBook, entry: LoadedEntry): LessonRun | null {
  if (entry.data.lesson === null) return null;
  const blocks = lessonBlocks(entry.data.lesson);
  const byKey = new Map(blocks.map((b) => [b.key, b]));
  const partOf = new Map(lessonParts(entry.data.lesson).flatMap((part) => part.blocks.map((b) => [b, part] as const)));
  const packages = lessonPackages(entry);
  const out: Record<string, RunBlock> = {};
  const add = (block: Block) => {
    if (out[block.key]) return;
    const { cwd, session } = partOf.get(block)!;
    out[block.key] = {
      code: block.code ?? '',
      prelude: needsPrelude(block) ? block.prelude.filter((k) => byKey.has(k)) : [],
      stdin: block.stdin === true,
      sample_input: block.sample_input ?? '',
      files: block.files.map((f) => clientFile(book.id, f, cwd)),
      ...(block.packages !== undefined && cwd !== undefined && session !== undefined ? { packages: block.packages, cwd, session } : {}),
    };
  };
  for (const block of blocks) {
    if (!isRunnable(block)) continue;
    add(block);
    if (needsPrelude(block)) for (const key of block.prelude) {
      const pre = byKey.get(key);
      if (pre) add(pre);
    }
  }
  return { session: entry.record.id, budget_ms: budgetFor(packages), ...(packages !== undefined ? { packages } : {}), blocks: out };
}

/** Every package a lesson's runnable blocks use; undefined when none says (a py4kids lesson). */
export function lessonPackages(entry: LoadedEntry): PackageName[] | undefined {
  const named = lessonBlocks(entry.data.lesson).filter((b) => isRunnable(b) && b.packages !== undefined);
  return named.length === 0 ? undefined : packageSet(named.flatMap((b) => b.packages!));
}

// ---------------------------------------------------------------------------------------------
// Route lists

export interface ItemRoute {
  book: string;
  entry: string;
  anchor: string;
  item: Item;
}

/** Every item of every book, with its anchor. */
export function itemRoutes(books: LoadedBook[]): ItemRoute[] {
  return books.flatMap((b) =>
    b.entries.flatMap((e) => {
      const anchors = itemAnchors(e.data.items);
      return e.data.items.map((item, i) => ({ book: b.id, entry: e.record.id, anchor: anchors[i]!, item }));
    }),
  );
}

/** Every bundle file a run or check may fetch, by book. */
export function bundleFiles(book: LoadedBook): BundlePath[] {
  const paths = new Set<string>();
  for (const entry of book.entries) {
    for (const path of entry.data.files) paths.add(path);
    const blocks = [...lessonBlocks(entry.data.lesson), ...(entry.data.review?.blocks ?? [])];
    for (const block of blocks) {
      for (const path of block.files) paths.add(path);
      // Export-time output images (aio), shown by the reading and review views.
      for (const path of block.images ?? []) paths.add(path);
    }
    for (const item of entry.data.items) {
      for (const path of item.files) paths.add(path);
      const check = item.check;
      if (check.kind === 'fixtures') for (const c of check.cases) {
        paths.add(c.in_file);
        paths.add(c.out_file);
      }
    }
  }
  return [...paths].sort();
}
