#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "=== MedChain AI-EHR Local Development Startup ==="

if ! docker ps --format '{{.Names}}' | grep -q '^medchain-postgres$'; then
  echo "Starting PostgreSQL 16 container..."
  docker start medchain-postgres 2>/dev/null || docker run -d --name medchain-postgres \
    -e POSTGRES_DB=medchain_ehr \
    -e POSTGRES_USER=medchain_user \
    -e POSTGRES_PASSWORD=medchain_dev_password \
    -p 5432:5432 --restart unless-stopped postgres:16-alpine
fi

echo "Running Alembic migrations..."
(cd backend && PYTHONPATH="..:." ../.venv/bin/alembic upgrade head)

echo "Starting Hardhat node in background (logs: hardhat_node.log)..."
(cd blockchain && npx hardhat node --hostname 127.0.0.1 --port 8545 > "$ROOT_DIR/hardhat_node.log" 2>&1) &
HARDHAT_PID=$!
sleep 4

echo "Deploying MedicalRecords.sol..."
(cd blockchain && npx hardhat run scripts/deploy.ts --network localhost)

echo "Starting FastAPI backend on http://localhost:8000 (Swagger: http://localhost:8000/docs)..."
(cd backend && PYTHONPATH="..:." ../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 > "$ROOT_DIR/backend.log" 2>&1) &
BACKEND_PID=$!

echo "Starting React frontend on http://localhost:5173..."
(cd frontend && npm run dev > "$ROOT_DIR/frontend.log" 2>&1) &
FRONTEND_PID=$!

trap 'kill $HARDHAT_PID $BACKEND_PID $FRONTEND_PID 2>/dev/null || true' EXIT
echo "Services started! Press Ctrl+C to stop."
wait
