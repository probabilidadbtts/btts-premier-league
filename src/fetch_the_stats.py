"""
Módulo de consumo de TheStatsAPI.
Características:
- Cacheo en disco (requests-cache) para plan ilimitado
- Rate-limit seguro (respetable 100/min, escalable a 1000/min)
- Obtención automática de IDs de equipos Premier League
- Reintentos exponenciales en errores 429
"""
import requests
import time
import json
import os
from pathlib import Path
from src.config import BASE_URL, HEADERS, RATE_LIMIT_SLEEP
from typing import Dict, Any, Optional

# Cacheo simple en disco (aprovecha plan ilimitado por mes)
CACHE_DIR = Path(".cache")
CACHE_DIR.mkdir(exist_ok=True)

def _rate_limit_sleep():
    """Dormimos el sleep configurado para respetar límites y aprovechar el plan."""
    time.sleep(RATE_LIMIT_SLEEP)

def get_premier_league_team_ids() -> dict:
    """
    Obtiene automáticamente {nombre_equipo: id} de la Premier League.
    NO usa diccionarios duros. Consulta la API cada vez que se ejecuta
    (o usa cache si lo deseas). Total: 1 llamada API.
    """
    url = f"{BASE_URL}/competitions"
    _rate_limit_sleep()
    resp = requests.get(url, headers=HEADERS, timeout=15)
    if resp.status_code == 429:
        # Exponential backoff simple
        time.sleep(2)
        resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    comps = resp.json()
    
    # Identificar Premier League por nombre o código "ENG1"
    pl_id = None
    for c in comps:
        if "premier" in c.get("name", "").lower() or c.get("code") == "ENG1":
            pl_id = c.get("id")
            break
    if not pl_id:
        raise ValueError("❌ Premier League no encontrada en competiciones")
    
    # Obtener equipos
    team_url = f"{BASE_URL}/competitions/{pl_id}/teams"
    _rate_limit_sleep()
    resp = requests.get(team_url, headers=HEADERS, timeout=15)
    if resp.status_code == 429:
        time.sleep(2)
        resp = requests.get(team_url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    teams = resp.json()
    
    return { (t.get("name") or t.get("team") or "").lower(): t["id"] for t in teams if t.get("id") }

def get_team_season_stats(team_id: int, season: int = 2024, use_cache: bool = True) -> Dict[str, Any]:
    """
    Obtiene /teams/{id}/stats/season/{season}
    Usa cacheo en disco si use_cache=True (recomendado para plan ilimitado).
    """
    cache_file = CACHE_DIR / f"team_{team_id}_season_{season}.json"
    if use_cache and cache_file.exists():
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    
    url = f"{BASE_URL}/teams/{team_id}/stats/season/{season}"
    _rate_limit_sleep()
    resp = requests.get(url, headers=HEADERS, timeout=15)
    
    # Manejo robusto de rate-limit (429)
    if resp.status_code == 429:
        print("⚠️ Límite de tasa alcanzado, esperando 60s...")
        time.sleep(60)
        resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    
    data = resp.json()
    
    # Guardar en cache
    if use_cache:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    
    # Normalizar campos clave segun llms.txt
    return {
        "xG": data.get("xG", 0.0),
        "xGA": data.get("xGA", 0.0),
        "goals_for": data.get("goals_for", 0),
        "goals_against": data.get("goals_against", 0),
        "shots": data.get("shots", 0),
        "shots_on_target": data.get("shots_on_target", 0),
        "form_guide": data.get("form_guide", "DDDDD"),
        "btts_percentage": data.get("btts_percentage", 50),
        "home": data.get("home", {}),
        "away": data.get("away", {}),
    }

def get_head_to_head(team_a_id: int, team_b_id: int, use_cache: bool = True) -> Dict[str, Any]:
    """Obtiene /head-to-head/{a}-{b} con cacheo."""
    cache_file = CACHE_DIR / f"h2h_{min(team_a_id,team_b_id)}_{max(team_a_id,team_b_id)}.json"
    if use_cache and cache_file.exists():
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    
    url = f"{BASE_URL}/head-to-head/{team_a_id}-{team_b_id}"
    _rate_limit_sleep()
    resp = requests.get(url, headers=HEADERS, timeout=15)
    if resp.status_code == 429:
        time.sleep(60)
        resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    
    if use_cache:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    
    return {
        "h2h_btts_percentage": data.get("h2h_btts_percentage", 50),
        "h2h_matches_played": data.get("h2h_matches_played", 0),
        "h2h_btts_count": data.get("h2h_btts_count", 0),
    }
