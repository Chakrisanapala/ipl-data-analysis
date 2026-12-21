import React, { useEffect, useState } from 'react';
import {
  Activity,
  Award,
  Crosshair,
  Database,
  Download,
  MapPin,
  Moon,
  Play,
  Sun,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from './services/api';

type Tab = 'overview' | 'players' | 'matchup' | 'venues' | 'ml' | 'sql';

export default function App() {
  const [tab, setTab] = useState<Tab>('overview');
  const [dark, setDark] = useState(true);
  const [health, setHealth] = useState<any>(null);
  const [filterOpts, setFilterOpts] = useState<any>(null);
  const [team, setTeam] = useState('');
  const [venue, setVenue] = useState('');
  const [seasonMin, setSeasonMin] = useState<number | undefined>();
  const [seasonMax, setSeasonMax] = useState<number | undefined>();

  const [ov, setOv] = useState<any>(null);
  const [pl, setPl] = useState<any>(null);
  const [ven, setVen] = useState<any>(null);
  const [ml, setMl] = useState<any>(null);

  // Matchup state
  const [batter, setBatter] = useState('V Kohli');
  const [bowler, setBowler] = useState('JJ Bumrah');
  const [matchupRes, setMatchupRes] = useState<any>(null);

  // ML Predictor state
  const [predVenue, setPredVenue] = useState('');
  const [inn1, setInn1] = useState(175);
  const [ppRuns, setPpRuns] = useState(52);
  const [ppWkts, setPpWkts] = useState(1);
  const [predRes, setPredRes] = useState<any>(null);

  // SQL state
  const [sqlExamples, setSqlExamples] = useState<any[]>([]);
  const [sqlQuery, setSqlQuery] = useState('');
  const [sqlRes, setSqlRes] = useState<any>(null);
  const [sqlErr, setSqlErr] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  useEffect(() => {
    (async () => {
      const [h, f, sq, mSum] = await Promise.all([
        api.health(),
        api.filters(),
        api.sqlExamples(),
        api.mlSummary(),
      ]);
      setHealth(h);
      setFilterOpts(f);
      setSeasonMin(f.min_season);
      setSeasonMax(f.max_season);
      if (f.top_batters?.length) setBatter(f.top_batters[0]);
      if (f.top_bowlers?.length) setBowler(f.top_bowlers[0]);
      if (f.venues?.length) setPredVenue(f.venues[0]);
      setSqlExamples(sq.queries || []);
      if (sq.queries?.length) setSqlQuery(sq.queries[0].sql);
      setMl(mSum);
    })();
  }, []);

  useEffect(() => {
    api.overview(seasonMin, seasonMax, team, venue).then(setOv);
    api.players(seasonMin, seasonMax, team).then(setPl);
    api.venues(seasonMin, seasonMax).then(setVen);
  }, [seasonMin, seasonMax, team, venue]);

  const tabs: { id: Tab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: 'overview', label: 'Season & Phases', icon: Activity },
    { id: 'players', label: 'Batting & Bowling', icon: Award },
    { id: 'matchup', label: 'Batter vs Bowler', icon: Crosshair },
    { id: 'venues', label: 'Venues & Stats Lab', icon: MapPin },
    { id: 'ml', label: 'Chase Win ML', icon: TrendingUp },
    { id: 'sql', label: 'DuckDB SQL', icon: Database },
  ];

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      <header className="border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 px-6 py-3.5">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-base font-bold tracking-tight flex items-center gap-2">
              <span className="h-3 w-3 rounded-full bg-emerald-500 inline-block" />
              CricIntel — IPL Cricket Analytics & Strategy Intelligence
            </h1>
            <p className="text-[11px] text-slate-500">
              {health ? `${health.dataset_name} · ${health.matches.toLocaleString()} matches · ${health.deliveries.toLocaleString()} deliveries` : 'Loading...'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {filterOpts && (
              <>
                <select value={team} onChange={(e) => setTeam(e.target.value)} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs">
                  <option value="">All Teams</option>
                  {filterOpts.teams.map((t: string) => <option key={t} value={t}>{t}</option>)}
                </select>
                <select value={venue} onChange={(e) => setVenue(e.target.value)} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs max-w-[200px]">
                  <option value="">All Venues</option>
                  {filterOpts.venues.map((v: string) => <option key={v} value={v}>{v}</option>)}
                </select>
              </>
            )}
            <a href={api.exportMatchesUrl(seasonMin, seasonMax, team, venue)} className="inline-flex items-center gap-1 rounded-lg border border-slate-300 dark:border-slate-700 px-2.5 py-1.5 text-xs">
              <Download className="h-3.5 w-3.5" /> Matches CSV
            </a>
            <button onClick={() => setDark((d) => !d)} className="p-2 rounded-lg border border-slate-300 dark:border-slate-700 cursor-pointer">
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </div>

        <nav className="max-w-7xl mx-auto flex flex-wrap gap-1.5 mt-4">
          {tabs.map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium cursor-pointer ${
                  tab === t.id ? 'bg-emerald-600 text-white' : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900'
                }`}
              >
                <Icon className="h-3.5 w-3.5" /> {t.label}
              </button>
            );
          })}
        </nav>
      </header>

      <main className="max-w-7xl mx-auto p-6 space-y-6">
        {tab === 'overview' && ov && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Matches Analyzed</div>
                <div className="text-2xl font-bold mt-1">{ov.kpis.matches?.toLocaleString()}</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Avg 1st Innings Score</div>
                <div className="text-2xl font-bold mt-1">{ov.kpis.avg_1st_innings}</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Chasing Win %</div>
                <div className="text-2xl font-bold mt-1 text-emerald-500">{ov.kpis.chase_win_pct}%</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
                <div className="text-xs text-slate-500">Total Sixes Hit</div>
                <div className="text-2xl font-bold mt-1">{ov.kpis.total_sixes?.toLocaleString()}</div>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
                <h2 className="text-sm font-semibold mb-3">Season Scoring Evolution (Avg 1st vs 2nd Innings)</h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={ov.season_trends}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis dataKey="season" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} domain={['auto', 'auto']} />
                      <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', fontSize: 12 }} />
                      <Line type="monotone" dataKey="avg_1st_inn" name="1st Inn Avg" stroke="#10b981" strokeWidth={2} />
                      <Line type="monotone" dataKey="avg_2nd_inn" name="2nd Inn Avg" stroke="#38bdf8" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
                <h2 className="text-sm font-semibold mb-3">Phase Run Rate (Powerplay / Middle / Death)</h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={ov.phase_summary}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis dataKey="phase" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', fontSize: 12 }} />
                      <Bar dataKey="run_rate" name="Run Rate" fill="#059669" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
              <h2 className="text-sm font-semibold mb-3">Franchise Win Percentage (Min 10 Matches)</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                    <tr><th className="py-2">Team</th><th className="py-2 text-right">Matches</th><th className="py-2 text-right">Wins</th><th className="py-2 text-right">Win %</th></tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                    {ov.team_standings.map((t: any) => (
                      <tr key={t.team}><td className="py-2 font-medium">{t.team}</td><td className="py-2 text-right">{t.matches}</td><td className="py-2 text-right">{t.wins}</td><td className="py-2 text-right font-semibold text-emerald-500">{t.win_pct}%</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === 'players' && pl && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
              <h2 className="text-sm font-semibold mb-3">Top Run Scorers</h2>
              <div className="overflow-x-auto max-h-96">
                <table className="w-full text-xs text-left">
                  <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                    <tr><th className="py-2">Batter</th><th className="py-2 text-right">Runs</th><th className="py-2 text-right">SR</th><th className="py-2 text-right">Avg</th><th className="py-2 text-right">6s</th></tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                    {pl.batters.map((b: any) => (
                      <tr key={b.player}><td className="py-2 font-medium">{b.player}</td><td className="py-2 text-right font-semibold">{b.runs}</td><td className="py-2 text-right">{b.strike_rate}</td><td className="py-2 text-right">{b.average}</td><td className="py-2 text-right">{b.sixes}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
              <h2 className="text-sm font-semibold mb-3">Top Wicket Takers</h2>
              <div className="overflow-x-auto max-h-96">
                <table className="w-full text-xs text-left">
                  <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                    <tr><th className="py-2">Bowler</th><th className="py-2 text-right">Wkts</th><th className="py-2 text-right">Econ</th><th className="py-2 text-right">Dot %</th><th className="py-2 text-right">SR</th></tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                    {pl.bowlers.map((b: any) => (
                      <tr key={b.player}><td className="py-2 font-medium">{b.player}</td><td className="py-2 text-right font-semibold">{b.wickets}</td><td className="py-2 text-right">{b.economy}</td><td className="py-2 text-right">{b.dot_pct}%</td><td className="py-2 text-right">{b.bowling_sr}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === 'matchup' && filterOpts && (
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4">
            <h2 className="text-sm font-semibold">Head-to-Head Batter vs Bowler Matchup</h2>
            <div className="flex flex-wrap gap-3">
              <select value={batter} onChange={(e) => setBatter(e.target.value)} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs">
                {filterOpts.top_batters.map((b: string) => <option key={b} value={b}>{b}</option>)}
              </select>
              <select value={bowler} onChange={(e) => setBowler(e.target.value)} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-3 py-1.5 text-xs">
                {filterOpts.top_bowlers.map((b: string) => <option key={b} value={b}>{b}</option>)}
              </select>
              <button onClick={() => api.matchup(batter, bowler).then(setMatchupRes)} className="rounded-lg bg-emerald-600 text-white px-4 py-1.5 text-xs font-medium cursor-pointer">
                Analyze Matchup
              </button>
            </div>
            {matchupRes && (
              matchupRes.available ? (
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs pt-2">
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">Balls: <strong>{matchupRes.balls}</strong></div>
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">Runs: <strong>{matchupRes.runs}</strong></div>
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">Dismissals: <strong className="text-rose-500">{matchupRes.dismissals}</strong></div>
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">Strike Rate: <strong>{matchupRes.strike_rate}</strong></div>
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">Dot %: <strong>{matchupRes.dot_pct}%</strong></div>
                </div>
              ) : <p className="text-xs text-slate-500">{matchupRes.reason}</p>
            )}
          </div>
        )}

        {tab === 'venues' && ven && (
          <div className="space-y-6">
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
              <h2 className="text-sm font-semibold mb-3">Venue Scoring & Chase Advantage</h2>
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <tr><th className="py-2">Venue</th><th className="py-2 text-right">Matches</th><th className="py-2 text-right">Avg 1st Inn</th><th className="py-2 text-right">Chase Win %</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {ven.venues.map((v: any) => (
                    <tr key={v.venue}><td className="py-2 font-medium">{v.venue}</td><td className="py-2 text-right">{v.matches}</td><td className="py-2 text-right">{v.avg_1st_inn}</td><td className="py-2 text-right font-semibold">{v.chase_win_pct}%</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="space-y-3">
              {ven.hypothesis_tests.map((t: any) => (
                <div key={t.name} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 text-xs">
                  <div className="font-semibold">{t.name}</div>
                  <div className="text-slate-500 mt-1">{t.hypothesis} · n={t.sample_size} · p={t.p_value}</div>
                  <div className="mt-1.5">{t.interpretation}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === 'ml' && ml && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5">
              <h2 className="text-sm font-semibold mb-2">Time-Aware Chase Win Evaluation</h2>
              <p className="text-[11px] text-slate-500 mb-3">Train: {ml.split_info?.train_seasons} · Test: {ml.split_info?.test_seasons}</p>
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <tr><th className="py-2">Model</th><th className="py-2 text-right">Acc</th><th className="py-2 text-right">F1</th><th className="py-2 text-right">ROC-AUC</th><th className="py-2 text-right">Brier</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {ml.models?.map((m: any) => (
                    <tr key={m.model}><td className="py-2 font-medium">{m.model}</td><td className="py-2 text-right">{m.accuracy}</td><td className="py-2 text-right">{m.f1_score}</td><td className="py-2 text-right font-semibold text-emerald-500">{m.roc_auc}</td><td className="py-2 text-right">{m.brier_score}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-3 text-xs">
              <h2 className="text-sm font-semibold">Powerplay Chase Win Simulator (After Over 6)</h2>
              <select value={predVenue} onChange={(e) => setPredVenue(e.target.value)} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5">
                {(ml.venues || []).map((v: string) => <option key={v} value={v}>{v}</option>)}
              </select>
              <div className="grid grid-cols-3 gap-2">
                <div><label className="text-slate-500">1st Inn Target</label><input type="number" value={inn1} onChange={(e) => setInn1(Number(e.target.value))} className="w-full rounded border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2 py-1" /></div>
                <div><label className="text-slate-500">PP Runs (0-6)</label><input type="number" value={ppRuns} onChange={(e) => setPpRuns(Number(e.target.value))} className="w-full rounded border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2 py-1" /></div>
                <div><label className="text-slate-500">PP Wickets</label><input type="number" value={ppWkts} onChange={(e) => setPpWkts(Number(e.target.value))} className="w-full rounded border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2 py-1" /></div>
              </div>
              <button onClick={() => api.mlPredict({ venue: predVenue, innings1_runs: inn1, pp_runs: ppRuns, pp_wickets: ppWkts }).then(setPredRes)} className="w-full rounded-lg bg-emerald-600 text-white py-2 font-medium cursor-pointer">
                Predict Chase Win Probability
              </button>
              {predRes?.available && (
                <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3 flex justify-between">
                  <span>Chase Win Prob: <strong className="text-emerald-500">{predRes.chase_win_probability_pct}%</strong></span>
                  <span>Venue Avg 1st Inn: <strong>{predRes.venue_avg_1st_inn}</strong></span>
                </div>
              )}
            </div>
          </div>
        )}

        {tab === 'sql' && (
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <select onChange={(e) => { const q = sqlExamples.find((x) => x.id === e.target.value); if (q) setSqlQuery(q.sql); }} className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 text-xs">
                {sqlExamples.map((q) => <option key={q.id} value={q.id}>{q.title}</option>)}
              </select>
              <button onClick={async () => { setSqlErr(null); try { setSqlRes(await api.sqlExecute(sqlQuery)); } catch (e: any) { setSqlErr(e.message); } }} className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 text-white px-3 py-1.5 text-xs font-medium cursor-pointer">
                <Play className="h-3.5 w-3.5" /> Run Query
              </button>
            </div>
            <textarea rows={6} value={sqlQuery} onChange={(e) => setSqlQuery(e.target.value)} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-950 text-slate-100 font-mono text-xs p-3" />
            {sqlErr && <div className="text-xs text-rose-500">{sqlErr}</div>}
            {sqlRes && (
              <div className="overflow-x-auto max-h-80 border border-slate-200 dark:border-slate-800 rounded-lg">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-100 dark:bg-slate-800"><tr>{sqlRes.columns.map((c: string) => <th key={c} className="py-2 px-3 font-mono">{c}</th>)}</tr></thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                    {sqlRes.rows.map((r: any, i: number) => <tr key={i}>{sqlRes.columns.map((c: string) => <td key={c} className="py-1.5 px-3">{String(r[c] ?? '')}</td>)}</tr>)}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
