/**
 * Where a long inline formula may break (plan aio-014). Browsers do not break a MathML formula across lines, so
 * one that is wider than its line makes the page wider than a phone. `splitMath` cuts KaTeX's MathML into pieces
 * at the places where printed mathematics breaks: before a relation, before a binary operator, after a comma;
 * and, inside a piece that is still long, at the same places one level down in parentheses or brackets.
 *
 * KaTeX writes fences as flat siblings, `<mo>(</mo>…<mo>)</mo>`, and a bar does not say whether it opens or
 * closes. So the row is balanced first, and a row that does not balance is not split.
 */

/** An element of KaTeX's MathML, with its own markup. */
export interface MathNode {
  tag: string;
  html: string;
  /** Its text, with entities decoded. */
  text: string;
  children: MathNode[];
  attrs: string;
}

const ENTITIES: Record<string, string> = { '&lt;': '<', '&gt;': '>', '&amp;': '&', '&quot;': '"', '&#x27;': "'" };
const decode = (text: string) => text.replace(/&(?:lt|gt|amp|quot|#x27);/g, (e) => ENTITIES[e]!);

/** The elements of `html`, which holds KaTeX's well-formed MathML and nothing else. */
export function parseMath(html: string): MathNode[] {
  const top: MathNode[] = [];
  const open: { node: MathNode; start: number }[] = [];
  const tag = /<(\/?)([a-z]+)((?:"[^"]*"|[^>"])*?)(\/?)>|([^<]+)/g;
  for (const m of html.matchAll(tag)) {
    const parent = open.at(-1)?.node;
    if (m[5] !== undefined) {
      if (parent) parent.text += decode(m[5]);
    } else if (m[1]) {
      const { node, start } = open.pop()!;
      node.html = html.slice(start, m.index + m[0].length);
      const above = open.at(-1)?.node;
      if (above) above.text += node.text;
    } else {
      const node: MathNode = { tag: m[2]!, html: m[0], text: '', children: [], attrs: m[3]! };
      (parent?.children ?? top).push(node);
      if (!m[4]) open.push({ node, start: m.index });
    }
  }
  return top;
}

const RELATIONS = new Set('=≠≈≡≅≃∼≜≤≥<>≪≫⩽⩾≺≻⪯⪰∈∉∋⊂⊃⊆⊇∝→←↔⇒⇐⇔⟶⟵⟹⟸⟺↦⟼⊥∥≔');
const BINARY = new Set('+−⋅×');
/** Operators that end a term, as a letter or a number does. */
const TERMS = new Set(['…', '⋯', '!', '′']);
const PAIRS: Record<string, string> = { '(': ')]', '[': '])', '{': '}', '⟨': '⟩', '⌊': '⌋', '⌈': '⌉' };
const CLOSERS = new Set(')]}⟩⌋⌉');
const BARS = new Set('∣∥|‖');
/** Fences that a piece may be broken in. */
const ROUND = new Set('([');

const SCRIPTS = new Set(['msup', 'msub', 'msubsup']);
const base = (node: MathNode): MathNode => (SCRIPTS.has(node.tag) ? base(node.children[0]!) : node);
const isSpace = (node: MathNode) => node.tag === 'mspace' || (node.tag === 'mtext' && node.text.trim() === '');
/** `\mid`: the one bar that KaTeX writes as a relation. */
const isMid = (node: MathNode) => node.tag === 'mo' && node.text === '∣' && node.attrs === '';
/** `a/b`: KaTeX writes the slash as a letter. A sign after it is a prefix sign. */
const isSlash = (node: MathNode) => node.tag === 'mi' && node.text === '/';
const isBar = (node: MathNode) => BARS.has(node.text) && (node.tag === 'mi' || node.tag === 'mo') && !isMid(node);

type Role = 'open' | 'close' | 'other';
/** For each element: what it does as a fence, and the fences around it, outermost first. */
interface Place {
  role: Role;
  around: readonly string[];
}

/** Does a term end with this element, so that a sign after it is a binary one? */
function endsTerm(node: MathNode | undefined, role: Role | undefined): boolean {
  if (!node || role === 'open') return false;
  if (role === 'close') return true;
  const b = base(node);
  if (b.tag === 'mo') return TERMS.has(b.text);
  if (b.tag === 'mrow') return b.children.at(-1)?.text !== '\u2061'; // `\max_D`
  return !isBar(b) && !isSlash(b); // a bar that separates
}

/** Can a term start with this element? A sign may stand before one. */
function startsTerm(node: MathNode | undefined): boolean {
  if (!node) return false;
  const b = base(node);
  return b.tag !== 'mo' || !(b.text === ',' || CLOSERS.has(b.text) || RELATIONS.has(b.text) || isMid(b));
}

