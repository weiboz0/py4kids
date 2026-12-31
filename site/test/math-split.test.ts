/** Where a long inline formula may break, and what the page gets of it (plan aio-014 Phases A and C). */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { renderInline, renderMarkdown, renderMath } from '../src/lib/markdown';
import { estimate, LIMIT, parseMath, splitMath } from '../src/lib/math-split';

const mathOf = (tex: string): string => renderMath(tex, false).replace(/^<span class="katex">|<\/span>$/g, '');
const text = (html: string) => parseMath(`<mrow>${html}</mrow>`)[0]!.text.replaceAll('\u2061', '');
/** The pieces of `tex` as text, whatever its length. */
const pieces = (tex: string, limit = 0) => splitMath(mathOf(tex), limit)?.map(text) ?? null;
/** The pieces at the top level only: each is below the limit then. */
const top = (tex: string) => pieces(tex, Math.max(0, estimate(mathOf(tex)) - 0.1));

describe('the places of a break', () => {
  it.each([
    ['a = b', ['a', '=b']],
    ['a \\le b < c', ['a', '≤b', '<c']],
    ['a \\ne b', ['a', '≠b']],
    ['80 \\to 40 \\to 20', ['80', '→40', '→20']],
    ['a + b - c', ['a', '+b', '−c']],
    ['a \\cdot b \\times c', ['a', '⋅b', '×c']],
    ['a, b, c', ['a,', 'b,', 'c']],
    ['a,\\; b', ['a,\u2005\u200a', 'b']],
    ['A \\mid B', ['A', '∣B']],
    ['n! = 1', ['n!', '=1']],
    ['1 + \\cdots + n', ['1', '+⋯', '+n']],
  ])('%s', (tex, want) => expect(top(tex)).toEqual(want));

  it.each([
    ['= -1', null], // a relation at the start, and a prefix sign
    ['a = -b', ['a', '=−b']],
    ['a \\cdot -b', ['a', '⋅−b']],
    ['a, -b', ['a,', '−b']],
    ['a, = b', ['a,', '=b']],
    ['\\log -x', null],
    ['\\max_D -x', null],
    ['\\sum_i -x', null],
    ['f(-x)', null],
    ['a = b/-c', ['a', '=b/−c']],
    ['a / -b', null],
    ['a,', null],
    ['x +', null],
  ])('a piece is never only an operator, and a prefix sign stays with its term: %s', (tex, want) => expect(top(tex)).toEqual(want));

  it.each([
    ['a = 10,000', ['a', '=10,000']],
    ['a = 1,234,567 + b', ['a', '=1,234,567', '+b']],
    ['a = 1,234.5', ['a', '=1,234.5']],
    ['10, 000', ['10,', '000']],
    ['64, 128, 256', ['64,', '128,', '256']],
    ['1,2,300', ['1,', '2,300']],
    ['3,1000', ['3,', '1000']],
    ['n,500', ['n,', '500']],
    ['a_{1,2} = 64, 128', ['a1,2', '=64,', '128']],
    ['\\text{a, b} = 64, 128', ['a,\u00a0b', '=64,128']], // its commas cannot be told apart: not broken
  ])('not after the comma inside a number, which has no space: %s', (tex, want) => expect(top(tex)).toEqual(want));

  it.each(['\\frac{a + b}{c - d}', '\\sqrt{a + b = c}', 'x^{a + b}', '\\begin{pmatrix} 1 + 2 & 3 \\\\ 4 & 5 = 6 \\end{pmatrix}', '\\left(a + b\\right)'])(
    'never inside a fraction, root, script or matrix: %s',
    (tex) => expect(pieces(tex)).toBeNull(),
  );
});

describe('one level down', () => {
  it('only in a piece that is still long, in parentheses or brackets', () => {
    const tex = '(a + b, c) = 1';
    expect(pieces(tex, 9)).toEqual(['(a+b,c)', '=1']);
    expect(pieces(tex, 5)).toEqual(['(a', '+b,', 'c)', '=1']);
    expect(pieces('[a + b] \\cdot c')).toEqual(['[a', '+b]', '⋅c']);
    expect(pieces('\\big(a + b\\big)^2')).toEqual(['(a', '+b)2']);
    expect(pieces('KL(q\\|p)')).toEqual(['KL(q', '∥p)']);
    expect(pieces('\\bigl(a + b\\bigr) = \\Bigl[c, d\\Bigr]')).toEqual(['(a', '+b)', '=[c,', 'd]']);
  });
  it('not two levels down, and not in braces, bars or angles', () => {
    expect(pieces('f(g(a + b), c)')).toEqual(['f(g(a+b),', 'c)']);
    for (const tex of ['\\{a + b\\}', '|a + b|', '\\lVert a + b \\rVert_2^2', '\\|a + b\\|^2', '\\langle a, b \\rangle']) expect(pieces(tex), tex).toBeNull();
  });
  it('a function keeps its bracket', () => {
    expect(pieces('f(x) = g(x, y)')).toEqual(['f(x)', '=g(x,', 'y)']);
  });
});

