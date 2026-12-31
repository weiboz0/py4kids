/**
 * The short answers the variant tests use (plans sav-001 Part 5, sav-002 to sav-009 Part 3), and their
 * answers, worked out from each statement: the bundle and the site hold only salted hashes.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { allItems, CONTENT, type Found } from './content';
import { SITE } from './env';

const found = allItems({ tryits: true }).filter((f) => f.book === 'acsl' && f.item.variants !== undefined);

/** A registered ACSL item by its key after the book. */
export function variantItem(key: string): Found {
  const f = found.find((x) => x.item.key === `acsl/${key}`);
  if (!f) throw new Error(`no ACSL item with variants: ${key}`);
  return f;
}

/** The number of versions, the authored one included. */
export const versions = (f: Found): number => f.item.variants!.length + 1;

/** Version `n`'s statement source; 1 is the authored one. */
const statementOf = (f: Found, n: number): string => (n === 1 ? f.item.statement_md : f.item.variants!.find((v) => v.n === n)!.statement_md);

/**
 * Every variant's visible text by `<item key>#v<n>`, as the export computed it in Python
 * (`tools/variants/markdown.py`, site/variant-text/): the site's renderer has no part in it.
 */
let exported: Map<string, string> | undefined;
export function exportedText(f: Found, n: number): string {
  if (exported === undefined) {
    const json = <T>(path: string) => JSON.parse(readFileSync(path, 'utf-8')) as T;
    const texts = json<{ content_hash: string; rows: { key: string; n: number; text: string }[] }>(join(SITE, 'variant-text', 'acsl.json'));
    const { release } = json<{ release: { content_hash: string } }>(join(CONTENT, 'acsl', 'book.json'));
    if (texts.content_hash !== release.content_hash) throw new Error('site/variant-text/acsl.json is stale: export acsl again');
    exported = new Map(texts.rows.map((row) => [`${row.key}#v${row.n}`, row.text]));
  }
  const text = exported.get(`${f.item.key}#v${n}`);
  if (text === undefined) throw new Error(`no exported text for ${f.item.key} variant ${n}`);
  return text;
}

const BASES: Record<string, number> = { '₂': 2, '₈': 8, '₁₆': 16 };
const decimal = (numeral: string): number => {
  const [, digits, base] = /^([0-9A-F]+)(₂|₈|₁₆)$/.exec(numeral)!;
  return Number.parseInt(digits!, BASES[base!]!);
};
const NUMERAL = /[0-9A-F]+(?:₂|₈|₁₆)/g;

/** A stack's commands, carried out in order: the last popped value. */
function lastPopped(commands: string[]): string {
  const stack: number[] = [];
  const names: Record<string, number> = {};
  const value = (term: string) => (/^\d+$/.test(term) ? Number(term) : names[term]!);
  let last = Number.NaN;
  for (const command of commands) {
    const push = /^PUSH\((\w+)(?: ([-+*]) (\w+))?\)$/.exec(command);
    if (push === null) {
      last = names[/^([A-Z]) = POP\(\)$/.exec(command)![1]!] = stack.pop()!;
      continue;
    }
    const [a, b] = [value(push[1]!), push[3] === undefined ? 0 : value(push[3])];
    stack.push(push[2] === '*' ? a * b : push[2] === '-' ? a - b : a + b);
  }
  if (!Number.isInteger(last)) throw new Error(`no value from ${commands.join('; ')}`);
  return String(last);
}

/** Can every edge be travelled once? All edges connected, and at most two corners of odd degree. */
function traversable(edges: string[]): string {
  const reached = new Set(edges[0]);
  for (let size = 0; size !== reached.size; ) {
    size = reached.size;
    for (const edge of edges) if (reached.has(edge[0]!) || reached.has(edge[1]!)) reached.add(edge[0]!).add(edge[1]!);
  }
  const odd = [...reached].filter((v) => edges.join('').split(v).length % 2 === 0);
  return edges.every((e) => reached.has(e[0]!)) && odd.length <= 2 ? 'YES' : 'NO';
}

