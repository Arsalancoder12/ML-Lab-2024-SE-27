"""Train the Lab 06 full model (Age, KM_k, CNG + one-hot Model) and save it.

Run from the project root:  python train.py
Creates: model/model.joblib, model/metadata.json, model/input_schema.json, model/metrics.json
"""
import json
import platform
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "pakistan_used_cars_clean.csv"
OUT = ROOT / "model"
OUT.mkdir(exist_ok=True)

REFERENCE_YEAR = 2020  # same reference year as Labs 05 and 06
SIX = ["Mehran VXR", "Alto", "Cultus VXR", "City IVTEC", "Civic VTi Oriel Prosmatec", "Corolla GLI"]

# ---- 1. Same filtering as Lab 06, Task 4 ------------------------------------------------
df = pd.read_csv(DATA)
cars = df[
    df["Model"].isin(SIX)
    & (df["Transaction Type"].astype(str).str.strip() == "Cash")
    & df["Year"].between(2005, 2018)
    & df["Fuel"].isin(["Petrol", "CNG"])
    & df["Price_lakh"].between(1, 40)
    & df["KMs Driven"].between(1000, 300000)
].copy()
cars["Model"] = cars["Model"].replace({"Civic VTi Oriel Prosmatec": "Civic"})
cars["Age"] = REFERENCE_YEAR - cars["Year"]
cars["KM_k"] = cars["KMs Driven"] / 1000
cars["CNG"] = (cars["Fuel"] == "CNG").astype(int)

X = cars[["Age", "KM_k", "CNG", "Model"]]
y = cars["Price_lakh"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# ---- 2. Pipeline = one-hot (drop first -> Alto is baseline) + Linear Regression ----------
pre = ColumnTransformer(
    [("model_ohe", OneHotEncoder(drop="first", handle_unknown="error", sparse_output=False), ["Model"])],
    remainder="passthrough",
)
pipe = Pipeline([("prep", pre), ("lr", LinearRegression())])
pipe.fit(X_train, y_train)

pred = pipe.predict(X_test)
metrics = {
    "test_mae_lakh": round(float(mean_absolute_error(y_test, pred)), 3),
    "test_rmse_lakh": round(float(np.sqrt(mean_squared_error(y_test, pred))), 3),
    "test_r2": round(float(r2_score(y_test, pred)), 3),
    "n_train": int(len(X_train)),
    "n_test": int(len(X_test)),
}
print("Test metrics:", metrics)  # Lab 06 reported MAE 1.335, RMSE 2.035, R2 0.879

# ---- 3. Save model + notes ---------------------------------------------------------------
joblib.dump(pipe, OUT / "model.joblib")

models = sorted(cars["Model"].unique().tolist())
counts = cars["Model"].value_counts().to_dict()
schema = {
    "fields": {
        "model": {"type": "string", "choices": models},
        "year": {"type": "integer", "min": 2005, "max": 2018},
        "km": {"type": "number", "min": 1000, "max": 300000, "unit": "km"},
        "fuel": {"type": "string", "choices": ["Petrol", "CNG"]},
    },
    "reference_year": REFERENCE_YEAR,
    "ads_per_model": {k: int(v) for k, v in counts.items()},
    "median_price_lakh": cars.groupby("Model")["Price_lakh"].median().round(2).to_dict(),
}
(OUT / "input_schema.json").write_text(json.dumps(schema, indent=2))
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
(OUT / "metadata.json").write_text(json.dumps({
    "name": "Used car price estimator (Lab 06 multiple linear regression)",
    "saved_on": date.today().isoformat(),
    "source_data": "pakistan_used_cars_clean.csv (OLX Pakistan used-car ads)",
    "training": "train.py: filter as in Lab 06 Task 4, 80/20 split random_state=42, "
                "OneHotEncoder(drop='first') on Model + LinearRegression",
    "features": ["Model (one-hot, baseline Alto)", "Age = 2020 - Year", "KM_k = km / 1000", "CNG (0/1)"],
    "target": "Price_lakh (1 lakh = 100,000 PKR)",
    "versions": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                 "pandas": pd.__version__, "numpy": np.__version__, "joblib": joblib.__version__},
}, indent=2))
print("Saved to", OUT)