describe('fences', () => {
  it.each([
    ['x \\in [0, 1) = I', ['x', '∈[0,1)', '=I']],
    ['\\big(a\\big) = b', ['(a)', '=b']],
    ['(x + y)^2 = z', ['(x+y)2', '=z']],
    ['|x| + |y| = 1', ['∣x∣', '+∣y∣', '=1']],
    ['2|x||y| = 1', ['2∣x∣∣y∣', '=1']],
    ['\\|w\\|_2^2 = 1', ['∥w∥22', '=1']],
    ['\\|a - b\\|^2 = c', ['∥a−b∥2', '=c']],
    ['\\lVert u - v \\rVert = c', ['∥u−v∥', '=c']],
    ['\\lvert a \\rvert \\cdot b', ['∣a∣', '⋅b']],
    ['KL(q\\|p) = 0', ['KL(q∥p)', '=0']],
    ['P(A \\mid B) = p', ['P(A∣B)', '=p']],
    ['p(z=1 | x) = \\sigma', ['p(z=1∣x)', '=σ']],
    ['q(x | -y) = 1', ['q(x∣−y)', '=1']],
    ['\\{x \\mid x > 0\\} = S', ['{x∣x>0}', '=S']],
    ['P(|\\cdot| > c) \\le 1', ['P(∣⋅∣>c)', '≤1']],
    ['|f(|x|)| = 1', ['∣f(∣x∣)∣', '=1']],
  ])('%s', (tex, want) => expect(top(tex)).toEqual(want));

  it.each(['|a + b = c', 'a + b = c|', '\\|a + b = c', 'a = (|b, c)', 'a = (b|) + c', 'a = q| = b', 'a, | b = c', 'a) = b', '(a = b', '[a = b\\}', '|a = b + c| + |d', 'f|_{x=0} = 1', 'a = |b + | c'])('a row that does not balance is not split: %s', (tex) =>
    expect(pieces(tex)).toBeNull(),
  );
});

describe('operators keep their form', () => {
  const split = (tex: string) => splitMath(mathOf(tex), 0)!;
  it('at both ends of a piece, and not at the ends of the formula', () => {
    expect(split('-a = b')).toEqual(['<mo>−</mo><mi>a</mi>', '<mo form="infix">=</mo><mi>b</mi>']);
    expect(split('a, b')[0]).toBe('<mi>a</mi><mo form="infix" separator="true">,</mo>');
  });
  it('a sign after a comma has the spacing of today', () => {
    expect(split('a, -b')[1]).toBe('<mo form="infix">−</mo><mi>b</mi>');
  });
  it('a bar too, but not as the base of a script, and no bracket, which has one form', () => {
    expect(split('a, \\lVert b \\rVert')[1]).toBe('<mo form="infix" stretchy="false">∥</mo><mi>b</mi><mo stretchy="false">∥</mo>');
    expect(split('\\lVert b \\rVert^2 = c')[0]).toBe('<mo stretchy="false">∥</mo><mi>b</mi><msup><mo stretchy="false">∥</mo><mn>2</mn></msup>');
    expect(split('a, (b)')[1]).toBe('<mo stretchy="false">(</mo><mi>b</mi><mo stretchy="false">)</mo>');
  });
});

/** Rows 3, 61, 94, 191 and 244 of the measured table, and three short but wide ones (137, 237, 243). */
const MEASURED: [string, string[] | null][] = [
  ['\\operatorname{Cov}(Az+b)=A\\operatorname{Cov}(z)A^\\top', ['Cov(Az+b)', '=ACov(z)A⊤']],
  ['x_2=(1.062765+0.349326,\\ -0.761222-0.349326)=(1.412091,-1.110548)', ['x2', '=(1.062765', '+0.349326,\u00a0', '−0.761222', '−0.349326)', '=(1.412091,', '−1.110548)']],
  ['\\lVert(A^\\top A+\\lambda I)u-A^\\top y\\rVert_2\\le10^{-10}', ['∥(A⊤A+λI)u−A⊤y∥2', '≤10−10']],
  ['= 0.5^4 \\cdot (-3) = -3/16 = -0.1875', ['=0.54', '⋅(−3)', '=−3/16', '=−0.1875']],
  [
    'U\\Sigma V^{\\mathsf T} = I \\begin{pmatrix} 3 & 0 \\\\ 0 & 2 \\end{pmatrix} \\begin{pmatrix} 1 & 0 \\\\ 0 & -1 \\end{pmatrix} = \\begin{pmatrix} 3 & 0 \\\\ 0 & -2 \\end{pmatrix} = W',
    ['UΣVT', '=I(3002)(100−1)', '=(300−2)', '=W'],
  ],
  ['\\lVert W \\rVert_F^2 = \\sum_i \\lVert w_i \\rVert^2 = \\sum_i G_{ii}', ['∥W∥F2', '=∑i∥wi∥2', '=∑iGii']],
  ['= 1 + 4 + 4 + 16 = 25 = 5^2 + 0^2', ['=1', '+4', '+4', '+16', '=25', '=52', '+02']],
  ['\\sum_i \\lambda_i c_i^2 \\le \\sum_i \\lambda_1 c_i^2 = \\lambda_1 \\sum_i c_i^2 = \\lambda_1', ['∑iλici2', '≤∑iλ1ci2', '=λ1∑ici2', '=λ1']],
];

