"""Loads the saved model once and turns car details into a price estimate."""
import json
from pathlib import Path

import joblib
import pandas as pd

MODEL_DIR = Path(__file__).resolve().parent.parent / "model"


class ModelService:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.pipeline = joblib.load(model_dir / "model.joblib")
        self.schema = json.loads((model_dir / "input_schema.json").read_text())
        self.metrics = json.loads((model_dir / "metrics.json").read_text())
        self.metadata = json.loads((model_dir / "metadata.json").read_text())
        self.ref_year = self.schema["reference_year"]

    def validate(self, model: str, year: int, km: float, fuel: str) -> list:
        """Return a list of problems (empty if fine). Hard errors only."""
        f, errors = self.schema["fields"], []
        if model not in f["model"]["choices"]:
            errors.append(f"model must be one of: {', '.join(f['model']['choices'])}")
        if fuel not in f["fuel"]["choices"]:
            errors.append(f"fuel must be one of: {', '.join(f['fuel']['choices'])}")
        return errors

    def warnings_for(self, model: str, year: int, km: float) -> list:
        f, w = self.schema["fields"], []
        if not f["year"]["min"] <= year <= f["year"]["max"]:
            w.append(f"Year {year} is outside the 2005-2018 range the model learned from; "
                     "treat this estimate as unreliable.")
        if not f["km"]["min"] <= km <= f["km"]["max"]:
            w.append("Mileage is outside the 1,000-300,000 km range the model learned from; "
                     "treat this estimate as unreliable.")
        n = self.schema["ads_per_model"].get(model, 0)
        if n < 350:
            w.append(f"Only {n} {model} ads were used for training, so this estimate is less certain.")
        return w

    def predict(self, model: str, year: int, km: float, fuel: str) -> dict:
        row = pd.DataFrame([{
            "Age": self.ref_year - year,
            "KM_k": km / 1000,
            "CNG": int(fuel == "CNG"),
            "Model": model,
        }])
        lakh = float(self.pipeline.predict(row)[0])
        mae = self.metrics["test_mae_lakh"]
        warnings = self.warnings_for(model, year, km)
        if lakh < 1:
            warnings.append("The model's raw estimate was below 1 lakh, which is unrealistic; "
                            "it is shown as 1 lakh. The car is likely very old or high-mileage.")
            lakh = 1.0
        return {
            "estimate_lakh": round(lakh, 2),
            "estimate_pkr": int(round(lakh * 100_000, -3)),
            "currency": "PKR",
            "range_lakh": [round(max(lakh - mae, 0), 2), round(lakh + mae, 2)],
            "warnings": warnings,
            "warning": warnings[0] if warnings else None,
        }
