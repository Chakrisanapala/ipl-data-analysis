"""Unit & integration tests for CricIntel analytics, SQL safety, time-aware ML, and API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.analytics.cricket import (
    compute_matchup,
    compute_overview,
    compute_player_leaderboards,
    compute_venue_and_stats,
)
from backend.app.database.duckdb_engine import (
    SAVED_CRICKET_QUERIES,
    execute_cricket_sql,
    validate_readonly_sql,
)
from backend.app.main import app
from backend.app.ml.win_predictor import ChaseWinPredictor
from backend.app.services.data_service import get_cricket_repo


def test_overview_phases_and_matchup():
    ds = get_cricket_repo().get_data(force_synthetic=True)
    ov = compute_overview(ds.deliveries, ds.matches)
    assert ov["kpis"]["matches"] == 160
    assert len(ov["phase_summary"]) == 3

    pl = compute_player_leaderboards(ds.deliveries, min_balls_bat=50, min_balls_bowl=50)
    assert len(pl["batters"]) > 0
    assert len(pl["bowlers"]) > 0

    mu = compute_matchup(ds.deliveries, pl["batters"][0]["player"], pl["bowlers"][0]["player"])
    assert "available" in mu

    ven = compute_venue_and_stats(ds.matches, ds.deliveries)
    assert len(ven["venues"]) > 0
    assert len(ven["hypothesis_tests"]) >= 1


def test_sql_safety_and_saved_queries():
    ds = get_cricket_repo().get_data(force_synthetic=True)
    for bad in ["DROP TABLE deliveries", "COPY deliveries TO 'x.csv'", "SELECT 1; DELETE FROM matches"]:
        with pytest.raises(ValueError):
            validate_readonly_sql(bad)

    for q in SAVED_CRICKET_QUERIES:
        res = execute_cricket_sql(ds.deliveries, ds.matches, q["sql"], limit=20)
        assert res["row_count"] >= 0


def test_time_aware_chase_win_ml():
    ds = get_cricket_repo().get_data(force_synthetic=True)
    pred = ChaseWinPredictor()
    summary = pred.train_and_evaluate(ds.matches, "syn_test", True)
    assert summary["available"] is True
    assert len(summary["models"]) == 2
    out = pred.predict(ds.matches, "syn_test", True, summary["venues"][0], 175, 55, 1)
    assert 0.0 <= out["chase_win_probability_pct"] <= 100.0


def test_api_endpoints():
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/overview").status_code == 200
        assert client.get("/api/players").status_code == 200
        assert client.get("/api/venues").status_code == 200
        assert client.get("/api/ml/chase-win/summary").status_code == 200
        assert client.get("/api/export/matches.csv").status_code == 200
        assert client.post("/api/sql/execute", json={"query": "SELECT COUNT(*) AS n FROM matches"}).status_code == 200
        assert client.post("/api/sql/execute", json={"query": "DROP TABLE matches"}).status_code == 400
