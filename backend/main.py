from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from data_engine import get_preview, run_deterministic_kpi
from agent_engine import run_self_correcting_agent

app = FastAPI(title="AI Sales Analyzer API", version="1.0.0")

class KPIRequest(BaseModel):
    kpi_name: str

class AIQueryRequest(BaseModel):
    question: str
    api_key: str

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/data/preview")
def data_preview(limit: int = 100):
    try:
        return {"rows": get_preview(limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/kpi")
def analyze_kpi(req: KPIRequest):
    try:
        return run_deterministic_kpi(req.kpi_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/ai")
def analyze_ai(req: AIQueryRequest):
    if not req.api_key:
        raise HTTPException(status_code=401, detail="Gemini API key is required.")
    try:
        return run_self_correcting_agent(req.question, req.api_key)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))