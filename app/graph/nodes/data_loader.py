from app.services.fastf1_service import load_race_session


def session_loader(state: dict) -> dict:
    try:
        session = load_race_session(state['season'], state['grand_prix'])
        laps = session.laps
        if laps is None or laps.empty:
            return {'error': 'FastF1 returned no lap data for this session.'}
        return {'session': session, 'laps': laps}
    except Exception as exc:
        return {'error': f'Unable to load session: {type(exc).__name__}: {exc}'}


def data_quality(state: dict) -> dict:
    laps = state['laps']
    required = ['Driver', 'LapNumber', 'LapTime']
    missing = [c for c in required if c not in laps.columns]
    if missing:
        return {'data_quality': {'valid': False, 'missing_columns': missing}}
    return {'data_quality': {'valid': True, 'lap_rows': int(len(laps)), 'drivers': sorted(laps['Driver'].dropna().astype(str).unique().tolist()), 'available_columns': list(laps.columns)}}
