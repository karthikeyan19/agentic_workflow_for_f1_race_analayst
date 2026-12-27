# F1 Race Strategy Analyst

Evidence-first, iterative multi-agent workflow for historical Formula 1 race strategy analysis. Uses FastF1 + Pandas for calculations, LangGraph for parallel specialist analysis, bounded critique/re-analysis, FastAPI for the API, and Streamlit for the web UI.

## MVP
- Race pace analysis from valid laps
- Tyre-age / stint pace trend estimation
- Pit-in / pit-out interval extraction
- Track-status and race-control message review
- Parallel specialist nodes
- Deterministic critic plus optional LLM critic
- Targeted retries with a configurable limit
- Final validation and evidence-backed report
- Agensi-style skill package in `skills/f1-race-strategy-analyst/`

## Architecture

```text
Streamlit / Agent Skill -> FastAPI -> LangGraph
  -> FastF1 session loader -> data-quality gate
  -> parallel: Pace | Tyres | Pit strategy | Events
  -> Evidence synthesis -> Critic
  -> targeted re-analysis (bounded loop) -> Final validator -> Report
```

Numerical calculations are Python-based. The LLM is optional and must not invent numeric evidence.

## Data coverage
Focus on detailed historical session data from 2018 onward. Data availability differs by season/session. Missing data is reported as unavailable.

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
UI: http://localhost:8501 · API docs: http://localhost:8000/docs

Set `OPENAI_API_KEY` in `.env` to enable semantic LLM critique and natural-language synthesis. Without it, deterministic review and structured reporting still work.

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
1. Specialist nodes calculate structured evidence.
2. The critic looks for missing evidence, absent methodology/caveats, contradictions and unsupported claims.
3. Retry routing selects only affected specialists.
4. The affected specialist analyses are rerun and evidence is synthesised again.
5. The retry loop is bounded (default: 2 rounds).
6. Final validation records unresolved issues. The report must expose limitations rather than fabricate data.

## Tests
```bash
pytest -q
```

## Limitations
- Tyre-age regression is descriptive, not causal.
- Traffic, fuel, track evolution, weather, damage and neutralisations confound pace.
- Pit-in to pit-out timing is not stationary tyre-change duration or total strategic loss.
- Counterfactual strategies are estimates, not proof of alternate outcomes.
- This is an independent project, not an official F1 product and has no access to team-internal data.

References: https://docs.fastf1.dev/ · https://docs.langchain.com/oss/python/langgraph/overview · https://fastapi.tiangolo.com/ · https://docs.streamlit.io/
