# BTTS Prediction — Premier League (Escala 1000 req/min)

## 🚀 Características
- **IDs de equipos 100% automáticos**: No más diccionarios duros. El script consulta TheStatsAPI al inicio y obtiene la lista actual.
- **Cacheo en disco**: Aprovecha tu plan "ilimitado por mes". Las respuestas de la API se guardan en `.cache/` y se reutilizan en runs siguientes.
- **Rate-limit seguro**: Código dorme `0.07s` por request (~14 req/seg = 840/min). Fácil de ajustar si tu plan es exactamente 1000/min.
- **Entrenamiento con temporadas pasadas**: `python src/training.py` usa 2022-2025 para calibrar pesos y umbral.
- **Predicción diaria**: `python src/predictor.py` genera reporte `data/btts_prediccion_YYYYMMDD_HHMMSS.json`.

## 🛠️ Flujo de trabajo

1. **Primera vez**:
   ```bash
   cp .env.example .env
   # Insertar THESTATS_API_KEY
   python src/training.py   # Entrena y genera config/btts_config.json
   python src/predictor.py  # Primera predicción (usará config entrenada)
