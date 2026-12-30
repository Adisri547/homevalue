import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.model import train

client = TestClient(app)
home = {"area_sqft": 1250, "bedrooms": 3, "age_years": 8, "distance_km": 5}


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["revision"]


def test_deployment_revision(monkeypatch):
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)
    monkeypatch.delenv("APP_REVISION", raising=False)
    assert client.get("/health").json()["revision"] == "local"
    monkeypatch.setenv("APP_REVISION", "docker-build")
    assert client.get("/health").json()["revision"] == "docker-build"
    monkeypatch.setenv("RENDER_GIT_COMMIT", "render-commit")
    assert client.get("/health").json()["revision"] == "render-commit"


def test_web_app():
    assert "Homevalue" in client.get("/").text
    for asset in ("style.css", "app.js", "house.svg"):
        assert client.get("/static/" + asset).status_code == 200


def price(**changes):
    response = client.post("/predict", json=home | changes)
    assert response.status_code == 200
    assert response.json()["synthetic"] is True
    return response.json()["price_inr"]


def test_typical_home():
    assert 10_000_000 < price() < 11_500_000
    assert price(distance_km=5.5) < price()


def test_model_direction():
    assert price(area_sqft=1500) > price() > price(age_years=20)
    assert price(bedrooms=4) > price() > price(distance_km=10)


def test_supported_limits():
    low = price(area_sqft=400, bedrooms=1, age_years=50, distance_km=40)
    high = price(area_sqft=4000, bedrooms=6, age_years=0, distance_km=0)
    assert 0 < low < high


@pytest.mark.parametrize(
    "bad",
    [
        {"area_sqft": 399},
        {"area_sqft": 4001},
        {"bedrooms": 0},
        {"bedrooms": 7},
        {"age_years": -1},
        {"age_years": 51},
        {"distance_km": -1},
        {"distance_km": 41},
        {"bedrooms": 2.5},
        {"age_years": True},
        {"unknown": 0},
        {"area_sqft": "1250"},
    ],
)
def test_invalid_input(bad):
    assert client.post("/predict", json=home | bad).status_code == 422


def test_missing_input():
    assert client.post("/predict", json={}).status_code == 422


def test_model_quality():
    report = client.get("/metrics").json()
    assert (report["train_rows"], report["test_rows"]) == (1200, 300)
    assert report["mae_inr"] < report["baseline_mae_inr"] * 0.25
    assert report["mae_inr"] < 400_000


def test_training_is_reproducible():
    assert round(train().mae) == client.get("/metrics").json()["mae_inr"]
