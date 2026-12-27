from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    season: int = Field(ge=2018, le=2035)
    grand_prix: str = Field(min_length=2, max_length=80)
    question: str = Field(min_length=5, max_length=1200)
    drivers: list[str] = Field(default_factory=list, max_length=6)
    max_retries: int = Field(default=2, ge=0, le=3)
