import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { apiFetch } from '../../api/client';

const CHECK_DELAY_MS = 300;
const MAX_CHARS = 60;

interface NameCheck {
  available: boolean;
  suggestions: string[];
}

/** Ask the server, shortly after typing stops, whether another template has this name. */
export function useNameCheck(value: string, templateId?: string) {
  const [name, setName] = useState('');
  useEffect(() => {
    const timer = setTimeout(() => setName(value.trim()), CHECK_DELAY_MS);
    return () => clearTimeout(timer);
  }, [value]);
  const query = useQuery({
    queryKey: ['templates', 'display-name', name, templateId],
    queryFn: () => {
      const params = new URLSearchParams({ name });
      if (templateId) params.set('template_id', templateId);
      return apiFetch<NameCheck>(`/templates/display-name?${params.toString()}`);
    },
    enabled: name !== '',
  });
  // An answer about an earlier spelling says nothing about what is typed now.
  const current = name !== '' && name === value.trim() ? query.data : undefined;
  return {
    taken: current?.available === false,
    suggestions: current?.suggestions ?? [],
  };
}

interface Props {
  value: string;
  onChange: (value: string) => void;
  /** The template being renamed, whose own name does not count as taken. */
  templateId?: string;
}

/** The unique dropdown name, with free names to click when the typed one is taken. */
export function DisplayNameField({ value, onChange, templateId }: Props) {
  const { taken, suggestions } = useNameCheck(value, templateId);
  const id = templateId ? `display-name-${templateId}` : 'display-name';
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-semibold">
        Name in the dropdown
      </label>
      <input
        id={id}
        type="text"
        value={value}
        maxLength={MAX_CHARS}
        aria-invalid={taken}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-tile border px-3 py-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald"
      />
      {taken ? (
        <div className="mt-1 text-sm" role="status">
          <p className="font-semibold text-status-failed">This name is taken. Try one of these:</p>
          <div className="mt-1 flex flex-wrap gap-2">
            {suggestions.map((name) => (
              <button
                key={name}
                type="button"
                onClick={() => onChange(name)}
                className="rounded-full border px-3 py-0.5 font-semibold hover:bg-mint"
              >
                {name}
              </button>
            ))}
          </div>
        </div>
      ) : (
        <p className="mt-1 text-sm text-muted">
          Shown when you choose a template. Each name must be different.
        </p>
      )}
    </div>
  );
}
