/**
 * The built site's short-answer variants against the bundle (plan sav-001 Part 5; design 018 D4,
 * "the delivered file is audited"). The expected files are rebuilt here from the bundle alone,
 * with no code of `answer-variants.ts`, so a serializer that swapped two hashes or dropped an alias
 * disagrees with them. Everything is plain data, so a test can hand in a mutated copy.
 */
import { createHash } from 'node:crypto';
import { itemAnchors } from '../../src/lib/checks';
import { renderMarkdown } from '../../src/lib/markdown';
import type { Item } from '../../src/lib/types';

/** One bundle item and where its page is. */
export interface BundleItem {
  book: string;
  entry: string;
  anchor: string;
  item: Item;
}

/** Every item of the given entries, with its route anchor. */
export function bundleItems(entries: { book: string; entry: string; items: Item[] }[]): BundleItem[] {
  return entries.flatMap(({ book, entry, items }) => {
    const anchors = itemAnchors(items);
    return items.map((item, i) => ({ book, entry, anchor: anchors[i]!, item }));
  });
}

export interface Delivered {
  /** URL path -> text, of every file under a `practice/variants/` folder. */
  files: Map<string, string>;
  /** Every practice section with a variants attribute: its item key, href and version. */
  pages: { key: string; href: string; version: string }[];
  /** The variants files the offline manifests list. */
  manifest: string[];
}

/** Sorted-key JSON (the delivered values are strings, numbers, arrays and objects). */
function sorted(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(sorted).join(',')}]`;
  if (value !== null && typeof value === 'object') {
    const pairs = Object.entries(value).filter(([, v]) => v !== undefined);
    return `{${pairs.sort(([a], [b]) => (a < b ? -1 : 1)).map(([k, v]) => `${JSON.stringify(k)}:${sorted(v)}`).join(',')}}`;
  }
  return JSON.stringify(value);
}

interface Expected {
  key: string;
  href: string;
  file: { version: string; answer_format: Record<string, unknown>; variants: { n: number; statement_html: string; hash: string }[] };
}

/** The files the bundle's items should have, one per item with `variants`. */
export function expectedFiles(items: BundleItem[]): Expected[] {
  return items.flatMap(({ book, entry, anchor, item }) => {
    if (item.variants === undefined) return [];
    if (item.check.kind !== 'answer') throw new Error(`${item.key}: variants on a ${item.check.kind} item`);
    const { hint: _hint, ...answer_format } = item.check.answer_format;
    const variants = item.variants.map(({ n, statement_md, hash }) => ({ n, statement_html: renderMarkdown(statement_md), hash }));
    const version = createHash('sha256').update(sorted({ answer_format, variants })).digest('hex');
    return [{ key: item.key, href: `/${book}/${entry}/practice/variants/${anchor}.${version.slice(0, 8)}.json`, file: { version, answer_format, variants } }];
  });
}

/** Every way the delivered variants differ from the bundle's; empty when they agree. */
export function variantsFindings(items: BundleItem[], built: Delivered): string[] {
  const out: string[] = [];
  const expected = expectedFiles(items);
  const same = (what: string, got: string[], want: string[]) => {
    for (const x of got) if (!want.includes(x)) out.push(`${what}: unexpected ${x}`);
    for (const x of want) if (!got.includes(x)) out.push(`${what}: missing ${x}`);
    if (new Set(got).size !== got.length) out.push(`${what}: a repeat`);
  };
  const hrefs = expected.map((e) => e.href);
  same('files', [...built.files.keys()], hrefs);
  same('offline manifest', built.manifest, hrefs);
  same('pages', built.pages.map((p) => `${p.key} ${p.href} ${p.version}`), expected.map((e) => `${e.key} ${e.href} ${e.file.version}`));
  for (const e of expected) {
    const text = built.files.get(e.href);
    if (text === undefined) continue;
    const got = JSON.parse(text) as Expected['file'];
    // Key order is free; a missing, extra or changed key or row is not.
    if (sorted(got) !== sorted(e.file)) out.push(`${e.href}: not the bundle's rows, format and version`);
  }
  return out;
}

const BLOCK = /^<\/?(?:p|ul|ol|li)\b/;
const ENTITIES: Record<string, string> = { '&lt;': '<', '&gt;': '>', '&quot;': '"', '&amp;': '&' };

/**
 * What a reader sees of a rendered statement, in the export's convention (`tools/variants/markdown.py`):
 * a soft line break is a space, a hard one or a new block a line break. Any tag the pilot's
 * statements do not use throws, so an unsupported construct is never read past.
 */
export function visibleText(html: string): string {
  let out = '';
  let block = false;
  for (const part of html.split(/(<[^>]*>)/)) {
    if (BLOCK.test(part)) {
      block = true;
    } else if (/^<br\b/.test(part)) {
      out = `${out}\n`;
    } else if (/^<\/?(?:code|strong|em)>$/.test(part)) {
      continue;
    } else if (part.startsWith('<')) {
      throw new Error(`visibleText: ${part}`);
    } else {
      // Between blocks the renderer writes line breaks of its own.
      if (part === '' || (block && part.trim() === '')) continue;
      const text = part.replace(/&(?:lt|gt|quot|amp);/g, (m) => ENTITIES[m]!);
      out += (block && out !== '' ? '\n' : '') + (out.endsWith('\n') ? text.replace(/^\n/, '') : text).replaceAll('\n', ' ');
      block = false;
    }
  }
  return out;
}
