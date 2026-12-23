import { useSystemStatus } from '../../api/queries';

export const HIGH_LIPSYNC_LABEL = 'Higher quality lip sync';

interface Props {
  high: boolean;
  onChange: (high: boolean) => void;
}

/** Step 1 option, shown only where the slower, better lip sync is set up. */
export function LipSyncChoice({ high, onChange }: Props) {
  const status = useSystemStatus();
  if (!status.data?.lipsync_high_available) return null;
  return (
    <div>
      <label className="flex items-center gap-2 text-sm font-semibold">
        <input type="checkbox" checked={high} onChange={(e) => onChange(e.target.checked)} />
        {HIGH_LIPSYNC_LABEL}
      </label>
      <p className="pl-6 text-sm text-muted">
        Better mouth and teeth, but about a minute or more per video. For learning use only.
      </p>
    </div>
  );
}
