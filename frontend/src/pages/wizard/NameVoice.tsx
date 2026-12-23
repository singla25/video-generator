import { Loader2, Play, RotateCcw } from 'lucide-react';

import type { NameVoices } from './useNameVoices';

const ICON_BUTTON = 'rounded-full border p-2 hover:bg-mint disabled:opacity-50';
const BUTTON =
  'rounded-full border px-4 py-1.5 text-sm font-semibold hover:bg-mint disabled:opacity-50';

interface RowProps {
  name: string;
  row: number;
  voices: NameVoices;
}

/** Play the name of one row, or have it spoken (again). */
export function NameVoiceButtons({ name, row, voices }: RowProps) {
  const state = voices.state(row);
  if (state === 'waiting') {
    return (
      <span className="flex w-20 justify-center" title="Getting ready">
        <Loader2
          aria-label={`Getting ${name} ready`}
          role="img"
          size={16}
          className="animate-spin"
        />
      </span>
    );
  }
  return (
    <span className="flex w-20 gap-1">
      {state === 'ready' && (
        <>
          <button
            type="button"
            aria-label={`Play ${name}`}
            title="Play"
            className={ICON_BUTTON}
            onClick={() => voices.play(row)}
          >
            <Play aria-hidden size={16} />
          </button>
          <button
            type="button"
            aria-label={`Say ${name} again`}
            title="Say it again"
            className={ICON_BUTTON}
            disabled={voices.busy}
            onClick={() => voices.speak([row], true)}
          >
            <RotateCcw aria-hidden size={16} />
          </button>
        </>
      )}
    </span>
  );
}

/** Have every name on the page spoken, with progress. */
export function NameVoicesBar({ rows, voices }: { rows: number[]; voices: NameVoices }) {
  const { readyCount, total, waiting, stalled, problem } = voices;
  if (total === 0) return null;
  return (
    <div className="space-y-1">
      <div className="flex items-center gap-3">
        <button
          type="button"
          className={BUTTON}
          disabled={voices.busy || waiting || readyCount === total}
          onClick={() => voices.speak(rows)}
        >
          Listen to these names
        </button>
        <p role="status" className="text-sm text-muted">
          {waiting && 'Getting the names ready. '}
          {(waiting || readyCount > 0) && `${readyCount} of ${total} can be played.`}
        </p>
      </div>
      {stalled && (
        <p role="alert" className="text-sm text-status-failed">
          Some names are still not ready. If another batch is running, they wait for it. Press
          “Listen to these names” to try again.
        </p>
      )}
      {problem && (
        <p role="alert" className="text-sm text-status-failed">
          {problem}
        </p>
      )}
    </div>
  );
}
