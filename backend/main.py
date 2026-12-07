"""BLACKTRACE API. Prediction is lexical: submitted URLs are never visited."""
import logging
import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.predictor import analyze_url, normalize_url

logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'))
logger = logging.getLogger('phishguard')
ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / 'frontend'
app = FastAPI(title='BLACKTRACE API', version='2.0.0', docs_url='/docs' if os.getenv('ENABLE_DOCS', '1') == '1' else None)
origins = [origin.strip() for origin in os.getenv('CORS_ORIGINS', '').split(',') if origin.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['GET', 'POST'], allow_headers=['Content-Type'], allow_credentials=False)

RATE_LIMIT = max(1, int(os.getenv('RATE_LIMIT_PER_MINUTE', '30')))
_windows = defaultdict(deque)
_lock = threading.Lock()

@app.middleware('http')
async def guard(request: Request, call_next):
    # Production deployments behind trusted proxies should use platform rate limiting.
    if request.url.path == '/api/analyze' or request.url.path == '/analyze':
        addr = request.client.host if request.client else 'unknown'
        now = time.monotonic()
        with _lock:
            hits = _windows[addr]
            while hits and hits[0] < now - 60:
                hits.popleft()
            if len(hits) >= RATE_LIMIT:
                from fastapi.responses import JSONResponse
                return JSONResponse({'detail': 'Too many scans. Please try again shortly.'}, status_code=429, headers={'Retry-After': '60'})
            hits.append(now)
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Content-Security-Policy'] = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self' " + (' '.join(origins) if origins else '') + "; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    return response

class URLRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)

@app.post('/api/analyze')
@app.post('/analyze', include_in_schema=False)
def analyze(req: URLRequest):
    try:
        clean = normalize_url(req.url)
        result = analyze_url(clean)
        return {'url': clean, **result}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception:
        logger.exception('Analysis failed')
        raise HTTPException(status_code=503, detail='Analysis engine is temporarily unavailable') from None

@app.get('/api/health')
@app.get('/health', include_in_schema=False)
def health():
    return {'status': 'ok', 'service': 'BLACKTRACE API', 'version': app.version}

if FRONTEND.is_dir():
    app.mount('/assets', StaticFiles(directory=FRONTEND), name='assets')

    @app.get('/', include_in_schema=False)
    def home():
        return FileResponse(FRONTEND / 'index.html')


@app.get('/api/model-results')
def blacktrace_saved_metrics():
    import json
    try:
        return json.loads((ROOT / 'models' / 'metrics.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise HTTPException(status_code=503, detail='Saved model metrics unavailable')
