import os
import re
import time
from pathlib import Path

import fastf1
import pandas as pd
from dotenv import load_dotenv

from app.logging_config import configure_logging

load_dotenv()
log = configure_logging()


def configure_cache() -> None:
    cache_dir = Path(os.getenv('F1_CACHE_DIR', './data/fastf1')).resolve()
    cache_dir.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(cache_dir))
    log.info("FastF1 cache ready | path=%s", cache_dir)


def load_race_session(season: int, grand_prix: str):
    configure_cache()
    log.info("Loading race session | season=%s grand_prix=%s", season, grand_prix)
    started = time.monotonic()

    session = fastf1.get_session(season, grand_prix, 'R')
    session.load(laps=True, telemetry=False, weather=False, messages=True)

    elapsed = time.monotonic() - started
    lap_count = len(session.laps) if session.laps is not None else 0
    log.info("Race session loaded | season=%s grand_prix=%s laps=%d duration=%.1fs", season, grand_prix, lap_count, elapsed)
    return session


def _detect_circuit_events(session) -> dict:
    track_status = getattr(session, 'track_status', None)
    race_control = getattr(session, 'race_control_messages', None)

    status_values = set()
    if track_status is not None and not track_status.empty:
        if 'Status' in track_status.columns:
            status_values = {
                str(value).strip().split('.')[0]
                for value in track_status['Status'].dropna().tolist()
            }

    messages = ''
    if race_control is not None and not race_control.empty:
        if 'Message' in race_control.columns:
            messages = ' '.join(race_control['Message'].fillna('').astype(str)).upper()

    red_flag = '5' in status_values or bool(re.search(r'(?<![A-Z])RED\s+FLAG\b', messages))

    return {
        'safety_car': '4' in status_values or 'SAFETY CAR DEPLOYED' in messages,
        'virtual_safety_car': '6' in status_values or 'VIRTUAL SAFETY CAR' in messages,
        'red_flag': red_flag,
    }


def load_circuit_history(season: int, grand_prix: str, years: int = 5) -> dict:
    start_year = max(2018, season - years)
    seasons = list(range(start_year, season))
    races = []

    for historical_season in seasons:
        try:
            session = load_race_session(historical_season, grand_prix)
            if not _session_matches_circuit(session, grand_prix):
                races.append({'season': historical_season, 'available': False, 'reason': 'Circuit did not match the requested Grand Prix.'})
                continue
            if session.laps is None or session.laps.empty:
                races.append({'season': historical_season, 'available': False, 'reason': 'Lap data unavailable.'})
                continue
            events = _detect_circuit_events(session)
            races.append({
                'season': historical_season,
                'available': True,
                **events,
            })
        except Exception as exc:
            races.append({
                'season': historical_season,
                'available': False,
                'reason': f'{type(exc).__name__}: {exc}',
            })

    available = [race for race in races if race.get('available')]
    denominator = len(available)
    summary = {
        'grand_prix': grand_prix,
        'requested_seasons': seasons,
        'requested_year_count': len(seasons),
        'available_race_count': denominator,
        'races': races,
    }
    if denominator:
        summary.update({
            'safety_car_race_probability': round(sum(race['safety_car'] for race in available) / denominator, 3),
            'virtual_safety_car_race_probability': round(sum(race['virtual_safety_car'] for race in available) / denominator, 3),
            'red_flag_race_probability': round(sum(race['red_flag'] for race in available) / denominator, 3),
        })
    else:
        summary.update({
            'safety_car_race_probability': None,
            'virtual_safety_car_race_probability': None,
            'red_flag_race_probability': None,
        })
    return summary


def _session_matches_circuit(session, grand_prix: str) -> bool:
    event = getattr(session, 'event', None)
    if event is None:
        return True

    requested = str(grand_prix).strip().lower().replace('-', ' ')
    names = [
        str(getattr(event, 'EventName', '') or ''),
        str(getattr(event, 'OfficialEventName', '') or ''),
        str(getattr(event, 'Location', '') or ''),
        str(getattr(event, 'Country', '') or ''),
    ]
    normalized_names = [' '.join(name.lower().replace('-', ' ').split()) for name in names]

    requested_tokens = [
        requested,
        requested.replace('grand prix', '').strip(),
        requested.replace(' gp', '').strip(),
    ]
    return any(token and any(token in name or name in token for name in normalized_names) for token in requested_tokens)
