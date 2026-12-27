import json

import pandas as pd
from app.services.analysis_service import normalize_tyre_fields, pace_analysis, pit_analysis, tyre_analysis
from app.services.fastf1_service import _detect_circuit_events, _session_matches_circuit


def sample_laps():
    return pd.DataFrame({'Driver': ['AAA'] * 6, 'Team': ['Team A'] * 6, 'LapTime': pd.to_timedelta([90, 91, 92, 93, 94, 95], unit='s'), 'IsAccurate': [True] * 6, 'Deleted': [False] * 6, 'PitInTime': pd.Series([pd.NaT] * 6, dtype='timedelta64[ns]'), 'PitOutTime': pd.Series([pd.NaT] * 6, dtype='timedelta64[ns]'), 'Compound': ['MEDIUM'] * 6, 'TyreLife': [1, 2, 3, 4, 5, 6], 'Stint': [1] * 6, 'LapNumber': [1, 2, 3, 4, 5, 6], 'TrackStatus': ['1'] * 6})


def test_pace_analysis():
    result = pace_analysis(sample_laps())
    assert result['available']
    assert result['drivers'][0]['driver'] == 'AAA'
    assert result['drivers'][0]['median_lap_seconds'] == 92.5


def test_tyre_slope():
    result = tyre_analysis(sample_laps())
    assert result['available']
    assert result['stints'][0]['estimated_seconds_per_tyre_age_lap'] > 0


def test_compound_normalization():
    laps = sample_laps().copy()
    laps['Compound'] = ['MED', 'M', 'MEDIUM', 'SOFT', 'S', 'HARD']
    normalized = normalize_tyre_fields(laps)
    assert normalized['CompoundNormalized'].iloc[0] == 'MEDIUM'
    assert normalized['CompoundNormalized'].iloc[3] == 'SOFT'


def test_pit_event_context():
    laps = sample_laps().copy()
    laps.loc[2, 'PitInTime'] = pd.Timedelta(seconds=30)
    laps.loc[3, 'PitOutTime'] = pd.Timedelta(seconds=55)
    laps.loc[2, 'TrackStatus'] = '4'

    class Session:
        race_control_messages = pd.DataFrame([
            {'Lap': 3, 'Category': 'Other', 'Message': 'SAFETY CAR DEPLOYED'}
        ])

    result = pit_analysis(laps, session=Session())
    assert result['available']
    assert result['stops'][0]['event_context']['track_status'] == ['4']
    assert result['stops'][0]['event_context']['race_control']
    assert result['stops'][0]['event_context']['race_control'] != ''  # Ensure it's a non-empty JSON-serializable event list
    json.dumps(result)  # Serialize the complete result


def test_circuit_event_detection():
    class Session:
        track_status = pd.DataFrame({'Status': ['1', '4', '1', '5']})
        race_control_messages = pd.DataFrame({'Message': ['CLEAR', 'VIRTUAL SAFETY CAR DEPLOYED']})

    events = _detect_circuit_events(Session())
    assert events == {'safety_car': True, 'virtual_safety_car': True, 'red_flag': True}


def test_historical_session_circuit_matching():
    class MonacoSession:
        event = type('Event', (), {'EventName': 'Monaco Grand Prix', 'OfficialEventName': 'FORMULA 1 GRAND PRIX DE MONACO', 'Location': 'Monte Carlo', 'Country': 'Monaco'})()

    class ItalianSession:
        event = type('Event', (), {'EventName': 'Italian Grand Prix', 'OfficialEventName': 'FORMULA 1 HEINEKEN GRAN PREMIO DITALIA', 'Location': 'Monza', 'Country': 'Italy'})()

    assert _session_matches_circuit(MonacoSession(), 'Monaco')
    assert not _session_matches_circuit(ItalianSession(), 'Monaco')


def test_chequered_flag_is_not_red_flag():
    class Session:
        track_status = pd.DataFrame({'Status': ['1', '2']})
        race_control_messages = pd.DataFrame({'Message': ['CHEQUERED FLAG']})

    events = _detect_circuit_events(Session())
    assert events['red_flag'] is False
