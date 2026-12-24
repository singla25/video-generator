import type { ReactNode } from 'react';

import { useSystemStatus } from '../api/queries';
import type { SystemLimits, SystemStatus } from '../api/types';
import { ErrorState, Skeleton } from '../components/states';
import { formatDuration, formatNumber, hasDevanagari } from '../format';

type Row = [label: string, value: ReactNode];

function suffixText(suffix: string): ReactNode {
  if (suffix.trim() === '') return 'Nothing, only the name';
  return <span lang={hasDevanagari(suffix) ? 'hi' : undefined}>{suffix.trim()}</span>;
}

/** Settings of the voice and the lips; what an older server does not send is left out. */
function videoRows(status: SystemStatus): Row[] {
  const rows: Row[] = [];
  if (status.ai_mode)
    rows.push(['AI', status.ai_mode === 'local' ? 'Real AI on this computer' : 'Fake AI (a beep)']);
  if (typeof status.spoken_suffix === 'string')
    rows.push(['Said after every name', suffixText(status.spoken_suffix)]);
  rows.push([
    'Higher quality lip sync',
    status.lipsync_high_available ? 'Available for demo data' : 'Not set up',
  ]);
  return rows;
}

function limitRows(limits: SystemLimits): Row[] {
  const shortest = formatDuration(limits.min_video_seconds);
  return [
    [
      'Template video',
      `${shortest} to ${formatDuration(limits.max_video_seconds)}, up to ${formatNumber(limits.max_video_mb)} MB`,
    ],
    ['Rows in one sheet', `Up to ${formatNumber(limits.max_sheet_rows)}`],
    ['Length of a name', `Up to ${limits.max_name_characters} characters`],
    ['Deleted videos and unused drafts are removed after', `${limits.retention_days} days`],
  ];
}

function healthRows(status: SystemStatus): Row[] {
  return [
    ['Video worker', status.worker_alive ? 'Running' : 'Not running'],
    ['Job queue', status.redis_ok ? 'Connected' : 'Not reachable'],
    ['Jobs waiting', status.queue_depth === null ? '-' : formatNumber(status.queue_depth)],
  ];
}

function Card({ title, rows }: { title: string; rows: Row[] }) {
  return (
    <section className="rounded-card border bg-card p-5">
      <h2 className="mb-2 font-semibold">{title}</h2>
      <dl>
        {rows.map(([label, value]) => (
          <div key={label} className="flex flex-wrap justify-between gap-x-6 border-t py-2 text-sm">
            <dt className="text-muted">{label}</dt>
            <dd className="font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

/** What the app is set to now. Read only: the values come from the server's .env file. */
export function SettingsPage() {
  const query = useSystemStatus();
  if (query.isPending) return <Skeleton className="h-72" />;
  if (query.isError)
    return <ErrorState title="Could not load settings" onRetry={() => void query.refetch()} />;
  const status = query.data;
  return (
    <div className="max-w-3xl space-y-4">
      <Card title="Videos" rows={videoRows(status)} />
      {status.limits && <Card title="Limits" rows={limitRows(status.limits)} />}
      <Card title="Health" rows={healthRows(status)} />
      <section className="rounded-card border bg-card p-5 text-sm">
        <h2 className="mb-2 text-base font-semibold">Change a setting</h2>
        <p>
          Settings are kept in the <code>.env</code> file in the project folder, not in the browser.
          For example, <code>VIDGEN_SPOKEN_SUFFIX</code> is what the voice says after every name;
          leave it empty to say only the name. Then run <code>scripts/dev_down.sh</code> and{' '}
          <code>scripts/dev_up.sh</code>.
        </p>
      </section>
    </div>
  );
}
