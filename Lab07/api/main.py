"""FastAPI app: /options, /health, /predict, plus the web UI at /."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .schemas import CarRequest, PredictionResponse
from .service import ModelService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("car-api")
UI_DIR = Path(__file__).resolve().parent.parent / "ui"

state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["svc"] = ModelService()          # load once at startup, not per request
    log.info("Model loaded. Test MAE %.3f lakh", state["svc"].metrics["test_mae_lakh"])
    yield


app = FastAPI(title="Pakistan Used Car Price Estimator", version="1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    ready = "svc" in state
    return {"status": "ok" if ready else "starting", "model_loaded": ready}


@app.get("/options")
def options():
    svc = state["svc"]
    s = svc.schema
    return {
        "models": s["fields"]["model"]["choices"],
        "fuels": s["fields"]["fuel"]["choices"],
        "year": {"min": s["fields"]["year"]["min"], "max": s["fields"]["year"]["max"]},
        "km": {"min": s["fields"]["km"]["min"], "max": s["fields"]["km"]["max"]},
        "ads_per_model": s["ads_per_model"],
        "median_price_lakh": s["median_price_lakh"],
        "metrics": svc.metrics,
    }


@app.post("/predict", response_model=PredictionResponse)
def predict(req: CarRequest):
    svc = state["svc"]
    problems = svc.validate(req.model, req.year, req.km, req.fuel)
    if problems:
        log.info("Rejected request: %s", problems)
        raise HTTPException(status_code=422, detail=problems)
    try:
        result = svc.predict(req.model, req.year, req.km, req.fuel)
    except Exception:
        log.exception("Prediction failed")
        raise HTTPException(status_code=500, detail="Prediction failed. Please try again.")
    log.info("Predicted %s %s -> %.2f lakh", req.model, req.year, result["estimate_lakh"])
    return result


# Web UI (index.html, styles.css, app.js) served from the same app. Mounted last.
app.mount("/", StaticFiles(directory=UI_DIR, html=True), name="ui")
