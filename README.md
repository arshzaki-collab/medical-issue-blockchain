# MedChain AI-EHR — Medical Image Analysis Using Deep Learning with Blockchain-Based EHR

> **Academic Research Prototype Notice**: This application is an academic decision-support prototype and is **NOT** a clinically validated medical device. AI predictions and Grad-CAM heatmaps are model explanations only and never replace clinician judgment.

## Overview

MedChain AI-EHR integrates deep learning chest radiograph screening (**EfficientNet-B0** and **ResNet50** with genuine **Grad-CAM** explainability) with a tamper-evident **Ethereum Smart Contract EHR Registry** (`MedicalRecords.sol` on Hardhat) and a role-based **FastAPI + PostgreSQL + React** web platform.

## Key Features
- **Deep Learning Screening & Explainability**: Transfer-learned `EfficientNet-B0` (94.07% test accuracy, 97.38% ROC-AUC) and `ResNet50` (87.66% test accuracy, 98.22% ROC-AUC) trained on PneumoniaMNIST 224×224 (CC BY 4.0), with real PyTorch hook-based Grad-CAM visualizations.
- **Clinician-in-the-Loop Workflow**: AI outputs are never automatically recorded as medical diagnoses; clinicians must review predictions/heatmaps, confirm or override the assessment, and add clinical notes.
- **Blockchain-Secured Integrity**: Canonical PII-free SHA-256 hashes of diagnostic records are anchored in `MedicalRecords.sol`. Off-chain tampering is immediately detected by comparing recomputed SHA-256 hashes against the immutable smart contract.
- **Zero PII On-Chain**: Patient names, contact details, raw images, and notes remain strictly in protected PostgreSQL/filesystem storage; only pseudonymous `bytes32` hashes and timestamps are stored on-chain.
- **RBAC & Security**: Argon2id password hashing, JWT + revocable refresh tokens, backend-enforced `ADMIN`/`DOCTOR`/`PATIENT` roles, magic-byte + PIL medical image validation, SlowAPI rate limiting, and audit logs.
- **PDF Diagnostic Reports**: ReportLab-generated clinical research PDFs embedding metadata, AI findings, Grad-CAM artifacts, clinician review, and blockchain verification proof.

## Architecture & Directory Structure

```text
.
├── ai_engine/          # Datasets, preprocessing, ResNet50/EfficientNet-B0, training, eval, Grad-CAM
├── backend/            # FastAPI REST API, SQLAlchemy 2.0 models, Alembic migrations, RBAC, Web3, PDF
├── blockchain/         # Hardhat, MedicalRecords.sol, TypeScript deploy & Chai tests
├── docs/               # Architecture, DB schema, API, AI model, Blockchain, Security, User & Deploy docs
├── frontend/           # React 18 + Vite + TypeScript + Tailwind CSS + Recharts (17 views)
├── infrastructure/     # Dockerfiles and Nginx configuration
├── scripts/            # Local development startup helper
├── storage/            # Protected local storage for sanitized scans, Grad-CAM PNGs, and PDFs
├── docker-compose.yml
├── .env.example
└── DEVELOPMENT_STATUS.md
```

## Technology Stack
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons, Axios, Vitest
- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16 (`psycopg`), Argon2id, PyJWT, ReportLab, Web3.py
- **AI/ML**: PyTorch 2.2, Torchvision 0.17, OpenCV, Scikit-Learn, MedMNIST
- **Blockchain**: Solidity 0.8.24, Hardhat, Ethers.js v6, TypeChain

## Prerequisites
- Python 3.12+ (with `uv` or `pip`)
- Node.js 20+ & npm
- Docker (for PostgreSQL 16 or full Docker Compose stack)

## Installation & Setup

### 1. Environment Variables
```bash
cp .env.example .env
```

### 2. Python Virtual Environment & Dependencies
```bash
uv venv --python python3.12 .venv
uv pip install --python .venv/bin/python -r backend/requirements.txt -r ai_engine/requirements.txt
```

### 3. Blockchain Setup & Compilation
```bash
cd blockchain
npm install
npx hardhat compile
```

### 4. Frontend Dependencies
```bash
cd frontend
npm install
```

### 5. Dataset & Model Training (Optional if artifacts already generated)
```bash
PYTHONPATH="." .venv/bin/python -m ai_engine.training.train --arch all --epochs 3 --batch-size 64 --source medmnist
```
See [docs/AI_MODEL_DOCUMENTATION.md](docs/AI_MODEL_DOCUMENTATION.md) for manual Kermany/ImageFolder dataset instructions.

## Running the Application

### Quick Start (PostgreSQL + Hardhat + FastAPI + Vite)
1. Start PostgreSQL 16:
   ```bash
   docker run -d --name medchain-postgres \
     -e POSTGRES_DB=medchain_ehr \
     -e POSTGRES_USER=medchain_user \
     -e POSTGRES_PASSWORD=medchain_dev_password \
     -p 5432:5432 --restart unless-stopped postgres:16-alpine
   ```
2. Run migrations:
   ```bash
   cd backend && PYTHONPATH="..:." ../.venv/bin/alembic upgrade head
   ```
3. Start Hardhat local node & deploy `MedicalRecords.sol`:
   ```bash
   cd blockchain && npx hardhat node --hostname 127.0.0.1 --port 8545
   # In a separate terminal:
   cd blockchain && npx hardhat run scripts/deploy.ts --network localhost
   ```
4. Start FastAPI Backend:
   ```bash
   cd backend && PYTHONPATH="..:." ../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
5. Start React Frontend:
   ```bash
   cd frontend && npm run dev
   ```
Or run `./scripts/dev_start.sh` to orchestrate all local services.

### Service URLs
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000/api
- **Swagger / OpenAPI Docs**: http://localhost:8000/docs
- **Hardhat JSON-RPC**: http://127.0.0.1:8545

### Demo Accounts
| Role | Email | Password |
| --- | --- | --- |
| **Doctor** | `doctor@medchain.org` | `Doctor123!` |
| **Admin** | `admin@medchain.org` | `Admin123!` |
| **Patient** | `patient@medchain.org` | `Patient123!` |

## Running Tests
```bash
# Smart contract unit & access control tests
cd blockchain && npx hardhat test

# AI engine unit tests
PYTHONPATH="." .venv/bin/pytest ai_engine/tests -v

# Backend & full E2E integration tests (requires running Postgres & Hardhat node)
PYTHONPATH=".:backend" .venv/bin/pytest backend/tests -v

# Frontend build & component tests
cd frontend && npm run build && npm test
```

## Documentation Index
- [System Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [AI Model Documentation](docs/AI_MODEL_DOCUMENTATION.md)
- [Blockchain Documentation](docs/BLOCKCHAIN_DOCUMENTATION.md)
- [Security & Limitations](docs/SECURITY.md)
- [User Guide](docs/USER_GUIDE.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
