# Installation Guide — Windows and Linux

This guide installs the local development version of the **Face Detection Attendance System**. It starts PostgreSQL, the FastAPI backend, the React Admin Portal and the React kiosk test harness.

> This is a development setup. Do not use sample passwords, unrestricted development CORS, local HTTP access or development seed scripts as a production configuration.

## 1. Services and ports

| Component | Local address | Host port |
|---|---|---:|
| PostgreSQL 16 + pgvector | localhost:5433 | 5433 |
| FastAPI | http://localhost:8000 | 8000 |
| Admin Portal | http://localhost:5177 | 5177 |
| Kiosk / test harness | http://localhost:5176 | 5176 |
| FastAPI OpenAPI docs | http://localhost:8000/docs | 8000 |

PostgreSQL listens on 5432 inside Docker. The host mapping is 5433:5432.

## 2. Prerequisites

| Tool | Recommended version | Purpose |
|---|---|---|
| Git | Current | Clone source code |
| Docker Engine / Docker Desktop | Current stable | Run PostgreSQL |
| Docker Compose | v2.20.3 or newer | Required by the root Compose include entry |
| Python | 3.12.x | Backend and migrations |
| Node.js | 26 LTS (or another compatible LTS) | React/Vite applications |
| npm | Included with Node.js | Install frontend dependencies |
| Modern browser | Current Chrome, Edge or Firefox | Admin and camera kiosk |

The root docker-compose.yml uses the Compose top-level include feature. Docker documents this feature as requiring Compose 2.20.3 or later.

Official installation pages:

