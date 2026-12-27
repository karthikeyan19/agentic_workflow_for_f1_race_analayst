from app.logging_config import configure_logging
from app.services.fastf1_service import load_circuit_history, load_race_session

log = configure_logging()


def session_loader(state: dict) -> dict:
    try:
        session = load_race_session(state['season'], state['grand_prix'])
        laps = session.laps
        if laps is None or laps.empty:
            log.warning("Session returned no lap data | season=%s grand_prix=%s", state['season'], state['grand_prix'])
            return {'error': 'FastF1 returned no lap data for this session.'}
        return {'session': session, 'laps': laps}
    except Exception as exc:
        log.error("Session load failed | season=%s grand_prix=%s error=%s:%s", state['season'], state['grand_prix'], type(exc).__name__, exc)
        return {'error': f'Unable to load session: {type(exc).__name__}: {exc}'}


def data_quality(state: dict) -> dict:
    laps = state['laps']
    required = ['Driver', 'LapNumber', 'LapTime']
    missing = [c for c in required if c not in laps.columns]
    if missing:
        log.warning("Data quality check failed | missing_columns=%s", ','.join(missing))
        return {'data_quality': {'valid': False, 'missing_columns': missing}}
    log.info("Data quality check passed | lap_rows=%d drivers=%d", len(laps), laps['Driver'].nunique(dropna=True))
    return {'data_quality': {'valid': True, 'lap_rows': int(len(laps)), 'drivers': sorted(laps['Driver'].dropna().astype(str).unique().tolist()), 'available_columns': list(laps.columns)}}


def circuit_history_loader(state: dict) -> dict:
    try:
        history = load_circuit_history(state['season'], state['grand_prix'], years=5)
        log.info(
            "Circuit history loaded | grand_prix=%s available=%d sc_probability=%s",
            state['grand_prix'],
            history['available_race_count'],
            history['safety_car_race_probability'],
        )
        return {'circuit_history': history}
    except Exception as exc:
        log.warning("Circuit history unavailable | grand_prix=%s error=%s:%s", state['grand_prix'], type(exc).__name__, exc)
        return {'circuit_history': {'grand_prix': state['grand_prix'], 'available_race_count': 0, 'reason': f'{type(exc).__name__}: {exc}'}}
