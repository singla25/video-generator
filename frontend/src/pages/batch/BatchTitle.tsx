import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { ApiError, apiFetch } from '../../api/client';
import type { Batch } from '../../api/types';
import { batchLabel } from '../../format';

const MAX_CHARS = 80;
const BUTTON = 'rounded-full border px-3 py-0.5 text-sm font-semibold hover:bg-mint';

/** The batch's name, which the user can change. The output folder keeps its name. */
export function BatchTitle({ batch }: { batch: Batch }) {
  const client = useQueryClient();
  const [draft, setDraft] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: (title: string) =>
      apiFetch(`/batches/${batch.id}`, { method: 'PATCH', body: JSON.stringify({ title }) }),
    onSuccess: async () => {
      await client.invalidateQueries();
      setDraft(null);
    },
  });

  if (draft === null) {
    return (
      <p className="flex items-center gap-2 text-sm text-muted">
        <span>{batchLabel(batch)}</span>
        <button type="button" className={BUTTON} onClick={() => setDraft(batch.title ?? '')}>
          Rename batch
        </button>
      </p>
    );
  }
  return (
    <form
      className="flex flex-wrap items-center gap-2 text-sm"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate(draft.trim());
      }}
    >
      <input
        type="text"
        aria-label="Batch name"
        autoFocus
        value={draft}
        maxLength={MAX_CHARS}
        onChange={(e) => setDraft(e.target.value)}
        className="rounded-full border px-3 py-1"
      />
      <button type="submit" className={BUTTON} disabled={save.isPending}>
        Save name
      </button>
      <button type="button" className={BUTTON} onClick={() => setDraft(null)}>
        Cancel
      </button>
      {save.error && (
        <span role="alert" className="font-semibold text-status-failed">
          {save.error instanceof ApiError ? save.error.message : 'Something went wrong.'}
        </span>
      )}
    </form>
  );
}
