# Inventory & Purchase Management

React frontend and FastAPI backend using PostgreSQL. Application credentials and runtime settings are read from ignored `.env` files. Startup creates the database schema and a first admin account from backend environment settings; it does not add sample products or suppliers.

The application has two roles. Admins and users can add products, view inventory, and record stock receipts or issues. Admins can also edit or archive products, manage suppliers, and create accounts from the **Users** page with either role. Both roles can view dashboard data and transaction history.

## Local setup (Windows PowerShell)

### 1. Configure PostgreSQL

From the repository root, create the local Compose settings file:

```powershell
Copy-Item .env.example .env
```

Change `POSTGRES_PASSWORD` in `.env` to a unique value, then start PostgreSQL:

```powershell
docker compose up -d db
```

### 2. Configure and start the backend

```powershell
cd backend
Copy-Item .env.example .env
```

Set `DATABASE_URL` in `backend/.env` to your PostgreSQL connection string. For the local Compose database, use the username, password, and port from the root `.env`. Set a strong `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` before starting the API.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

If the users table is empty, startup creates the configured admin account. Changing `ADMIN_PASSWORD` later does not reset an existing account's password.

### 3. Configure and start the frontend

Open a second PowerShell window:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

The frontend proxies `/api` requests to `API_PROXY_TARGET` in `frontend/.env`. Open the local Vite URL shown in the terminal. API documentation is available at `http://localhost:8000/docs`.

## Environment settings

- Root `.env`: local PostgreSQL container settings.
- `backend/.env`: database URL, secrets, auth settings, CORS origins, product defaults, and API limits.
- `frontend/.env`: app name, locale, currency display, and local backend proxy target.
- Vercel deployments: configure the backend variables in the backend service and `VITE_*` variables in the frontend service; local `.env` files are ignored and are not uploaded.

Use the matching `.env.example` files as templates. Never commit `.env` files or put backend secrets in `frontend/.env`.

## Tests

Tests require a dedicated, empty PostgreSQL database because the API test setup drops and recreates tables. Create it first, then from `backend`:

```powershell
cd backend
Copy-Item .env.test.example .env.test
# Set TEST_DATABASE_URL, TEST_SECRET_KEY, TEST_ADMIN_USERNAME, and TEST_ADMIN_PASSWORD in .env.test.
pytest -q
```

Do not point `TEST_DATABASE_URL` at a database with data you need: the test setup drops its tables.

## Deployment

The repository includes a root `vercel.json` for the Vercel frontend and FastAPI services. Set the project's framework to **Services**, then add the variables listed in the backend and frontend `.env.example` files to the corresponding Vercel services. Use a managed PostgreSQL URL and strong production secrets. The frontend and `/api` backend share the Vercel domain.
