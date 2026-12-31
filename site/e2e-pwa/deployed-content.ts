/**
 * This release's exported bundles as the release before aio-005 knew them (schema 3.3.0): its site can only be
 * built from content of its own schema. aio code is read-only, an aio item's test cases (plan aio-006) are
 * the self-check they replaced, and none of the newer fields is there.
 */
type Json = Record<string, unknown>;

/** Schema 3.4.0's fields, on blocks, parts and items. */
const SINCE_3_4 = new Set(['packages', 'needs', 'cwd', 'session']);
/** What only an item with test cases of the `program` form has (schema 3.5.0). */
const OF_PROGRAMS = ['program', 'cases', 'completion', 'single_set', 'also_check'];

function deployedItem(item: Json): Json {
  if (item.program === undefined) return item;
  const old = Object.fromEntries(Object.entries(item).filter(([key]) => !OF_PROGRAMS.includes(key)));
  return { ...old, check: { kind: 'self-check', confirmed: false, turtle: false, unlock: 'checklist', requirements: ['The work of the statement'] } };
}

/** One document of `book`: its `book.json` or an entry. */
export function deployedDocument(book: string, text: string): string {
  const document = JSON.parse(text) as Json;
  if (Array.isArray(document.items)) document.items = (document.items as Json[]).map(deployedItem);
  return JSON.stringify(document, (key, value: unknown) =>
    SINCE_3_4.has(key) ? undefined : key === 'schema_version' ? '3.3.0' : key === 'runnable' && book.startsWith('aio-') ? false : value,
  );
}
