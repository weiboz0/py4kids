/**
 * Short-answer variants (plan sav-001 Part 5, "vitest"; design 018 D4, D6): the file builder
 * `src/lib/answer-variants.ts`, the view model's `answerVariants`, the salted hash, and what
 * `dist/` delivers.
 *
 * - the salted hash agrees with Python's `answer_hash` on pinned vectors;
 * - the envelope's and rows' exact keys; its version follows the rendering and the format;
 * - `answerVariants` is null on a checkpoint and without variants, and `variants` change no
 *   revision, check projection or mastery map;
 * - variant 1 rendered by the variants' own path is the page's statement;
 * - the feedback store starts again when either half of its revision changes;
 * - on the built `dist` (after `astro build`): every variant's visible text is the one the export
 *   computed (`site/variant-text/`), line breaks included, and the delivered rows, format, version, pages and offline
 *   manifests are the bundle's, each comparison shown to fail on a mutated copy.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderStatement, variantsFile, variantsRoutes, variantsUrl, version8 } from '../src/lib/answer-variants';
import { bundleValidator, loadBooks, repoRoot } from '../src/lib/bundle';
import { checkProjection } from '../src/lib/checks';
import { practiceView, tryitPanels } from '../src/lib/entry';
import { masteryProjection } from '../src/lib/mastery';
import { answerHash, type NormaliseOptions } from '../src/lib/normalise';
import { itemRevision } from '../src/lib/revision';
import type { AnswerFormat, EntryKind, Item } from '../src/lib/types';
import { answerVariantsRevision, recordVariantPass, variantKey, variantPasses, type VariantStorage } from '../src/lib/variants';
import { bundleItems, innerHtml, variantsFindings, visibleText, visibleTextFindings, type BundleItem, type Delivered } from './helpers/answer-variants-dist';
import { fakeBook, item } from './helpers/fake-book';

const BOOK = 'vb';
const UNIT = 'unit-01-start';
const KEY = `${BOOK}/${UNIT}/exercises/e-1`;
const hex = (c: string) => `sha256:${c.repeat(64)}`;

/** A synthetic short answer with three variants. */
function shortAnswer(change: Partial<Item> = {}, format: AnswerFormat = { case: 'sensitive', hint: 'a number' }): Item {
  return {
    ...item(KEY, []),
    statement_md: 'What is `10`₂?\nWrite it in **base 10**.\n',
    check: { kind: 'answer', hash: hex('a'), answer_format: format, turtle: false, confirmed: true },
    variants: ['b', 'c', 'd'].map((c, i) => ({ n: i + 2, statement_md: `What is \`1${i}1\`₂?\nWrite it in **base 10**.\n`, hash: hex(c) })),
    ...change,
  } as Item;
}

const bookOf = (one: Item, kind: EntryKind = 'unit', id = UNIT) => fakeBook(BOOK, [], [{ id, kind, items: [one] }]);

afterEach(() => {
  vi.doUnmock('../src/lib/markdown');
  vi.resetModules();
});

// ---------------------------------------------------------------------------------------------
// The salted hash

describe('the salted hash agrees with tools/export/normalise.py answer_hash', () => {
  // Computed by Python: `answer_hash(variant key, typed, **format)`.
  const VECTORS: { key: string; n: number; typed: string; format: NormaliseOptions; hash: string }[] = [
    { key: 'acsl/u/exercises/e-012', n: 2, typed: '1100101', format: { case: 'sensitive' }, hash: 'sha256:9c919bfd5df6512ba4faccff7cbfb757958082c9c9a2ca256ca0207f432fc7f4' },
    { key: 'acsl/u/exercises/e-012', n: 10, typed: '  1100101 \n', format: { case: 'sensitive' }, hash: 'sha256:31192665a1e9afa6ed40ac649ba7da0dd48b71a97944960b7fa71fd6d5ad7128' },
    { key: 'acsl/u/exercises/e-046', n: 3, typed: '5E', format: { case: 'insensitive' }, hash: 'sha256:345043884df9f20854d9052db848d0de68480a40359b84a6b25fdd25f927b94c' },
    { key: 'acsl/u/exercises/e-018', n: 4, typed: '0011, 1011', format: { case: 'sensitive' }, hash: 'sha256:d58c56697d809c4749009bfe88ed001e00a0de3a59a4ef21c0b6fd6c1d7ab6d9' },
    { key: 'acsl/u/exercises/e-024', n: 5, typed: 'A B ^', format: { case: 'sensitive', aliases: { '^': '↑' } }, hash: 'sha256:add0d6a5ccb3789b3443166b24c662f2d512583382c6c04dd4bb284fb923fb38' },
    { key: 'acsl/u/exercises/e-026', n: 6, typed: '  a\tb ', format: { case: 'sensitive', whitespace: 'exact' }, hash: 'sha256:9699de8e95f42818e876cf1c7cda3b371cdd7e93ff697390b1ca162b5e85e3de' },
  ];
  it.each(VECTORS)('$key variant $n', async ({ key, n, typed, format, hash }) => {
    expect(await answerHash(variantKey(key, n), typed, format)).toBe(hash);
    // The salt is the variant's: the same answer to the item, or to another variant, hashes otherwise.
    expect(await answerHash(key, typed, format)).not.toBe(hash);
    expect(await answerHash(variantKey(key, n + 1), typed, format)).not.toBe(hash);
  });
});

