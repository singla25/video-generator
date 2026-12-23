// V1 polish: Settings and Help pages, history status, retry button, missing column titles, phone menu.
import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';

import { looksLikeData } from '../../../frontend/src/pages/wizard/headerCheck';
import { renderApp } from '../helpers';
import { COUNTS, IDS, batch } from '../mocks/data';
import { server } from '../mocks/server';

const LIMITS = {
  min_video_seconds: 1,
  max_video_seconds: 300,
  max_video_mb: 500,
  max_sheet_rows: 100000,
  max_name_characters: 40,
  retention_days: 30,
};

function serveStatus(over: Record<string, unknown> = {}) {
  server.use(
    http.get('*/system/status', () =>
      HttpResponse.json({ worker_alive: true, queue_depth: 0, redis_ok: true, ...over }),
    ),
  );
}

describe('settings page', () => {
  it('shows what is set now and where to change it', async () => {
    serveStatus({ ai_mode: 'local', spoken_suffix: 'जी', limits: LIMITS });
    renderApp('/settings');
    expect(await screen.findByText('Real AI on this computer')).toBeInTheDocument();
    expect(screen.getByText('जी')).toHaveAttribute('lang', 'hi');
    expect(screen.getByText('1 s to 5 min, up to 500 MB')).toBeInTheDocument();
    expect(screen.getByText('Up to 100,000')).toBeInTheDocument();
    expect(screen.getByText('VIDGEN_SPOKEN_SUFFIX')).toBeInTheDocument();
    expect(screen.queryByText(/coming soon/i)).not.toBeInTheDocument();
  });

  it('works with an older server and says when the worker is down', async () => {
    serveStatus({ worker_alive: false, queue_depth: null });
    renderApp('/settings');
    expect(await screen.findByText('Not running')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Limits' })).not.toBeInTheDocument();
  });

  it('shows an error state when the server cannot answer', async () => {
    server.use(http.get('*/system/status', () => HttpResponse.error()));
    renderApp('/settings');
    expect(await screen.findByText('Could not load settings')).toBeInTheDocument();
  });
});

describe('help page', () => {
  it('lists the steps with links to the pages they need', async () => {
    renderApp('/help');
    const heading = await screen.findByRole('heading', { name: 'Make your first videos' });
    const steps = within(heading.closest('section')!);
    expect(steps.getAllByRole('listitem')).toHaveLength(5);
    expect(steps.getByRole('link', { name: 'Templates' })).toHaveAttribute('href', '/templates');
    expect(steps.getByRole('link', { name: 'New batch' })).toHaveAttribute('href', '/batches/new');
  });
});

describe('history', () => {
  it.each([
    ['DRAFT', 'Not started', null, '-'],
    ['RUNNING', 'Running', 1, '-'],
    ['COMPLETED', 'Completed', 0.8, '80 %'],
    ['SOMETHING_NEW', 'SOMETHING_NEW', 0.5, '50 %'],
  ])('a %s batch reads "%s"', async (status, label, rate, shown) => {
    server.use(
      http.get('*/batches', () =>
        HttpResponse.json({
          batches: [batch({ status, success_rate: rate })],
          page: 1,
          page_size: 50,
          total: 1,
          total_pages: 1,
        }),
      ),
    );
    renderApp('/history');
    const cells = within((await screen.findAllByRole('row'))[1]!).getAllByRole('cell');
    expect(cells[3]).toHaveTextContent(label);
    expect(cells[5]!.textContent).toBe(shown);
  });
});

describe('retry failed', () => {
  it('is not offered when nothing failed', async () => {
    server.use(
      http.get('*/batches/:id', () =>
        HttpResponse.json(batch({ status: 'COMPLETED', counts: { ...COUNTS, failed: 0 } })),
      ),
    );
    renderApp(`/batches/${IDS.batch}`);
    expect(await screen.findByRole('button', { name: 'Delete batch' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Retry failed' })).not.toBeInTheDocument();
  });
});

describe('a sheet without column titles', () => {
  it.each([
    [['Aarav Mehta', 'R01'], [['Om', 'R02'], ['Kabir', 'R10']], true],
    [['Asha', '9876543210'], [['Om', '9876500000']], true],
    [['Name', 'ID'], [['Om', 'R02']], false],
    [['Name', 'Phone 1'], [['Om', '98765']], false],
    [['Asha', 'R01'], [], false],
    [['Asha', 'R01'], [['Om']], false],
  ])('%j above %j gives %s', (headers, rows, expected) => {
    expect(looksLikeData(headers, rows)).toBe(expected);
  });
});

describe('phone menu', () => {
  it('opens, and closes again after choosing a page', async () => {
    renderApp('/help');
    const button = await screen.findByRole('button', { name: 'Menu' });
    expect(button).toHaveAttribute('aria-expanded', 'false');
    await userEvent.click(button);
    expect(button).toHaveAttribute('aria-expanded', 'true');
    await userEvent.click(screen.getByRole('link', { name: 'Settings' }));
    expect(button).toHaveAttribute('aria-expanded', 'false');
  });
});
