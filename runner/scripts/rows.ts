/** The rows of aio_tools/browser_runs.json: lesson blocks and solutions (browser-runs.ts), and test cases (case-runs.ts). */
export interface Row {
  digest: string;
  result: string;
}
export type Rows = Record<string, Row>;

/** The key of an item's test cases (aio_tools/site_runnable.py `CASES`). */
const isCaseKey = (key: string): boolean => key.endsWith('#cases');

/** The two scripts' rows apart: each writes and compares its own, and keeps the other's. */
export function splitRows(rows: Rows): { blocks: Rows; cases: Rows } {
  const entries = Object.entries(rows);
  return { blocks: Object.fromEntries(entries.filter(([key]) => !isCaseKey(key))), cases: Object.fromEntries(entries.filter(([key]) => isCaseKey(key))) };
}
