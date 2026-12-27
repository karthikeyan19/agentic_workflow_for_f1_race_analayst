# F1 Race Strategy Analyst

Evidence-first, iterative multi-agent workflow for analysing historical Formula 1 race strategy. Uses FastF1 + Pandas for calculations, LangGraph for parallel specialist analysis and bounded critique/re-analysis, FastAPI for the API, and Streamlit for the web UI.

## MVP
- Load historical race-session data through FastF1.
- Analyse representative driver pace from valid laps.
- Estimate lap-time change against tyre age by driver, compound and stint.
- Extract pit-in/pit-out intervals where possible.
- Inspect available track-status and race-control messages.
- Run specialist analyses in parallel through LangGraph.
- Critique evidence, identify targeted retries and re-run affected specialists.
- Apply a bounded retry loop and mandatory final validation.
- Produce structured reports that distinguish observations, estimates and hypotheses.
- Expose the engine through FastAPI, Streamlit and an Agensi-style skill package.

## State-flow diagram

The following diagram shows the LangGraph execution path, including the parallel specialist branches and bounded critique/re-analysis loop.

```mermaid
flowchart TD
    START([Start]) --> INPUT[Input router]
    INPUT -->|Invalid request| STOP([Stop with error])
    INPUT -->|Valid request| LOAD[Load FastF1 race session]
    LOAD -->|Load failed| STOP
    LOAD --> QUALITY[Validate session data]

    QUALITY -->|Invalid data| STOP
    QUALITY -->|Valid data| PACE[Pace analyst]
    QUALITY --> TYRE[Tyre analyst]
    QUALITY --> PIT[Pit strategy analyst]
    QUALITY --> EVENT[Race events analyst]

    PACE --> SYNTH[Evidence synthesis]
    TYRE --> SYNTH
    PIT --> SYNTH
    EVENT --> SYNTH

    SYNTH --> DCRITIC[Deterministic critic]
    DCRITIC --> LCRIT[Optional LLM critic]
    LCRIT --> ROUTE{Retry targets found<br/>and retry budget remains?}

    ROUTE -->|Yes| TARGET[Targeted re-analysis]
    TARGET -->|Only selected specialists rerun| SYNTH

    ROUTE -->|No| VALIDATE[Final validator]
    VALIDATE --> REPORT[Generate evidence-backed report]
    REPORT --> END([End])
```

### State carried between nodes

LangGraph passes a shared `RaceAnalysisState` through the workflow. Key fields include:

| State field | Purpose |
|---|---|
| `season`, `grand_prix`, `question`, `drivers` | User's analysis request |
| `session`, `laps` | Loaded FastF1 session and lap data |
| `data_quality` | Required-field and data-availability checks |
| `pace`, `tyres`, `pits`, `events` | Specialist analysis outputs |
| `evidence` | Combined evidence supplied to the critics |
| `critique` | Findings and selected retry targets |
| `retry_count`, `max_retries` | Bounded iteration control |
| `validation` | Final validation outcome and blockers |
| `report` | Final report returned by the workflow |

The retry loop is bounded (default: 2 rounds). When retry targets are present and the retry budget remains, only the selected specialist nodes are rerun. Otherwise, the workflow proceeds to final validation and report generation.


## Historical data coverage

The MVP focuses on detailed timing from 2018 onwards. Data availability varies by season and session; unavailable fields must be reported as unavailable.

## Run locally

Python 3.11 recommended.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.api.main:app --reload
```

In another terminal:

```bash
streamlit run frontend/streamlit_app.py
```

UI: http://localhost:8501 · API docs: http://localhost:8000/docs · Health: http://localhost:8000/health

Set `OPENAI_API_KEY` in `.env` for optional LLM critique and report synthesis. Deterministic analysis remains available without an API key.

## Example API request

```json
{
  "season": 2024,
  "grand_prix": "Monaco",
  "question": "How did tyre degradation and pit-stop timing affect the race?",
  "drivers": ["LEC", "VER"],
  "max_retries": 2
}
```

## Iterative workflow

1. Specialists calculate structured evidence.
2. Deterministic and optional LLM critics look for missing evidence, contradictions, unsupported claims and weak methodology.
3. Retry routing selects only the affected specialists.
4. Those specialists re-run and evidence is synthesised again.
5. The loop stops when no retry targets remain or the retry budget is exhausted.
6. Final validation exposes unresolved issues; the report must never fabricate missing facts.

Default retry budget: 2 rounds (configurable from 0 to 3).

## Tests

```bash
pytest -q
```

## Agent Skill

`skills/f1-race-strategy-analyst/SKILL.md` contains the reusable workflow and evidence guardrails. The skill is not a hosted runtime; use this repository's API or provide the compatible agent with FastF1/Python tools.

## Limitations

- Tyre-age regression is descriptive, not causal.
- Traffic, fuel, track evolution, weather, damage and neutralisations confound pace.
- Pit-in to pit-out time is not stationary tyre-change duration or total strategic loss.
- Counterfactual strategy outcomes are estimates, not certainties.
- This is an independent project, not an official F1 product. It has no access to team-internal data.

References: https://docs.fastf1.dev/ · https://docs.langchain.com/oss/python/langgraph/overview · https://fastapi.tiangolo.com/ · https://docs.streamlit.io/
