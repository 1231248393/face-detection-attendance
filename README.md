# Face Detection Attendance System

<p align="center">
  <strong>GNE Face Authentication & Lecture Attendance Platform</strong><br/>
  A multi-component attendance application with a browser kiosk, administration portal, FastAPI services and PostgreSQL.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white" />
  <img alt="React" src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=111827" />
  <img alt="FastAPI" src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white" />
  <img alt="PostgreSQL" src="https://img.shields.io/badge/Database-PostgreSQL%2016-4169E1?logo=postgresql&logoColor=white" />
  <img alt="Docker Compose" src="https://img.shields.io/badge/Runtime-Docker%20Compose-2496ED?logo=docker&logoColor=white" />
</p>

## Project overview

**Face Detection Attendance System** is a development platform for face-based student/employee authentication and lecture attendance workflows. It brings together a browser-based kiosk, an admin portal, a Python API and a PostgreSQL database.

The repository contains the application source, a React face-authentication SDK package, database migrations, local development infrastructure and a timetable/attendance implementation for the GNEC/GNDEC D3ECB demonstration class.

> **Project status:** Development / demonstration platform. Review the security, privacy, deployment and operational requirements in this README before using it with real people or production attendance records.

## Main capabilities

- **Face kiosk:** browser camera experience for face enrollment and authentication through the bundled SDK.
- **Enrollment review:** plant-scoped admin queue for reviewing, approving or rejecting pending registrations.
- **Admin portal:** permission-gated administration screens for students/employees, plant workspaces, admins, audit history and authentication logs.
- **Lecture timetable:** weekly class timetable with lecture, tutorial and practical/lab slots.
- **Lecture attendance:** date-specific lecture sessions and face-based check-in / check-out workflows.
- **Backend API:** FastAPI routes and services with SQLAlchemy, Pydantic settings and Alembic migrations.
- **Database:** PostgreSQL 16 with the pgvector image for face-embedding storage.
- **Local development:** Docker Compose plus one-command startup scripts for Ubuntu/Linux and Windows PowerShell.

The kiosk in this repository is a **browser-based React test harness** for the SDK. It is not a separately packaged native Android application. The SDK README describes how a host application such as Mendix can mount the face-authentication experience.

## Application architecture

~~~mermaid
flowchart LR
  K["Kiosk / React test harness"] -->|" /api via Vite proxy "| API["FastAPI"]
  A["Admin Portal / React"] -->|" /api via Vite proxy "| API
  API --> DB[("PostgreSQL 16 + pgvector")]
  API --> MIG["Alembic migrations"]
~~~

Both browser applications use the local Vite /api proxy during development. The API listens on port 8000; PostgreSQL is exposed on host port 5433 and listens on 5432 inside its container.

## Repository layout

| Path | Purpose |
|---|---|
| admin-portal/ | React + TypeScript administration portal |
| backend/ | FastAPI application, schemas, services, SQLAlchemy models, migrations and tests |
| test-harness/ | Browser kiosk / SDK integration test harness |
| sdk/ | Face-authentication SDK source and usage notes |
| test-harness/vendor/ | Versioned SDK package archive consumed by the kiosk |
| infrastructure/docker/ | PostgreSQL Docker Compose service definition |
| docker-compose.yml | Root Compose entry point |
| docs/INSTALLATION.md | Full Windows and Linux installation guide |
| docs/ARCHITECTURE.md | Component and data-flow notes |
| start-all.sh | Linux one-command development launcher |
| start-all.ps1 | Windows PowerShell one-command development launcher |

## Local service URLs

| Service | URL | Host port |
|---|---|---:|
| Admin Portal | http://localhost:5177 | 5177 |
| Face Attendance Kiosk | http://localhost:5176 | 5176 |
| FastAPI documentation | http://localhost:8000/docs | 8000 |
| FastAPI health check | http://localhost:8000/health | 8000 |
| PostgreSQL | localhost:5433 | 5433 |

The Compose database container listens on port 5432 internally. 5433 is the host-side port used to avoid conflicts with a locally installed PostgreSQL service.

## Installation

