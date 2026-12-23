import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';

import { ApiError, apiFetch, apiUrl } from '../../api/client';
import type { RowVoices } from '../../api/types';

const POLL_MS = 2000;
/** Give up when no further name becomes ready for this long (a running batch goes first). */
export const STALLED_MS = 3 * 60 * 1000;
const PLAY_FAILED = 'This name could not be played. Try again.';

/** `none`: not spoken yet; `off`: heard elsewhere (the preview row) or not available. */
export type VoiceState = 'ready' | 'waiting' | 'none' | 'off';

export interface NameVoices {
  state: (row: number) => VoiceState;
  /** Rows on this page that can be heard, and those that can be or could be. */
  readyCount: number;
  total: number;
  waiting: boolean;
  stalled: boolean;
  busy: boolean;
  problem: string | null;
  /** Have rows spoken; `again` replaces audio that exists. */
  speak: (rows: number[], again?: boolean) => void;
  play: (row: number) => void;
  /** A corrected name is a new name: stop waiting for the old one. */
  forget: (row: number) => void;
}

/** Listen to the names on one page before any video is made. */
export function useNameVoices(batchId: string, rows: number[]): NameVoices {
  const client = useQueryClient();
  const [asked, setAsked] = useState<ReadonlySet<number>>(new Set());
  const [stalled, setStalled] = useState(false);
  const [playFailed, setPlayFailed] = useState(false);
  const player = useRef<HTMLAudioElement | null>(null);
  // Under 'rows' so that saving a spelling also refreshes this.
  const queryKey = ['rows', batchId, 'voices', ...rows];

  const query = useQuery({
    queryKey,
    queryFn: () =>
      apiFetch<RowVoices>(
        `/batches/${batchId}/voices?${rows.map((row) => `row=${row}`).join('&')}`,
      ),
    enabled: rows.length > 0,
    refetchInterval: ({ state }) =>
      !stalled && state.data?.voices.some((v) => !v.ready && asked.has(v.row_number))
        ? POLL_MS
        : false,
  });
  const voices = query.data?.voices ?? [];
  const pending = voices.filter((v) => !v.ready && asked.has(v.row_number)).length;

  const request = useMutation({
    mutationFn: ({ rows: numbers, again }: { rows: number[]; again: boolean }) =>
      apiFetch<RowVoices>(`/batches/${batchId}/voices`, {
        method: 'POST',
        body: JSON.stringify({ row_numbers: numbers, again }),
      }),
    onSuccess: ({ voices: changed }, { rows: numbers }) => {
      const states = new Map(changed.map((v) => [v.row_number, v]));
      client.setQueryData<RowVoices>(
        queryKey,
        (old) => old && { voices: old.voices.map((v) => states.get(v.row_number) ?? v) },
      );
      setStalled(false);
      setAsked((old) => new Set([...old, ...numbers]));
    },
  });

  useEffect(() => {
    if (pending === 0 || stalled) return;
    const timer = setTimeout(() => setStalled(true), STALLED_MS);
    return () => clearTimeout(timer);
  }, [pending, stalled]);

  useEffect(() => () => player.current?.pause(), []);

  function play(row: number): void {
    player.current?.pause();
    const audio = new Audio(apiUrl(`/batches/${batchId}/rows/${row}/voice`));
    player.current = audio;
    setPlayFailed(false);
    audio.play().catch((error: unknown) => {
      // Starting another name interrupts this one; that is not a failure.
      if (!(error instanceof DOMException && error.name === 'AbortError')) setPlayFailed(true);
    });
  }

  function state(row: number): VoiceState {
    const voice = voices.find((v) => v.row_number === row);
    if (!voice) return 'off';
    if (voice.ready) return 'ready';
    return asked.has(row) && !stalled ? 'waiting' : 'none';
  }

  let problem: string | null = playFailed ? PLAY_FAILED : null;
  if (request.error) {
    problem = request.error instanceof ApiError ? request.error.message : 'Something went wrong.';
  }
  return {
    state,
    readyCount: voices.filter((v) => v.ready).length,
    total: voices.length,
    waiting: pending > 0 && !stalled,
    stalled: pending > 0 && stalled,
    busy: request.isPending,
    problem,
    speak: (numbers, again = false) => request.mutate({ rows: numbers, again }),
    play,
    forget: (row) => setAsked((old) => new Set([...old].filter((n) => n !== row))),
  };
}
