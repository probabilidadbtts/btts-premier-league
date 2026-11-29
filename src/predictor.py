import json
import os
from datetime import datetime
from src.fetch_the_stats import (
    get_premier_league_team_ids,
    get_team_season_stats,
    get_head_to_head,
)
from src.metrics import BTTSMetrics
import os

OUTPUT_DIR = "data"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# --- MAPEO AUTOMÁTICO DE EQUIPOS (SIN HARDCODEO) ---
try:
    PREMIER_LEAGUE_TEAMS = get_premier_league_team_ids()
    print(f"✅ {len(PREMIER_LEAGUE_TEAMS)} equipos de Premier League cargados automáticamente")
except Exception as e:
    print(f"⚠️ Error obteniendo IDs automáticamente: {e}")
    # Fallback mínimo (solo para que no se rompa el script)
    PREMIER_LEAGUE_TEAMS = {"arsenal": 2, "man_city": 3, "liverpool": 6}

# Cargar configuración entrenada si existe
CONFIG_PATH = "config/btts_config.json"
config = {}
if os.path.exists(CONFIG_PATH):
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)
    print(f"⚙️ Pesos y umbral cargados desde: {CONFIG_PATH}")
else:
    print("⚠️ No hay config entrenada. Usando pesos por defecto. Ejecuta training.py para calibrar.")

def run_prediction():
    resultados = []

    for nombre, team_id in PREMIER_LEAGUE_TEAMS.items():
        try:
            # 1. Obtener stats (usa cacheo automático)
            stats = get_team_season_stats(team_id, season=2024, use_cache=True)

            # 2. H2H con un rival (ej. Liverpool)
            rival_nombre = "liverpool"
            rival_id = PREMIER_LEAGUE_TEAMS.get(rival_nombre)
            if not rival_id:
                continue

            h2h = get_head_to_head(team_id, rival_id, use_cache=True)
            btts_h2h = h2h.get("h2h_btts_percentage", 50) / 100  # a 0-1

            # 3. Forma reciente (form_guide)
            form_guide = stats.get("form_guide", "DDDDD")
            # Placeholder: calcularía form_btts real aquí
            form_btts = 0.5

            # 4. Instanciar métricas CON pesos de config
            metrics = BTTSMetrics(
                team_id=team_id,
                xG_ofensiva=stats.get("xG", 1.5),
                xGA_defensiva=stats.get("xGA", 1.5),
                btts_h2h=btts_h2h,
                form_reciente_btts=form_btts,
                local_visitante_factor=1.0,
                weights=config.get("weights", {}),  # ← Clave: pesos entrenados
            )

            metrics.calcular_puntuacion()
            prediccion = "BTTS_Yes" if metrics.evaluar_btts_yes() else "BTTS_No"

            resultados.append({
                "equipo": nombre,
                "puntuacion_btts": metrics.puntuacion_btts,
                "prediccion": prediccion,
                "xG_ofensiva": metrics.xG_ofensiva,
                "xGA_defensiva": metrics.xGA_defensiva,
                "btts_h2h_%": round(btts_h2h * 100, 1),
                "form_btts_%": round(form_btts * 100, 1),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            })

            print(f"✅ {nombre} | Puntuación: {metrics.puntuacion_btts} | {prediccion}")

        except Exception as e:
            print(f"⚠️ Error procesando {nombre}: {e}")
            continue

    # 5. Guardar reporte
    fecha = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(OUTPUT_DIR, f"btts_prediccion_{fecha}.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, ensure_ascii=False)

    print(f"\n📁 Predicciones guardadas en: {output_path}")
    print(f"📊 Total: {len(resultados)} partidos analizados")


if __name__ == "__main__":
    run_prediction()
