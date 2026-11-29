import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

THESTATS_API_KEY = os.getenv("THESTATS_API_KEY")
if not THESTATS_API_KEY:
    raise ValueError("❌ FALTA THESTATS_API_KEY en .env")

BASE_URL = "https://api.thestatsapi.com/v1"
HEADERS = {"Authorization": f"Bearer {THESTATS_API_KEY}"}

# Configuración de rate-limit (tu plan: 1000 req/min = ~16.6 por segundo)
# El código usa un semáforo interno; este valor es el sleep por defecto en Actions
RATE_LIMIT_SLEEP = float(os.getenv("RATE_LIMIT_SLEEP", "0.07"))
