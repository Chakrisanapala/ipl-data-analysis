"""Cricket Analytics Engine: Overview, Phases, Batting/Bowling, Venues, Matchups, and Stats."""

from __future__ import annotations

from typing import Any

import pandas as pd
from scipy import stats


def filter_cricket_data(
    deliveries: pd.DataFrame,
    matches: pd.DataFrame,
    season_min: int | None = None,
    season_max: int | None = None,
    team: str | None = None,
    venue: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply season, team, and venue filters consistently across deliveries and matches."""
    d_mask = pd.Series(True, index=deliveries.index)
    m_mask = pd.Series(True, index=matches.index)

    if season_min is not None:
        d_mask &= deliveries["season_year"] >= season_min
        m_mask &= matches["season"] >= season_min
    if season_max is not None:
        d_mask &= deliveries["season_year"] <= season_max
        m_mask &= matches["season"] <= season_max
    if team:
        d_mask &= (deliveries["batting_team"] == team) | (deliveries["bowling_team"] == team)
        m_mask &= (matches["team_bat_first"] == team) | (matches["team_chase"] == team)
    if venue:
        d_mask &= deliveries["venue"] == venue
        m_mask &= matches["venue"] == venue

    return deliveries.loc[d_mask].copy(), matches.loc[m_mask].copy()


def compute_overview(deliveries: pd.DataFrame, matches: pd.DataFrame) -> dict[str, Any]:
    """Compute core IPL KPIs, season scoring trends, and team win leaderboard."""
    if deliveries.empty or matches.empty:
        return {"kpis": {"matches": 0}, "season_trends": [], "team_standings": [], "phase_summary": []}

    total_matches = int(matches["match_id"].nunique())
    total_runs = int(deliveries["total_runs"].sum())
    total_wickets = int(deliveries["is_wicket"].sum())
    total_sixes = int(deliveries["is_six"].sum())
    total_fours = int(deliveries["is_four"].sum())
    avg_first_inn = round(float(matches["innings1_runs"].mean()), 1)
    chase_win_pct = round(float(matches["chased_won"].mean() * 100.0), 2)

    # Season trends
    season_grp = (
        matches.groupby("season", as_index=False)
        .agg(
            matches=("match_id", "count"),
            avg_1st_inn=("innings1_runs", "mean"),
            avg_2nd_inn=("innings2_runs", "mean"),
            chase_win_pct=("chased_won", lambda s: float(s.mean() * 100.0)),
        )
        .sort_values("season")
    )
    season_trends = [
        {
            "season": int(r["season"]),
            "matches": int(r["matches"]),
            "avg_1st_inn": round(float(r["avg_1st_inn"]), 1),
            "avg_2nd_inn": round(float(r["avg_2nd_inn"]), 1),
            "chase_win_pct": round(float(r["chase_win_pct"]), 1),
        }
        for _, r in season_grp.iterrows()
    ]

    # Team win %
    played = pd.concat([matches["team_bat_first"], matches["team_chase"]]).value_counts()
    wins = matches[matches["winner"] != "Tie/No Result"]["winner"].value_counts()
    team_standings = []
    for team_name, p_cnt in played.items():
        w_cnt = int(wins.get(team_name, 0))
        if p_cnt < 10:
            continue
        team_standings.append(
            {
                "team": str(team_name),
                "matches": int(p_cnt),
                "wins": w_cnt,
                "win_pct": round(w_cnt / int(p_cnt) * 100.0, 2),
            }
        )
    team_standings.sort(key=lambda x: x["win_pct"], reverse=True)

    # Phase summary
    phase_order = ["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"]
    p_grp = deliveries.groupby("phase", as_index=False).agg(
        runs=("total_runs", "sum"),
        balls=("is_legal_ball", "sum"),
        wickets=("is_wicket", "sum"),
        dots=("is_dot", "sum"),
        boundaries=("is_four", "sum"),
        sixes=("is_six", "sum"),
    )
    p_grp["phase"] = pd.Categorical(p_grp["phase"], categories=phase_order, ordered=True)
    p_grp = p_grp.sort_values("phase")
    phase_summary = []
    for _, r in p_grp.iterrows():
        balls = max(1, int(r["balls"]))
        phase_summary.append(
            {
                "phase": str(r["phase"]),
                "run_rate": round(float(r["runs"]) / (balls / 6.0), 2),
                "strike_rate": round(float(r["runs"]) / balls * 100.0, 1),
                "dot_pct": round(float(r["dots"]) / balls * 100.0, 1),
                "boundary_pct": round(float(r["boundaries"] + r["sixes"]) / balls * 100.0, 1),
                "balls_per_wicket": round(balls / max(1, int(r["wickets"])), 1),
            }
        )

    return {
        "kpis": {
            "matches": total_matches,
            "deliveries": int(len(deliveries)),
            "total_runs": total_runs,
            "total_wickets": total_wickets,
            "total_sixes": total_sixes,
            "total_fours": total_fours,
            "avg_1st_innings": avg_first_inn,
            "chase_win_pct": chase_win_pct,
        },
        "season_trends": season_trends,
        "team_standings": team_standings,
        "phase_summary": phase_summary,
    }


def compute_player_leaderboards(
    deliveries: pd.DataFrame, min_balls_bat: int = 150, min_balls_bowl: int = 120
) -> dict[str, Any]:
    """Compute qualified batting and bowling leaderboards."""
    if deliveries.empty:
        return {"batters": [], "bowlers": []}

    bat_grp = deliveries.groupby("striker", as_index=False).agg(
        matches=("match_id", "nunique"),
        runs=("runs_off_bat", "sum"),
        balls=("is_legal_ball", "sum"),
        fours=("is_four", "sum"),
        sixes=("is_six", "sum"),
        dots=("is_dot", "sum"),
        dismissals=("is_wicket", "sum"),
    )
    bat_q = bat_grp[bat_grp["balls"] >= min_balls_bat].sort_values("runs", ascending=False).head(25)
    batters = [
        {
            "player": str(r["striker"]),
            "matches": int(r["matches"]),
            "runs": int(r["runs"]),
            "balls": int(r["balls"]),
            "strike_rate": round(int(r["runs"]) / max(1, int(r["balls"])) * 100.0, 2),
            "average": round(int(r["runs"]) / max(1, int(r["dismissals"])), 2),
            "fours": int(r["fours"]),
            "sixes": int(r["sixes"]),
            "boundary_pct": round((int(r["fours"]) + int(r["sixes"])) / max(1, int(r["balls"])) * 100.0, 1),
        }
        for _, r in bat_q.iterrows()
    ]

    bowl_grp = deliveries.groupby("bowler", as_index=False).agg(
        matches=("match_id", "nunique"),
        balls=("is_legal_ball", "sum"),
        runs_conceded=("total_runs", "sum"),
        wickets=("bowler_wicket", "sum"),
        dots=("is_dot", "sum"),
    )
    bowl_q = bowl_grp[bowl_grp["balls"] >= min_balls_bowl].sort_values("wickets", ascending=False).head(25)
    bowlers = [
        {
            "player": str(r["bowler"]),
            "matches": int(r["matches"]),
            "overs": round(int(r["balls"]) / 6.0, 1),
            "wickets": int(r["wickets"]),
            "economy": round(int(r["runs_conceded"]) / max(1.0, int(r["balls"]) / 6.0), 2),
            "bowling_sr": round(int(r["balls"]) / max(1, int(r["wickets"])), 1),
            "dot_pct": round(int(r["dots"]) / max(1, int(r["balls"])) * 100.0, 1),
        }
        for _, r in bowl_q.iterrows()
    ]
    return {"batters": batters, "bowlers": bowlers}


def compute_matchup(deliveries: pd.DataFrame, batter: str, bowler: str) -> dict[str, Any]:
    """Compute head-to-head batter vs bowler matchup across overall & phases."""
    sub = deliveries[(deliveries["striker"] == batter) & (deliveries["bowler"] == bowler)]
    if sub.empty:
        return {"available": False, "reason": f"No deliveries found for {batter} vs {bowler}."}

    balls = int(sub["is_legal_ball"].sum())
    runs = int(sub["runs_off_bat"].sum())
    dismissals = int(sub["bowler_wicket"].sum())
    dots = int(sub["is_dot"].sum())
    fours = int(sub["is_four"].sum())
    sixes = int(sub["is_six"].sum())

    by_phase = []
    for ph, grp in sub.groupby("phase"):
        pb = max(1, int(grp["is_legal_ball"].sum()))
        pr = int(grp["runs_off_bat"].sum())
        by_phase.append(
            {
                "phase": str(ph),
                "balls": int(grp["is_legal_ball"].sum()),
                "runs": pr,
                "dismissals": int(grp["bowler_wicket"].sum()),
                "strike_rate": round(pr / pb * 100.0, 1),
            }
        )

    return {
        "available": True,
        "batter": batter,
        "bowler": bowler,
        "balls": balls,
        "runs": runs,
        "dismissals": dismissals,
        "strike_rate": round(runs / max(1, balls) * 100.0, 2),
        "average": round(runs / dismissals, 2) if dismissals > 0 else None,
        "dot_pct": round(dots / max(1, balls) * 100.0, 1),
        "fours": fours,
        "sixes": sixes,
        "by_phase": by_phase,
    }


def compute_venue_and_stats(matches: pd.DataFrame, deliveries: pd.DataFrame) -> dict[str, Any]:
    """Compute venue scoring/chase profiles and statistical hypothesis tests."""
    if matches.empty:
        return {"venues": [], "hypothesis_tests": []}

    v_grp = (
        matches.groupby("venue", as_index=False)
        .agg(
            matches=("match_id", "count"),
            avg_1st_inn=("innings1_runs", "mean"),
            chase_win_pct=("chased_won", lambda s: float(s.mean() * 100.0)),
        )
        .sort_values("matches", ascending=False)
        .head(15)
    )
    venues = [
        {
            "venue": str(r["venue"]),
            "matches": int(r["matches"]),
            "avg_1st_inn": round(float(r["avg_1st_inn"]), 1),
            "chase_win_pct": round(float(r["chase_win_pct"]), 1),
        }
        for _, r in v_grp.iterrows()
    ]

    # Statistical Test: Is overall chase win rate significantly different from 50% (Binomial test)?
    n_decided = int((matches["chased_won"] + matches["defended_won"]).sum())
    chase_wins = int(matches["chased_won"].sum())
    tests = []
    if n_decided >= 20:
        res = stats.binomtest(chase_wins, n_decided, p=0.5, alternative="two-sided")
        tests.append(
            {
                "name": "Exact Binomial Test: Chasing vs. Defending Win Proportion",
                "hypothesis": "H0: P(Chasing team wins) = 0.50",
                "sample_size": n_decided,
                "observed_pct": round(chase_wins / n_decided * 100.0, 2),
                "p_value": float(f"{res.pvalue:.4e}"),
                "interpretation": (
                    f"Chasing teams won {chase_wins}/{n_decided} ({chase_wins / n_decided * 100:.1f}%) decided matches. "
                    + ("Statistically different from 50% (p < 0.05)." if res.pvalue < 0.05 else "Not significantly different from 50% (p >= 0.05).")
                ),
            }
        )

    # Test 2: Kruskal-Wallis on Scoring Rate across Phases
    phase_groups = [
        g.groupby("match_id")["total_runs"].sum().values
        for _, g in deliveries.groupby("phase")
        if len(g) >= 30
    ]
    if len(phase_groups) == 3:
        h_stat, kw_p = stats.kruskal(*phase_groups)
        tests.append(
            {
                "name": "Kruskal-Wallis Test: Match Runs Across Phases (PP / Middle / Death)",
                "hypothesis": "H0: Phase run distributions per match are identical.",
                "sample_size": int(deliveries["match_id"].nunique()),
                "observed_pct": None,
                "p_value": float(f"{kw_p:.4e}"),
                "interpretation": f"H={h_stat:.2f}; phase scoring distributions differ significantly (p < 0.05)." if kw_p < 0.05 else "No significant difference.",
            }
        )

    return {"venues": venues, "hypothesis_tests": tests}
