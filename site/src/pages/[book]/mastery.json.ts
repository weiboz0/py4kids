/**
 * The concept islands' build-time projection, `/<book>/mastery.json` (plan 103 "Mastery map and
 * cards"; plan site-ux-001 Phase F.2): every card's concepts, every concept of the book (registry
 * and `entry.concepts`), and each entry's unit-scoped card keys per strip concept.
 */
import type { APIRoute, GetStaticPaths } from 'astro';
import { getBooks, type LoadedBook } from '../../lib/bundle';
import { masteryProjection } from '../../lib/mastery';

export const getStaticPaths = (() =>
  getBooks().map((book) => ({ params: { book: book.id }, props: { book } }))) satisfies GetStaticPaths;

export const GET: APIRoute = ({ props }) =>
  new Response(JSON.stringify(masteryProjection((props as { book: LoadedBook }).book)), {
    headers: { 'Content-Type': 'application/json' },
  });
