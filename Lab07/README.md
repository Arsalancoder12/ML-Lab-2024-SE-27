---
title: Used Car Price Estimator
emoji: 🚗
colorFrom: green
colorTo: yellow
sdk: docker
app_port: 7860
---

# Used Car Price Estimator (Lab 07)

Turns the Lab 06 multiple linear regression model (Age, KM, fuel, car model → price in lakh PKR)
into a web app: **saved model → FastAPI → HTML/CSS/JS form**.

Trained on `pakistan_used_cars_clean.csv` (OLX Pakistan ads): Alto, City IVTEC, Civic, Corolla GLI,
Cultus VXR, Mehran VXR; cash ads, 2005–2018, petrol/CNG. Test MAE ≈ 1.34 lakh, R² ≈ 0.88.

## Structure
```
train.py            re-creates the Lab 06 model and saves it (joblib)
model/              model.joblib, metadata.json, input_schema.json, metrics.json
api/main.py         routes: GET /options, GET /health, POST /predict (+ serves the UI)
api/schemas.py      request/response checks (Pydantic)
api/service.py      loads the model once, builds features, returns estimate + warnings
api/tests/          pytest checks (matches Lab 06 predictions, rejects bad input)
ui/                 index.html, styles.css, app.js
Dockerfile, render.yaml, requirements.txt   deployment
```

## Run locally
```
pip install -r requirements.txt
python train.py                      # optional: model/ is already included
uvicorn api.main:app --reload        # open http://localhost:8000  (API docs: /docs)
pytest api/tests
```

## API
`POST /predict`
```json
{"model": "Civic", "year": 2016, "km": 60000, "fuel": "Petrol"}
```
returns
```json
{"estimate_lakh": 19.79, "estimate_pkr": 1979000, "currency": "PKR",
 "range_lakh": [18.45, 21.12], "warnings": ["..."], "warning": "..."}
```
Bad input (unknown model/fuel, wrong types) returns HTTP 422 with an explanation.

## Limits
Age is computed as 2020 − year (same reference year as Labs 05/06). The model ignores condition, city and
seller, and assumes the same age slope for every model. Warnings are returned for years/mileage outside the
training range and for models with few training ads.

## Deploy (free options)
**Hugging Face Spaces (Docker):** create a new Space → SDK *Docker* → upload all files in this folder
(except `data/`). It builds from the `Dockerfile` and serves on port 7860.

**Render:** push this folder to a GitHub repo → New → *Blueprint* (uses `render.yaml`) or New Web Service
with build `pip install -r requirements.txt` and start `uvicorn api.main:app --host 0.0.0.0 --port $PORT`.
