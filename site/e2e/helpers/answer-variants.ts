/**
 * The pilot short answers the variant tests use (plan sav-001 Part 5), and their answers, worked out
 * from each statement: the bundle and the site hold only salted hashes.
 */
import { allItems, type Found } from './content';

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

const BASES: Record<string, number> = { '₂': 2, '₈': 8, '₁₆': 16 };
const decimal = (numeral: string): number => {
  const [, digits, base] = /^([0-9A-F]+)(₂|₈|₁₆)$/.exec(numeral)!;
  return Number.parseInt(digits!, BASES[base!]!);
};
const NUMERAL = /[0-9A-F]+(?:₂|₈|₁₆)/g;

/** By item: the values a version shows, and its answer. */
const SOLVERS: Record<string, { values: RegExp; answer: (values: string[]) => string }> = {
  'e-012': {
    values: /LCIRC-\d+ [01]+/g,
    answer: ([expression]) => {
      const [, by, bits] = /^LCIRC-(\d+) ([01]+)$/.exec(expression!)!;
      const at = Number(by) % bits!.length;
      return bits!.slice(at) + bits!.slice(0, at);
    },
  },
  'e-040': { values: NUMERAL, answer: ([n]) => String(decimal(n!)) },
  'e-052': { values: NUMERAL, answer: (all) => String(Math.max(...all.map(decimal))) },
  'e-054': { values: /#[0-9A-F]{6}/g, answer: ([colour]) => String(Number.parseInt(colour!.slice(3, 5), 16)) },
  u01t01: { values: NUMERAL, answer: ([n]) => String(decimal(n!)) },
};
const solver = (f: Found) => SOLVERS[f.item.key.split('/').at(-1)!]!;

/** The values version `n` shows, in order, each once. */
export const valuesIn = (f: Found, n: number): string[] => [...new Set(statementOf(f, n).match(solver(f).values) ?? [])];

/** Version `n`'s answer. */
export const answerTo = (f: Found, n: number): string => solver(f).answer(valuesIn(f, n));
