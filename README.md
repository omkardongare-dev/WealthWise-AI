# WealthWise AI
**AI-Based Personal Finance and Wealth Management System**

A startup-style full-stack application with 12 modules, React + TypeScript frontend, FastAPI backend, PostgreSQL, optional MongoDB/Redis, scikit-learn-ready AI services, and Gemini integration.

## Included modules
1. Smart Financial Dashboard
2. Smart Transaction Management
3. AI Budget Management
4. Smart Savings Goals
5. AI Financial Coach
6. Scam Shield – Fraud Detection
7. Investment Portfolio Management
8. Advanced Financial Analytics
9. Financial Health Score
10. Financial Learning Center
11. Notifications and Alerts
12. Enterprise Admin Panel

## Architecture
- `frontend/`: React, TypeScript, Vite, Tailwind CSS, Recharts, React Router.
- `backend/`: FastAPI, SQLAlchemy, PostgreSQL, JWT authentication, password hashing.
- `backend/app/ai/`: rule-based baseline intelligence and integration points for trained ML models.
- Gemini is optional and only used when `GEMINI_API_KEY` is configured.
- Docker Compose runs PostgreSQL and the API. Frontend runs locally with Vite.

> This is a runnable project foundation with working authentication, database persistence, CRUD flows, dashboards, analytics, alerts, educational content, and AI integration points. ML predictions use transparent baseline logic until you train and register models with real, suitable datasets. Do not treat outputs as professional financial advice or verified fraud findings.

## Requirements
- Python 3.11+
- Node.js 20+
- npm
- PostgreSQL 15+ (or Docker)
- Google AI Studio API key only if enabling Gemini: https://aistudio.google.com/app/apikey

## 1. Configure environment
From the project root:
```bash
cp backend/.env.example backend/.env
```
On Windows PowerShell:
```powershell
Copy-Item backend/.env.example backend/.env
```
Edit `backend/.env`. Set a long random `SECRET_KEY`, your PostgreSQL URL, and optionally `GEMINI_API_KEY`.

## 2. Start PostgreSQL
Recommended Docker option:
```bash
docker compose up -d db
```
Or install PostgreSQL locally and create a database named `wealthwise`.

Default Docker database:
- Database: `wealthwise`
- User: `wealthwise`
- Password: `wealthwise_dev_password`
- Port: `5432`

Change these credentials before any public deployment.

## 3. Start the FastAPI backend
```bash
cd backend
python -m venv .venv
```
Windows:
```powershell
.venv\Scripts\Activate.ps1
```
macOS/Linux:
```bash
source .venv/bin/activate
```
Install and run:
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API: http://localhost:8000  
Swagger docs: http://localhost:8000/docs  
Health check: http://localhost:8000/health

The app creates the starter tables on startup. For production, use Alembic migrations rather than `create_all`.

## 4. Start the React frontend
Open another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the Vite URL, normally http://localhost:5173.

The frontend sends requests to `http://localhost:8000/api/v1`. Configure `VITE_API_URL` in `frontend/.env` if needed:
```env
VITE_API_URL=http://localhost:8000/api/v1
```

## 5. Register and sign in
- Open the frontend.
- Register with your name, email, and password.
- Sign in.
- The backend hashes passwords and issues JWT access tokens.
- A starter admin role is not created automatically. For local testing, register a user and promote it manually in PostgreSQL:
```sql
UPDATE users SET role = 'admin' WHERE email = 'your-email@example.com';
```
Then sign out and sign in again to receive an admin token.

## 6. Gemini API setup
1. Create an API key in Google AI Studio: https://aistudio.google.com/app/apikey
2. Put it in `backend/.env`:
```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash
```
3. Restart the backend.
4. Open AI Financial Coach and ask a question.

Never put the Gemini key in frontend code or commit `.env` to GitHub. The coach uses a limited financial context summary and is not a regulated financial adviser.

## 7. ML model integration
Baseline service functions live in `backend/app/ai/services.py`.
- Expense forecast: moving-average baseline.
- Transaction category: keyword baseline.
- Anomaly detection: robust amount/frequency heuristics.
- Financial health: deterministic weighted score.
These are deliberately transparent starter baselines, not claims of trained ML models.

Suggested next ML development:
1. Collect or create a properly licensed, de-identified dataset.
2. Perform EDA and preprocessing with Pandas/NumPy.
3. Train and evaluate models using scikit-learn.
4. Save model artifacts with joblib.
5. Add model version, training date, feature schema and metrics.
6. Load artifacts in an inference service and compare against baseline.
7. Monitor drift and prediction quality.

Never train on identifiable real bank data without consent and appropriate security controls.

## 8. API overview
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `GET/POST /api/v1/transactions`
- `GET/POST /api/v1/budgets`
- `GET/POST /api/v1/goals`
- `GET/POST /api/v1/investments`
- `GET /api/v1/dashboard/summary`
- `GET /api/v1/analytics/overview`
- `GET /api/v1/health-score`
- `GET /api/v1/notifications`
- `GET /api/v1/learning`
- `POST /api/v1/ai/chat`
- `GET /api/v1/admin/overview` (admin role)

Interactive API documentation is available at `/docs`.

## 9. Troubleshooting
- Database connection refused: check PostgreSQL is running and `DATABASE_URL` matches its host/port.
- CORS error: add the frontend origin to `BACKEND_CORS_ORIGINS` in `.env`.
- 401 response: sign in again; the frontend stores the access token in localStorage for this development starter. For production, prefer secure HttpOnly cookies and a hardened refresh-token flow.
- Gemini errors: verify key, model availability, quota and network; the app still works without Gemini.
- Port conflicts: change Vite port or PostgreSQL mapping.

## 10. Before production deployment
This starter is not yet production-hardened. Add HTTPS, secure cookies, refresh-token rotation/revocation, rate limiting, CSRF protections where applicable, strict CSP, audit trails, backups, secrets management, migrations, observability, automated tests, dependency scanning, and a privacy/security review. Review all financial data handling and local regulatory requirements.