// ---------------------------------------------------------------------------------------------
// The file

describe('variantsFile (D4)', () => {
  it('has exactly the envelope and row keys, ordered by n, with the hint left out', () => {
    const file = variantsFile(shortAnswer({}, { case: 'insensitive', hint: 'SECRET-HINT', whitespace: 'exact', aliases: { '^': '↑' } }))!;
    expect(Object.keys(file).sort()).toEqual(['answer_format', 'variants', 'version']);
    expect(file.answer_format).toEqual({ case: 'insensitive', whitespace: 'exact', aliases: { '^': '↑' } });
    for (const row of file.variants) expect(Object.keys(row).sort()).toEqual(['hash', 'n', 'statement_html']);
    expect(file.variants.map((r) => r.n)).toEqual([2, 3, 4]);
    expect(file.variants[0]).toEqual({ n: 2, statement_html: '<p>What is <code>101</code>₂?\nWrite it in <strong>base 10</strong>.</p>\n', hash: hex('b') });
    expect(JSON.stringify(file)).not.toContain('SECRET-HINT');
    expect(file.version).toMatch(/^[0-9a-f]{64}$/);
    // Optional format keys absent from the bundle stay absent.
    expect(variantsFile(shortAnswer())!.answer_format).toEqual({ case: 'sensitive' });
  });

  it('orders the rows by n whatever the bundle\'s order', () => {
    const one = shortAnswer();
    const file = variantsFile({ ...one, variants: [...one.variants!].reverse() })!;
    expect(file).toEqual(variantsFile(one));
  });

  it('is null without variants, on another check kind, and on a checkpoint or project item', () => {
    expect(variantsFile(shortAnswer({ variants: undefined }))).toBeNull();
    expect(variantsFile({ ...shortAnswer(), check: item(KEY, []).check })).toBeNull();
    for (const kind of ['checkpoint', 'project'] as const) expect(variantsFile(shortAnswer({ kind }))).toBeNull();
    expect(variantsFile(shortAnswer({ kind: 'try-it' }))).not.toBeNull();
  });

  it('changes its version, and so its name, for a format-only change', () => {
    const base = variantsFile(shortAnswer())!;
    for (const format of [
      { case: 'insensitive', hint: 'a number' },
      { case: 'sensitive', hint: 'a number', whitespace: 'exact' },
      { case: 'sensitive', hint: 'a number', aliases: { '^': '↑' } },
    ] as AnswerFormat[]) {
      const other = variantsFile(shortAnswer({}, format))!;
      expect(other.variants).toEqual(base.variants);
      expect(other.version).not.toBe(base.version);
      expect(variantsUrl(BOOK, UNIT, 'e', other.version)).not.toBe(variantsUrl(BOOK, UNIT, 'e', base.version));
    }
    // The hint is not what the browser grades with.
    expect(variantsFile(shortAnswer({}, { case: 'sensitive', hint: 'another hint' }))!.version).toBe(base.version);
  });

  it('changes its version for a renderer-only change', async () => {
    const base = variantsFile(shortAnswer())!;
    vi.resetModules();
    vi.doMock('../src/lib/markdown', async (original) => {
      const real = await original<typeof import('../src/lib/markdown')>();
      return { ...real, renderMarkdown: (text: string) => real.renderMarkdown(text).replaceAll('<code>', '<code class="new">') };
    });
    const changed = (await import('../src/lib/answer-variants')).variantsFile(shortAnswer())!;
    expect(changed.variants.map((r) => r.hash)).toEqual(base.variants.map((r) => r.hash));
    expect(changed.answer_format).toEqual(base.answer_format);
    expect(changed.version).not.toBe(base.version);
  });
});

