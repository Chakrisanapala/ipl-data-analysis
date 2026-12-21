"""Sandboxed read-only DuckDB SQL workspace over IPL deliveries and matches."""

from __future__ import annotations

import re
import time
from typing import Any

import duckdb
import pandas as pd

FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|"
    r"COPY|EXPORT|IMPORT|INSTALL|LOAD|PRAGMA|CALL|EXECUTE|PREPARE|"
    r"READ_CSV|READ_CSV_AUTO|READ_PARQUET|READ_JSON|GLOB|SYSTEM|SHELL)\b",
    re.IGNORECASE,
)

SAVED_CRICKET_QUERIES: list[dict[str, str]] = [
    {
        "id": "top_batters",
        "title": "1. All-Time Top 15 Run Scorers (Min 200 Balls)",
        "sql": """SELECT
    striker AS batter,
    COUNT(DISTINCT match_id) AS matches,
    SUM(runs_off_bat) AS runs,
    SUM(is_legal_ball) AS balls,
    ROUND(SUM(runs_off_bat) * 100.0 / NULLIF(SUM(is_legal_ball), 0), 2) AS strike_rate,
    SUM(is_six) AS sixes
FROM deliveries
GROUP BY striker
HAVING SUM(is_legal_ball) >= 200
ORDER BY runs DESC
LIMIT 15;""",
    },
    {
        "id": "phase_scoring",
        "title": "2. Phase-Wise Scoring & Wicket Rates (PP / Middle / Death)",
        "sql": """SELECT
    phase,
    SUM(total_runs) AS runs,
    SUM(is_legal_ball) AS balls,
    ROUND(SUM(total_runs) * 6.0 / NULLIF(SUM(is_legal_ball), 0), 2) AS run_rate,
    ROUND(SUM(is_dot) * 100.0 / NULLIF(SUM(is_legal_ball), 0), 1) AS dot_pct,
    SUM(is_wicket) AS wickets
FROM deliveries
GROUP BY phase
ORDER BY run_rate DESC;""",
    },
    {
        "id": "venue_chase",
        "title": "3. Venue 1st-Innings Avg & Chase Win % (Min 15 Matches)",
        "sql": """SELECT
    venue,
    COUNT(*) AS matches,
    ROUND(AVG(innings1_runs), 1) AS avg_1st_inn,
    ROUND(AVG(chased_won) * 100.0, 1) AS chase_win_pct
FROM matches
GROUP BY venue
HAVING COUNT(*) >= 15
ORDER BY matches DESC
LIMIT 15;""",
    },
    {
        "id": "death_bowlers",
        "title": "4. Best Death-Over Bowlers (Overs 16-20, Min 120 Balls)",
        "sql": """SELECT
    bowler,
    SUM(is_legal_ball) AS balls,
    SUM(bowler_wicket) AS wickets,
    ROUND(SUM(total_runs) * 6.0 / NULLIF(SUM(is_legal_ball), 0), 2) AS economy,
    ROUND(SUM(is_dot) * 100.0 / NULLIF(SUM(is_legal_ball), 0), 1) AS dot_pct
FROM deliveries
WHERE over_num >= 16
GROUP BY bowler
HAVING SUM(is_legal_ball) >= 120
ORDER BY economy ASC, wickets DESC
LIMIT 15;""",
    },
    {
        "id": "season_orange_cap",
        "title": "5. Season-by-Season Top Run Scorer (Window RANK)",
        "sql": """WITH season_bat AS (
    SELECT
        season_year,
        striker,
        SUM(runs_off_bat) AS runs,
        RANK() OVER (PARTITION BY season_year ORDER BY SUM(runs_off_bat) DESC) AS rnk
    FROM deliveries
    GROUP BY season_year, striker
)
SELECT season_year, striker, runs
FROM season_bat
WHERE rnk = 1
ORDER BY season_year DESC;""",
    },
    {
        "id": "batter_vs_bowler_top",
        "title": "6. Most Frequent Batter-vs-Bowler Rivalries",
        "sql": """SELECT
    striker AS batter,
    bowler,
    SUM(is_legal_ball) AS balls,
    SUM(runs_off_bat) AS runs,
    SUM(bowler_wicket) AS dismissals,
    ROUND(SUM(runs_off_bat) * 100.0 / NULLIF(SUM(is_legal_ball), 0), 1) AS strike_rate
FROM deliveries
GROUP BY striker, bowler
HAVING SUM(is_legal_ball) >= 30
ORDER BY balls DESC
LIMIT 20;""",
    },
]


def validate_readonly_sql(query: str) -> str:
    cleaned = query.strip()
    if not cleaned:
        raise ValueError("SQL query cannot be empty.")
    no_trailing = cleaned.rstrip(";").strip()
    if ";" in no_trailing:
        raise ValueError("Multiple SQL statements are not allowed.")
    no_comments = re.sub(r"--.*?$|/\*.*?\*/", " ", no_trailing, flags=re.MULTILINE | re.DOTALL).strip()
    upper = no_comments.lstrip().upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise ValueError("Only read-only SELECT or WITH (CTE) queries are permitted.")
    m = FORBIDDEN_SQL.search(no_comments)
    if m:
        raise ValueError(f"Forbidden SQL operation: {m.group(1).upper()}")
    return no_trailing


def execute_cricket_sql(
    deliveries: pd.DataFrame, matches: pd.DataFrame, query: str, limit: int = 200
) -> dict[str, Any]:
    safe_sql = validate_readonly_sql(query)
    safe_limit = max(1, min(int(limit), 1000))
    t0 = time.perf_counter()
    con = duckdb.connect(database=":memory:")
    try:
        con.register("deliveries", deliveries)
        con.register("matches", matches)
        con.execute("SET enable_external_access = false;")
        df = con.execute(f"SELECT * FROM ({safe_sql}) AS _q LIMIT {safe_limit}").fetchdf()
    finally:
        con.close()
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    rows = df.where(pd.notna(df), None).to_dict(orient="records")
    return {"columns": list(df.columns), "rows": rows, "row_count": len(rows), "execution_time_ms": ms}
