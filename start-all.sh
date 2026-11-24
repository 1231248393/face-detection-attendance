#!/usr/bin/env bash

set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
LOGS="$ROOT/logs"

cd "$ROOT"
mkdir -p "$LOGS"

# Create local environment files from templates on first run.
[ -f "$ROOT/.env" ] || cp "$ROOT/.env.example" "$ROOT/.env"
[ -f "$ROOT/backend/.env" ] || cp "$ROOT/backend/.env.example" "$ROOT/backend/.env"
[ -f "$ROOT/admin-portal/.env" ] || cp "$ROOT/admin-portal/.env.example" "$ROOT/admin-portal/.env"
[ -f "$ROOT/test-harness/.env" ] || cp "$ROOT/test-harness/.env.example" "$ROOT/test-harness/.env"

PIDS=()
NAMES=()

cleanup() {
    echo ""
    echo "Stopping Face Ascentia services..."

    for pid in "${PIDS[@]}"; do
        kill -TERM -- "-$pid" 2>/dev/null || true
    done

    for pid in "${PIDS[@]}"; do
        wait "$pid" 2>/dev/null || true
    done

    PIDS=()
    echo "Application services stopped."
}

trap cleanup EXIT
trap 'exit 130' INT TERM

# Check required software
for cmd in docker npm curl ss setsid; do
    command -v "$cmd" >/dev/null || {
        echo "Missing command: $cmd"
        exit 1
    }
done

if [ ! -x "$ROOT/backend/.venv/bin/python" ]; then
    echo "Python environment not found: backend/.venv"
    exit 1
fi

echo "======================================"
echo "       GNE FACE ASCENTIA"
echo "======================================"

# 1. Start database
echo "[1/5] Starting PostgreSQL..."
docker compose up -d

# Wait for database readiness
DB_READY=0

for i in {1..60}; do
    if docker exec face-auth-db \
        pg_isready -U face_auth -d face_auth >/dev/null 2>&1; then
        DB_READY=1
        break
    fi
    sleep 1
done

if [ "$DB_READY" -ne 1 ]; then
    echo "ERROR: PostgreSQL did not become ready."
    docker compose ps
    exit 1
fi

echo "PostgreSQL is ready."

# 2. Apply pending migrations
echo "[2/5] Checking database migrations..."

(
    cd "$ROOT/backend"
    .venv/bin/python -m alembic upgrade head
)

echo "Database migrations completed."

# Start a service only if its port is free.
start_service() {
    local name="$1"
    local port="$2"
    local logfile="$3"
    local directory="$4"
    shift 4

    if ss -ltnH "sport = :$port" | grep -q .; then
        echo "$name: port $port already occupied; reusing existing listener."
        return
    fi

    echo "Starting $name on port $port..."

    (
        cd "$directory"
        exec setsid "$@"
    ) >> "$LOGS/$logfile" 2>&1 &

    local pid=$!
    PIDS+=("$pid")
    NAMES+=("$name")
}

# 3. FastAPI
echo "[3/5] Starting backend..."

start_service \
    "FastAPI" 8000 backend.log "$ROOT/backend" \
    "$ROOT/backend/.venv/bin/python" \
    -m uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8000

# 4. Admin portal
echo "[4/5] Starting Admin..."

start_service \
    "Admin" 5177 admin.log "$ROOT/admin-portal" \
    npm run dev -- \
    --host 0.0.0.0 --port 5177 --strictPort

# 5. Kiosk
echo "[5/5] Starting Kiosk..."

start_service \
    "Kiosk" 5176 kiosk.log "$ROOT/test-harness" \
    npm run dev -- \
    --host 0.0.0.0 --port 5176 --strictPort

# Wait and verify HTTP readiness
wait_url() {
    local name="$1"
    local url="$2"
    local logfile="$3"

    echo "Checking $name..."

    for i in {1..40}; do
        if curl -fsS "$url" >/dev/null 2>&1; then
            echo "$name is responding."
            return 0
        fi
        sleep 1
    done

    echo "ERROR: $name did not respond."
    tail -n 60 "$LOGS/$logfile" || true
    return 1
}

wait_url "Backend" "http://127.0.0.1:8000/openapi.json" backend.log
wait_url "Admin" "http://127.0.0.1:5177/" admin.log
wait_url "Kiosk" "http://127.0.0.1:5176/" kiosk.log

echo ""
echo "======================================"
echo " ALL SERVICES ARE RESPONDING"
echo "======================================"
echo "Backend : http://localhost:8000/docs"
echo "Admin   : http://localhost:5177"
echo "Kiosk   : http://localhost:5176"
echo ""
echo "Logs: $LOGS"
echo "Press CTRL+C to stop services started by this script."
echo "======================================"

# Monitor services started by this script.
if [ "${#PIDS[@]}" -gt 0 ]; then
    while true; do
        for i in "${!PIDS[@]}"; do
            if ! kill -0 "${PIDS[$i]}" 2>/dev/null; then
                echo "ERROR: ${NAMES[$i]} stopped."
                tail -n 60 "$LOGS/$(case "${NAMES[$i]}" in
                    FastAPI) echo backend.log ;;
                    Admin) echo admin.log ;;
                    Kiosk) echo kiosk.log ;;
                esac)" || true
                exit 1
            fi
        done
        sleep 2
    done
fi

echo "All services were already running."
