# BTTS Prediction — Premier League

Automated team-season BTTS estimates using TheStatsAPI. The report is a team-season estimate, **not** a probability for a specific upcoming fixture.

## Provider identifiers

The API uses string IDs rather than calendar years. Defaults are the Premier League competition `comp_3039` and current season `sn_8406098` (26/27). Historical training seasons default to `sn_6125938` (25/26), `sn_3057848` (24/25), `sn_606923` (23/24), and `sn_654318` (22/23). Override these with `THESTATS_COMPETITION_ID`, `THESTATS_SEASON_ID`, and comma-separated `THESTATS_TRAINING_SEASONS`.

## Setup and run

1. Set `THESTATS_API_KEY` in your environment or GitHub Actions secret.
2. Install dependencies: `python -m pip install -r requirements.txt`.
3. Train from historical seasons: `python -m src.training`.
4. Generate a report: `python -m src.predictor`.

Running as a module ensures imports work consistently from the repository root and in GitHub Actions. Output is written to `data/`; API response cache is stored in `.cache/`.

## Configuration

- `RATE_LIMIT_SLEEP` controls the pause between API calls (default `0.07`).
- `THESTATS_REQUEST_TIMEOUT` and `THESTATS_MAX_RETRIES` configure request resilience.
- `BTTS_CACHE_DIR`, `BTTS_OUTPUT_DIR`, and `BTTS_CONFIG_PATH` can relocate generated files.

Run local checks with `python -m compileall -q src tests` and `python -m unittest discover -s tests -v`.
