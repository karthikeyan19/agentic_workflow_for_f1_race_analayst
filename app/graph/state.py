from typing import Any, TypedDict


class RaceAnalysisState(TypedDict, total=False):
    season: int
    grand_prix: str
    question: str
    drivers: list[str]
    max_retries: int
    retry_count: int
    retry_targets: list[str]
    session: Any
    laps: Any
    data_quality: dict
    pace: dict
    tyres: dict
    pits: dict
    events: dict
    evidence: dict
    critique: dict
    validation: dict
    report: dict
    error: str
    circuit_history: dict
