"""Generate BTTS estimates for Premier League teams."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from src.config import CONFIG_PATH, CURRENT_SEASON_ID, OUTPUT_DIR
from src.fetch_the_stats import get_head_to_head, get_premier_league_team_ids, get_team_season_stats
from src.metrics import BTTSMetrics

logger = logging.getLogger(__name__)


def _load_config(path=CONFIG_PATH) -> dict[str, Any]:
    if not path.is_file():
        logger.warning("No trained config at %s; using transparent heuristic defaults", path)
        return {}
    try:
        with path.open(encoding="utf-8") as handle:
            config = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Could not read model config {path}: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError(f"Model config {path} must contain a JSON object")
    return config


def run_prediction(
    season_id: str = CURRENT_SEASON_ID,
    config_path=CONFIG_PATH,
    output_dir=OUTPUT_DIR,
) -> str:
    """Fetch team season data, estimate BTTS rates and write a JSON report."""
    config = _load_config(config_path)
    weights = config.get("weights", {})
    threshold = float(config.get("threshold_percentage", 50.0))
    teams = get_premier_league_team_ids()
    logger.info("Loaded %d Premier League teams for season %s", len(teams), season_id)
    if len(teams) < 2:
        raise RuntimeError("At least two teams are required to produce predictions")

    rival_name = next((name for name in teams if "liverpool" in name), None)
    results: list[dict[str, Any]] = []
    for name, team_id in sorted(teams.items()):
        if name == rival_name:
            continue
        try:
            stats = get_team_season_stats(team_id, season=season_id, use_cache=True)
            h2h = get_head_to_head(team_id, teams[rival_name], use_cache=True) if rival_name else {}
            metrics = BTTSMetrics(
                team_id=team_id,
                xG_ofensiva=stats["xG"],
                xGA_defensiva=stats["xGA"],
                btts_h2h=float(h2h.get("h2h_btts_percentage", 50)) / 100,
                weights=weights,
            )
            estimate = metrics.estimar_porcentaje(stats)
            prediction = "BTTS_Yes" if metrics.evaluar_btts_yes(threshold) else "BTTS_No"
            results.append({
                "equipo": name,
                "temporada_id": season_id,
                "porcentaje_btts_estimado": estimate,
                "puntuacion_btts": metrics.puntuacion_btts,
                "prediccion": prediction,
                "xG_ofensiva": stats["xG"],
                "xGA_defensiva": stats["xGA"],
                "btts_h2h_%": round(float(h2h.get("h2h_btts_percentage", 50)), 1),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            logger.info("%s: %s (%.1f%%)", name, prediction, estimate)
        except Exception:
            logger.exception("Failed to process team %s (%s)", name, team_id)

    if not results:
        raise RuntimeError("No predictions were produced; check API credentials, IDs and API responses")

    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"btts_prediccion_{timestamp}.json"
    temporary = output_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(output_path)
    logger.info("Saved %d estimates to %s", len(results), output_path)
    return str(output_path)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_prediction()
