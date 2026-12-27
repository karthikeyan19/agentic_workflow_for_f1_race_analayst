import pandas as pd
from app.services.analysis_service import pace_analysis, tyre_analysis


def sample_laps():
    return pd.DataFrame({'Driver': ['AAA'] * 6, 'Team': ['Team A'] * 6, 'LapTime': pd.to_timedelta([90, 91, 92, 93, 94, 95], unit='s'), 'IsAccurate': [True] * 6, 'Deleted': [False] * 6, 'PitInTime': [pd.NaT] * 6, 'PitOutTime': [pd.NaT] * 6, 'Compound': ['MEDIUM'] * 6, 'TyreLife': [1, 2, 3, 4, 5, 6], 'Stint': [1] * 6})


def test_pace_analysis():
    result = pace_analysis(sample_laps())
    assert result['available']
    assert result['drivers'][0]['driver'] == 'AAA'
    assert result['drivers'][0]['median_lap_seconds'] == 92.5


def test_tyre_slope():
    result = tyre_analysis(sample_laps())
    assert result['available']
    assert result['stints'][0]['estimated_seconds_per_tyre_age_lap'] > 0
