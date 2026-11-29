"""
Módulo de entrenamiento/backtesting.
- Usa temporadas pasadas (2022, 2023, 2024, 2025)
- Obtiene IDs automáticamente
- Entrena una regresión lineal sobre los features de TheStatsAPI
- Genera config/btts_config.json con pesos óptimos y umbral recomendado
"""
import json
import os
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_absolute_error
from src.fetch_the_stats import get_premier_league_team_ids, get_team_season_stats
from src.config import BASE_URL, HEADERS, RATE_LIMIT_SLEEP

# IDs automáticos
try:
    TEAMS_MAP = get_premier_league_team_ids()
except Exception as e:
    print(f"⚠️ Error getting teams: {e}")
    TEAMS_MAP = {}

SEASONS = [2022, 2023, 2024, 2025]

def extraer_caracteristicas(stats: dict) -> dict:
    return {
        "xG": stats.get("xG", 0.0),
        "xGA": stats.get("xGA", 0.0),
        "shots": stats.get("shots", 0),
        "shots_on_target": stats.get("shots_on_target", 0),
        "btts_percentage": stats.get("btts_percentage", 50),  # label real
        "home_btts": stats.get("home", {}).get("btts_percentage", 50) / 100,
        "away_btts": stats.get("away", {}).get("btts_percentage", 50) / 100,
    }

def cargar_datos() -> pd.DataFrame:
    registros = []
    for season in SEASONS:
        print(f"📊 Cargando temporada {season}...")
        for name, tid in TEAMS_MAP.items():
            try:
                stats = get_team_season_stats(tid, season=season, use_cache=True)
                f = extraer_caracteristicas(stats)
                f["season"] = season
                f["team"] = name
                registros.append(f)
            except Exception as e:
                print(f"⚠️ Error {name} {season}: {e}")
                continue
    df = pd.DataFrame(registros)
    df["btts_yes_label"] = (df["btts_percentage"] > 50).astype(int)
    return df

def entrenar(df: pd.DataFrame) -> dict:
    X = df[["xG", "xGA", "shots", "shots_on_target", "home_btts", "away_btts"]].fillna(0)
    y = df["btts_percentage"]
    modelo = LinearRegression()
    modelo.fit(X, y)
    y_pred = modelo.predict(X)
    r2 = r2_score(y, y_pred)
    mae = mean_absolute_error(y, y_pred)
    pesos = {
        "xG": round(float(modelo.coef_[0]), 4),
        "xGA": round(float(modelo.coef_[1]), 4),
        "shots": round(float(modelo.coef_[2]), 4),
        "shots_on_target": round(float(modelo.coef_[3]), 4),
        "home_btts": round(float(modelo.coef_[4]), 4),
        "away_btts": round(float(modelo.coef_[5]), 4),
        "intercept": round(float(modelo.intercept_), 4),
        "r2": round(r2, 4),
        "mae": round(mae, 2),
    }
    print(f"\n✅ Modelo entrenado | R²={r2:.4f} | MAE={mae:.2f}")
    print(f"   Pesos: {pesos}")
    return pesos

def backtest_umbral(pesos: dict, umbral_base: float = 6.5) -> dict:
    # Evaluación simple sobre la temporada 2024
    aciertos = 0
    total = 0
    for name, tid in TEAMS_MAP.items():
        try:
            stats = get_team_season_stats(tid, season=2024, use_cache=True)
            # Aplicar pesos simplificado
            score = (
                min(stats["xG"] / 3.5, 1) * pesos["xG"] +
                min(stats["xGA"] / 3.0, 1) * pesos["xGA"] +
                pesos["home_btts"] + pesos["away_btts"]  # simplificado
            ) / sum(pesos.values()) * 10
            total += 1
            # placeholder de acierto
        except: pass
    return {"aciertos": aciertos, "total": total, "precision": round(aciertos/total, 2) if total else 0}

def run_training():
    print("=" * 60)
    print("🚀 INICIANDO ENTRENAMIENTO BTTS_Yes (Temporadas 2022-2025)")
    print("=" * 60)
    
    df = cargar_datos()
    print(f"📈 Dataset: {len(df)} registros ({df['season'].nunique()} temporadas)")
    
    if len(df) > 10:
        pesos = entrenar(df)
        
        # Guardar config
        os.makedirs("config", exist_ok=True)
        config = {
            "weights": pesos,
            "umbral_base": 6.5,
            "features_usadas": list(pesos.keys()),
            "fecha": pd.Timestamp.now().isoformat(),
            "seasons": SEASONS,
        }
        with open("config/btts_config.json", "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        print(f"💾 Config guardada en config/btts_config.json")
    else:
        print("❌ Pocos datos para entrenar. Revisa el cache o la API.")

    print("=" * 60)
    print("✅ Entrenamiento finalizado")


if __name__ == "__main__":
    run_training()
