"""Train a small regression model from historical Premier League team stats."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

from src.config import CONFIG_PATH, TRAINING_SEASON_IDS
from src.fetch_the_stats import get_premier_league_team_ids, get_team_season_stats

logger = logging.getLogger(__name__)
FEATURES = ("xG", "xGA", "shots", "shots_on_target")


def extraer_caracteristicas(stats: dict[str, Any]) -> dict[str, float]:
    """Select numeric predictors and the observed season BTTS rate as target."""
    row: dict[str, float] = {}
    for key in FEATURES:
        try:
            row[key] = float(stats.get(key, 0) or 0)
        except (TypeError, ValueError):
            row[key] = 0.0
    try:
        row["btts_percentage"] = min(max(float(stats.get("btts_percentage", 50)), 0.0), 100.0)
    except (TypeError, ValueError):
        row["btts_percentage"] = 50.0
    return row


def cargar_datos(season_ids=TRAINING_SEASON_IDS) -> pd.DataFrame:
    teams = get_premier_league_team_ids()
    records: list[dict[str, Any]] = []
    for season_id in season_ids:
        logger.info("Loading season %s", season_id)
        for name, team_id in teams.items():
            try:
                record = extraer_caracteristicas(get_team_season_stats(team_id, season_id, use_cache=True))
                record.update({"season_id": season_id, "team": name})
                records.append(record)
            except Exception:
                logger.exception("Could not load %s for %s", name, season_id)
    return pd.DataFrame.from_records(records)


def entrenar(df: pd.DataFrame) -> dict[str, float]:
    missing = set((*FEATURES, "btts_percentage")) - set(df.columns)
    if missing:
        raise ValueError(f"Training data is missing columns: {', '.join(sorted(missing))}")
    clean = df.loc[:, [*FEATURES, "btts_percentage"]].apply(pd.to_numeric, errors="coerce").dropna()
    if len(clean) < 8:
        raise ValueError(f"Not enough valid training rows: {len(clean)} (need at least 8)")
    if clean["btts_percentage"].nunique() < 2:
        raise ValueError("Training target must contain at least two distinct values")

    model = LinearRegression()
    model.fit(clean.loc[:, FEATURES], clean["btts_percentage"])
    predictions = model.predict(clean.loc[:, FEATURES])
    return {
        **{feature: round(float(coef), 6) for feature, coef in zip(FEATURES, model.coef_)},
        "intercept": round(float(model.intercept_), 6),
        "r2": round(float(r2_score(clean["btts_percentage"], predictions)), 4),
        "mae": round(float(mean_absolute_error(clean["btts_percentage"], predictions)), 2),
    }


def run_training(season_ids=TRAINING_SEASON_IDS, config_path=CONFIG_PATH) -> dict[str, Any]:
    df = cargar_datos(season_ids)
    if df.empty:
        raise RuntimeError("Training dataset is empty; check API credentials, season IDs and API availability")
    weights = entrenar(df)
    config = {
        "weights": weights,
        "threshold_percentage": 50.0,
        "features_used": list(FEATURES),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "season_ids": list(season_ids),
        "training_rows": int(len(df)),
        "note": "Historical team-season estimate; not a fixture-level match probability.",
    }
    config_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = config_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(config_path)
    logger.info("Saved model config to %s (R²=%s, MAE=%s)", config_path, weights["r2"], weights["mae"])
    return config


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_training()
