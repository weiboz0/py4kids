/** What is too wide on a phone (plan aio-014 Phase C): the page itself, and a formula inside it. */
import type { Page } from '@playwright/test';

export interface PhoneWidth {
  /** How far the page is wider than the screen, in px. */
  over: number;
  /** The formulas that stick out of the box of their line: how far, and their TeX. */
  out: string[];
  /** How many formulas were measured: a piece, or a formula that stays whole, counts as one. */
  formulas: number;
}

/**
 * Everything is measured by what is drawn: a `<math>` box can be narrower than its glyphs. The hidden whole of
 * a split formula is no part of the page for the eye, and tables and display formulas scroll in their own box.
 */
export const phoneWidth = (page: Page): Promise<PhoneWidth> =>
  page.evaluate(() => {
    const root = document.documentElement;
    const out: string[] = [];
    let formulas = 0;
    for (const math of document.querySelectorAll('.katex math:not([display="block"])')) {
      if (math.closest('.math-whole, .table-wrap') || math.getClientRects().length === 0) continue;
      formulas++;
      let right = -Infinity;
      for (const glyph of math.querySelectorAll('mo, mi, mn, mtext, msqrt')) {
        if (glyph.textContent!.replace(/[\s\u2061]/g, '') !== '') right = Math.max(right, glyph.getBoundingClientRect().right);
      }
      let box = math.parentElement!;
      while (getComputedStyle(box).display.startsWith('inline')) box = box.parentElement!;
      const style = getComputedStyle(box);
      const edge = box.getBoundingClientRect().right - parseFloat(style.paddingRight) - parseFloat(style.borderRightWidth);
      if (right > edge + 1) {
        const tex = math.closest('.katex')!.querySelector('annotation')?.textContent ?? '';
        out.push(`${Math.round(right - edge)} px: ${math.textContent!.slice(0, 40)} of ${tex}`);
      }
    }
    return { over: root.scrollWidth - root.clientWidth, out, formulas };
  });
