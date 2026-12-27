import numpy as np
import pandas as pd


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
    return df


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
    required = {'Driver', 'Compound', 'TyreLife', 'Stint'}
    if df.empty or not required.issubset(df.columns):
        return {'available': False, 'reason': 'Tyre compound, tyre age or stint data unavailable.'}
    if drivers:
        df = df[df['Driver'].isin(drivers)]
    results = []
    for (driver, compound, stint), group in df.groupby(['Driver', 'Compound', 'Stint'], dropna=False):
        group = group.dropna(subset=['TyreLife', 'LapTimeSeconds'])
        if len(group) < 5 or group['TyreLife'].nunique() < 4:
            continue
        slope, _ = np.polyfit(group['TyreLife'].astype(float), group['LapTimeSeconds'].astype(float), 1)
        results.append({'driver': str(driver), 'compound': str(compound), 'stint': None if pd.isna(stint) else int(stint), 'laps_used': int(len(group)), 'estimated_seconds_per_tyre_age_lap': round(float(slope), 4)})
    return {'available': bool(results), 'stints': results, 'method': 'OLS slope of valid lap time against TyreLife per driver/compound/stint; minimum five laps and four distinct tyre-age values.', 'caveat': 'This is an association, not a causal tyre model. Traffic, fuel load, weather, track evolution and interruptions can confound it.'}


def pit_analysis(laps: pd.DataFrame, drivers: list[str] | None = None) -> dict:
    df = laps.copy()
    if not {'PitInTime', 'PitOutTime', 'LapNumber', 'Driver'}.issubset(df.columns):
        return {'available': False, 'reason': 'Pit-in/out timing fields unavailable.'}
    if drivers:
        df = df[df['Driver'].isin(drivers)]
    stops = []
    for driver, group in df.groupby('Driver'):
        group = group.sort_values('LapNumber')
        pit_ins = group[group['PitInTime'].notna()]
        for row in pit_ins.itertuples():
            later_out = group.loc[group['LapNumber'] > row.LapNumber, 'PitOutTime'].dropna()
            if later_out.empty:
                continue
            seconds = (later_out.iloc[0] - row.PitInTime).total_seconds()
            if 0 < seconds < 180:
                stops.append({'driver': str(driver), 'pit_entry_lap': int(row.LapNumber), 'pit_lane_entry_to_exit_seconds': round(float(seconds), 3)})
    return {'available': bool(stops), 'stops': stops, 'caveat': 'Entry-to-exit interval is not stationary tyre-change duration or total strategic time loss.'}


def event_analysis(session) -> dict:
    output = {'track_status': [], 'race_control_messages': []}
    for attr, key, limit in (('track_status', 'track_status', 100), ('race_control_messages', 'race_control_messages', 150)):
        value = getattr(session, attr, None)
        if value is not None and not value.empty:
            output[key] = value.head(limit).astype(str).to_dict('records')
    output['available'] = bool(output['track_status'] or output['race_control_messages'])
    output['caveat'] = 'Only available session messages are represented; missing messages do not prove no event occurred.'
    return output
