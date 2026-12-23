import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { ApiError, apiFetch } from '../../api/client';
import type { BatchRow, RowsPage } from '../../api/types';
import { Pager } from '../../components/Pager';
import { NameVoiceButtons, NameVoicesBar } from './NameVoice';
import { useNameVoices, type NameVoices } from './useNameVoices';

const PAGE_SIZE = 20;
const BUTTON =
  'rounded-full border px-4 py-1.5 text-sm font-semibold hover:bg-mint disabled:opacity-50';

interface RowProps {
  batchId: string;
  row: BatchRow;
  voices: NameVoices;
}

function SpellingRow({ batchId, row, voices }: RowProps) {
  const client = useQueryClient();
  const stored = row.spoken_name ?? '';
  const [text, setText] = useState(stored);
  const save = useMutation({
    mutationFn: (spoken: string) =>
      apiFetch(`/batches/${batchId}/rows/${row.row_number}/spoken-name`, {
        method: 'PUT',
        body: JSON.stringify({ spoken_name: spoken }),
      }),
    onSuccess: () => {
      voices.forget(row.row_number);
      return client.invalidateQueries({ queryKey: ['rows'] });
    },
  });
  const trimmed = text.trim();
  return (
    <li className="space-y-1">
      <div className="flex items-center gap-2">
        <span className="w-1/3 truncate text-sm">{row.name}</span>
        <input
          type="text"
          lang="hi"
          aria-label={`Spoken name for ${row.name}`}
          placeholder="Spoken as written"
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="flex-1 rounded-tile border px-3 py-1.5 text-sm"
        />
        <button
          type="button"
          aria-label={`Save spelling for ${row.name}`}
          className={BUTTON}
          disabled={!trimmed || trimmed === stored || save.isPending}
          onClick={() => save.mutate(trimmed)}
        >
          Save
        </button>
        {voices.total > 0 && (
          <NameVoiceButtons name={row.name} row={row.row_number} voices={voices} />
        )}
      </div>
      {save.error && (
        <p role="alert" className="text-sm text-status-failed">
          {save.error instanceof ApiError ? save.error.message : 'Something went wrong.'}
        </p>
      )}
    </li>
  );
}

/** Optional check before the start: the spelling each waiting row will be spoken with (BL-13). */
export function SpellingReview({ batchId }: { batchId: string }) {
  const [open, setOpen] = useState(false);
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ['rows', batchId, 'spellings', page],
    queryFn: () =>
      apiFetch<RowsPage>(
        `/batches/${batchId}/rows?status=QUEUED&page=${page}&page_size=${PAGE_SIZE}`,
      ),
    enabled: open,
    placeholderData: keepPreviousData,
  });
  const numbers = query.data?.rows.map((row) => row.row_number) ?? [];
  const voices = useNameVoices(batchId, open ? numbers : []);
  return (
    <div className="space-y-3">
      <button type="button" aria-expanded={open} className={BUTTON} onClick={() => setOpen(!open)}>
        Check and listen to the names
      </button>
      {open && query.isError && (
        <p role="alert" className="text-sm text-status-failed">
          Could not load rows
        </p>
      )}
      {open && query.data && (
        <>
          <p className="text-sm text-muted">
            An empty box is spoken as the name is written. The first row is confirmed in the
            preview.
          </p>
          <NameVoicesBar rows={numbers} voices={voices} />
          <ul className="space-y-2">
            {query.data.rows.map((row) => (
              <SpellingRow
                key={`${row.row_number}-${row.spoken_name ?? ''}`}
                batchId={batchId}
                row={row}
                voices={voices}
              />
            ))}
          </ul>
          <Pager page={page} pages={query.data.total_pages} onPage={setPage} />
        </>
      )}
    </div>
  );
}
