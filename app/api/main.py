import time

from fastapi import FastAPI, HTTPException

from app.logging_config import configure_logging
from app.schemas.request import AnalysisRequest
from app.graph.workflow import run_analysis

log = configure_logging()

app = FastAPI(title='F1 Race Strategy Analyst API', version='0.1.0')


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/analyze')
def analyze(request: AnalysisRequest):
    started = time.monotonic()
    log.info("Analysis request started | season=%d grand_prix=%s retries=%d", request.season, request.grand_prix, request.max_retries)
    try:
        result = run_analysis(request.model_dump())
        elapsed = time.monotonic() - started
        log.info("Analysis request completed | season=%d grand_prix=%s duration=%.1fs", request.season, request.grand_prix, elapsed)
        return result
    except ValueError as exc:
        elapsed = time.monotonic() - started
        log.warning("Analysis request rejected | season=%d grand_prix=%s reason=%s duration=%.1fs", request.season, request.grand_prix, exc, elapsed)
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        elapsed = time.monotonic() - started
        log.exception("Analysis request failed | season=%d grand_prix=%s duration=%.1fs", request.season, request.grand_prix, elapsed)
        raise HTTPException(status_code=500, detail=f'Analysis failed: {type(exc).__name__}: {exc}')
