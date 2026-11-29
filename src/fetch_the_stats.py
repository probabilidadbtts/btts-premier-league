"""Small, cached client for the TheStatsAPI endpoints used by this project."""
from __future__ import annotations

import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Any

import requests

from src.config import (
    BASE_URL,
    CACHE_DIR,
    COMPETITION_ID,
    MAX_RETRIES,
    RATE_LIMIT_SLEEP,
    REQUEST_TIMEOUT,
    get_headers,
)

logger = logging.getLogger(__name__)
_SESSION = requests.Session()


def _cache_path(key: str) -> Path:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return CACHE_DIR / f"{digest}.json"


def _request_json(path: str, *, cache_key: str | None = None, use_cache: bool = True) -> Any:
    """GET JSON with a persistent cache and bounded retries for transient errors."""
    cache_file = _cache_path(cache_key) if cache_key else None
    if use_cache and cache_file and cache_file.is_file():
        try:
            with cache_file.open(encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, json.JSONDecodeError):
            logger.warning("Ignoring invalid cache file %s", cache_file)
            cache_file.unlink(missing_ok=True)

    url = f"{BASE_URL}/{path.lstrip('/')}"
    headers = get_headers()
    for attempt in range(MAX_RETRIES):
        if RATE_LIMIT_SLEEP:
            time.sleep(RATE_LIMIT_SLEEP)
        try:
            response = _SESSION.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
        except requests.RequestException:
            if attempt + 1 == MAX_RETRIES:
                raise
            delay = min(2**attempt, 30)
            logger.warning("Network error calling %s; retrying in %ss", url, delay)
            time.sleep(delay)
            continue

        if response.status_code == 429 or response.status_code >= 500:
            if attempt + 1 == MAX_RETRIES:
                response.raise_for_status()
            retry_after = response.headers.get("Retry-After")
            try:
                delay = min(float(retry_after), 60) if retry_after else min(2**attempt, 30)
            except ValueError:
                delay = min(2**attempt, 30)
            logger.warning("HTTP %s calling %s; retrying in %ss", response.status_code, url, delay)
            time.sleep(delay)
            continue

        response.raise_for_status()
        payload = response.json()
        if use_cache and cache_file:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            temporary = cache_file.with_suffix(".tmp")
            temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            temporary.replace(cache_file)
        return payload

    raise RuntimeError(f"Request failed after {MAX_RETRIES} attempts: {url}")


def _unwrap(payload: Any) -> Any:
    """Handle common API response envelopes without assuming one response shape."""
    if isinstance(payload, dict) and "data" in payload:
        return payload["data"]
    return payload


def get_premier_league_team_ids() -> dict[str, str | int]:
    """Return normalized team names mapped to provider team IDs."""
    payload = _unwrap(_request_json(
        f"competitions/{COMPETITION_ID}/teams",
        cache_key=f"competition-teams:{COMPETITION_ID}",
    ))
    if not isinstance(payload, list):
        raise ValueError("Unexpected teams response: expected a list of teams")

    teams: dict[str, str | int] = {}
    for team in payload:
        if not isinstance(team, dict):
            continue
        team_id = team.get("id") or team.get("team_id")
        name = team.get("name") or team.get("team")
        if team_id is not None and name:
            teams[str(name).strip().casefold()] = team_id
    if not teams:
        raise ValueError(f"No teams found for competition {COMPETITION_ID}")
    return teams


def _normalize_stats(payload: Any) -> dict[str, Any]:
    data = _unwrap(payload)
    if isinstance(data, list):
        if not data:
            raise ValueError("The API returned an empty team stats list")
        data = data[0]
    if not isinstance(data, dict):
        raise ValueError("Unexpected team stats response: expected an object")

    defaults = {
        "xG": 0.0,
        "xGA": 0.0,
        "goals_for": 0,
        "goals_against": 0,
        "shots": 0,
        "shots_on_target": 0,
        "form_guide": "",
        "btts_percentage": 50.0,
        "home": {},
        "away": {},
    }
    result = {key: data.get(key, default) for key, default in defaults.items()}
    for key in ("xG", "xGA", "goals_for", "goals_against", "shots", "shots_on_target", "btts_percentage"):
        try:
            result[key] = float(result[key] or 0)
        except (TypeError, ValueError):
            result[key] = defaults[key]
    return result


def get_team_season_stats(
    team_id: str | int,
    season: str | int,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Fetch and normalize a team's season stats using a provider season ID."""
    season_id = str(season)
    payload = _request_json(
        f"teams/{team_id}/stats/season/{season_id}",
        cache_key=f"team-stats:{team_id}:{season_id}",
        use_cache=use_cache,
    )
    return _normalize_stats(payload)


def get_head_to_head(
    team_a_id: str | int,
    team_b_id: str | int,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Fetch normalized head-to-head BTTS statistics for two teams."""
    payload = _unwrap(_request_json(
        f"head-to-head/{team_a_id}-{team_b_id}",
        cache_key=f"h2h:{min(str(team_a_id), str(team_b_id))}:{max(str(team_a_id), str(team_b_id))}",
        use_cache=use_cache,
    ))
    if not isinstance(payload, dict):
        raise ValueError("Unexpected head-to-head response: expected an object")
    try:
        percentage = float(payload.get("h2h_btts_percentage", 50) or 0)
    except (TypeError, ValueError):
        percentage = 50.0
    return {
        "h2h_btts_percentage": min(max(percentage, 0.0), 100.0),
        "h2h_matches_played": payload.get("h2h_matches_played", 0),
        "h2h_btts_count": payload.get("h2h_btts_count", 0),
    }
