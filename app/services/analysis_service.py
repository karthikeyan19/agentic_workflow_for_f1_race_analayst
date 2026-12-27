import numpy as np
import pandas as pd


COMPOUND_ALIASES = {
    'MEDIUM': 'MEDIUM', 'MED': 'MEDIUM', 'M': 'MEDIUM',
    'HARD': 'HARD', 'H': 'HARD',
    'SOFT': 'SOFT', 'S': 'SOFT',
    'INTERMEDIATE': 'INTERMEDIATE', 'INTER': 'INTERMEDIATE', 'I': 'INTERMEDIATE',
    'WET': 'WET', 'W': 'WET',
}


def normalize_tyre_fields(df: pd.DataFrame) -> pd.DataFrame:
    normalized = df.copy()
    if 'Compound' in normalized:
        raw_compound = normalized['Compound'].fillna('UNKNOWN').astype(str).str.strip().str.upper()
        normalized['CompoundNormalized'] = raw_compound.map(COMPOUND_ALIASES).fillna(raw_compound)
    if 'Stint' in normalized:
        normalized['StintNormalized'] = pd.to_numeric(normalized['Stint'], errors='coerce')
    if 'TyreLife' in normalized:
        normalized['TyreLifeNormalized'] = pd.to_numeric(normalized['TyreLife'], errors='coerce')
    return normalized


def valid_laps(laps: pd.DataFrame) -> pd.DataFrame:
    df = laps.copy()
    if 'LapTime' not in df.columns:
        return pd.DataFrame()
    df['LapTimeSeconds'] = df['LapTime'].dt.total_seconds()
    df = df[df['LapTimeSeconds'].between(40, 300)]
    if 'IsAccurate' in df.columns:
        df = df[df['IsAccurate'].fillna(False)]
    if 'Deleted' in df.columns:
        df = df[df['Deleted'].fillna(False) == False]  # noqa: E712
    for column in ('PitInTime', 'PitOutTime'):
        if column in df.columns:
            df = df[df[column].isna()]
    return normalize_tyre_fields(df)


def pace_analysis(laps: pd.DataFrame, drivers: list[str] | None = None) -> dict:
    df = valid_laps(laps)
    if df.empty:
        return {'available': False, 'reason': 'No valid lap-time data was available.'}
    if drivers:
        df = df[df['Driver'].isin(drivers)]
    if df.empty:
        return {'available': False, 'reason': 'No valid laps for selected drivers.'}
    grouped = df.groupby(['Driver', 'Team'], dropna=False)['LapTimeSeconds'].agg(laps='count', median_seconds='median', mean_seconds='mean').reset_index().sort_values('median_seconds')
    return {'available': True, 'method': 'Median and mean of valid non-pit-in/out laps.', 'drivers': [{'driver': str(r.Driver), 'team': str(r.Team), 'valid_laps': int(r.laps), 'median_lap_seconds': round(float(r.median_seconds), 3), 'mean_lap_seconds': round(float(r.mean_seconds), 3)} for r in grouped.itertuples()], 'caveat': 'Pace is confounded by tyre age, fuel load, traffic, track evolution, weather, damage and race events.'}