Read the complete platform-specific guide:

**[Windows and Linux installation guide](docs/INSTALLATION.md)**

The guide covers prerequisites, Docker setup, environment files, Python dependencies, Node dependencies, database migrations, development account setup, starting all services and troubleshooting.

### Quick start — Ubuntu / Linux

After installing Docker Engine + Docker Compose, Node.js LTS, Python 3.12 and Git:

~~~bash
git clone https://github.com/1231248393/face-detection-attendance.git
cd face-detection-attendance

cp .env.example .env
cp backend/.env.example backend/.env
cp admin-portal/.env.example admin-portal/.env
cp test-harness/.env.example test-harness/.env

python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/python -m pip install -r backend/requirements.txt

npm ci --prefix admin-portal
npm ci --prefix test-harness

./start-all.sh
~~~

The startup script starts PostgreSQL, applies pending migrations, starts FastAPI and launches both Vite applications. It uses the ports listed above. See the installation guide for Windows PowerShell commands and first-run database setup.

## Development database setup

For a new local development database, apply migrations before creating a development administrator. From the repository root:

~~~bash
cd backend
.venv/bin/python -m alembic upgrade head
~~~

A local plant admin can be created with the development seed utility:

~~~bash
cd backend
.venv/bin/python testing/dev-enroll/seed_admin.py --employee-id ADMIN001 --full-name "Local Development Admin" --password "REPLACE_WITH_A_UNIQUE_LOCAL_PASSWORD" --plant-code DEV01
~~~

Use your own local password. The seed utility is a development helper and should not be used as a production account-provisioning process.

The optional backend/testing/dev-enroll/seed_d3ecb_timetable.py script loads a **predefined demonstration timetable** for class D3ECB. It replaces the existing timetable slots attached to that class before reseeding them. Do not run it if you need to preserve manually entered D3ECB timetable slots.

## Configuration

Copy the example files to local .env files and review them before starting:

- Root .env — Docker Compose database settings.
- backend/.env — FastAPI database URL and backend settings.
- admin-portal/.env — Admin API base URL (local Vite proxy).
- test-harness/.env — Kiosk API base URL (local Vite proxy).

For this repository's local setup, keep the following values consistent in the root and backend environment files:

~~~dotenv
POSTGRES_PORT=5433
DATABASE_URL=postgresql+psycopg://face_auth:YOUR_LOCAL_DB_PASSWORD@localhost:5433/face_auth
~~~

The example files contain development placeholders only. Set a unique local database password and keep real .env files out of Git.

## Build checks

Run the frontend TypeScript/Vite production builds:

~~~bash
npm run build --prefix admin-portal
npm run build --prefix test-harness
~~~

Run backend tests from the backend directory:

~~~bash
cd backend
.venv/bin/python -m pytest
~~~

The commands above are verification commands; they do not imply that every external camera, biometric, browser or production deployment scenario has been validated.

## Security and privacy

Face images and face embeddings are sensitive biometric information. Before any real deployment:

- Obtain the required informed consent and confirm applicable institutional and legal requirements.
- Do not commit student photographs, face captures, embeddings, production credentials, private keys or real .env files.
- Keep the repository private while the bundled SDK package is marked UNLICENSED; confirm redistribution rights before making the repository public.
- Use HTTPS for remote browser access. Browser camera access is available on localhost in development; remote origins generally need a secure context.
- Replace development passwords, configure explicit CORS origins, restrict database access, protect backups and define retention/deletion procedures.
- Review face-match thresholds and false-accept / false-reject behaviour in a controlled evaluation before operational use.

## Documentation

- [Installation — Windows and Linux](docs/INSTALLATION.md)
- [Architecture and data flow](docs/ARCHITECTURE.md)
- [Face-authentication SDK notes](sdk/README.md)
- [Development enrollment notes](backend/testing/dev-enroll/README.md)

## License

The repository does not currently declare a project-wide open-source license. The bundled @ascentia/face-auth-sdk package metadata identifies it as UNLICENSED. Do not assume that source or SDK artifacts may be redistributed or used commercially without the relevant permission.
