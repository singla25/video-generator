import { useQueryClient } from '@tanstack/react-query';
import { LogOut } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError, apiFetch } from '../api/client';
import { LOGIN_PATH } from '../config';

/** Ends the session and forgets everything loaded, so the next person sees none of it. */
export function LogoutButton() {
  const navigate = useNavigate();
  const queries = useQueryClient();
  const [problem, setProblem] = useState<string | null>(null);

  async function logOut() {
    setProblem(null);
    try {
      await apiFetch('/auth/logout', { method: 'POST' });
    } catch (error) {
      setProblem(error instanceof ApiError ? error.message : 'Could not log out.');
      return;
    }
    navigate(LOGIN_PATH);
    queries.clear();
  }

  return (
    <>
      {problem && (
        <p role="alert" className="text-sm text-status-failed">
          {problem}
        </p>
      )}
      <button
        type="button"
        aria-label="Log out"
        title="Log out"
        onClick={() => void logOut()}
        className="grid size-9 place-items-center rounded-full bg-mint text-emerald"
      >
        <LogOut aria-hidden="true" strokeWidth={1.5} className="size-5" />
      </button>
    </>
  );
}
