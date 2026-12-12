# StockPilot — Inventory & Purchase Management System

A complete local-first inventory application built with React, FastAPI and SQLAlchemy. It includes admin authentication, product and supplier CRUD, stock receipts/issues, transactional stock updates, history, dashboard KPIs and low-stock alerts.

## Quick start (Windows PowerShell)

### 1. Backend
Open PowerShell in the project root:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Start PostgreSQL first with Docker Compose (see below). The API creates its tables and seeds the admin account and demo inventory automatically. Keep this terminal running.

### 2. Frontend
Open a second PowerShell terminal in the project root:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### Demo admin login
- Username: `admin`
- Password: `Admin@123`

Change the password/secret in `backend/.env` before using this outside a local demo. The `.env` file is ignored by Git.

## API documentation
With the backend running, open http://localhost:8000/docs

## Tests
From the `backend` folder with the virtual environment activated:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://inventory_user:inventory_password@localhost:5433/inventory_test"
# Create inventory_test in PostgreSQL before running the test suite.
$env:SECRET_KEY = "test-secret"
$env:ADMIN_PASSWORD = "TestAdmin@123"
pytest -q
```

## PostgreSQL locally
Docker Desktop must be running. From the project root:

```powershell
docker compose up -d db
```

Set `DATABASE_URL` in `backend/.env` to:

```env
DATABASE_URL=postgresql+psycopg://inventory_user:inventory_password@localhost:5433/inventory_db
```

The PostgreSQL driver is installed with `pip install -r requirements.txt`.

The application and test suite use PostgreSQL.

## Features
- Admin login with JWT bearer tokens and hashed passwords
- Product CRUD, SKU uniqueness, product search and low-stock filtering
- Supplier CRUD and supplier/product associations
- Stock receipt and issue with positive quantity validation
- Conditional stock update to block concurrent negative-stock issues
- Stock movement and transaction history with before/after quantities
- Dashboard: product count, total units, inventory value and low-stock alerts
- Responsive React dashboard and forms
- FastAPI Swagger documentation and API integration test

## Deployment preparation
This project is configured for local-first use. Before public deployment:
1. Use managed PostgreSQL and set `DATABASE_URL`.
2. Set a long random `SECRET_KEY` and a strong `ADMIN_PASSWORD`.
3. Set `CORS_ORIGINS` to the deployed frontend origin.
4. Build the frontend with `npm run build` and deploy `frontend/dist` to a static host.
5. Deploy the backend as an ASGI service with start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

The API seeds the configured admin user at startup if it does not exist. It does not reset an existing admin password.
