"""Ball-by-ball and match-level IPL data ingestion, validation, and synthetic fallback."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from backend.app.core.config import RAW_DIR, TEAM_ALIASES


@dataclass
class CricketDataset:
    """Holds cleaned ball-by-ball deliveries and derived match-level summary."""

    dataset_id: str
    dataset_name: str
    is_synthetic: bool
    deliveries: pd.DataFrame
    matches: pd.DataFrame


def _normalize_team(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().replace(TEAM_ALIASES)


def _derive_matches_from_deliveries(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate ball-by-ball deliveries into match-level summaries (1st/2nd innings, winner, chase)."""
    inn = (
        df[df["innings"].isin([1, 2])]
        .groupby(["match_id", "innings"], as_index=False)
        .agg(
            season=("season_year", "first"),
            start_date=("start_date", "first"),
            venue=("venue", "first"),
            team=("batting_team", "first"),
            runs=("total_runs", "sum"),
            wickets=("is_wicket", "sum"),
            legal_balls=("is_legal_ball", "sum"),
        )
    )
    i1 = inn[inn["innings"] == 1].set_index("match_id")
    i2 = inn[inn["innings"] == 2].set_index("match_id")
    common = i1.index.intersection(i2.index)

    m = pd.DataFrame(
        {
            "match_id": common,
            "season": i1.loc[common, "season"].values,
            "start_date": i1.loc[common, "start_date"].values,
            "venue": i1.loc[common, "venue"].values,
            "team_bat_first": i1.loc[common, "team"].values,
            "team_chase": i2.loc[common, "team"].values,
            "innings1_runs": i1.loc[common, "runs"].values,
            "innings1_wickets": i1.loc[common, "wickets"].values,
            "innings2_runs": i2.loc[common, "runs"].values,
            "innings2_wickets": i2.loc[common, "wickets"].values,
        }
    )
    m["winner"] = np.where(
        m["innings2_runs"] > m["innings1_runs"],
        m["team_chase"],
        np.where(m["innings1_runs"] > m["innings2_runs"], m["team_bat_first"], "Tie/No Result"),
    )
    m["chased_won"] = (m["innings2_runs"] > m["innings1_runs"]).astype(int)
    m["defended_won"] = (m["innings1_runs"] > m["innings2_runs"]).astype(int)

    # Powerplay (overs 1..6) features for innings 2 (chase) for time-aware win prediction
    pp2 = (
        df[(df["innings"] == 2) & (df["over_num"] <= 6)]
        .groupby("match_id")
        .agg(
            pp2_runs=("total_runs", "sum"),
            pp2_wickets=("is_wicket", "sum"),
            pp2_balls=("is_legal_ball", "sum"),
        )
    )
    m = m.merge(pp2, on="match_id", how="left")
    m["pp2_runs"] = m["pp2_runs"].fillna(0).astype(int)
    m["pp2_wickets"] = m["pp2_wickets"].fillna(0).astype(int)
    m["pp2_balls"] = m["pp2_balls"].fillna(36).clip(lower=1).astype(int)
    m["pp2_run_rate"] = (m["pp2_runs"] / (m["pp2_balls"] / 6.0)).round(2)
    return m.sort_values(["season", "match_id"]).reset_index(drop=True)


