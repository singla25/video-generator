import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, RotateCcw, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { ApiError, apiFetch, apiUrl } from '../api/client';
import type { Video, VideoList, VideoView } from '../api/types';
import { Pager } from '../components/Pager';
import { EmptyState, ErrorState, Skeleton } from '../components/states';
import { formatDate, hasDevanagari } from '../format';

const TABS: { view: VideoView; label: string; empty: string }[] = [
  { view: 'current', label: 'Current', empty: 'No videos yet' },
  { view: 'deleted', label: 'Deleted', empty: 'No deleted videos' },
];
const ACTION = 'inline-flex items-center gap-1.5 rounded-full border px-3 py-1 hover:bg-mint';

function VideoCard({ video, busy, onMove }: { video: Video; busy: boolean; onMove: () => void }) {
  const file = apiUrl(`/videos/${video.id}/file`);
  const binned = video.deleted_at !== null;
  const batch = video.batch_name ?? 'Batch';
  return (
    <li data-testid="video-card" className="space-y-2 rounded-card border bg-card p-4">
      <video
        src={file}
        controls
        preload="metadata"
        aria-label={`Video for ${video.name}`}
        className="aspect-video w-full rounded-tile bg-black"
      />
      <h2 className="font-semibold" lang={hasDevanagari(video.name) ? 'hi' : undefined}>
        {video.name}
      </h2>
      <p className="text-sm text-muted">
        {video.voter_id} ·{' '}
        {video.batch_available ? (
          <Link to={`/batches/${video.batch_id}`} className="underline">
            {batch}
          </Link>
        ) : (
          <span>{`${batch} (batch deleted)`}</span>
        )}
        {video.created_at && ` · ${formatDate(video.created_at)}`}
      </p>
      {video.purge_at && (
        <p className="text-sm text-muted">{`Removed for good after ${formatDate(video.purge_at)}`}</p>
      )}
      <div className="flex flex-wrap gap-2 text-sm font-semibold">
        <a href={file} download aria-label={`Download video for ${video.name}`} className={ACTION}>
          <Download aria-hidden="true" strokeWidth={1.5} className="size-4" />
          Download
        </a>
        <button
          type="button"
          disabled={busy}
          onClick={onMove}
          aria-label={`${binned ? 'Restore' : 'Delete'} video for ${video.name}`}
          className={`${ACTION} disabled:opacity-50 ${binned ? '' : 'text-status-failed'}`}
        >
          {binned ? (
            <RotateCcw aria-hidden="true" strokeWidth={1.5} className="size-4" />
          ) : (
            <Trash2 aria-hidden="true" strokeWidth={1.5} className="size-4" />
          )}
          {binned ? 'Restore' : 'Delete'}
        </button>
      </div>
    </li>
  );
}

/** One of the two lists, newest first, with paging. */
function VideoGrid({ view, empty }: { view: VideoView; empty: string }) {
  const [page, setPage] = useState(1);
  const client = useQueryClient();
  const query = useQuery({
    queryKey: ['videos', view, page],
    queryFn: () => apiFetch<VideoList>(`/videos?view=${view}&page=${page}`),
    placeholderData: keepPreviousData,
  });
  // A delete can be undone from the other list, so neither action asks first.
  const move = useMutation({
    mutationFn: (video: Video) =>
      video.deleted_at === null
        ? apiFetch(`/videos/${video.id}`, { method: 'DELETE' })
        : apiFetch(`/videos/${video.id}/restore`, { method: 'POST' }),
    onSettled: () =>
      Promise.all(['videos', 'rows'].map((key) => client.invalidateQueries({ queryKey: [key] }))),
  });

  if (query.isPending) return <Skeleton className="h-72" />;
  if (query.isError)
    return <ErrorState title="Could not load videos" onRetry={() => void query.refetch()} />;

  const { videos, page: current, total_pages: pages } = query.data;
  // The last video of a later page was moved away: step back instead of showing nothing.
  if (videos.length === 0 && current > 1) setPage(current - 1);
  return (
    <div className="space-y-4">
      {move.isError && (
        <p role="alert" className="text-sm text-status-failed">
          {move.error instanceof ApiError ? move.error.message : 'Something went wrong.'}
        </p>
      )}
      {videos.length === 0 ? (
        <EmptyState title={empty} />
      ) : (
        <>
          <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {videos.map((v) => (
              <VideoCard key={v.id} video={v} busy={move.isPending} onMove={() => move.mutate(v)} />
            ))}
          </ul>
          <Pager page={current} pages={pages} onPage={setPage} />
        </>
      )}
      {view === 'deleted' && (
        <p className="text-sm text-muted">
          {`Videos stay here for ${query.data.retention_days} days and can be restored until then.`}
        </p>
      )}
    </div>
  );
}

/** Every finished video, whatever happened to its batch or template. */
export function VideosPage() {
  const [view, setView] = useState<VideoView>('current');
  const active = TABS.find((t) => t.view === view) ?? TABS[0]!;
  return (
    <div className="space-y-4">
      <div role="tablist" aria-label="Videos" className="flex gap-2">
        {TABS.map((t) => (
          <button
            key={t.view}
            type="button"
            role="tab"
            id={`videos-${t.view}`}
            aria-selected={view === t.view}
            onClick={() => setView(t.view)}
            className={`rounded-full border px-4 py-1.5 text-sm font-semibold ${
              view === t.view ? 'bg-mint text-emerald' : 'text-muted hover:bg-mint'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div role="tabpanel" aria-labelledby={`videos-${view}`}>
        <VideoGrid key={view} view={view} empty={active.empty} />
      </div>
    </div>
  );
}
