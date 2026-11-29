"""BTTS feature scoring and trained-model evaluation."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Any


@dataclass
class BTTSMetrics:
    team_id: str | int
    xG_ofensiva: float
    xGA_defensiva: float
    btts_h2h: float = 0.5
    form_reciente_btts: float = 0.5
    local_visitante_factor: float = 1.0
    weights: dict[str, float] | None = None
    puntuacion_btts: float = field(default=0.0, init=False)
    es_btts_yes: bool = field(default=False, init=False)
    estimated_percentage: float = field(default=0.0, init=False)

    def _safe_number(self, value: Any, default: float = 0.0) -> float:
        try:
            number = float(value)
            return number if isfinite(number) else default
        except (TypeError, ValueError):
            return default

    def calcular_puntuacion(self) -> float:
        """Score available team/H2H indicators on a consistent 0–10 scale."""
        xg = max(0.0, self._safe_number(self.xG_ofensiva))
        xga = max(0.0, self._safe_number(self.xGA_defensiva))
        h2h = min(max(self._safe_number(self.btts_h2h, 0.5), 0.0), 1.0)
        form = min(max(self._safe_number(self.form_reciente_btts, 0.5), 0.0), 1.0)
        factor = min(max(self._safe_number(self.local_visitante_factor, 1.0), 0.0), 2.0)
        defaults = {"off": 0.40, "def": 0.30, "h2h": 0.20, "form": 0.10}
        weights = self.weights or {}
        values = {key: max(0.0, self._safe_number(weights.get(key), default)) for key, default in defaults.items()}
        total_weight = sum(values.values())
        if total_weight <= 0:
            values, total_weight = defaults, 1.0
        score = (
            min(xg / 3.5, 1.0) * values["off"]
            + min(xga / 3.0, 1.0) * values["def"]
            + h2h * values["h2h"]
            + form * values["form"]
        ) / total_weight * 10 * factor
        self.puntuacion_btts = round(min(max(score, 0.0), 10.0), 2)
        self.estimated_percentage = round(self.puntuacion_btts * 10, 1)
        return self.puntuacion_btts

    def estimar_porcentaje(self, stats: dict[str, Any]) -> float:
        """Use compatible trained regression weights, otherwise the heuristic score."""
        weights = self.weights or {}
        features = ("xG", "xGA", "shots", "shots_on_target")
        if all(key in weights for key in features) and "intercept" in weights:
            prediction = self._safe_number(weights.get("intercept"))
            for key in features:
                prediction += self._safe_number(weights.get(key)) * self._safe_number(stats.get(key))
            self.estimated_percentage = round(min(max(prediction, 0.0), 100.0), 1)
            self.puntuacion_btts = round(self.estimated_percentage / 10, 2)
        else:
            self.calcular_puntuacion()
        return self.estimated_percentage

    def evaluar_btts_yes(self, umbral: float = 50.0) -> bool:
        threshold = self._safe_number(umbral, 50.0)
        self.es_btts_yes = self.estimated_percentage >= threshold
        return self.es_btts_yes
