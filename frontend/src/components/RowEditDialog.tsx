import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { ApiError, apiFetch } from '../api/client';
import type { BatchRow } from '../api/types';

const BUTTON = 'rounded-full border px-5 py-2 font-semibold hover:bg-mint disabled:opacity-50';

function Field({
  label,
  value,
  onChange,
  autoFocus,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  autoFocus?: boolean;
}) {
  return (
    <label className="block text-sm font-semibold">
      {label}
      <input
        type="text"
        autoFocus={autoFocus}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full rounded-tile border px-3 py-2 font-normal"
      />
    </label>
  );
}

/** Correct one row's name, ID and spoken name. A video already made is made again. */
export function RowEditDialog({
  batchId,
  row,
  onClose,
}: {
  batchId: string;
  row: BatchRow;
  onClose: () => void;
}) {
  const client = useQueryClient();
  const [name, setName] = useState(row.name);
  const [voterId, setVoterId] = useState(row.voter_id);
  const [spoken, setSpoken] = useState(row.spoken_name ?? '');
  const [spokenTyped, setSpokenTyped] = useState(false);
  const save = useMutation({
    mutationFn: () =>
      apiFetch(`/batches/${batchId}/rows/${row.row_number}`, {
        method: 'PUT',
        body: JSON.stringify({ name, voter_id: voterId, spoken_name: spoken.trim() || null }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries();
      onClose();
    },
  });

  function changeName(value: string) {
    setName(value);
    // The stored spoken name belongs to the old name.
    if (!spokenTyped) setSpoken(value === row.name ? (row.spoken_name ?? '') : '');
  }

  return (
    <div className="fixed inset-0 z-20 grid place-items-center bg-black/30 p-4">
      <form
        role="dialog"
        aria-modal="true"
        aria-label="Edit row"
        onKeyDown={(e) => e.key === 'Escape' && onClose()}
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
        className="w-full max-w-sm space-y-3 rounded-card bg-card p-6 text-left"
      >
        <h2 className="text-lg font-bold">Edit row</h2>
        <Field label="Name" value={name} onChange={changeName} autoFocus />
        <Field label="ID" value={voterId} onChange={setVoterId} />
        <Field
          label="Spoken name"
          value={spoken}
          onChange={(value) => {
            setSpoken(value);
            setSpokenTyped(true);
          }}
        />
        {row.has_video && (
          <p className="text-sm text-muted">
            Saving a change replaces the video already made for this row with a new one.
          </p>
        )}
        {save.error && (
          <p role="alert" className="text-sm font-semibold text-status-failed">
            {save.error instanceof ApiError ? save.error.message : 'Something went wrong.'}
          </p>
        )}
        <div className="flex justify-end gap-3">
          <button type="button" className={BUTTON} onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className={`${BUTTON} bg-lime`} disabled={save.isPending}>
            Save row
          </button>
        </div>
      </form>
    </div>
  );
}
