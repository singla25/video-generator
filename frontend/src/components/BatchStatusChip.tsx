import type { BatchState } from '../api/types';
import { StatusChip, type RowStatus } from './StatusChip';

/** Batch states in plain words, each with the row status whose colour it borrows. */
const STATES: Record<string, { label: string; like: RowStatus }> = {
  DRAFT: { label: 'Not started', like: 'QUEUED' },
  READY: { label: 'Ready', like: 'QUEUED' },
  RUNNING: { label: 'Running', like: 'PROCESSING' },
  PAUSED: { label: 'Paused', like: 'SKIPPED' },
  COMPLETED: { label: 'Completed', like: 'COMPLETED' },
  CANCELLED: { label: 'Cancelled', like: 'CANCELLED' },
  FAILED: { label: 'Failed', like: 'FAILED' },
};

/** Pill with the state of a whole batch. */
export function BatchStatusChip({ status }: { status: BatchState }) {
  const known = STATES[status];
  return <StatusChip status={known?.like ?? 'QUEUED'} label={known?.label ?? status} />;
}
