import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { describe, expect, it, vi } from 'vitest';

import { LipSyncChoice, HIGH_LIPSYNC_LABEL } from '../../../frontend/src/pages/wizard/LipSyncChoice';
import { server } from '../mocks/server';

function show(available: boolean, demo = true, onChange = vi.fn()) {
  let asked = false;
  server.use(
    http.get('*/system/status', () => {
      asked = true;
      return HttpResponse.json({ lipsync_high_available: available });
    }),
  );
  render(
    <QueryClientProvider client={new QueryClient()}>
      <LipSyncChoice high={false} demo={demo} onChange={onChange} />
    </QueryClientProvider>,
  );
  return { onChange, asked: () => asked };
}

describe('higher quality lip sync choice', () => {
  it('is offered where it is set up, and reports the tick', async () => {
    const { onChange } = show(true);
    await userEvent.click(await screen.findByLabelText(HIGH_LIPSYNC_LABEL));
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it('cannot be ticked for real data', async () => {
    show(true, false);
    expect(await screen.findByLabelText(HIGH_LIPSYNC_LABEL)).toBeDisabled();
  });

  it('is hidden where it is not set up', async () => {
    const { asked } = show(false);
    await waitFor(() => expect(asked()).toBe(true));
    expect(screen.queryByLabelText(HIGH_LIPSYNC_LABEL)).toBeNull();
  });
});
