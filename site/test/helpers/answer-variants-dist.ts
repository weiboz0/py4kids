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

// The last two are the code highlighter's.
const ENTITIES: Record<string, string> = { '&lt;': '<', '&gt;': '>', '&quot;': '"', '&amp;': '&', '&#x3C;': '<', '&#x26;': '&' };
const decode = (text: string) => text.replace(/&(?:lt|gt|quot|amp|#x3C|#x26);/g, (m) => ENTITIES[m]!);

const BLOCK = /^<\/?(?:p|ul|ol|li)>$/;
const INLINE = /^<\/?(?:code|strong|em)>$/;
// The renderer's table: its wrapper, and cells with a column's alignment and a header's scope.
const TABLE = /^<(?:div class="table-wrap"|\/div|\/?(?:table|thead|tbody|tr))>$/;
const CELL = /^<(?:td(?: class="align-(?:left|center|right)")?|th(?: class="align-(?:left|center|right)")? scope="col")>$/;
// A highlighted fence: a line is a span. In a `text` fence it holds one token, its whole text. A
// language's line holds several, which only a LISP statement (`isLisp`) and a line of Python (`isPython`)
// may: the page does not name the language.
const FENCE = /^<pre class="shiki [^"]*" tabindex="0">$/;
const LINE = '<span class="line">';
const TOKEN = /^<span(?: class="sh-[\w-]+")?>$/;
const FENCE_PART = /^<\/?code>$/;

/** One statement of ACSL LISP: its words, numbers, signs and quotes, in brackets that close at the end. */
function isLisp(line: string): boolean {
  if (!/^\((?:[A-Z]+|-?\d+|[-+*/]|[ ()'])*\)$/.test(line)) return false;
  let depth = 0;
  return [...line].every((char, at) => {
    depth += char === '(' ? 1 : char === ')' ? -1 : 0;
    return depth > 0 || at === line.length - 1;
  }) && depth === 0;
}

/**
 * A line of the Python that ACSL's programs use: small names, one capital letter for a list or a
 * text, whole numbers, texts in double quotes and signs, with one space at most between two of them,
 * and two names, numbers or texts side by side only at a keyword. A list may go on in the next line, so
 * its brackets are not matched.
 */
function isPython(line: string): boolean {
  const text = /(?<![\w"])"(?:[A-Za-z@+]+(?: [A-Za-z@+]+)*)?"(?![\w"])/g;
  const bare = line.replace(text, '0');
  if (!/^ *(?:(?:(?:[a-z][a-z0-9]*|[A-Z]|\d+)(?!\w)|<=|>=|==|!=|\/\/|[-+*%=<>()[\],.:]) ?)+(?<! )$/.test(bare)) return false;
  return !/\b(?!(?:and|def|elif|for|if|import|in|not|or|return|while) )\w+ (?!(?:and|in|or) )\w/.test(bare);
}

/**
 * What a reader sees of a rendered statement, in the export's convention (`tools/variants/markdown.py`):
 * a soft line break is a space, a hard one or a new block a line break. A table's cells are
 * separated by a space (an empty cell too) and its rows by a line break; a fence keeps its line
 * breaks. Any other tag throws, so an unsupported construct is never read past.
 */
export function visibleText(html: string): string {
  let out = '';
  /** Between two blocks, where the renderer writes line breaks of its own. */
  let block = false;
  let place: 'prose' | 'table' | 'cell' | 'fence' = 'prose';
  /** Cells read in this row, or tokens in this line of a fence. */
  let column = 0;
  /** In a fence: 1 in a line, 2 in a token of it; and the line's text so far. */
  let depth = 0;
  let line = '';
  const newBlock = () => {
    if (out !== '') out += '\n';
    block = false;
  };
  for (const part of html.split(/(<[^>]*>)/)) {
    if (part === '') continue;
    if (place === 'fence') {
      if (part === '</pre>') [place, block] = ['prose', true];
      else if (!part.startsWith('<')) {
        // Between two lines there is only white space: a line break, or the comparison finds what else.
        if (depth !== 2 && !(depth === 0 && part.trim() === '')) throw new Error(`visibleText: ${part} outside a token`);
        out += decode(part);
        line += decode(part);
      } else if (part === LINE && depth === 0) [depth, column, line] = [1, 0, ''];
      else if (TOKEN.test(part) && depth === 1) {
        depth = 2;
        column++;
      } else if (part === '</span>' && depth > 0) {
        depth--;
        if (depth === 0 && column > 1 && !isLisp(line) && !isPython(line)) throw new Error(`visibleText: several tokens in ${line}`);
      } else if (!FENCE_PART.test(part)) throw new Error(`visibleText: ${part} in a fence`);
    } else if (place === 'table') {
      if (part === '<tr>') column = 0;
      else if (CELL.test(part)) {
        if (column === 0) newBlock();
        else out += ' ';
        column++;
        place = 'cell';
      } else if (part === '</div>') [place, block] = ['prose', true];
      else if (!TABLE.test(part) && part.trim() !== '') throw new Error(`visibleText: ${part} in a table`);
    } else if (place === 'cell' && /^<\/t[dh]>$/.test(part)) {
      place = 'table';
    } else if (place === 'prose' && FENCE.test(part)) {
      newBlock();
      place = 'fence';
    } else if (place === 'prose' && part === '<div class="table-wrap">') {
      place = 'table';
    } else if (place === 'prose' && BLOCK.test(part)) {
      block = true;
    } else if (/^<br\b/.test(part)) {
      out = `${out}\n`;
    } else if (INLINE.test(part)) {
      continue;
    } else if (part.startsWith('<')) {
      throw new Error(`visibleText: ${part}`);
    } else {
      if (block && part.trim() === '') continue;
      if (block) newBlock();
      const text = decode(part);
      out += (out.endsWith('\n') ? text.replace(/^\n/, '') : text).replaceAll('\n', ' ');
    }
  }
  return out;
}

/**
 * Every way the delivered variants' visible texts differ from the ones the export computed
 * (`wanted`, by `<item key>#v<n>`), character for character: line breaks count.
 */
export function visibleTextFindings(built: Delivered, wanted: Map<string, string>): string[] {
  const out: string[] = [];
  const shown = new Map<string, string>();
  for (const page of built.pages) {
    const file = JSON.parse(built.files.get(page.href)!) as Expected['file'];
    for (const row of file.variants) shown.set(`${page.key}#v${row.n}`, visibleText(row.statement_html));
  }
  for (const key of shown.keys()) if (!wanted.has(key)) out.push(`${key}: not in the export's texts`);
  for (const [key, text] of wanted) {
    const got = shown.get(key);
    if (got !== text) out.push(`${key}: shows ${JSON.stringify(got)}, not ${JSON.stringify(text)}`);
  }
  return out;
}

/**
 * The inner HTML of the first element that starts with the tag `open` in `html`, up to its own end
 * tag: elements of the same name inside it (a table's wrapper in a statement) are counted.
 */
export function innerHtml(html: string, open: string): string {
  const start = html.indexOf(open);
  if (start < 0) throw new Error(`innerHtml: no ${open}`);
  const from = start + open.length;
  const name = /^<([a-z][a-z0-9]*)/.exec(open)![1]!;
  let depth = 1;
  for (const tag of html.slice(from).matchAll(new RegExp(`<(/?)${name}(?=[\\s>])[^>]*>`, 'g'))) {
    depth += tag[1] === '/' ? -1 : 1;
    if (depth === 0) return html.slice(from, from + tag.index);
  }
  throw new Error(`innerHtml: ${open} is not closed`);
}
