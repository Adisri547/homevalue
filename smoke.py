"""Check a running service, waiting for the expected commit during deployment."""

import argparse
import json
import time
from urllib.request import Request, urlopen


def fetch(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(url, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=8) as response:
        return json.load(response)


def check(base, revision, wait):
    deadline = time.monotonic() + wait
    while True:
        try:
            health = fetch(base + "/health")
            if health.get("status") == "ok" and health.get("revision") == revision:
                break
            reason = f"Waiting for revision {revision}, received {health}"
        except (OSError, ValueError) as exc:
            reason = str(exc)
        if time.monotonic() >= deadline:
            raise SystemExit("Health check failed. " + reason)
        time.sleep(2)

    example = {"area_sqft": 1250, "bedrooms": 3, "age_years": 8, "distance_km": 5}
    prediction = fetch(base + "/predict", example)
    if not 10_000_000 < prediction["price_inr"] < 11_500_000:
        raise SystemExit(f"Unexpected prediction {prediction}")
    print(f"Healthy revision {revision}. Prediction {prediction['price_inr']:,} INR.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:8000")
    parser.add_argument("--revision", default="local")
    parser.add_argument("--wait", default=60, type=int)
    args = parser.parse_args()
    check(args.url.rstrip("/"), args.revision, args.wait)