// ---------------------------------------------------------------------------------------------
// The view model

describe('answerVariants on the page (D5)', () => {
  it('names the item\'s own file, version and count, on an exercise', () => {
    const one = shortAnswer();
    const b = bookOf(one);
    const view = practiceView(b, UNIT).items[0]!;
    const file = variantsFile(one)!;
    expect(view.answerVariants).toEqual({ href: `/${BOOK}/${UNIT}/practice/variants/${view.anchor}.${version8(file.version)}.json`, version: file.version, total: 4 });
    expect(variantsRoutes([b]).map((r) => variantsUrl(r.book, r.entry, r.anchor, r.file.version))).toEqual([view.answerVariants!.href]);
    // Design 017's case controls stay off a typed item.
    expect(view.variants).toBe(false);
  });

  it('is null without variants and on a checkpoint question', () => {
    expect(practiceView(bookOf(shortAnswer({ variants: undefined })), UNIT).items[0]!.answerVariants).toBeNull();
    const checkpoint = bookOf(shortAnswer({ kind: 'checkpoint' }), 'checkpoint', 'checkpoint-01');
    expect(practiceView(checkpoint, 'checkpoint-01').items[0]!.answerVariants).toBeNull();
    expect(variantsRoutes([checkpoint])).toEqual([]);
  });

  it('changes nothing else: the revision, the check projection, the mastery map and the rest of the view', () => {
    const one = shortAnswer();
    const bare = shortAnswer({ variants: undefined });
    expect(itemRevision(one)).toBe(itemRevision(bare));
    expect(checkProjection(BOOK, one)).toEqual(checkProjection(BOOK, bare));
    expect(JSON.stringify(checkProjection(BOOK, one))).not.toContain('variant');
    expect(masteryProjection(bookOf(one))).toEqual(masteryProjection(bookOf(bare)));
    const view = practiceView(bookOf(one), UNIT).items[0]!;
    expect({ ...view, answerVariants: null }).toEqual(practiceView(bookOf(bare), UNIT).items[0]);
  });

  it('renders variant 1 by the variants\' own path exactly as the page shows it', () => {
    const one = shortAnswer();
    const asVariant = variantsFile({ ...one, variants: [{ n: 2, statement_md: one.statement_md, hash: hex('b') }] })!;
    expect(asVariant.variants[0]!.statement_html).toBe(practiceView(bookOf(one), UNIT).items[0]!.statement);
  });

  it('validates against the schema only as exact rows on an answer item of a unit or a Try-it', () => {
    const { entry } = bundleValidator();
    const valid = (one: Item) => entry(JSON.parse(JSON.stringify(bookOf(one).entries[0]!.data)));
    expect(valid(shortAnswer()), JSON.stringify(entry.errors)).toBe(true);
    const rows = shortAnswer().variants!;
    expect(valid(shortAnswer({ variants: rows.map((r) => ({ ...r, answer: '5' })) }))).toBe(false);
    expect(valid({ ...shortAnswer(), check: item(KEY, []).check })).toBe(false);
  });
});

// ---------------------------------------------------------------------------------------------
// The feedback store

describe('the feedback store with a joined revision (D6)', () => {
  const memory = (): VariantStorage => {
    const data = new Map<string, string>();
    return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => void data.set(k, v) };
  };
  const [V1, V2] = ['1'.repeat(64), '2'.repeat(64)];

  it('keeps passes at the same revision and version, and drops them when either changes', () => {
    for (const other of [answerVariantsRevision(hex('a'), V2), answerVariantsRevision(hex('b'), V1)]) {
      const s = memory();
      const at = answerVariantsRevision(hex('a'), V1);
      expect(recordVariantPass(BOOK, KEY, at, 3, s)).toEqual([3]);
      expect(variantPasses(BOOK, KEY, at, s)).toEqual([3]);
      expect(variantPasses(BOOK, KEY, other, s)).toEqual([]);
      expect(variantPasses(BOOK, KEY, at, s)).toEqual([]);
    }
  });

  it('has no revision without the item\'s', () => {
    expect(answerVariantsRevision(undefined, V1)).toBeUndefined();
  });
});

// ---------------------------------------------------------------------------------------------
// The visible text's reader

