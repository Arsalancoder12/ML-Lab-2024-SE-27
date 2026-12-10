from fastapi.testclient import TestClient

from api.main import app


def test_health_and_options():
    with TestClient(app) as c:
        assert c.get("/health").json() == {"status": "ok", "model_loaded": True}
        o = c.get("/options").json()
        assert "Civic" in o["models"] and o["fuels"] == ["Petrol", "CNG"]


def test_predict_matches_lab06():
    # Lab 06 Task 7c: Civic 2016 60,000 km petrol -> 19.79; Mehran 2012 90,000 CNG -> 4.95; Cultus 2017 30,000 -> 12.31
    cases = [("Civic", 2016, 60000, "Petrol", 19.79),
             ("Mehran VXR", 2012, 90000, "CNG", 4.95),
             ("Cultus VXR", 2017, 30000, "Petrol", 12.31)]
    with TestClient(app) as c:
        for m, y, km, f, want in cases:
            r = c.post("/predict", json={"model": m, "year": y, "km": km, "fuel": f})
            assert r.status_code == 200
            assert abs(r.json()["estimate_lakh"] - want) < 0.01


def test_bad_requests():
    with TestClient(app) as c:
        assert c.post("/predict", json={"model": "Ferrari", "year": 2015, "km": 5000, "fuel": "Petrol"}).status_code == 422
        assert c.post("/predict", json={"model": "Alto", "year": 2015, "km": 5000, "fuel": "Diesel"}).status_code == 422
        assert c.post("/predict", json={"model": "Alto", "year": "abc", "km": 5000, "fuel": "Petrol"}).status_code == 422
        assert c.post("/predict", json={"model": "Alto"}).status_code == 422


def test_out_of_range_warns():
    with TestClient(app) as c:
        r = c.post("/predict", json={"model": "Alto", "year": 1995, "km": 500000, "fuel": "Petrol"})
        assert r.status_code == 200 and r.json()["warnings"]
        assert r.json()["estimate_lakh"] >= 1