describe('formulas of the books', () => {
  it.each(MEASURED)('%s', (tex, want) => expect(splitMath(mathOf(tex))?.map(text) ?? null).toEqual(want));

  const root = join(import.meta.dirname, '..', 'content');
  it.skipIf(!existsSync(root))('the pieces of every formula in the bundles, joined, are the old row', () => {
    const seen = new Set<string>();
    for (const book of readdirSync(root)) {
      for (const file of readdirSync(join(root, book, 'entries'))) {
        for (const m of readFileSync(join(root, book, 'entries', file), 'utf-8').matchAll(/\$([^$"\n]{12,}?)\$/g)) seen.add(JSON.parse(`"${m[1]}"`) as string);
      }
    }
    let split = 0;
    for (const tex of seen) {
      const math = mathOf(tex);
      if (!math.startsWith('<math')) continue;
      const found = splitMath(math);
      if (found === null) continue;
      split++;
      const row = parseMath(math)[0]!.children[0]!.children[0]!;
      expect(`<mrow>${found.join('').replaceAll(' form="infix"', '')}</mrow>`, tex).toBe(row.html);
    }
    expect(split).toBeGreaterThan(200);
  });
});

describe('what the page gets', () => {
  const LONG = MEASURED[6]![0];
  const whole = mathOf(LONG);
  const count = (html: string, what: string) => html.split(what).length - 1;

  it('two layers: the whole formula, byte for byte, and the pieces, hidden from screen readers and from the search', () => {
    const html = renderMarkdown(`So $${LONG}$ holds`);
    expect(html).toContain(`<span class="katex"><span class="visually-hidden math-whole">${whole}</span><span aria-hidden="true" data-pagefind-ignore><math><mo>`);
    expect(count(html, '<wbr>')).toBe(6);
    expect(count(html, '<annotation')).toBe(1);
    expect(count(html, 'xmlns=')).toBe(1);
    expect(html).not.toMatch(/\sstyle=|tabindex|math-tail/);
    expect(html).toContain('</math></span></span> holds</p>');
  });

  it('the last piece keeps its punctuation, which a screen reader still reads', () => {
    for (const tail of ['.', ',', ').', ';', '…']) {
      const html = renderMarkdown(`(So $${LONG}$${tail} Next`);
      expect(html, tail).toMatch(/<wbr><\/span><span class="math-tail"><span aria-hidden="true" data-pagefind-ignore><math>/);
      expect(html, tail).toContain(`</math></span>${tail}</span></span> Next</p>`);
    }
    expect(renderMarkdown(`$${LONG}$ (a)`)).toContain('</span> (a)</p>');
    expect(renderMarkdown(`**$${LONG}$**.`)).toContain('</strong>.</p>');
  });

  it('in lists, headings and checklist lines too', () => {
    for (const html of [renderMarkdown(`- $${LONG}$`), renderMarkdown(`## $${LONG}$`), renderInline(`$${LONG}$`)]) expect(html).toContain('math-whole');
  });

  it('a table cell, a short formula and a display formula stay as they are', () => {
    const table = renderMarkdown(`| a |\n|---|\n| $${LONG}$. |\n\n$${LONG}$`);
    expect(table).toContain(`<td><span class="katex">${whole}</span>.</td>`);
    expect(count(table, 'math-whole')).toBe(1); // the one after the table
    expect(renderMarkdown('Let $a + b = c$.')).toBe(`<p>Let ${renderMath('a + b = c', false)}.</p>\n`);
    expect(renderMarkdown(`$$${LONG}$$`)).toBe(`<p>${renderMath(LONG, true)}</p>\n`);
    expect(estimate(mathOf('a + b = c'))).toBeLessThan(LIMIT);
  });

  it('the same formula in a table and in a paragraph, in either order', () => {
    const cell = `| a |\n|---|\n| $${LONG}$ |`;
    expect(renderMarkdown(`$${LONG}$\n\n${cell}`)).toContain(`<td><span class="katex">${whole}</span></td>`);
  });

  it('a formula that KaTeX cannot read is still shown as code', () => {
    expect(renderMarkdown('$\\nosuch{a} = b + c + d + e + f + g + h$')).toContain('<code class="math-error">');
  });
});