/**
 * The fences of a row, or null when they do not balance. A bar alone among its neighbours separates, if it
 * stands between two terms (`KL(q‖p)`); an even number of them opens and closes in turn (`‖w‖`), and anything
 * else is not understood.
 */
function places(row: readonly MathNode[]): Place[] | null {
  const group: number[] = []; // the round, square, … group that each element stands in
  const stack: { id: number; closers: string }[] = [];
  let groups = 0;
  for (const node of row) {
    const b = base(node);
    if (b.tag === 'mo' && CLOSERS.has(b.text)) {
      if (!stack.pop()?.closers.includes(b.text)) return null;
    }
    group.push(stack.at(-1)?.id ?? 0);
    if (b.tag === 'mo' && b.text in PAIRS) {
      if (b !== node) return null; // an opening fence with a script
      stack.push({ id: ++groups, closers: PAIRS[b.text]! });
    }
  }
  if (stack.length > 0) return null;

  const bars = new Map<string, number>();
  const barKey = (i: number) => `${group[i]}${base(row[i]!).text}`;
  row.forEach((node, i) => {
    if (isBar(base(node))) bars.set(barKey(i), (bars.get(barKey(i)) ?? 0) + 1);
  });

  const found: Place[] = [];
  const around: string[] = [];
  let before = -1; // the last element that is no space
  for (const [i, node] of row.entries()) {
    const b = base(node);
    let role: Role = 'other';
    if (b.tag === 'mo' && b.text in PAIRS) role = 'open';
    else if (b.tag === 'mo' && CLOSERS.has(b.text)) role = 'close';
    else if (isBar(b)) {
      if (bars.get(barKey(i)) === 1) {
        if (b !== node) return null; // `f|_{x=0}`
        const next = row.slice(i + 1).find((n) => !isSpace(n));
        if (!endsTerm(row[before], found[before]?.role) || !startsTerm(next)) return null; // `|a + b`
      } else if (around.at(-1) === b.text) role = 'close';
      else role = 'open';
      if (role === 'open' && b !== node) return null;
      const placeholder = row[before]?.text === '⋅' && found[before - 1]?.role === 'open'; // `|⋅|`
      if (role === 'close' && !placeholder && !endsTerm(row[before], found[before]?.role)) return null;
    }
    if (role === 'close') {
      const opened = around.pop();
      if (opened === undefined || BARS.has(opened) !== isBar(b)) return null;
    }
    found.push({ role, around: [...around] });
    // `\left(` grows with its row, so a cut inside would change its height; `\bigl(` has a size of its own.
    if (role === 'open') around.push(b.attrs.includes('fence="true"') && !b.attrs.includes('maxsize=') ? 'left' : b.text);
    if (!isSpace(node)) before = i;
  }
  return around.length === 0 ? found : null;
}

const isComma = (node: MathNode) => node.tag === 'mo' && node.text === ',';

/**
 * The commas inside a number, as in `10,000`. MathML does not keep the space that tells `1, 500` from `1,500`,
 * so the TeX is asked. Where its commas cannot be matched, every comma that could be one counts as one.
 */
function numberCommas(row: readonly MathNode[], tex: string): Set<MathNode> {
  const commas = (nodes: readonly MathNode[]): MathNode[] => nodes.flatMap((node) => (isComma(node) ? [node] : commas(node.children)));
  const all = commas(row);
  const spaced = [...tex.replaceAll('{,}', '').matchAll(/(?<!\\),(\s?)/g)].map((m) => m[1] !== '');
  const inNumber = (node: MathNode, i: number) => /\d$/.test(row[i - 1]?.text ?? '') && /^\d{3}(?!\d)/.test(row[i + 1]?.text ?? '') && isComma(node);
  return new Set(row.filter((node, i) => inNumber(node, i) && !(all.length === spaced.length && spaced[all.indexOf(node)])));
}

/** The indices of `row` that a line may start with, by level: 0 outside all fences, 1 inside one parenthesis. */
function breaks(row: readonly MathNode[], at: readonly Place[], tex: string): Map<number, 0 | 1> {
  const numbers = numberCommas(row, tex);
  const found = new Map<number, 0 | 1>();
  const solid = (from: number, step: 1 | -1) => {
    let i = from;
    while (row[i] && isSpace(row[i]!)) i += step;
    return i;
  };
  row.forEach((node, i) => {
    const { around, role } = at[i]!;
    if (role !== 'other' || around.length > 1 || (around.length === 1 && !ROUND.has(around[0]!))) return;
    const level = around.length as 0 | 1;
    const next = solid(i + 1, 1);
    if (!row[next] || at[next]!.role === 'close') return; // nothing follows
    if (isComma(node)) {
      if (!numbers.has(node)) found.set(next, level); // a space after the comma stays with it
    } else if ((node.tag === 'mo' && (RELATIONS.has(node.text) || BINARY.has(node.text))) || isMid(node) || isBar(node)) {
      // A bar that is no fence separates, as in `KL(q‖p)`: a relation too.
      const last = solid(i - 1, -1);
      if (endsTerm(row[last], at[last]?.role)) found.set(i, level);
    }
  });
  return found;
}

