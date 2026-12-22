import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { ApiError, apiFetch } from '../../api/client';
import type { Template } from '../../api/types';
import { templateLabel } from '../../format';
import { DisplayNameField, useNameCheck } from './DisplayNameField';

const BUTTON =
  'rounded-full border px-4 py-1.5 text-sm font-semibold hover:bg-mint disabled:opacity-50';

function RenameForm({ template, onDone }: { template: Template; onDone: () => void }) {
  const client = useQueryClient();
  const [name, setName] = useState(templateLabel(template));
  const { taken } = useNameCheck(name, template.id);
  const save = useMutation({
    mutationFn: () =>
      apiFetch(`/templates/${template.id}/display-name`, {
        method: 'PUT',
        body: JSON.stringify({ display_name: name.trim() }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ['templates'] });
      onDone();
    },
  });
  return (
    <form
      className="mt-3 space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <DisplayNameField value={name} onChange={setName} templateId={template.id} />
      {save.error && (
        <p role="alert" className="text-sm font-semibold text-status-failed">
          {save.error instanceof ApiError ? save.error.message : 'Something went wrong.'}
        </p>
      )}
      <div className="flex gap-2">
        <button type="submit" className={BUTTON} disabled={!name.trim() || taken || save.isPending}>
          Save name
        </button>
        <button type="button" className={BUTTON} onClick={onDone}>
          Cancel
        </button>
      </div>
    </form>
  );
}

/** A button on a template card that opens the dropdown-name form. */
export function RenameTemplate({ template }: { template: Template }) {
  const [open, setOpen] = useState(false);
  if (open) return <RenameForm template={template} onDone={() => setOpen(false)} />;
  return (
    <button type="button" className={`${BUTTON} mt-3`} onClick={() => setOpen(true)}>
      Rename template
    </button>
  );
}
