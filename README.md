# Homevalue

Learn CI/CD by shipping a house price estimator. A small web page calls a FastAPI endpoint backed by scikit-learn. The app trains on **simulated sales** at startup. Its rupee estimates are for practice only.

## Try the app

With Docker Desktop running, open PowerShell in the folder containing this README.

```powershell
docker build -t homevalue:local .
docker run --rm -d --name homevalue-demo-wh -p 127.0.0.1:8765:8000 homevalue:local
```

If the demo is already running, skip those commands. Open [the estimator](http://127.0.0.1:8765/) and increase floor area from 1,250 to 1,275 sq ft. Watch the price rise, then select **Reset**. Open [API docs](http://127.0.0.1:8765/docs) to send requests directly.

```powershell
python smoke.py http://127.0.0.1:8765
docker stop homevalue-demo-wh
```

The first command checks the running service using Python's standard library. The second stops and removes the demo container. After changing app files, rebuild the image and run it again.

## Run the same checks as CI

Use Python 3.13. The commands below use a local virtual environment on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pytest -q
```

To work on the app without Docker, run the following command and open [port 8000](http://127.0.0.1:8000/). Press Ctrl+C to stop.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

## What the pipeline does

Read [.github/workflows/pipeline.yml](.github/workflows/pipeline.yml) from top to bottom. It runs on pull requests, pushes to `main` and manual runs.

| Stage | What you learn | What stops the pipeline |
| --- | --- | --- |
| Test | Ruff checks code and formatting. Pytest checks the API, inputs and model. | Any failing check |
| Build | Docker packages the application and records the Git commit. | A failed image build |
| Smoke test | [smoke.py](smoke.py) calls the running container. | Wrong revision, unhealthy API or implausible prediction |
| Publish · optional | Push the same image to Docker Hub with a commit-specific tag. | Login or upload failure |
| Deploy · optional | Ask Render to deploy that tag, then check the live API. | Wrong revision after ten minutes or unsuccessful prediction |

The container job has `needs: test`, so a failed test blocks the build. Publishing and deployment run only from `main` on a push or manual run, with the settings below enabled. Pull requests only run checks.

## Your first CI exercise

1. Create an empty GitHub repository named `homevalue`. From this project folder, run the commands below after replacing YOUR_USERNAME. If you already have a Git repository here, skip initialization.
   
   ```powershell
   git init -b main
   git add .
   git commit -m "Build Homevalue and add CI"
   git remote add origin https://github.com/YOUR_USERNAME/homevalue.git
   git push -u origin main
   ```
2. Open **Actions** in the repository and look for the green test and container jobs. No Docker Hub or Render setup is needed for this part.
3. Run `git switch -c practice/quality-check`. In [tests/test_app.py](tests/test_app.py), change the model error limit from `400_000` to `1`. This deliberately demands an average error below one rupee.
4. Run the following commands, then open a pull request into `main`.

   ```powershell
   git add tests/test_app.py
   git commit -m "Try a one-rupee error limit"
   git push -u origin practice/quality-check
   ```
5. Open the failed Pytest step. Find `test_model_quality` and the actual error. The container job should be skipped.
6. Restore `400_000`, commit and push the fix. Watch both jobs pass. You can close this practice pull request without merging.

## How the model works

[app/model.py](app/model.py) generates 1,500 fictional sales with a fixed random seed. A linear regression fits 1,200 examples. The other 300 measure mean absolute error (MAE), the average distance between predicted and simulated sale prices. The test requires MAE below ₹4,00,000 and below one quarter of the error from always guessing the training median. The generated prices follow a linear formula, so this is an intentionally simple task. The results say nothing about real housing markets.

[app/main.py](app/main.py) serves the web page, `GET /health`, `GET /metrics` and `POST /predict`. Try this request in the API docs.

```json
{"area_sqft": 1250, "bedrooms": 3, "age_years": 8, "distance_km": 5}
```

Change bedrooms to zero to see the API return HTTP 422. The valid ranges are 400–4,000 sq ft, 1–6 bedrooms, 0–50 years and 0–40 km.

## Verify the live deployment

The [live estimator](https://homevalue-y9tv.onrender.com/) runs on Render's free plan. Render builds the root Dockerfile directly from `main` after the GitHub checks pass. The optional Docker Hub steps in the workflow stay disabled for this setup.

After a push to `main`, check [GitHub Actions](https://github.com/Adisri547/homevalue/actions) and run this in PowerShell from the same commit. It waits up to ten minutes for [the health endpoint](https://homevalue-y9tv.onrender.com/health) to report that commit, then sends a sample prediction.

```powershell
python smoke.py https://homevalue-y9tv.onrender.com --revision (git rev-parse HEAD) --wait 600
```

## Optional alternative using Docker Hub and an image-backed service

Only enable these steps when you intend to publish the image and create a hosted service. Check the hosting plan and visibility before proceeding. Keep tokens and deploy hooks in GitHub Actions secrets.

1. Create a Docker Hub repository named `homevalue`. In GitHub, go to **Settings → Secrets and variables → Actions**. Add the variables and secret in the first three rows below.
2. Run the workflow manually on `main`. Copy the published image name from the run summary.
3. Create a [Render web service from the existing image](https://render.com/docs/deploying-an-image) using that exact image name, including `docker.io/`. Supply registry credentials on Render if the image is private. Use `/health` as the health check path. The app reads Render's `PORT` automatically.
4. Add the remaining settings below. Push a new commit to `main` and check the deployed revision at `/health`. The workflow uses a [Render deploy hook](https://render.com/docs/deploy-hooks) with the new image tag.

| Kind | Name | Value |
| --- | --- | --- |
| Variable | `DOCKERHUB_USERNAME` | Your Docker Hub username |
| Secret | `DOCKERHUB_TOKEN` | Docker Hub access token with read and write access |
| Variable | `PUBLISH_IMAGE` | `true` |
| Secret | `RENDER_DEPLOY_HOOK` | The service's private deploy hook URL |
| Variable | `RENDER_SERVICE_URL` | The public HTTPS base URL of the service |
| Variable | `DEPLOY_RENDER` | `true` |

Set both flags to `false` to go back to CI only. This leaves previously published images and hosted services in place. A failed live check marks the workflow as failed. To roll back, redeploy a previously successful image tag on Render.
