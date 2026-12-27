from fastapi import FastAPI, HTTPException
from app.schemas.request import AnalysisRequest
from app.graph.workflow import run_analysis

app = FastAPI(title='F1 Race Strategy Analyst API', version='0.1.0')


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/analyze')
def analyze(request: AnalysisRequest):
    try:
        return run_analysis(request.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f'Analysis failed: {type(exc).__name__}: {exc}')