def tyre_analysis(laps: pd.DataFrame, drivers: list[str] | None = None) -> dict:
    df = valid_laps(laps)
    required = {'Driver', 'CompoundNormalized', 'TyreLifeNormalized', 'StintNormalized'}
    if df.empty or not required.issubset(df.columns):
        return {'available': False, 'reason': 'Tyre compound, tyre age or stint data unavailable.'}
    if drivers:
        df = df[df['Driver'].isin(drivers)]

    results = []
    for (driver, compound, stint), group in df.groupby(
        ['Driver', 'CompoundNormalized', 'StintNormalized'], dropna=False
    ):
        group = group.dropna(subset=['TyreLifeNormalized', 'LapTimeSeconds'])
        if len(group) < 5 or group['TyreLifeNormalized'].nunique() < 4:
            continue
        tyre_age = group['TyreLifeNormalized'].astype(float)
        slope, intercept = np.polyfit(tyre_age, group['LapTimeSeconds'].astype(float), 1)
        residual = group['LapTimeSeconds'].astype(float) - (slope * tyre_age + intercept)
        rmse = float(np.sqrt(np.mean(np.square(residual))))
        results.append({
            'driver': str(driver),
            'compound': str(compound),
            'compound_normalized': str(compound),
            'stint': None if pd.isna(stint) else int(stint),
            'stint_normalized': None if pd.isna(stint) else int(stint),
            'laps_used': int(len(group)),
            'tyre_age_min': int(tyre_age.min()),
            'tyre_age_max': int(tyre_age.max()),
            'estimated_seconds_per_tyre_age_lap': round(float(slope), 4),
            'fit_rmse_seconds': round(rmse, 3),
        })

    return {
        'available': bool(results),
        'stints': results,
        'method': 'OLS slope of valid lap time against normalized TyreLife within each normalized driver/compound/stint. Minimum five laps and four distinct tyre-age values.',
        'comparison_guardrail': 'Do not rank compounds across unrelated stints or drivers. Compare only observations within the same driver and stint context, and describe effects as associations.',
        'caveat': 'Negative slopes can reflect fuel burn, traffic clearing or track evolution. This is not a causal tyre model.',
    }


def pit_analysis(laps: pd.DataFrame, drivers: list[str] | None = None, session=None) -> dict:
    df = laps.copy()
    required = {'PitInTime', 'PitOutTime', 'LapNumber', 'Driver'}
    if not required.issubset(df.columns):
        return {'available': False, 'reason': 'Pit-in/out timing fields unavailable.'}
    if drivers:
        df = df[df['Driver'].isin(drivers)]

    stops = []
    for driver, group in df.groupby('Driver'):
        group = group.sort_values('LapNumber')
        for row in group[group['PitInTime'].notna()].itertuples():
            later_out = group.loc[group['LapNumber'] > row.LapNumber, 'PitOutTime'].dropna()
            if later_out.empty:
                continue
            seconds = (later_out.iloc[0] - row.PitInTime).total_seconds()
            if not 0 < seconds < 180:
                continue

            event_context = {'lap': int(row.LapNumber), 'track_status': [], 'race_control': []}
            if 'TrackStatus' in group.columns:
                lap_status = group.loc[group['LapNumber'] == row.LapNumber, 'TrackStatus'].dropna().astype(str)
                event_context['track_status'] = sorted(set(lap_status.tolist()))

            if session is not None:
                messages = getattr(session, 'race_control_messages', None)
                if messages is not None and not messages.empty and 'Lap' in messages:
                    nearby = messages[messages['Lap'].notna()].copy()
                    nearby['LapNumeric'] = pd.to_numeric(nearby['Lap'], errors='coerce')
                    nearby = nearby[
                        nearby['LapNumeric'].between(int(row.LapNumber) - 1, int(row.LapNumber) + 1)
                    ]
                    race_control_records = nearby.head(10).to_dict('records')
                    event_context['race_control'] = [
                        {str(key): str(value) if value is not None and not pd.isna(value) else None
                         for key, value in record.items()}
                        for record in race_control_records
                    ]

            stops.append({
                'driver': str(driver),
                'pit_entry_lap': int(row.LapNumber),
                'pit_lane_entry_to_exit_seconds': round(float(seconds), 3),
                'event_context': event_context,
            })

    return {
        'available': bool(stops),
        'stops': stops,
        'method': 'Pit entry lap matched to lap-level track status and race-control messages within one lap.',
        'caveat': 'Entry-to-exit interval is not stationary tyre-change duration or total strategic time loss. Proximity to an event does not prove causation.',
    }


def event_analysis(session) -> dict:
    output = {'track_status': [], 'race_control_messages': []}
    for attr, key, limit in (('track_status', 'track_status', 100), ('race_control_messages', 'race_control_messages', 150)):
        value = getattr(session, attr, None)
        if value is not None and not value.empty:
            output[key] = value.head(limit).astype(str).to_dict('records')
    output['available'] = bool(output['track_status'] or output['race_control_messages'])
    output['caveat'] = 'Only available session messages are represented; missing messages do not prove no event occurred.'
    return output