describe('visibleText', () => {
  it('reads a soft break as a space, a hard break and a new block as a line break', () => {
    const text = (md: string) => visibleText(renderStatement(md));
    expect(text('A card says `1 < 2`.\nWhat **is** it?\n')).toBe('A card says 1 < 2. What is it?');
    expect(text('one  \ntwo')).toBe('one\ntwo');
    expect(text('Here:\n\n- 11₂\n- `5` & 6\n\nWhich?\nWrite it.')).toBe('Here:\n11₂\n5 & 6\nWhich? Write it.');
  });

  const text = (md: string) => visibleText(renderStatement(md));

  it('keeps a `text` fence\'s lines, without its last line break', () => {
    expect(text('Run:\n\n```text\nPUSH(5)\nX = POP()\n\n  PUSH(X - 1)\n```\n\nWhat is `X`?\n')).toBe('Run:\nPUSH(5)\nX = POP()\n\n  PUSH(X - 1)\nWhat is X?');
    expect(text('```text\na & b\n```')).toBe('a & b');
  });

  it('reads a table\'s cells with a space between, empty ones too, and its rows as lines', () => {
    expect(text('Here:\n\n| M | A | B |\n|---|:-:|--:|\n| **A** | 0 | `1` |\n| | | 1 |\n\nHow\nmany?\n')).toBe('Here:\nM A B\nA 0 1\n  1\nHow many?');
    expect(text('| | A |\n|---|---|\n| B | |\n')).toBe(' A\nB ');
  });

  // The sources after the drawn value, and the texts, of `test_the_visible_text_of_units_08_11_and_13`
  // in tests/test_variants_markdown.py: the export and the site read them alike.
  it.each([
    ['operators', 'Simplify `~(A ⊙ B) ⊙ C`.', 'Simplify ~(A ⊙ B) ⊙ C.'],
    ['a netlist', 'Run:\n\n```text\nINPUTS A B\nout = NOR(A, B)\n```\n\nWhen is `out` 1?', 'Run:\nINPUTS A B\nout = NOR(A, B)\nWhen is out 1?'],
    [
      'an FSA table with fixed text and λ',
      'The FSA starts in `q0`:\n\n| state | a | b |\n|---|---|---|\n| **q0** | `q1` | — |\n\nWhich are accepted?\n\n- **(A)** `ba`\n- **(B)** λ',
      'The FSA starts in q0:\nstate a b\nq0 q1 —\nWhich are accepted?\n(A) ba\n(B) λ',
    ],
  ])('reads %s of Units 08, 11 and 13 as the export does', (_what, source, shown) => {
    expect(text(source)).toBe(shown);
  });

  // `test_the_visible_text_of_an_assembly_fence` in the same file, its values drawn.
  it('keeps the columns of an assembly program, spaces at a line\'s start included, as the export does', () => {
    const program = 'N     DC    -7\nLOOP  LOAD  N\n      SUB   =12\n      STORE N\n      BG    LOOP\n      END';
    expect(text(`After it runs, what is \`N\`?\n\n\`\`\`text\n${program}\n\`\`\`\n`)).toBe(`After it runs, what is N?\n${program}`);
  });

  // `test_the_visible_text_of_a_recursive_definition` in the same file, its values drawn.
  it('shows `<`, `<=` and `!=` in a definition as written, columns included, as the export does', () => {
    const cases = 'f(x) = { f(x - 2) + 3        if x > 6 and x != 7\n       { x * x - 1           if x <= 6\n       { 0                   if x < 9 and x = 7';
    expect(text(`\`\`\`text\n${cases}\n\`\`\`\n\nFind \`f(-20)\`.\n`)).toBe(`${cases}\nFind f(-20).`);
  });

  // `test_the_visible_text_of_a_lisp_fence` in the same file, its values drawn.
  it('reads the several tokens of a highlighted LISP line as the line, as the export does', () => {
    const program = "(SETQ A '(GREEN (-3 40)))\n(CONS 'X (CDR A))";
    const md = `Consider the following program.\n\n\`\`\`lisp\n${program}\n\`\`\`\n\nWhat is the value?\n`;
    expect(renderStatement(md).split('<span class="sh-').length).toBeGreaterThan(5);
    expect(text(md)).toBe(`Consider the following program.\n${program}\nWhat is the value?`);
  });

  // `test_the_visible_text_of_a_python_fence_and_its_input` in the same file, its values drawn.
  it('reads a highlighted Python program and its Input block, as the export does', () => {
    const program = 'def f(n):\n    if n <= 20:\n        return n % 5\n    return f(n // 2)\n\n\nA = [[1, 2],\n     [3, 4]]\nfor i in range(7, 0, -2):\n    A[0][1] = A[1][0] + f(i)\nprint(len(A), A[0][1])';
    const md = `\`\`\`python\n${program}\n\`\`\`\n\n**Input**\n\n\`\`\`text\n3 1 60\n\`\`\`\n\nWhat is\nprinted?\n`;
    expect(renderStatement(md).split('<span class="sh-').length).toBeGreaterThan(20);
    expect(text(md)).toBe(`${program}\nInput\n3 1 60\nWhat is printed?`);
  });

  // `test_the_visible_text_of_pseudocode_and_its_input_span` in the same file, its values drawn.
  it('reads an ACSL program and its input span, as the export does', () => {
    const program = 'INPUT n\nWHILE n < 50\n   n = n * 3\nEND WHILE\nOUTPUT n';
    expect(text(`\`\`\`text\n${program}\n\`\`\`\n\n**Input.** \`n = 11\`\n\nWhat **exactly** is output?\n`)).toBe(`${program}\nInput. n = 11\nWhat exactly is output?`);
  });

  // `test_the_visible_text_of_a_python_fence_with_texts` in the same file, its values drawn.
  it('reads the texts of a highlighted Python program, and a word as its input, as the export does', () => {
    const program = 'import math\n\nS = "HAPPY OTTER"\nout = ""\nif not (S[0] != "a") or "AN" in S and len(S) > 3:\n    out = S[1:].lower() + "@"\nelif S[0] >= "N":\n    out = S.replace("A", "+")\nprint(out, -7)';
    const md = `\`\`\`python\n${program}\n\`\`\`\n\n**Input**\n\n\`\`\`text\nTiger\n\`\`\`\n\nWhat is printed?\n`;
    expect(renderStatement(md).split('<span class="sh-').length).toBeGreaterThan(20);
    expect(text(md)).toBe(`${program}\nInput\nTiger\nWhat is printed?`);
  });

  // `test_the_visible_text_of_an_input_of_several_lines` in the same file, its values drawn.
  it('keeps the lines of an input, and reads a pair and a split line, as the export does', () => {
    const program = 'n = int(input())\nlast = (0, 0)\nwhile n != 0:\n    last = (n, last[0] + 1)\n    n = int(input())\na, b = last[1], last[0]\nprint(a, b)';
    const md = `\`\`\`python\n${program}\n\`\`\`\n\n**Input**\n\n\`\`\`text\n12\n1\n7\n0\n\`\`\`\n\nWhat is printed?\n`;
    expect(text(md)).toBe(`${program}\nInput\n12\n1\n7\n0\nWhat is printed?`);
    const split = 'parts = input().split()\nx = parts[0] + parts[1]\nprint(x)';
    expect(text(`\`\`\`python\n${split}\n\`\`\``)).toBe(split);
  });

  // `test_an_input_of_several_names_is_placed` in the same file, its values drawn.
  it.each(['Input:', 'Input.'])('reads an input of two names, a signed number and a text, after `**%s**`, as the export does', (label) => {
    const program = 'INPUT x, S\nOUTPUT x';
    expect(text(`\`\`\`text\n${program}\n\`\`\`\n\n**${label}** \`x = -12\`, \`S = "OTTER"\`\n`)).toBe(`${program}\n${label} x = -12, S = "OTTER"`);
  });

  // `test_an_array_above_the_program_is_placed` in the same file, its values drawn.
  it('reads an array above the program, as the export does', () => {
    const md = 'The array `A` holds\n`A(1) = 4`, `A(2) = 7`.\n\n```text\nOUTPUT A(1)\n```\n\n**Input.** None: the array is given above.\n';
    expect(text(md)).toBe('The array A holds A(1) = 4, A(2) = 7.\nOUTPUT A(1)\nInput. None: the array is given above.');
  });

  const fence = (line: string) => `<pre class="shiki x" tabindex="0"><code><span class="line">${line}</span></code></pre>`;
  const token = (part: string) => `<span class="sh-1">${part}</span>`;

  it('takes several tokens in a Python line, side by side', () => {
    expect(visibleText(fence(token('    x') + token(' =') + token(' A[i') + token(' + 1]')))).toBe('    x = A[i + 1]');
    expect(visibleText(fence(token('if') + token(' "A B"') + token(' != S') + token(' or') + token(' x:')))).toBe('if "A B" != S or x:');
    for (const line of [
      token('x =') + token('  2'), // two spaces
      token('x = 2') + token(' '), // a space at the end
      token('x = ') + token('2y'), // a number and a name run together
      token('x = ') + token('y 2'), // no sign between them
      token('x = ') + token("'a'"), // a text in single quotes
      token('x = ') + token('"a'), // a text that does not end
      token('x = ') + token('" a"'), // a space at the start of a text
      token('x = ') + token('"a1"'), // a number in a text
      token('x = ') + token('"a" "b"'), // two texts side by side
      token('x = y') + token('"a"'), // a name and a text run together
      token('x = 2') + token('  # two'), // a comment
      token('x ') + token('! 2'), // a sign that no program has
      token('x = ') + token('FOO'), // a long name in capitals
      token('x =' + token(' 2')), // one token inside another
      `${token('x =')} ${token('2')}`, // text outside the tokens
      `${token('x =')}<b> 2</b>`,
      `${token('x =')}${token(' 2')}</span>${token('y')}`, // a line that closes too early
    ]) {
      expect(() => visibleText(fence(line)), line).toThrow(/visibleText/);
    }
  });

  it('takes several tokens in a LISP line, side by side', () => {
    expect(visibleText(fence(token('(ADD') + token(' -3') + token(' 40)')))).toBe('(ADD -3 40)');
    for (const line of [
      token('x ') + token('? 2'), // another language
      token('(ADD 1') + token(' 2'), // a bracket that does not close
      token('(ADD') + token(' 1 2) 3'), // something after the statement
      token('(ADD') + token(' 1 x)'), // no word of the language
      token('(ADD' + token(' 1 2)')), // one token inside another
      `${token('(ADD')} 1${token(' 2)')}`, // text outside the tokens
      token('(ADD') + '<b> 1 2)</b>',
    ]) {
      expect(() => visibleText(fence(line)), line).toThrow(/visibleText/);
    }
  });

  it('throws on a construct no variant uses', () => {
    for (const md of ["```python\nprint('a')\n```", '```lisp\n(add 1 2)\n```', '# Title', '> quoted', '[a link](https://example.org)', '$x$', '::: {.notice}\nNote.\n:::', '| A |\n|---|\n| ~~1~~ |']) {
      expect(() => text(md), md).toThrow(/visibleText/);
    }
  });
});

