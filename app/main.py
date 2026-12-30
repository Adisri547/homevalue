import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from app.model import train

static = Path(__file__).parent / "static"
app = FastAPI(
    title="Homevalue", description="Practice API using simulated home sales in INR."
)
app.mount("/static", StaticFiles(directory=static), name="static")
model = train()


class Home(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    area_sqft: int = Field(ge=400, le=4000, examples=[1250])
    bedrooms: int = Field(ge=1, le=6, examples=[3])
    age_years: int = Field(ge=0, le=50, examples=[8])
    distance_km: float = Field(ge=0, le=40, examples=[5])


class Estimate(BaseModel):
    price_inr: int
    synthetic: bool = True


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(static / "index.html")


@app.get("/health")
def health():
    revision = os.getenv("RENDER_GIT_COMMIT") or os.getenv("APP_REVISION") or "local"
    return {"status": "ok", "revision": revision}


@app.get("/metrics")
def metrics():
    return {
        "model": "Linear regression",
        "synthetic": True,
        "train_rows": model.train_rows,
        "test_rows": model.test_rows,
        "mae_inr": round(model.mae),
        "baseline_mae_inr": round(model.baseline_mae),
    }


@app.post("/predict")
def predict(home: Home) -> Estimate:
    row = [home.area_sqft, home.bedrooms, home.age_years, home.distance_km]
    return Estimate(price_inr=round(float(model.regressor.predict([row])[0])))
