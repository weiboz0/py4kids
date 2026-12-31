/** Words the pages and their scripts share. */

/** "numpy", "numpy and pandas", "numpy, pandas and matplotlib". */
export const wordList = (words: readonly string[]): string => (words.length < 2 ? (words[0] ?? '') : `${words.slice(0, -1).join(', ')} and ${words.at(-1)!}`);
