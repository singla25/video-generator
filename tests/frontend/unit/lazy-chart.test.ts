// Bundle budget (optimizer round 5): the chart library (recharts, about 260 kB minified) must not
// be part of the entry chunk. The Overview page loads VideosChart lazily, with a placeholder.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { describe, expect, it } from 'vitest';

const SRC = resolve(__dirname, '../../../frontend/src');
const read = (path: string): string => readFileSync(resolve(SRC, path), 'utf8');

describe('lazy chart', () => {
  it('the Overview page does not import VideosChart statically', () => {
    const page = read('pages/OverviewPage.tsx');
    expect(page).not.toMatch(/import\s*\{[^}]*VideosChart[^}]*\}\s*from/);
  });

  it('the Overview page loads VideosChart with lazy() and a dynamic import', () => {
    const page = read('pages/OverviewPage.tsx');
    expect(page).toMatch(
      /lazy\(\s*\(\)\s*=>\s*import\(['"]\.\.\/components\/VideosChart['"]\)/,
    );
    expect(page).toMatch(/<Suspense/);
  });

  it('only the Overview page uses the chart library, so nothing else pulls it into the entry', () => {
    const users = [
      'App.tsx',
      'main.tsx',
      'layout/AppShell.tsx',
      'components/KpiCards.tsx',
    ];
    for (const file of users) {
      let text = '';
      try {
        text = read(file);
      } catch {
        continue; // a file that does not exist cannot import the chart
      }
      expect(text, file).not.toMatch(/recharts|components\/VideosChart/);
    }
  });

  it('the placeholder keeps the card height so the page does not jump when the chart arrives', () => {
    const page = read('pages/OverviewPage.tsx');
    expect(page).toMatch(/fallback=\{<Skeleton[^>]*h-60/);
  });
});
