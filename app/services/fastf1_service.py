import os
from pathlib import Path
import fastf1


def configure_cache() -> None:
    cache_dir = Path(os.getenv('F1_CACHE_DIR', './data/fastf1'))
    cache_dir.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(cache_dir))


def load_race_session(season: int, grand_prix: str):
    configure_cache()
    session = fastf1.get_session(season, grand_prix, 'R')
    session.load(laps=True, telemetry=False, weather=False, messages=True)
    return session