- [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/)
- [Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
- [Docker Compose installation](https://docs.docker.com/compose/install/)
- [Node.js downloads](https://nodejs.org/en/download/)
- [Python 3.12 downloads](https://www.python.org/downloads/)
- [Python on Windows](https://docs.python.org/3.12/using/windows.html)
- [Git downloads](https://git-scm.com/downloads)

## 3. Get the source

This repository is private by default. The GitHub account cloning it must have access.

~~~bash
git clone https://github.com/1231248393/face-detection-attendance.git
cd face-detection-attendance
~~~

If Git reports that the repository is not found, verify that you are signed in to GitHub and have been granted access. A private repository cannot be cloned anonymously.

## 4. Configure environment files

Linux / macOS shell:

~~~bash
cp .env.example .env
cp backend/.env.example backend/.env
cp admin-portal/.env.example admin-portal/.env
cp test-harness/.env.example test-harness/.env
~~~

Windows PowerShell:

~~~powershell
Copy-Item .env.example .env
Copy-Item backend/.env.example backend/.env
Copy-Item admin-portal/.env.example admin-portal/.env
Copy-Item test-harness/.env.example test-harness/.env
~~~

Open the root .env and backend/.env in a text editor. Ensure the host port and database URL agree. Use a unique local password in both files:

~~~dotenv
POSTGRES_DB=face_auth
POSTGRES_USER=face_auth
POSTGRES_PASSWORD=REPLACE_WITH_A_UNIQUE_LOCAL_PASSWORD
POSTGRES_PORT=5433
POSTGRES_HOST=localhost

DATABASE_URL=postgresql+psycopg://face_auth:REPLACE_WITH_A_UNIQUE_LOCAL_PASSWORD@localhost:5433/face_auth
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
~~~

Also confirm that both frontend .env files use the local Vite proxy:

~~~dotenv
VITE_API_BASE_URL=/api
~~~

Do not commit populated .env files. The .env.example files are templates, not production secrets.

## 5. Confirm the SDK package archive

The kiosk package uses this local npm archive:

~~~text
test-harness/vendor/ascentia-face-auth-sdk-0.1.4.tgz
~~~

Linux check:

~~~bash
test -f test-harness/vendor/ascentia-face-auth-sdk-0.1.4.tgz && echo "SDK archive found"
~~~

Windows PowerShell check:

~~~powershell
Test-Path test-harness/vendor/ascentia-face-auth-sdk-0.1.4.tgz
~~~

The SDK package metadata currently marks it UNLICENSED. Keep the repository private and confirm that you have permission to use or redistribute this artifact. If the archive is absent, obtain the approved package from its owner; do not replace it with an unrelated package version.

## 6. Start PostgreSQL

From the repository root:

~~~bash
docker compose version
docker compose config --services
docker compose up -d
docker compose ps
~~~

Wait for the database health check:

~~~bash
docker exec face-auth-db pg_isready -U face_auth -d face_auth
~~~

The expected response includes accepting connections.

If Compose reports that include is unsupported, upgrade Docker Compose to v2.20.3 or newer.

## 7. Install backend dependencies and migrate the database

Linux:

~~~bash
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/python -m pip install -r backend/requirements.txt
cd backend
.venv/bin/python -m alembic upgrade head
cd ..
~~~

Windows PowerShell:

~~~powershell
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

Push-Location backend
try {
    .\.venv\Scripts\python.exe -m alembic upgrade head
}
finally {
    Pop-Location
}
~~~

Use Python 3.12 for this setup. The backend requirements include native/compiled computer-vision dependencies; if installation fails, first verify the Python version and platform wheel availability before changing dependency versions.

## 8. Install frontend dependencies

Run from the repository root.

Linux:

~~~bash
npm ci --prefix admin-portal
npm ci --prefix test-harness
~~~

Windows PowerShell:

~~~powershell
npm ci --prefix admin-portal
npm ci --prefix test-harness
~~~

npm ci uses the committed lockfiles. If it reports ENOENT for ascentia-face-auth-sdk-0.1.4.tgz, verify the SDK archive path in section 5.

## 9. Create a development administrator (new local database only)

The seed utility creates or updates a development plant administrator. Run it only when you need a local test admin and understand that rerunning it for an existing employee updates that account's password and role permissions.

Linux:

~~~bash
cd backend
.venv/bin/python testing/dev-enroll/seed_admin.py --employee-id ADMIN001 --full-name "Local Development Admin" --password "REPLACE_WITH_A_UNIQUE_LOCAL_PASSWORD" --plant-code DEV01
cd ..
~~~

Windows PowerShell:

~~~powershell
Push-Location backend
try {
    .\.venv\Scripts\python.exe testing\dev-enroll\seed_admin.py --employee-id ADMIN001 --full-name "Local Development Admin" --password "REPLACE_WITH_A_UNIQUE_LOCAL_PASSWORD" --plant-code DEV01
}
finally {
    Pop-Location
}
~~~

Use the password you supplied when signing in. Do not use a published or shared sample password.

### Optional: seed the D3ECB demonstration timetable

Linux:

~~~bash
cd backend
.venv/bin/python testing/dev-enroll/seed_d3ecb_timetable.py
cd ..
~~~

Windows PowerShell:

~~~powershell
Push-Location backend
try {
    .\.venv\Scripts\python.exe testing\dev-enroll\seed_d3ecb_timetable.py
}
finally {
    Pop-Location
}
~~~

**Important:** this development seed script deletes the current timetable slots attached to the D3ECB class and inserts its predefined demonstration schedule. It is not a backup/recovery tool for a separately entered timetable. Back up and review data before using it on a database that already contains timetable entries.

## 10. Start all services

### Ubuntu / Linux — one command

~~~bash
chmod +x start-all.sh
./start-all.sh
~~~

The script starts the Compose database, waits for PostgreSQL to become healthy, applies pending Alembic migrations, starts FastAPI on port 8000, starts Admin on port 5177, starts the kiosk on port 5176, checks the HTTP endpoints and writes logs under logs/.

Press Ctrl+C in the launcher terminal to stop the application processes started by the script. The database container remains running.

### Windows — one command

Open PowerShell in the repository root:

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start-all.ps1
~~~

The script starts PostgreSQL, applies migrations and launches the backend and both Vite development servers as managed background processes. It writes logs under logs/. Press Ctrl+C in the launcher window to stop the application processes it started.

### Manual startup (any platform)

If you prefer separate terminals, use three terminals from the repository root.

Terminal 1 — backend, Linux:

~~~bash
cd backend
.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
~~~

Terminal 1 — backend, Windows PowerShell:

~~~powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
~~~

Terminal 2 — Admin:

~~~bash
npm run dev --prefix admin-portal -- --host 0.0.0.0 --port 5177 --strictPort
~~~

Terminal 3 — Kiosk:

~~~bash
npm run dev --prefix test-harness -- --host 0.0.0.0 --port 5176 --strictPort
~~~

Keep the database container running while using the application.

## 11. Open the applications

- Admin Portal: http://localhost:5177
- Kiosk: http://localhost:5176
- API health: http://localhost:8000/health
- API schema: http://localhost:8000/docs

Allow camera access when prompted by the browser. Camera access is suitable for local development on localhost. For access from another device or a non-local hostname, configure HTTPS and the correct API CORS origins.

## 12. Build and test

Frontend production builds:

~~~bash
npm run build --prefix admin-portal
npm run build --prefix test-harness
~~~

Backend tests, Linux:

~~~bash
cd backend
.venv/bin/python -m pytest
~~~

Backend tests, Windows PowerShell:

~~~powershell
cd backend
..\.venv\Scripts\python.exe -m pytest
~~~

## 13. Logs and troubleshooting

| Symptom | Checks / action |
|---|---|
| docker compose rejects include | Upgrade Compose to v2.20.3 or newer. |
| Database connection refused | Run docker compose ps; inspect docker compose logs db; check container health. |
| Port 5433 is occupied | Choose another host port and update POSTGRES_PORT in root .env and DATABASE_URL in backend/.env to the same port. |
| Backend port 8000 is occupied | Stop the old backend process or change the backend port and matching frontend proxy configuration. |
| Admin / Kiosk Vite port is occupied | Stop the existing Vite process or change the port in the launcher and use the same URL. |
| Kiosk npm ci cannot find the SDK archive | Confirm test-harness/vendor/ascentia-face-auth-sdk-0.1.4.tgz exists and that you have repository/package access. |
| API returns HTTP 500 | Inspect logs/backend.log and logs/backend-error.log for the server traceback. |
| Browser does not see a camera | Grant camera permission; use localhost or an HTTPS origin; verify no other application is holding the camera. |
| Admin shows no timetable sessions | Confirm that the class and timetable slots exist in the same database/plant selected by the admin session. |

Linux launcher logs:

~~~bash
tail -n 100 logs/backend.log
tail -n 100 logs/admin.log
tail -n 100 logs/kiosk.log
~~~

Windows launcher logs:

~~~powershell
Get-Content logs/backend.log -Tail 100
Get-Content logs/admin.log -Tail 100
Get-Content logs/kiosk.log -Tail 100
~~~

## 14. Stop containers and preserve data

Stop the database container:

~~~bash
docker compose stop
~~~

To remove the containers and network while retaining the named PostgreSQL volume:

~~~bash
docker compose down
~~~

**Do not use docker compose down -v** unless you intentionally want to delete the database volume and all records stored in it. Back up the database before maintenance or migration work.

## 15. Production-readiness checklist

Before deploying beyond a local test environment:

- Configure TLS/HTTPS and explicit allowed CORS origins.
- Replace every development credential and placeholder secret.
- Protect PostgreSQL with network restrictions, strong authentication and backups.
- Review biometric consent, lawful basis, retention, deletion, access logging and incident response.
- Review SDK redistribution rights; its current package metadata is UNLICENSED.
- Evaluate face-match thresholds and test false-accept / false-reject rates with a representative, consented test process.
- Add monitoring, rate limiting, operational alerting and a documented recovery procedure.

The local startup scripts are for development only; they are not production deployment or process-supervision tooling.
