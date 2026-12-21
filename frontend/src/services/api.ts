const BASE = import.meta.env.VITE_API_BASE_URL || '';

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, init);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try { msg = (await res.json()).detail || msg; } catch { /* ignore */ }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => req<any>('/api/health'),
  filters: () => req<any>('/api/filters'),
  overview: (sMin?: number, sMax?: number, team?: string, venue?: string) => {
    const p = new URLSearchParams();
    if (sMin) p.set('season_min', String(sMin));
    if (sMax) p.set('season_max', String(sMax));
    if (team) p.set('team', team);
    if (venue) p.set('venue', venue);
    return req<any>(`/api/overview?${p.toString()}`);
  },
  players: (sMin?: number, sMax?: number, team?: string) => {
    const p = new URLSearchParams();
    if (sMin) p.set('season_min', String(sMin));
    if (sMax) p.set('season_max', String(sMax));
    if (team) p.set('team', team);
    return req<any>(`/api/players?${p.toString()}`);
  },
  matchup: (batter: string, bowler: string) =>
    req<any>(`/api/matchup?batter=${encodeURIComponent(batter)}&bowler=${encodeURIComponent(bowler)}`),
  venues: (sMin?: number, sMax?: number) => {
    const p = new URLSearchParams();
    if (sMin) p.set('season_min', String(sMin));
    if (sMax) p.set('season_max', String(sMax));
    return req<any>(`/api/venues?${p.toString()}`);
  },
  sqlExamples: () => req<any>('/api/sql/examples'),
  sqlExecute: (query: string) =>
    req<any>('/api/sql/execute', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, limit: 200 }),
    }),
  mlSummary: () => req<any>('/api/ml/chase-win/summary'),
  mlPredict: (payload: { venue: string; innings1_runs: number; pp_runs: number; pp_wickets: number }) =>
    req<any>('/api/ml/chase-win/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  exportMatchesUrl: (sMin?: number, sMax?: number, team?: string, venue?: string) => {
    const p = new URLSearchParams();
    if (sMin) p.set('season_min', String(sMin));
    if (sMax) p.set('season_max', String(sMax));
    if (team) p.set('team', team);
    if (venue) p.set('venue', venue);
    return `${BASE}/api/export/matches.csv?${p.toString()}`;
  },
};