def _clean_cricsheet_df(raw: pd.DataFrame) -> pd.DataFrame:
    """Standardize Cricsheet ball-by-ball CSV into CricIntel schema."""
    df = raw.copy()
    df["season_year"] = (
        df["season"].astype(str).str.extract(r"(\d{4})")[0].astype(int)
    )
    df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df["venue"] = df["venue"].astype(str).str.split(",").str[0].str.strip()
    df["batting_team"] = _normalize_team(df["batting_team"])
    df["bowling_team"] = _normalize_team(df["bowling_team"])

    for col in ("runs_off_bat", "extras", "wides", "noballs"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
        else:
            df[col] = 0

    df["total_runs"] = df["runs_off_bat"] + df["extras"]
    df["over_num"] = df["ball"].astype(float).astype(int) + 1  # Cricsheet 0.1 -> over 1
    df["phase"] = np.where(
        df["over_num"] <= 6,
        "Powerplay (1-6)",
        np.where(df["over_num"] <= 15, "Middle (7-15)", "Death (16-20)"),
    )
    df["is_legal_ball"] = ((df["wides"] == 0) & (df["noballs"] == 0)).astype(int)
    df["is_dot"] = ((df["total_runs"] == 0) & (df["is_legal_ball"] == 1)).astype(int)
    df["is_four"] = (df["runs_off_bat"] == 4).astype(int)
    df["is_six"] = (df["runs_off_bat"] == 6).astype(int)

    wt = df.get("wicket_type", pd.Series("", index=df.index)).fillna("").astype(str).str.strip()
    df["is_wicket"] = ((wt != "") & (~wt.isin(["retired hurt", "retired not out"]))).astype(int)
    df["bowler_wicket"] = (
        (df["is_wicket"] == 1) & (~wt.isin(["run out", "retired hurt", "retired out", "obstructing the field"]))
    ).astype(int)
    return df


def generate_synthetic_ipl_df(n_matches: int = 160, seed: int = 42) -> pd.DataFrame:
    """Generate realistic synthetic ball-by-ball IPL data (fallback/testing only)."""
    rng = np.random.default_rng(seed)
    teams = [
        "Mumbai Indians", "Chennai Super Kings", "Royal Challengers Bengaluru",
        "Kolkata Knight Riders", "Sunrisers Hyderabad", "Rajasthan Royals",
    ]
    venues = [
        "Wankhede Stadium", "M Chinnaswamy Stadium", "MA Chidambaram Stadium", "Eden Gardens",
    ]
    batters = ["V Kohli", "RG Sharma", "DA Warner", "MS Dhoni", "AB de Villiers", "SK Raina", "KL Rahul", "JC Buttler"]
    bowlers = ["JJ Bumrah", "SL Malinga", "YS Chahal", "R Ashwin", "SP Narine", "Rashid Khan", "B Kumar", "TA Boult"]

    rows: list[dict[str, Any]] = []
    for mid in range(1, n_matches + 1):
        season = 2016 + (mid % 9)
        t1, t2 = rng.choice(teams, size=2, replace=False)
        venue = str(rng.choice(venues))
        for inn, (bat_t, bowl_t) in enumerate([(t1, t2), (t2, t1)], start=1):
            for over in range(20):
                phase_lam = 1.35 if over < 6 else (1.15 if over < 15 else 1.65)
                bowler = str(bowlers[(over + inn) % len(bowlers)])
                for b in range(1, 7):
                    batter = str(batters[(over + b) % len(batters)])
                    probs = [0.36, 0.34, 0.08, 0.14, 0.08] if phase_lam < 1.5 else [0.30, 0.34, 0.08, 0.15, 0.13]
                    runs = int(rng.choice([0, 1, 2, 4, 6], p=probs))
                    wkt = "caught" if rng.random() < (0.045 if over < 15 else 0.085) else ""
                    rows.append(
                        {
                            "match_id": mid,
                            "season": str(season),
                            "start_date": f"{season}-04-{(mid % 28) + 1:02d}",
                            "venue": venue,
                            "innings": inn,
                            "ball": float(f"{over}.{b}"),
                            "batting_team": bat_t,
                            "bowling_team": bowl_t,
                            "striker": batter,
                            "bowler": bowler,
                            "runs_off_bat": runs,
                            "extras": 0,
                            "wides": 0,
                            "noballs": 0,
                            "wicket_type": wkt,
                        }
                    )
    return pd.DataFrame(rows)


class CricketDataRepo:
    """Singleton repository holding active IPL deliveries & match summaries."""

    def __init__(self) -> None:
        self._data: CricketDataset | None = None

    def get_data(self, force_synthetic: bool = False) -> CricketDataset:
        if self._data is not None and not force_synthetic:
            return self._data

        csv_path = RAW_DIR / "ipl_all_matches.csv"
        if csv_path.exists() and not force_synthetic:
            raw = pd.read_csv(csv_path, low_memory=False)
            clean = _clean_cricsheet_df(raw)
            matches = _derive_matches_from_deliveries(clean)
            self._data = CricketDataset(
                dataset_id="cricsheet_real",
                dataset_name="Cricsheet IPL Official Open Data",
                is_synthetic=False,
                deliveries=clean,
                matches=matches,
            )
            return self._data

        raw_syn = generate_synthetic_ipl_df()
        clean_syn = _clean_cricsheet_df(raw_syn)
        matches_syn = _derive_matches_from_deliveries(clean_syn)
        syn_ds = CricketDataset(
            dataset_id="synthetic_demo",
            dataset_name="Synthetic IPL Demo Dataset",
            is_synthetic=True,
            deliveries=clean_syn,
            matches=matches_syn,
        )
        if not force_synthetic:
            self._data = syn_ds
        return syn_ds


_REPO = CricketDataRepo()


def get_cricket_repo() -> CricketDataRepo:
    return _REPO
