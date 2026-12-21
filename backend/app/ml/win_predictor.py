"""Time-aware Chase Win Predictor (chronological season split, zero future leakage)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, f1_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


class ChaseWinPredictor:
    """Predicts 2nd-innings chase win probability using target & Powerplay (overs 1-6) state."""

    def __init__(self) -> None:
        self._cached_key: str | None = None
        self._best_model: Pipeline | None = None
        self._summary: dict[str, Any] = {}
        self._venue_avg_map: dict[str, float] = {}
        self._global_avg: float = 165.0

    def train_and_evaluate(self, matches: pd.DataFrame, key: str, is_synthetic: bool) -> dict[str, Any]:
        if self._cached_key == key and self._summary:
            return self._summary

        if len(matches) < 40:
            return {"available": False, "reason": "Insufficient matches (<40) for chronological ML split."}

        work = matches.sort_values(["season", "match_id"]).copy()
        seasons = sorted(work["season"].unique().tolist())
        if len(seasons) < 3:
            return {"available": False, "reason": "Need at least 3 seasons for chronological split."}

        # Chronological split: earliest ~80% of seasons for train, latest ~20% for test
        cut_season = seasons[max(1, int(len(seasons) * 0.80)) - 1]
        train_df = work[work["season"] <= cut_season].copy()
        test_df = work[work["season"] > cut_season].copy()

        if len(train_df) < 20 or len(test_df) < 10:
            return {"available": False, "reason": "Insufficient train/test match counts."}

        # Compute venue avg 1st-innings score strictly on training seasons to prevent target leakage!
        self._global_avg = float(train_df["innings1_runs"].mean())
        self._venue_avg_map = train_df.groupby("venue")["innings1_runs"].mean().to_dict()

        for df_part in (train_df, test_df):
            df_part["venue_avg_1st_inn"] = df_part["venue"].map(self._venue_avg_map).fillna(self._global_avg)
            df_part["target_minus_venue_avg"] = df_part["innings1_runs"] - df_part["venue_avg_1st_inn"]
            df_part["req_rate_after_pp"] = np.maximum(
                0.0, (df_part["innings1_runs"] + 1 - df_part["pp2_runs"]) / 14.0
            )

        features = [
            "innings1_runs",
            "target_minus_venue_avg",
            "pp2_runs",
            "pp2_wickets",
            "pp2_run_rate",
            "req_rate_after_pp",
        ]
        X_train, y_train = train_df[features], train_df["chased_won"].values
        X_test, y_test = test_df[features], test_df["chased_won"].values

        lr = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=42))])
        rf = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", RandomForestClassifier(n_estimators=150, max_depth=6, min_samples_leaf=5, random_state=42)),
            ]
        )
        lr.fit(X_train, y_train)
        rf.fit(X_train, y_train)

        results = []
        best_auc = -1.0
        for name, pipe in [("Logistic Regression (Baseline)", lr), ("Random Forest", rf)]:
            prob = pipe.predict_proba(X_test)[:, 1]
            pred = (prob >= 0.5).astype(int)
            auc = float(roc_auc_score(y_test, prob)) if len(np.unique(y_test)) > 1 else 0.5
            results.append(
                {
                    "model": name,
                    "accuracy": round(float(accuracy_score(y_test, pred)), 4),
                    "f1_score": round(float(f1_score(y_test, pred, zero_division=0)), 4),
                    "roc_auc": round(auc, 4),
                    "brier_score": round(float(brier_score_loss(y_test, prob)), 4),
                }
            )
            if auc > best_auc:
                best_auc = auc
                self._best_model = pipe

        self._cached_key = key
        self._summary = {
            "available": True,
            "is_synthetic_warning": is_synthetic,
            "split_info": {
                "train_seasons": f"{int(train_df['season'].min())}–{int(train_df['season'].max())} ({len(train_df)} matches)",
                "test_seasons": f"{int(test_df['season'].min())}–{int(test_df['season'].max())} ({len(test_df)} matches)",
            },
            "features_used": features,
            "models": results,
            "venues": sorted(work["venue"].unique().tolist()),
        }
        return self._summary

    def predict(self, matches: pd.DataFrame, key: str, is_synthetic: bool, venue: str, innings1_runs: int, pp_runs: int, pp_wickets: int) -> dict[str, Any]:
        summary = self.train_and_evaluate(matches, key, is_synthetic)
        if not summary.get("available") or self._best_model is None:
            return {"available": False, "reason": summary.get("reason", "Unavailable")}

        v_avg = self._venue_avg_map.get(venue, self._global_avg)
        row = pd.DataFrame(
            [
                {
                    "innings1_runs": innings1_runs,
                    "target_minus_venue_avg": innings1_runs - v_avg,
                    "pp2_runs": pp_runs,
                    "pp2_wickets": pp_wickets,
                    "pp2_run_rate": round(pp_runs / 6.0, 2),
                    "req_rate_after_pp": max(0.0, (innings1_runs + 1 - pp_runs) / 14.0),
                }
            ]
        )
        prob = float(self._best_model.predict_proba(row)[0, 1])
        return {
            "available": True,
            "chase_win_probability_pct": round(prob * 100.0, 2),
            "defend_win_probability_pct": round((1.0 - prob) * 100.0, 2),
            "venue_avg_1st_inn": round(v_avg, 1),
        }


_PREDICTOR = ChaseWinPredictor()


def get_win_predictor() -> ChaseWinPredictor:
    return _PREDICTOR
