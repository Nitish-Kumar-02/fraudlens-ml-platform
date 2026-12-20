# FraudLens | Risk intelligence
A full-stack educational fraud investigation workspace. Ingest synthetic payments, score risk, investigate flagged records and export findings. Not a bank integration or a validated fraud prevention system.

## Quick start (Windows)
Install and start Docker Desktop. Extract the ZIP, open PowerShell in the inner fraudlens directory, then run:
```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
docker compose ps
```
Open http://localhost:8001. Register with a demo email and password, click Simulate 25 transactions, then review flagged records. Import sample.csv or enter a transaction manually. The live simulator adds one transaction every three seconds while enabled in the browser. Stop with docker compose down (database volume persists). Do not use down -v unless you intend to delete data.

## Architecture
Browser (HTML/CSS/JS) -> FastAPI REST API -> SQLAlchemy -> PostgreSQL. The API trains a deterministic scikit-learn random forest on startup. Local development can use SQLite. No external API keys needed.

## Model card
6,000 generated examples with six features: amount, hour, foreign transaction, new device, recent transaction count, distance. Labels are sampled from a synthetic logistic risk function. Stratified 75/25 split, fixed seed, 100 trees, minimum leaf size 12. ROC AUC and average precision are calculated on the 1,500 held-out rows and displayed in the UI. Scores are model probabilities multiplied by 100, not calibrated real-world probabilities. A demonstration threshold of 50 opens a pending review. Review decisions do not retrain the model. No real-world accuracy or fairness claims are made.

## API
Interactive documentation at /docs. Register/login/logout, GET/POST /api/transactions, PATCH /api/transactions/{id}, POST /api/simulate?count=25, POST /api/import (multipart file), GET /api/export, GET /api/model. Authenticated requests require Bearer token. Each account sees its own records. Dashboard shows latest 2,000 transactions; export includes all account records. CSV fields are in sample.csv.

## Tests and local development
```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
uvicorn app:app --port 8001
```
GitHub Actions runs tests on pushes and pull requests. Tests cover model behavior, authentication, isolation, simulation, review, export and CSV import. Docker/Postgres and browser flows require separate verification.

## Deployment
For a private demo on a VM, install Docker and Compose, create .env with a random hexadecimal DB_PASSWORD, then docker compose up -d --build. The app binds to localhost; use an SSH tunnel (ssh -L 8001:127.0.0.1:8001 user@host) or a TLS reverse proxy with access controls. For a managed container platform, build the Dockerfile, expose port 8001, set DATABASE_URL to a managed PostgreSQL SQLAlchemy psycopg URL, and configure /health. Never commit .env. Before public deployment add rate limiting, expiring sessions, account verification, migration tooling, quotas, monitoring, backups and security review. The demo uses one revocable token per account, stored in browser sessionStorage. No role hierarchy, WebSockets or bank integrations are implemented.

## Portfolio demo
Show manual low/high-risk examples, bulk simulation, case review, CSV export and held-out model metrics. Explain synthetic data limitations and the distinction between risk scoring and confirmed fraud. Add your own screenshots and verified CI badge to GitHub.
