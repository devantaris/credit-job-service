\# Credit Job Service



FastAPI, PostgreSQL, Celery and Redis. Each job costs 1 credit, refunded if it fails.



\## Setup (Windows PowerShell)



Needs Python 3.10+ and Docker Desktop.



```powershell

python -m venv .venv

.venv\\Scripts\\Activate.ps1

pip install -r requirements.txt

docker compose up -d

python -m app.seed

```



\## Run



API:



```powershell

uvicorn app.main:app --reload

```



Worker, in a second terminal with the venv active (`--pool=solo` is for Windows):



```powershell

celery -A app.worker worker --pool=solo --loglevel=info

```



\## API



Seeded API keys: `acme-key` and `globex-key`, 5 credits each.



\- `POST /api/jobs/` needs `X-API-Key`, `Idempotency-Key` and a JSON object body.

&#x20; Returns 201 (new), 200 (retry), 409 (same key, different payload) or 402 (no credits).

\- `GET /api/jobs/<job\_id>/` needs `X-API-Key`.



Interactive docs: http://127.0.0.1:8000/docs



\## Test



```powershell

python -m pytest -v

```