/** The number of paths of length 3 from `C` back to `C`, from the matrix's rows `A 0 1 0 1`. */
function closedWalks(rows: string[]): string {
  const m = rows.map((row) => row.split(' ').slice(1).map(Number));
  let count = 0;
  for (const i of m.keys()) for (const j of m.keys()) count += m[2]![i]! * m[i]![j]! * m[j]![2]!;
  return String(count);
}

/** The value, 0 or 1, of a Boolean expression in the book's notation. */
function valueOf(expression: string, letters: Record<string, number>): number {
  // JavaScript's own operators bind in the book's order; `x ⊙ y` is `x ^ -1 ^ y`.
  const signs: Record<string, string> = { '*': '&', '⊕': '^', '⊙': '^ -1 ^', '+': '|' };
  if (!/^[A-D ()~*+⊕⊙]+$/.test(expression)) throw new Error(`not a Boolean expression: ${expression}`);
  const source = expression.replace(/[*⊕⊙+]/g, (sign) => signs[sign]!).replace(/[A-D]/g, (letter) => String(letters[letter]!));
  return (new Function(`return ${source};`)() as number) & 1;
}

/** In how many of the 16 rows of `A`, `B`, `C` and `D` is it 1? */
function trueRows(value: (letters: Record<string, number>) => number): string {
  let count = 0;
  for (let row = 0; row < 16; row++) count += value({ A: row >> 3, B: (row >> 2) & 1, C: (row >> 1) & 1, D: row & 1 });
  return String(count);
}

const GATES: Record<string, (a: number, b: number) => number> = {
  AND: (a, b) => a & b,
  NAND: (a, b) => 1 - (a & b),
  OR: (a, b) => a | b,
  NOR: (a, b) => 1 - (a | b),
  XOR: (a, b) => a ^ b,
  XNOR: (a, b) => 1 - (a ^ b),
};

/** The output of a circuit of two-input gates, line by line. */
function output(gates: string[], letters: Record<string, number>): number {
  const signals = { ...letters };
  for (const line of gates) {
    const [, name, gate, a, b] = /^(\w+) = ([A-Z]+)\((\w+), (\w+)\)$/.exec(line)!;
    signals[name!] = GATES[gate!]!(signals[a!]!, signals[b!]!);
  }
  return signals.out!;
}

/** How many strings of the length named last does a machine accept? Its rows come first: `→ q0 (final) q0 q1`. */
function acceptedStrings(shown: string[]): string {
  const rows = shown.slice(0, -1).map((row) => ({ state: /q\d/.exec(row)![0], start: row.startsWith('→'), final: row.includes('(final)'), moves: row.split(' ').slice(-2) }));
  // The number of strings that lead to each state, one symbol longer at every step.
  let ways = new Map(rows.map((row) => [row.state, row.start ? 1 : 0]));
  for (let left = Number(/\d+/.exec(shown.at(-1)!)![0]); left > 0; left--) {
    const next = new Map(rows.map((row) => [row.state, 0]));
    for (const { state, moves } of rows) for (const to of moves) next.set(to, next.get(to)! + ways.get(state)!);
    ways = next;
  }
  return String(rows.reduce((sum, row) => sum + (row.final ? ways.get(row.state)! : 0), 0));
}

/** The number at the end in the location named first, after an assembly program without input, division or `PRINT`. */
function finalNumber([location, ...lines]: string[]): string {
  const rows = lines.map((line) => /^(?:([A-Z]+) )??(DC|LOAD|STORE|ADD|SUB|MULT|BE|BG|BL|BU|END)(?: (\S+))?$/.exec(line)!.slice(1));
  const places: Record<string, number> = {};
  for (const [label, opcode, operand] of rows) if (opcode === 'DC') places[label!] = Number(operand);
  const value = (operand: string) => (operand.startsWith('=') ? Number(operand.slice(1)) : places[operand]!);
  let acc = 0;
  for (let at = 0, steps = 0; steps < 2000; steps++) {
    const [, opcode, operand] = rows[at++]!;
    if (opcode === 'END') return String(places[location!]);
    if (opcode === 'LOAD') acc = value(operand!);
    else if (opcode === 'ADD') acc += value(operand!);
    else if (opcode === 'SUB') acc -= value(operand!);
    else if (opcode === 'MULT') acc *= value(operand!);
    else if (opcode === 'STORE') places[operand!] = acc;
    else if (opcode === 'BU' || (opcode === 'BE' && acc === 0) || (opcode === 'BG' && acc > 0) || (opcode === 'BL' && acc < 0)) at = rows.findIndex(([label]) => label === operand);
  }
  throw new Error('the program does not end');
}

