# FinLedger

Personal finance dashboard for tracking income, expenses, budgets, goals, loans, investments, and salary/tax scenarios in India.

![FinLedger overview](docs/screenshots/overview.png)

## Features

- **Calculators** — CTC take-home estimator, FY 2025–26 old vs. new tax regime comparison, loan EMI & prepayment schedule, SIP/compound growth, and job offer comparator.
- **Ledger** — Accounts, internal transfers, searchable transactions with pagination, CSV import with column mapping, and CSV export.
- **Planning** — Monthly category budgets with warnings, savings goals, recurring schedules, investments, loans with separate principal/interest payments, and saved calculator scenarios.
- **Auth & Profile** — HttpOnly JWT + rotating refresh cookie sessions, profile editor, avatar upload, dark/light/system theme, currency conversion, account deletion, and a read-only demo workspace.

## Run with Docker Compose

Requires Docker with Compose v2, `sh`, and OpenSSL.

```sh
sh scripts/init-env.sh
docker compose up --build -d --wait
```

Open `http://127.0.0.1:8080` (`http://127.0.0.1:8080/api/docs` for API docs).

For HTTPS on a server with a domain, obtain a Let's Encrypt certificate named `finledger` in `/etc/letsencrypt/live/finledger`, update `.env` with `COMPOSE_FILE=compose.yaml:compose.https.yaml`, `WEB_BIND=0.0.0.0`, `HTTP_PORT=80`, `COOKIE_SECURE=true`, and your `https://` origin in `ALLOWED_ORIGINS`, then start with `docker compose up --build -d --wait`.

## Deploy on PaaS / Static Hosts

- **Backend (`backend/Dockerfile`)** — Set `DATABASE_URL` (`postgresql://` or `postgres://` URLs are accepted), `JWT_SECRET` (32+ random chars), `ALLOWED_ORIGINS` (exact frontend origin), `COOKIE_SECURE=true`, `APP_ENV=production`, and optionally `ENABLE_DEMO=true`. The container binds to `$PORT` (default `8000`), runs Alembic migrations, seeds the demo if enabled, and starts Uvicorn. Set `API_ROOT_PATH=/api` only if a reverse proxy strips `/api` (as Compose does).
- **Frontend (`frontend/`)** — Build with `npm ci && npm run build` and publish `dist/`. Set `VITE_API_URL` to your API URL (default `/api`). SPA rewrites are included in `frontend/vercel.json` and `frontend/public/_redirects`. Use a same-site proxy/domain for Strict HttpOnly cookies.

## Local Development

```sh
sh scripts/init-env.sh
createdb finledger
createdb finledger_test
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
cd backend && alembic upgrade head && python seed.py && cd ..
cd frontend && npm ci && cd ..
sh scripts/dev.sh
```

Run checks with:

```sh
cd backend && ruff check . && alembic check && pytest -q
cd ../frontend && npm run lint && npm test && npm run build
```

## Notes

- All financial calculations use Python `Decimal` and PostgreSQL `NUMERIC(18, 2)`.
- Tax rules cover FY 2025–26 resident individuals under 60 (salary and ordinary interest).
- Demo mode uses deterministic synthetic data and blocks writes on the API.
- Run `sh scripts/backup.sh` to create a custom-format PostgreSQL dump from Docker Compose.

## Made by

**Aaishleen Sinha**

- GitHub: https://github.com/aaishleen2032/
- LinkedIn: https://www.linkedin.com/in/aaishleensinha/
- Email: [aaishleensinha2032@gmail.com](mailto:aaishleensinha2032@gmail.com)