/** The width of a symbol in digits, its spacing included: fitted to the 312 formulas measured for plan aio-014. */
function symbolWidth({ tag, text }: MathNode): number {
  if (text === '\u2061') return 0;
  if (/^[∑∏]$/.test(text)) return 3;
  if (/^[⋯…]$/.test(text)) return 2.5;
  if (tag === 'mo' && (RELATIONS.has(text) || text === '∣')) return 3;
  if (tag === 'mo' && BINARY.has(text)) return 2.3;
  return [...text].length + 0.5 * (text.match(/[A-Z]/g)?.length ?? 0);
}

/** An estimate of an element's width, in digits: enough to tell long formulas from short ones. */
function width(node: MathNode): number {
  if (node.children.length === 0 && node.tag !== 'mspace') return symbolWidth(node);
  const parts = node.children.map(width);
  const sum = parts.reduce((a, b) => a + b, 0);
  switch (node.tag) {
    case 'mspace':
      return 0.5;
    case 'mfrac':
      return Math.max(...parts);
    case 'msqrt':
      return sum + 1;
    case 'msub':
    case 'msup':
    case 'msubsup':
      return parts[0]! + 0.7 * Math.max(...parts.slice(1));
    case 'munder':
    case 'mover':
    case 'munderover':
      return Math.max(parts[0]!, ...parts.slice(1).map((w) => 0.7 * w));
    case 'mtr':
      return sum + parts.length - 1;
    case 'mtable':
      return Math.max(0, ...parts);
    default:
      return sum;
  }
}
const rowWidth = (row: readonly MathNode[]) => row.reduce((total, node) => total + width(node), 0);

/** Formulas and pieces up to this estimate stay whole. Chosen by `e2e/phone-width.spec.ts` (plan aio-014). */
export const LIMIT = 24;

/**
 * An operator's form (prefix, infix, postfix) follows from its place in its row, and its spacing from its form.
 * One that the cut moves to an end of a piece keeps the form it had in the middle. A bracket has one form only.
 * The base of a script (`‖w‖²`) is left alone: WebKit would add space that the whole formula does not have there.
 * Firefox does have it, so there such a piece is 9 px narrower for each bar.
 */
function infix(node: MathNode): string {
  if (node.tag !== 'mo' || node.text in PAIRS || CLOSERS.has(node.text)) return node.html;
  return node.html.replace('<mo', '<mo form="infix"');
}

/**
 * The pieces of an inline formula, each the MathML of a row; null when it stays whole. `math` is the
 * `<math>…</math>` of KaTeX's output.
 */
export function splitMath(math: string, limit = LIMIT): string[] | null {
  const [row, annotation] = parseMath(math)[0]?.children[0]?.children ?? [];
  if (row?.tag !== 'mrow') return null;
  const nodes = row.children;
  if (rowWidth(nodes) <= limit) return null;
  const at = places(nodes);
  if (at === null) return null;
  const all = breaks(nodes, at, annotation?.text ?? '');
  const starts = (level: 0 | 1, from: number, to: number) =>
    [...all].filter(([i, l]) => l === level && i > from && i < to).map(([i]) => i).sort((a, b) => a - b);

  const cuts: number[] = [0];
  const outer = [0, ...starts(0, 0, nodes.length), nodes.length];
  outer.slice(0, -1).forEach((from, n) => {
    const to = outer[n + 1]!;
    if (from > 0) cuts.push(from);
    if (rowWidth(nodes.slice(from, to)) > limit) cuts.push(...starts(1, from, to));
  });
  if (cuts.length === 1) return null;
  return cuts.map((from, n) => {
    const to = cuts[n + 1] ?? nodes.length;
    return nodes
      .slice(from, to)
      .map((node, i) => ((i === 0 && from > 0) || (from + i === to - 1 && to < nodes.length) ? infix(node) : node.html))
      .join('');
  });
}

/** For the calibration of `LIMIT`: the estimate that `splitMath` compares with it. */
export function estimate(math: string): number {
  return rowWidth(parseMath(math)[0]?.children[0]?.children[0]?.children ?? []);
}