/** The asked value of a function `f(x)` defined by cases: its rows, then the call, such as `f(10)`. */
function valueByCases(shown: string[]): string {
  const script = (text: string) => {
    if (!/^[\dfx ()+*<>!=-]+$/.test(text.replace(/\b(?:mod|and)\b/g, ''))) throw new Error(`not a value or a condition: ${text}`);
    return text.replace(/\bmod\b/g, '%').replace(/\band\b/g, '&&').replace(/(?<![<>!])=/g, '===').replace(/!=/g, '!==');
  };
  const rows = shown.slice(0, -1).map((row) => {
    const [, value, condition] = /\{ (.*) if (.*)$/.exec(row)!;
    return { value: new Function('f', 'x', `return ${script(value!)};`), fits: new Function('x', `return ${script(condition!)};`) };
  });
  const f = (x: number): number => {
    const fitting = rows.filter((row) => row.fits(x) as boolean);
    if (fitting.length !== 1) throw new Error(`${fitting.length} rows fit ${x}`);
    return fitting[0]!.value(f, x) as number;
  };
  return String(f(Number(/^f\((-?\d+)\)$/.exec(shown.at(-1)!)![1])));
}

type Lisp = number | string | Lisp[];

/** The whole-number value of the last line of a LISP program that uses `SETQ`, `ADD` and the shortcuts of `CAR` and `CDR`. */
function lispValue(lines: string[]): string {
  const read = (tokens: string[]): Lisp => {
    const token = tokens.shift()!;
    if (token === "'") return ["'", read(tokens)];
    if (token !== '(') return /^-?\d+$/.test(token) ? Number(token) : token;
    const list: Lisp[] = [];
    while (tokens[0] !== ')') list.push(read(tokens));
    tokens.shift();
    return list;
  };
  const variables: Record<string, Lisp> = {};
  const value = (tree: Lisp): Lisp => {
    if (typeof tree === 'number') return tree;
    if (typeof tree === 'string') return variables[tree]!;
    const [name, first, ...rest] = tree as [string, Lisp, ...Lisp[]];
    if (name === "'") return first;
    if (name === 'SETQ') return (variables[first as string] = value(rest[0]!));
    if (name === 'ADD') return [first, ...rest].reduce<number>((sum, part) => sum + (value(part) as number), 0);
    const steps = /^C([AD]+)R$/.exec(name)![1]!;
    return [...steps].reduceRight<Lisp>((list, step) => (step === 'A' ? (list as Lisp[])[0]! : (list as Lisp[]).slice(1)), value(first));
  };
  const last = lines.map((line) => value(read(line.match(/[()']|[^\s()']+/g)!))).at(-1);
  if (!Number.isInteger(last)) throw new Error(`no whole number from ${lines.join(' ')}`);
  return String(last);
}

/** The largest of n, 2n, ... 8n modulo 11, and the first multiple that gives it, from the input `n = 7`. */
function bestRemainder(input: string): string {
  const n = Number(/^n = (\d+)$/.exec(input)![1]);
  const remainders = [1, 2, 3, 4, 5, 6, 7, 8].map((k) => (n * k) % 11);
  const best = Math.max(...remainders);
  return `${best} ${remainders.indexOf(best) + 1}`;
}

/** One pass of swaps of neighbours over a line such as `A = [6, 2, 8]`: items 0, 2 and 5, and the number of swaps. */
function onePass(line: string): string {
  const a = line.match(/\d+/g)!.map(Number);
  let swaps = 0;
  for (let i = 0; i + 1 < a.length; i++) {
    if (a[i]! <= a[i + 1]!) continue;
    [a[i], a[i + 1]] = [a[i + 1]!, a[i]!];
    swaps++;
  }
  return `${a[0]} ${a[2]} ${a[5]} ${swaps}`;
}

/** *Nested Decisions*: `z` for the inputs `x = -4` and `y = -9`. */
function nestedDecisions(inputs: string[]): string {
  const [x, y] = ['x', 'y'].map((name, i) => Number(new RegExp(`^${name} = (-?\\d+)$`).exec(inputs[i]!)![1])) as [number, number];
  if (x > y) return String(x % 2 === 0 ? x * 2 - y : x + y * 2);
  return String(y % 3 === 0 || x < 0 ? y - x : x * y);
}

/** *Front or Back*: the letters at odd positions from the last to the first, then those at even ones in order. */
function frontOrBack(word: string): string {
  const letters = [...word];
  return [...letters.filter((_, at) => at % 2 === 1).reverse(), ...letters.filter((_, at) => at % 2 === 0)].join('');
}

/** *Trace the Sentinel Loop*: how many numbers stand before the 0, and the sum of those larger than their place, counted from 0. */
function sentinelLoop(input: string): string {
  const all = input.split(' ').map(Number);
  const read = all.slice(0, all.indexOf(0));
  return `${read.length} ${read.filter((value, at) => value > at).reduce((sum, value) => sum + value, 0)}`;
}

/** A fence's line with its columns closed up (`exportedText` keeps them). */
const closedUp = (line: string) => line.replace(/\s+/g, ' ').trim();

/** A table's row as the page shows it: its cells with a space between. */
const cells = (row: string) => row.replace(/[|*\s]+/g, ' ').trim();

interface Solver {
  /** The values in a version's source. */
  values: RegExp;
  /** A value as the page shows it, where that differs from its source. */
  shown?: (value: string) => string;
  /** The answer, from every value as shown, in order. */
  answer: (values: string[]) => string;
}

/** By unit and item id (ids repeat across units): the values a version shows, and its answer. */
const SOLVERS: Record<string, Solver> = {
  'unit-05-bit-string-flicking/e-012': {
    values: /LCIRC-\d+ [01]+/g,
    answer: ([expression]) => {
      const [, by, bits] = /^LCIRC-(\d+) ([01]+)$/.exec(expression!)!;
      const at = Number(by) % bits!.length;
      return bits!.slice(at) + bits!.slice(0, at);
    },
  },
  'unit-01-computer-number-systems/e-040': { values: NUMERAL, answer: ([n]) => String(decimal(n!)) },
  'unit-01-computer-number-systems/e-052': { values: NUMERAL, answer: (all) => String(Math.max(...all.map(decimal))) },
  'unit-01-computer-number-systems/e-054': { values: /#[0-9A-F]{6}/g, answer: ([colour]) => String(Number.parseInt(colour!.slice(3, 5), 16)) },
  'unit-01-computer-number-systems/u01t01': { values: NUMERAL, answer: ([n]) => String(decimal(n!)) },
  // The lines of the command fence.
  'unit-09-data-structures/e-018': { values: /^(?:PUSH\(.*\)|[A-Z] = POP\(\))$/gm, answer: lastPopped },
  // The rows of the matrix.
  'unit-12-graph-theory/e-026': {
    values: /^\| \*\*[A-D]\*\* \|.*$/gm,
    shown: cells,
    answer: closedWalks,
  },
  // The edges.
  'unit-12-graph-theory/e-008': { values: /\b[A-E]{2}\b/g, answer: traversable },
  // The expression.
  'unit-08-boolean-algebra/e-042': {
    values: /(?<=make `)[^`]+(?=` TRUE)/g,
    answer: ([expression]) => trueRows((letters) => valueOf(expression!, letters)),
  },
  // The rows of the machine's table, and the length.
  'unit-11-fsas-regular-expressions/c9c144dc': {
    values: /^\| (?:→ )?q\d.*$|exactly \d+/gm,
    shown: cells,
    answer: acceptedStrings,
  },
  // The lines of the netlist.
  'unit-13-digital-electronics/e-026': {
    values: /^(?:INPUTS .*|\w+ = [A-Z]+\(.*\))$/gm,
    answer: ([, ...gates]) => trueRows((letters) => output(gates, letters)),
  },
  // The location, and the program's lines.
  'unit-15-assembly-language/987a91ab': {
    values: /(?<=location `)[A-Z]+(?=`)|^(?:[A-Z]+ +| {6})(?:DC|LOAD|STORE|ADD|SUB|MULT|BL|END)\b.*$/gm,
    shown: closedUp,
    answer: finalNumber,
  },
  // The rows of the definition, and the asked call.
  'unit-02-recursive-functions/0ff04372': {
    values: /^.*\{ .* if .*$|(?<=^Find `)[^`]+(?=`)/gm,
    shown: closedUp,
    answer: valueByCases,
  },
  // The lines of the program.
  'unit-07-lisp/1c562367': { values: /^\(.*\)$/gm, answer: lispValue },
  // The input span.
  'unit-06-wdtpd-looping/5435da91': { values: /(?<=^\*\*Input\.\*\* `)[^`]+(?=`)/gm, answer: ([input]) => bestRemainder(input!) },
  // The line of the Input block: its digits backwards, and how many are odd.
  'unit-06-wdtpd-looping/9b7f57ab': {
    values: /^\d+$/gm,
    answer: ([number]) => `${[...number!].reverse().join('')} ${number!.replace(/[02468]/g, '').length}`,
  },
  // The line that fills the array.
  'unit-10-wdtpd-arrays/b59b6dc0': { values: /^A = \[.*\]$/gm, answer: ([line]) => onePass(line!) },
  // The two input spans.
  'unit-03-wdtpd-branching/0c40ee09': { values: /(?<=`)[xy] = -?\d+(?=`)/g, answer: nestedDecisions },
  // The word of the Input block.
  'unit-14-wdtpd-strings/8724e18e': { values: /^[A-Z]+$/gm, answer: ([word]) => frontOrBack(word!) },
  // The lines of the Input block, as one value: a single digit also stands in the program.
  'unit-00-acsl-foundations/cb202366': { values: /(?<=^```text\n)[\d\n]+(?=\n```$)/gm, shown: closedUp, answer: ([input]) => sentinelLoop(input!) },
};

function solver(f: Found): Solver {
  const parts = f.item.key.split('/');
  const found = SOLVERS[`${parts[1]}/${parts.at(-1)}`];
  if (!found) throw new Error(`no solver for ${f.item.key}`);
  return found;
}

/** Every value version `n` shows, in order, repeats included. */
export function allValues(f: Found, n: number): string[] {
  const { values, shown = (v: string) => v } = solver(f);
  return (statementOf(f, n).match(values) ?? []).map(shown);
}

/** The values version `n` shows, in order, each once. */
export const valuesIn = (f: Found, n: number): string[] => [...new Set(allValues(f, n))];

/** The answer to the values a page shows. */
export const answerFrom = (f: Found, shown: string[]): string => solver(f).answer(shown);

/** A wrong answer of the right one's kind: the other choice, a word with a letter more, or the next number (after a last one of several). */
export function wrongFor(right: string): string {
  if (right === 'YES' || right === 'NO') return right === 'YES' ? 'NO' : 'YES';
  if (/^[A-Z]+$/.test(right)) return `${right}A`;
  if (!/^-?\d+(?: -?\d+)*$/.test(right)) throw new Error(`no wrong answer for ${right}`);
  return right.replace(/-?\d+$/, (last) => String(Number(last) + 1));
}

/** Version `n`'s answer. */
export const answerTo = (f: Found, n: number): string => answerFrom(f, allValues(f, n));
