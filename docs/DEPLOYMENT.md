# Deployment & Operations Guide

## Option A: Local Development (Recommended for Academic Demo)

### 1. Environment Configuration
```bash
cp .env.example .env
```

### 2. Start PostgreSQL 16
```bash
docker run -d --name medchain-postgres \
  -e POSTGRES_DB=medchain_ehr \
  -e POSTGRES_USER=medchain_user \
  -e POSTGRES_PASSWORD=medchain_dev_password \
  -p 5432:5432 --restart unless-stopped postgres:16-alpine
```

### 3. Run Database Migrations
```bash
cd backend
PYTHONPATH="..:." ../.venv/bin/alembic upgrade head
```

### 4. Start Local Hardhat Node & Deploy Smart Contract
```bash
cd blockchain
npx hardhat node --hostname 127.0.0.1 --port 8545
# In a second terminal:
npx hardhat run scripts/deploy.ts --network localhost
```

### 5. Train AI Models (If Checkpoints Not Yet Present)
```bash
PYTHONPATH="." .venv/bin/python -m ai_engine.training.train --arch all --epochs 3 --batch-size 64
```

### 6. Start Backend & Frontend
```bash
# Terminal A (Backend)
cd backend && PYTHONPATH="..:." ../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal B (Frontend)
cd frontend && npm run dev
```

Or use the all-in-one helper script:
```bash
./scripts/dev_start.sh
```

## Option B: Docker Compose Full Stack
```bash
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- Swagger Docs: `http://localhost:8000/docs`
- Local Ethereum RPC: `http://localhost:8545`