describe('innerHtml', () => {
  it('takes the whole statement when a table is followed by a paragraph', () => {
    const statement = renderStatement('Read this:\n\n| M | A |\n|---|---|\n| **A** | 0 |\n\nHow many paths are there?\n');
    expect(statement).toMatch(/<\/div>\n<p>How many paths are there\?<\/p>\n$/);
    const page = `<section><div class="statement">${statement}</div><div class="work"><div>later</div></div></section>`;
    expect(innerHtml(page, '<div class="statement">')).toBe(statement);
    expect(() => innerHtml('<div class="statement"><div></div>', '<div class="statement">')).toThrow(/not closed/);
    expect(() => innerHtml('<p></p>', '<div class="statement">')).toThrow(/no <div/);
  });
});

// ---------------------------------------------------------------------------------------------
// The built site

const SITE = join(repoRoot(), 'site');
const DIST = join(SITE, 'dist');
const CONTENT = join(SITE, 'content');
const built = existsSync(join(DIST, 'index.html')) && existsSync(CONTENT);

function filesUnder(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((d) => (d.isDirectory() ? filesUnder(join(dir, d.name)) : [join(dir, d.name)]));
}

/** What `dist` delivers for `books`: read from the files, the pages' attributes and the manifests. */
function deliveredIn(dist: string, books: string[]): Delivered {
  const files = new Map<string, string>();
  const pages: Delivered['pages'] = [];
  for (const book of books) {
    for (const path of filesUnder(join(dist, book))) {
      const url = path.slice(dist.length).split('\\').join('/');
      if (url.includes('/practice/variants/')) files.set(url, readFileSync(path, 'utf-8'));
      if (!path.endsWith('.html')) continue;
      for (const [tag] of readFileSync(path, 'utf-8').matchAll(/<section[^>]*\sdata-variant[^>]*>/g)) {
        const attr = (name: string) => new RegExp(`\\s${name}="([^"]*)"`).exec(tag)?.[1] ?? '(none)';
        pages.push({ key: attr('data-item-key'), href: attr('data-variants-href'), version: attr('data-variant-version') });
      }
    }
  }
  const manifest = readdirSync(join(dist, '_offline')).flatMap((name) =>
    (JSON.parse(readFileSync(join(dist, '_offline', name), 'utf-8')) as { files: { url: string }[] }).files.map((f) => f.url).filter((url) => url.includes('/practice/variants/')),
  );
  return { files, pages, manifest };
}

