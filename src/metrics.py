from dataclasses import dataclass, field
from typing import Dict, Any, Optional
import numpy as np

@dataclass
class BTTSMetrics:
    team_id: int
    xG_ofensiva: float
    xGA_defensiva: float
    btts_h2h: float = field(default=0.5)  # 0.0 a 1.0
    form_reciente_btts: float = field(default=0.5)  # 0.0 a 1.0
    local_visitante_factor: float = field(default=1.0)
    
    # Pesos: se cargan desde config/btts_config.json si existen, sino por defecto
    weights: Optional[Dict[str, float]] = None

    puntuacion_btts: float = 0.0
    es_btts_yes: bool = False

    def _obtener_peso(self, clave: str) -> float:
        if self.weights and clave in self.weights:
            return self.weights[clave]
        # Por defecto (según análisis inicial): Ofensiva 40% | Defensiva 30% | H2H 20% | Forma 10%
        defaults = {"off": 0.40, "def": 0.30, "h2h": 0.20, "form": 0.10}
        return defaults.get(clave, 0.1)

    def calcular_puntuacion(self) -> float:
        w_off = self._obtener_peso("off")
        w_def = self._obtener_peso("def")
        w_h2h = self._obtener_peso("h2h")
        w_form = self._obtener_peso("form")

        # Normalizar a 0-1
        off_norm = min(self.xG_ofensiva / 3.5, 1.0)
        def_norm = min(self.xGA_defensiva / 3.0, 1.0)
        h2h_norm = min(self.btts_h2h, 1.0)
        form_norm = min(self.form_reciente_btts, 1.0)

        score = (off_norm * w_off + def_norm * w_def + h2h_norm * w_h2h + form_norm * w_form) * 10
        self.puntuacion_btts = round(min(score, 10), 2)
        return self.puntuacion_btts

    def evaluar_btts_yes(self, umbral: Optional[float] = None) -> bool:
        umbral = umbral if umbral else float(self._obtener_peso("umbral") or 6.5)
        self.es_btts_yes = self.puntuacion_btts >= umbral
        return self.es_btts_yes
