from app.services.analysis_service import pace_analysis, tyre_analysis, pit_analysis, event_analysis


def pace_node(state: dict) -> dict:
    return {'pace': pace_analysis(state['laps'], state.get('drivers'))}


def tyre_node(state: dict) -> dict:
    return {'tyres': tyre_analysis(state['laps'], state.get('drivers'))}


def pit_node(state: dict) -> dict:
    return {'pits': pit_analysis(state['laps'], state.get('drivers'), state.get('session'))}


def event_node(state: dict) -> dict:
    return {'events': event_analysis(state['session'])}
