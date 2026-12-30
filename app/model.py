"""A reproducible regression exercise. All prices are synthetic, in INR."""

from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split


@dataclass(frozen=True)
class Model:
    regressor: LinearRegression
    mae: float
    baseline_mae: float
    train_rows: int
    test_rows: int


def train() -> Model:
    rng = np.random.default_rng(42)
    n = 1500
    area = rng.integers(400, 4001, n)
    bedrooms = rng.integers(1, 7, n)
    age = rng.integers(0, 51, n)
    distance = rng.uniform(0, 40, n)
    features = np.column_stack([area, bedrooms, age, distance])
    prices = (
        3_500_000
        + 5_400 * area
        + 280_000 * bedrooms
        - 32_000 * age
        - 65_000 * distance
        + rng.normal(0, 350_000, n)
    )
    x_train, x_test, y_train, y_test = train_test_split(
        features, prices, test_size=0.2, random_state=7
    )
    regressor = LinearRegression().fit(x_train, y_train)
    baseline = np.full_like(y_test, np.median(y_train))
    return Model(
        regressor,
        float(mean_absolute_error(y_test, regressor.predict(x_test))),
        float(mean_absolute_error(y_test, baseline)),
        len(y_train),
        len(y_test),
    )
