"""Application configuration, resolved independently of the current directory."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

BASE_URL = os.getenv("THESTATS_BASE_URL", "https://api.thestatsapi.com/v1").rstrip("/")
COMPETITION_ID = os.getenv("THESTATS_COMPETITION_ID", "comp_3039")
CURRENT_SEASON_ID = os.getenv("THESTATS_SEASON_ID", "sn_8406098")
RATE_LIMIT_SLEEP = float(os.getenv("RATE_LIMIT_SLEEP", "0.07"))
REQUEST_TIMEOUT = float(os.getenv("THESTATS_REQUEST_TIMEOUT", "20"))
MAX_RETRIES = int(os.getenv("THESTATS_MAX_RETRIES", "4"))
CACHE_DIR = Path(os.getenv("BTTS_CACHE_DIR", str(ROOT_DIR / ".cache")))
OUTPUT_DIR = Path(os.getenv("BTTS_OUTPUT_DIR", str(ROOT_DIR / "data")))
CONFIG_PATH = Path(os.getenv("BTTS_CONFIG_PATH", str(ROOT_DIR / "config" / "btts_config.json")))

DEFAULT_TRAINING_SEASONS = (
    "sn_6125938",  # 25/26
    "sn_3057848",  # 24/25
    "sn_606923",   # 23/24
    "sn_654318",   # 22/23
)
TRAINING_SEASON_IDS = tuple(
    item.strip()
    for item in os.getenv("THESTATS_TRAINING_SEASONS", ",".join(DEFAULT_TRAINING_SEASONS)).split(",")
    if item.strip()
)


def get_headers() -> dict[str, str]:
    """Return authenticated request headers or raise a clear configuration error."""
    api_key = os.getenv("THESTATS_API_KEY")
    if not api_key or api_key == "tu_clave_aqui":
        raise RuntimeError(
            "THESTATS_API_KEY is missing. Set it in the environment or repository secret."
        )
    return {"Authorization": f"Bearer {api_key}"}


if RATE_LIMIT_SLEEP < 0:
    raise ValueError("RATE_LIMIT_SLEEP must be zero or a positive number")
if REQUEST_TIMEOUT <= 0:
    raise ValueError("THESTATS_REQUEST_TIMEOUT must be positive")
if MAX_RETRIES < 1:
    raise ValueError("THESTATS_MAX_RETRIES must be at least 1")
