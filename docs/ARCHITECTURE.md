# Architecture and Data Flow

## Components

### Browser kiosk — test-harness/

The React/Vite kiosk is a browser-based host/test harness for @ascentia/face-auth-sdk. The SDK package provides camera and face-authentication UI flows to the host page. The repository README in sdk/ documents the intended host integration pattern.

### Administration portal — admin-portal/

The React/TypeScript portal uses a session token returned by the backend. Navigation and features are gated by permission codes returned at login. The backend independently enforces role-based and plant-scoped permissions for API requests.

The portal includes registration review, student/employee views, plant/admin management, audit/authentication logs and lecture attendance.

### API — backend/

FastAPI exposes authentication, registration, plant, admin, kiosk and lecture endpoints. SQLAlchemy services and repositories perform database access. Pydantic models define request and response contracts. Alembic manages schema migrations.

### Database — PostgreSQL 16 + pgvector

The Docker Compose service uses the pgvector/pgvector:pg16 image. The database persists in the named face_auth_pgdata volume. The local host port is 5433; the container port is 5432.

## Development request flow

1. The browser opens the Admin Portal or Kiosk on localhost.
2. Vite forwards browser requests under /api to FastAPI on port 8000.
3. FastAPI validates the request, authentication/session and permission requirements.
4. Services use SQLAlchemy to read or write PostgreSQL records.
5. The browser receives a JSON response and updates the displayed workflow.

## Face-authentication flow

The SDK owns the browser-side camera and capture experience. The backend owns authentication/enrollment decisions and persistence. The SDK README describes camera capture, blink/liveness prompts and the host integration API. A host application must provide a reachable API origin and appropriate CORS configuration.

## Lecture-attendance flow

The academic class and timetable-slot records define the weekly timetable. The lecture routes/services derive sessions for a requested date and record attendance events against a timetable slot and employee. Admin and kiosk must use the same backend/database and the appropriate plant/class context to display consistent sessions.

The development seed at backend/testing/dev-enroll/seed_d3ecb_timetable.py supplies a fixed D3ECB example timetable. It is optional and replaces slots for that class when re-run.

## Local ports

| Process | Port |
|---|---:|
| PostgreSQL host mapping | 5433 |
| FastAPI | 8000 |
| Admin Portal | 5177 |
| Kiosk | 5176 |

## Boundaries and limitations

- The kiosk is a browser test harness, not a native Android application.
- The local launchers support development startup; they are not production process supervisors.
- The repository does not include a production deployment configuration, institutional privacy review or a validated biometric performance report.
- The bundled SDK archive is marked UNLICENSED; confirm permissions before redistribution.
