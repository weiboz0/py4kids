/**
 * `/<book>/<entry>/practice/variants/<anchor>.<version8>.json`: a short answer's variants (design
 * 018 D4; `variantsFile` in src/lib/answer-variants.ts). The check island fetches exactly the
 * version its page names, the first time "Try other values" is pressed.
 */
import type { APIRoute, GetStaticPaths } from 'astro';
import { getBooks } from '../../../../../lib/bundle';
import { variantsRoutes, version8, type VariantsRoute } from '../../../../../lib/answer-variants';

export const getStaticPaths = (() =>
  variantsRoutes(getBooks()).map((route) => ({
    params: { book: route.book, entry: route.entry, item: route.anchor, version8: version8(route.file.version) },
    props: { route },
  }))) satisfies GetStaticPaths;

export const GET: APIRoute = ({ props }) => {
  const { route } = props as { route: VariantsRoute };
  return new Response(JSON.stringify(route.file), {
    headers: { 'Content-Type': 'application/json' },
  });
};
