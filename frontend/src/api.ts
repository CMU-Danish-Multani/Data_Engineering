import { useEffect, useState } from 'react';

// Keep credentials on the backend. Vite forwards same-origin /api requests.
export async function get<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api${path}`, { signal });
  if (!response.ok) {
    throw new Error(response.status === 503
      ? 'The database is unavailable. Check the backend connection and migrations.'
      : `Could not load dashboard data (HTTP ${response.status}).`);
  }
  return response.json() as Promise<T>;
}

export function useApi<T>(path: string) {
  const [state, setState] = useState<{ path: string; data?: T; error?: string }>({ path: '' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setState({ path });
    get<T>(path, controller.signal).then(data => {
      if (!controller.signal.aborted) setState({ path, data });
    }).catch(error => {
      if (!controller.signal.aborted) setState({ path, error: error instanceof TypeError
        ? 'Cannot reach the API. Start the FastAPI server on port 8000, then retry.' : String(error.message) });
    });
    return () => controller.abort();
  }, [path, attempt]);
  const current = state.path === path ? state : { path };
  return { ...current, loading: current.data === undefined && !current.error,
    retry: () => setAttempt(n => n + 1) };
}
