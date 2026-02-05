# Raw Material Forecast MVP (FastAPI + Next.js)

End-to-end MVP to upload monthly raw material consumption, train a simple forecasting model, and forecast the next 12 months.

## What this does
- Upload a monthly time series (CSV `month,value` with `YYYY-MM`).
- Stores observations in SQLite.
- Trains a simple forecasting model (Holt linear trend) with safe fallbacks.
- Forecasts the next 12 months (+ naive uncertainty bands).
- Supports appending monthly actuals and retraining.
- Frontend dashboard shows chart + table + metrics + insights.

## Prerequisites
- Python 3.11+
- Node.js 18+

## Quickstart

### 1) Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Backend health:
```bash
curl http://localhost:8000/api/v1/health
```

### 2) Frontend
```bash
cd frontend
npm install
npm run dev
```

Open: http://localhost:3000

## CSV format
Example:
```csv
month,value
2025-01,120
2025-02,130
...
```

## Optional: local LLM insights (Ollama)
This MVP works without Ollama.

If you want LLM insights:
- Run Ollama: http://localhost:11434
- Set env (backend):
  - `OLLAMA_BASE_URL` (default `http://localhost:11434`)
  - `OLLAMA_MODEL` (default `llama3.1:8b`)

## Repo layout
- `backend/` FastAPI + SQLite + forecasting
- `frontend/` Next.js UI
