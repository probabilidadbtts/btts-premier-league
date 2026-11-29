import unittest
from pathlib import Path

from src.metrics import BTTSMetrics
from src.predictor import _load_config


class MetricsTests(unittest.TestCase):
    def test_default_score_is_bounded(self):
        metrics = BTTSMetrics(team_id="team", xG_ofensiva=99, xGA_defensiva=99)
        self.assertGreaterEqual(metrics.calcular_puntuacion(), 0)
        self.assertLessEqual(metrics.puntuacion_btts, 10)

    def test_trained_regression_estimate_is_bounded(self):
        metrics = BTTSMetrics(
            team_id="team",
            xG_ofensiva=1.5,
            xGA_defensiva=1.2,
            weights={"xG": 100, "xGA": 100, "shots": 0, "shots_on_target": 0, "intercept": 100},
        )
        value = metrics.estimar_porcentaje({"xG": 2, "xGA": 2, "shots": 0, "shots_on_target": 0})
        self.assertEqual(value, 100.0)
        self.assertTrue(metrics.evaluar_btts_yes(50))

    def test_zero_threshold_is_respected(self):
        metrics = BTTSMetrics(team_id=1, xG_ofensiva=1, xGA_defensiva=1)
        metrics.calcular_puntuacion()
        self.assertTrue(metrics.evaluar_btts_yes(0))

    def test_missing_config_is_allowed(self):
        self.assertEqual(_load_config(Path("/definitely/not/a/config.json")), {})


if __name__ == "__main__":
    unittest.main()
