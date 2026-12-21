"""REST API endpoints for CricIntel."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.app.analytics.cricket import (
    compute_matchup,
    compute_overview,
    compute_player_leaderboards,
    compute_venue_and_stats,
    filter_cricket_data,
)
from backend.app.database.duckdb_engine import SAVED_CRICKET_QUERIES, execute_cricket_sql
from backend.app.ml.win_predictor import get_win_predictor
from backend.app.services.data_service import get_cricket_repo

router = APIRouter(prefix="/api")


class SQLRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    limit: int = Field(default=200, ge=1, le=1000)


class WinPredictRequest(BaseModel):
    venue: str
    innings1_runs: int = Field(..., ge=40, le=320)
    pp_runs: int = Field(..., ge=0, le=140)
    pp_wickets: int = Field(..., ge=0, le=10)


@router.get("/health")
def health() -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    return {
        "status": "healthy",
        "dataset_id": ds.dataset_id,
        "dataset_name": ds.dataset_name,
        "is_synthetic": ds.is_synthetic,
        "matches": int(ds.matches["match_id"].nunique()),
        "deliveries": int(len(ds.deliveries)),
    }


@router.get("/filters")
def get_filters() -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    seasons = sorted(ds.matches["season"].unique().tolist())
    teams = sorted(set(ds.matches["team_bat_first"].unique()) | set(ds.matches["team_chase"].unique()))
    venues = sorted(ds.matches["venue"].unique().tolist())
    batters = sorted(ds.deliveries["striker"].value_counts().head(60).index.tolist())
    bowlers = sorted(ds.deliveries["bowler"].value_counts().head(60).index.tolist())
    return {
        "min_season": int(min(seasons)),
        "max_season": int(max(seasons)),
        "teams": teams,
        "venues": venues,
        "top_batters": batters,
        "top_bowlers": bowlers,
    }


@router.get("/overview")
def overview(
    season_min: int | None = None,
    season_max: int | None = None,
    team: str | None = None,
    venue: str | None = None,
) -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    d, m = filter_cricket_data(ds.deliveries, ds.matches, season_min, season_max, team or None, venue or None)
    return compute_overview(d, m)


@router.get("/players")
def players(
    season_min: int | None = None,
    season_max: int | None = None,
    team: str | None = None,
    min_balls_bat: int = 150,
    min_balls_bowl: int = 120,
) -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    d, _ = filter_cricket_data(ds.deliveries, ds.matches, season_min, season_max, team or None, None)
    return compute_player_leaderboards(d, min_balls_bat=min_balls_bat, min_balls_bowl=min_balls_bowl)


@router.get("/matchup")
def matchup(batter: str, bowler: str) -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    return compute_matchup(ds.deliveries, batter=batter, bowler=bowler)


@router.get("/venues")
def venues(season_min: int | None = None, season_max: int | None = None) -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    d, m = filter_cricket_data(ds.deliveries, ds.matches, season_min, season_max, None, None)
    return compute_venue_and_stats(m, d)


@router.get("/sql/examples")
def sql_examples() -> dict[str, Any]:
    return {"queries": SAVED_CRICKET_QUERIES}


@router.post("/sql/execute")
def sql_execute(req: SQLRequest) -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    try:
        return execute_cricket_sql(ds.deliveries, ds.matches, req.query, limit=req.limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/ml/chase-win/summary")
def ml_summary() -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    return get_win_predictor().train_and_evaluate(ds.matches, ds.dataset_id, ds.is_synthetic)


@router.post("/ml/chase-win/predict")
def ml_predict(req: WinPredictRequest) -> dict[str, Any]:
    ds = get_cricket_repo().get_data()
    return get_win_predictor().predict(
        ds.matches, ds.dataset_id, ds.is_synthetic, req.venue, req.innings1_runs, req.pp_runs, req.pp_wickets
    )


@router.get("/export/matches.csv")
def export_matches_csv(
    season_min: int | None = None,
    season_max: int | None = None,
    team: str | None = None,
    venue: str | None = None,
) -> Response:
    ds = get_cricket_repo().get_data()
    _, m = filter_cricket_data(ds.deliveries, ds.matches, season_min, season_max, team or None, venue or None)
    return Response(
        content=m.to_csv(index=False).encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="cricintel_matches.csv"'},
    )
