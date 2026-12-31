import { readFileSync } from 'node:fs';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  // The harness sources are text, as in the worker's bundle (scripts/build.ts `loader`).
  plugins: [{ name: 'python-as-text', enforce: 'pre', load: (id) => (id.endsWith('.py') ? `export default ${JSON.stringify(readFileSync(id, 'utf-8'))}` : null) }],
  test: {
    include: ['test/**/*.test.ts'],
    testTimeout: 60_000,
  },
});
