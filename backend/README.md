# forecast-api (FastAPI)

## Run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## API
- `GET /api/v1/health`
- `POST /api/v1/series?overwrite=false`
- `GET /api/v1/series/{seriesId}`
- `POST /api/v1/series/{seriesId}/append?overwrite=false`
- `GET /api/v1/series/{seriesId}/forecast?horizon=12`