describe.skipIf(!built)('the variants in site/dist', () => {
  const books = built ? loadBooks({ contentDir: CONTENT }) : [];
  const items: BundleItem[] = bundleItems(books.flatMap((b) => b.entries.map((e) => ({ book: b.id, entry: e.record.id, items: e.data.items }))));
  const withVariants = items.filter((i) => i.item.variants !== undefined);
  const delivered = built ? deliveredIn(DIST, books.map((b) => b.id)) : { files: new Map<string, string>(), pages: [], manifest: [] };
  const copy = (): Delivered => ({ files: new Map(delivered.files), pages: delivered.pages.map((p) => ({ ...p })), manifest: [...delivered.manifest] });

  it('delivers exactly the bundle\'s rows, format and version: files, pages and offline manifests agree', () => {
    expect(withVariants.length).toBeGreaterThan(0);
    expect(delivered.files.size).toBe(withVariants.length);
    expect(variantsFindings(items, delivered)).toEqual([]);
  });

  it('covers every registered ACSL item (plans sav-001 to sav-009)', () => {
    const count: Record<string, number> = {};
    for (const i of withVariants) count[`${i.book}/${i.entry}`] = (count[`${i.book}/${i.entry}`] ?? 0) + 1;
    expect(count).toEqual({
      'acsl/unit-00-acsl-foundations': 5,
      'acsl/unit-01-computer-number-systems': 19,
      'acsl/unit-02-recursive-functions': 11,
      'acsl/unit-03-wdtpd-branching': 18,
      'acsl/unit-04-prefix-infix-postfix': 20,
      'acsl/unit-05-bit-string-flicking': 18,
      'acsl/unit-06-wdtpd-looping': 16,
      'acsl/unit-07-lisp': 14,
      'acsl/unit-08-boolean-algebra': 19,
      'acsl/unit-09-data-structures': 17,
      'acsl/unit-10-wdtpd-arrays': 16,
      'acsl/unit-11-fsas-regular-expressions': 11,
      'acsl/unit-12-graph-theory': 23,
      'acsl/unit-13-digital-electronics': 12,
      'acsl/unit-14-wdtpd-strings': 15,
      'acsl/unit-15-assembly-language': 12,
    });
    expect(withVariants).toHaveLength(246);
  });

  /** The export's visible text of every variant, by `<item key>#v<n>`. */
  function exportedTexts(): Map<string, string> {
    const wanted = new Map<string, string>();
    for (const book of books) {
      if (!withVariants.some((i) => i.book === book.id)) continue;
      const path = join(SITE, 'variant-text', `${book.id}.json`);
      expect(existsSync(path), `${path} is missing: export ${book.id} again`).toBe(true);
      const vectors = JSON.parse(readFileSync(path, 'utf-8')) as { book: string; content_hash: string; rows: { key: string; n: number; text: string }[] };
      expect(vectors.content_hash, `${path} is stale: export ${book.id} again`).toBe(book.book.release.content_hash);
      for (const row of vectors.rows) wanted.set(`${row.key}#v${row.n}`, row.text);
    }
    return wanted;
  }

  it('shows each variant\'s visible text as the export computed it (site/variant-text/)', () => {
    const wanted = exportedTexts();
    expect(wanted.size).toBe(withVariants.reduce((sum, i) => sum + i.item.variants!.length, 0));
    expect(visibleTextFindings(delivered, wanted)).toEqual([]);
  });

  it('renders each variant as its bundle statement, and variant 1 the same way as the page', () => {
    for (const { book, entry, item: one } of withVariants) {
      const page = delivered.pages.find((p) => p.key === one.key)!;
      const file = JSON.parse(delivered.files.get(page.href)!) as { variants: { n: number; statement_html: string }[] };
      expect(file.variants.map((r) => r.statement_html), one.key).toEqual(one.variants!.map((r) => renderStatement(r.statement_md)));
      const html = readFileSync(join(DIST, book, entry, ...(one.kind === 'try-it' ? [] : ['practice']), 'index.html'), 'utf-8');
      const section = html.slice(html.indexOf(`data-item-key="${one.key}"`));
      expect(innerHtml(section, '<div class="statement">'), one.key).toBe(renderStatement(one.statement_md));
    }
  });

  it('gives every Try-it panel the file its practice route has', () => {
    const tryits = withVariants.filter((i) => i.item.kind === 'try-it');
    expect(tryits.length).toBeGreaterThan(0);
    for (const t of tryits) {
      const panel = tryitPanels(books.find((b) => b.id === t.book)!, t.entry).find((p) => p.key === t.item.key)!;
      expect(delivered.files.has(panel.item.answerVariants!.href), t.item.key).toBe(true);
    }
  });

  describe('each comparison fails on a mutated copy', () => {
    const first = () => [...delivered.files.keys()][0]!;
    const edit = (d: Delivered, href: string, change: (file: { version: string; answer_format: Record<string, unknown>; variants: { n: number; hash: string; statement_html: string }[] }) => void) => {
      const file = JSON.parse(d.files.get(href)!) as Parameters<typeof change>[0];
      change(file);
      d.files.set(href, JSON.stringify(file));
    };

    it('two swapped hashes', () => {
      const d = copy();
      edit(d, first(), ({ variants: [a, b] }) => ([a!.hash, b!.hash] = [b!.hash, a!.hash]));
      expect(variantsFindings(items, d)).toEqual([`${first()}: not the bundle's rows, format and version`]);
    });

    // One change in the first variant of the first statement that holds `from`: only it is reported.
    it.each([
      ['a command\'s line break turned into a space', '<span class="line">', /<\/span>\n<span class="line">/, '</span> <span class="line">'],
      ['two table rows run together', '<table>', /<\/tr>\n<tr>\n/, ''],
      ['a table cell dropped', '<table>', /<td>[^<]+<\/td>\n/, ''],
    ])('%s', (_what, holds, from, to) => {
      const d = copy();
      const page = d.pages.find((p) => d.files.get(p.href)!.includes(JSON.stringify(holds).slice(1, -1)))!;
      let n = 0;
      edit(d, page.href, ({ variants: [row] }) => {
        expect(row!.statement_html).toMatch(from);
        row!.statement_html = row!.statement_html.replace(from, to);
        n = row!.n;
      });
      const found = visibleTextFindings(d, exportedTexts());
      expect(found).toHaveLength(1);
      expect(found[0]!.startsWith(`${page.key}#v${n}: shows `), found[0]).toBe(true);
    });

    it('a dropped alias, on a synthetic item that has one', () => {
      const one: BundleItem = { book: BOOK, entry: UNIT, anchor: 'e', item: shortAnswer({}, { case: 'sensitive', hint: 'h', aliases: { '^': '↑' } }) };
      const file = variantsFile(one.item)!;
      const href = variantsUrl(BOOK, UNIT, 'e', file.version);
      const d: Delivered = { files: new Map([[href, JSON.stringify(file)]]), pages: [{ key: KEY, href, version: file.version }], manifest: [href] };
      expect(variantsFindings([one], d)).toEqual([]);
      edit(d, href, (f) => delete f.answer_format.aliases);
      expect(variantsFindings([one], d)).toEqual([`${href}: not the bundle's rows, format and version`]);
    });

    it('a stale extra file, delivered or in the manifest', () => {
      const stale = first().replace(/\.[0-9a-f]{8}\.json$/, '.00000000.json');
      const d = copy();
      d.files.set(stale, d.files.get(first())!);
      expect(variantsFindings(items, d)).toEqual([`files: unexpected ${stale}`]);
      const m = copy();
      m.manifest.push(stale);
      expect(variantsFindings(items, m)).toEqual([`offline manifest: unexpected ${stale}`]);
    });

    it('a missing file, and one the manifest leaves out', () => {
      const d = copy();
      d.files.delete(first());
      expect(variantsFindings(items, d)).toEqual([`files: missing ${first()}`]);
      const m = copy();
      m.manifest = m.manifest.filter((url) => url !== first());
      expect(variantsFindings(items, m)).toEqual([`offline manifest: missing ${first()}`]);
    });

    it('a page naming another version', () => {
      const d = copy();
      const page = d.pages[0]!;
      page.version = '0'.repeat(64);
      const found = variantsFindings(items, d);
      expect(found).toHaveLength(2);
      expect(found[0]).toBe(`pages: unexpected ${page.key} ${page.href} ${page.version}`);
      expect(found[1]).toMatch(new RegExp(`^pages: missing ${page.key} `));
    });
  });
});
