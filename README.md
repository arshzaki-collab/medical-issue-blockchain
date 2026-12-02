# Medical Image Analysis Using Deep Learning with Blockchain-Based EHR (MedChain AI-EHR)

> **Academic Disclaimer**: This application is an **academic research and decision-support prototype**, **NOT** a clinically validated or regulatory-cleared medical diagnostic device. AI predictions and Grad-CAM heatmaps are model explanations only and must never be used as standalone medical diagnoses or with real patient-identifiable data (PHI).

---

## Project Overview

**MedChain AI-EHR** is a full-stack healthcare decision-support platform that combines deep-learning-based chest radiograph classification (**EfficientNet-B0** and **ResNet50**) and **Grad-CAM** visual explainability with a **tamper-evident Ethereum Smart Contract EHR registry** (`MedicalRecords.sol`) backed by **FastAPI**, **PostgreSQL 16**, and **React + TypeScript**.

Clinicians register synthetic patients, upload chest X-ray scans, run transfer-learned deep learning inference, inspect Grad-CAM saliency maps, confirm or override the AI screening assessment with clinical notes, anchor a canonical PII-free SHA-256 hash onto a local private Ethereum network, verify integrity against the smart contract, and export structured PDF reports.

---

## Main Features

- **Deep Learning Screening & Model Comparison**: Transfer-learned `EfficientNet-B0` and `ResNet50` pipelines for `Normal` vs `Pneumonia` chest X-ray classification, evaluated on a held-out 624-image test split.
- **Genuine Explainable AI (Grad-CAM)**: PyTorch activation and gradient hook-based Grad-CAM generating Original, Heatmap, and Overlaid saliency PNGs for every prediction.
- **Clinician-in-the-Loop EHR Workflow**: AI predictions are never auto-recorded as medical diagnoses; doctors must review and explicitly confirm, override, or flag follow-up before saving an EHR record.
- **Tamper-Evident Blockchain Integrity**: `MedicalRecords.sol` (Solidity `^0.8.24`) stores only `bytes32` pseudonymous patient hashes, canonical SHA-256 record hashes, model version hashes, organization IDs, authorized clinician addresses, and block timestamps — **zero PII on-chain**.
- **End-to-End Integrity Verification**: Recomputes canonical off-chain JSON SHA-256 hashes from PostgreSQL and verifies them against immutable on-chain state to detect any unauthorized record tampering.
- **Role-Based Access Control (RBAC)**: Backend-enforced `ADMIN`, `DOCTOR`, and `PATIENT` permissions with Argon2id password hashing, JWT + DB-backed revocable refresh tokens, SlowAPI rate limiting, and audit logs.
- **Secure Medical Image Ingestion**: Validates extension (`.png`, `.jpg`, `.jpeg`), MIME type, size (<= 10 MB), PNG/JPEG magic bytes, PIL decoding, and dimensions (64..8192 px), then re-encodes to strip EXIF metadata into protected storage.
- **Structured PDF Diagnostic Reports**: ReportLab-generated PDFs separating AI-generated findings from clinician-confirmed assessments, embedding Grad-CAM images and blockchain transaction proofs.

---

## System Architecture

```mermaid
flowchart LR
    U["Admin / Doctor / Patient Browser"] --> FE["React + Vite Frontend (:5173)"]
    FE -->|"REST API + JWT Bearer"| API["FastAPI Backend (:8000)"]
    API -->|"SQLAlchemy 2.0 / psycopg"| DB[("PostgreSQL 16 (:5432)")]
    API -->|"Protected Local Storage"| ST["Images / Grad-CAM / PDFs"]
    API -->|"PyTorch Inference + Grad-CAM"| AI["AI Engine (EfficientNet-B0 / ResNet50)"]
    API -->|"Web3.py JSON-RPC"| BC["Hardhat Ethereum Node (:8545) / MedicalRecords.sol"]
```

For full architectural, sequence, and ER diagrams, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md).

---

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite 6, Tailwind CSS 3, React Router 6, Recharts, Lucide Icons, Axios, Vitest
- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16 (`psycopg`), Argon2id (`argon2-cffi`), PyJWT, SlowAPI, ReportLab, Web3.py
- **AI / Deep Learning**: PyTorch 2.2, Torchvision 0.17, OpenCV, Scikit-Learn, Pillow, MedMNIST
- **Blockchain**: Solidity `0.8.24`, Hardhat, Ethers.js v6, TypeChain, Chai/Mocha
- **Infrastructure**: Docker, Docker Compose, Nginx

---

## Project Directory Structure

```text
.
├── ai_engine/
│   ├── artifacts/
│   │   ├── evaluations/          # Held-out test metrics JSON & comparison.json
│   │   └── model_registry.json   # Trained model metadata registry
│   ├── datasets/                 # PneumoniaMNIST & patient-split ImageFolder loader
│   ├── evaluation/               # Accuracy, Precision, Recall, F1, ROC-AUC, Sensitivity, Specificity
│   ├── explainability/           # PyTorch forward/backward hook Grad-CAM
│   ├── inference/                # Checkpoint loader & ModelNotReadyError guard
│   ├── models/                   # EfficientNet-B0 & ResNet50 transfer-learning builders
│   ├── preprocessing/            # Modality-specific torchvision transforms
│   ├── tests/                    # AI engine unit tests
│   └── training/                 # Training & validation CLI
├── backend/
│   ├── alembic/                  # Alembic migrations (0001_initial_schema)
│   ├── app/
│   │   ├── api/                  # auth, patients, images, ai, records, blockchain, dashboard, admin
│   │   ├── core/                 # Settings, DB engine, SlowAPI limiter
│   │   ├── models/               # 11 normalized PostgreSQL tables
│   │   ├── schemas/              # Pydantic v2 schemas
│   │   ├── security/             # Argon2id, JWT, RBAC dependencies
│   │   └── services/             # Audit, Web3, canonical SHA-256, image validation, PDF, seed
│   └── tests/                    # Backend unit & full E2E integration tests
├── blockchain/
│   ├── contracts/                # MedicalRecords.sol
│   ├── scripts/                  # deploy.ts
│   └── test/                     # Hardhat smart contract & access-control tests
├── docs/                         # 8 technical & operational guides
├── frontend/                     # React + TypeScript application (17 views)
├── infrastructure/docker/        # Backend, Frontend, Blockchain Dockerfiles & nginx.conf
├── scripts/                      # Local dev orchestration script (dev_start.sh)
├── storage/                      # Protected local storage (gitignored contents)
├── docker-compose.yml
├── .env.example
├── DEVELOPMENT_STATUS.md
└── LICENSE
```

---

## Prerequisites

- **Python** 3.12+ (`uv` or `pip`)
- **Node.js** 20+ and **npm**
- **Docker** (for PostgreSQL 16 or full Docker Compose stack)

---

## Installation & Environment Configuration

### 1. Environment Variables
```bash
cp .env.example .env
```
Review `.env` and update `JWT_SECRET_KEY` and database credentials if needed. Never commit `.env` to Git.

### 2. Python Virtual Environment & Dependencies
```bash
uv venv --python python3.12 .venv
uv pip install --python .venv/bin/python -r backend/requirements.txt -r ai_engine/requirements.txt
```

### 3. Blockchain Dependencies
```bash
cd blockchain
npm install
npx hardhat compile
cd ..
```

### 4. Frontend Dependencies
```bash
cd frontend
npm install
cd ..
```

---

## PostgreSQL Configuration

Start PostgreSQL 16 via Docker matching `.env.example` defaults (`medchain_ehr` / `medchain_user`):

```bash
docker run -d --name medchain-postgres \
  -e POSTGRES_DB=medchain_ehr \
  -e POSTGRES_USER=medchain_user \
  -e POSTGRES_PASSWORD=medchain_dev_password \
  -p 5432:5432 --restart unless-stopped postgres:16-alpine
```

Apply Alembic migrations:
```bash
cd backend
PYTHONPATH="..:." ../.venv/bin/alembic upgrade head
cd ..
```

---

## Dataset Setup, AI Model Setup & Model Training

Large dataset binaries (`*.npz`, 204 MB) and trained PyTorch checkpoint binaries (`*.pt`, 16 MB & 90 MB) are excluded from Git via `.gitignore` to keep the repository lightweight.

### Option A: Automatic Research Dataset (`PneumoniaMNIST`, 224×224, CC BY 4.0)
Running the training command automatically downloads and MD5-verifies `pneumoniamnist_224.npz` (derived from Kermany et al., *Cell* 2018) into `ai_engine/datasets/data/`:

```bash
PYTHONPATH="." .venv/bin/python -m ai_engine.training.train \
  --arch all \
  --epochs 3 \
  --batch-size 64 \
  --lr 5e-4 \
  --max-train-samples 1600 \
  --train-mode top_block \
  --source medmnist
```

### Option B: Manual Full-Resolution Dataset (`ImageFolder`)
Place images in `ai_engine/datasets/data/` under `NORMAL/` and `PNEUMONIA/` (or pre-split `train/`, `val/`, `test/`). The dataset loader extracts patient IDs via `extract_patient_id()` and uses `GroupShuffleSplit` to prevent data leakage across splits:

```bash
PYTHONPATH="." .venv/bin/python -m ai_engine.training.train --arch all --source imagefolder --epochs 5 --batch-size 32
```

### Measured Held-Out Test Set Metrics (624 Real Test Images)
Saved in [comparison.json](ai_engine/artifacts/evaluations/comparison.json):

| Metric | EfficientNet-B0 (`v1.0.0`) | ResNet50 (`v1.0.0`) |
| --- | ---: | ---: |
| **Accuracy** | 94.07% | 87.66% |
| **Precision** | 94.91% | 83.80% |
| **Recall / Sensitivity** | 95.64% | 99.49% |
| **Specificity** | 91.45% | 67.95% |
| **F1-Score** | 95.27% | 90.97% |
| **ROC-AUC** | 97.38% | 98.22% |

---

## Blockchain Deployment & Smart Contract Interaction

Start the local Hardhat Ethereum node (`chainId: 31337`):
```bash
cd blockchain
npx hardhat node --hostname 127.0.0.1 --port 8545
```

In a second terminal, deploy `MedicalRecords.sol`, register `ORG-METRO-GENERAL-01`, authorize clinician signers, and generate `blockchain/deployment.json`:
```bash
cd blockchain
npx hardhat run scripts/deploy.ts --network localhost
```

Core contract functions in [MedicalRecords.sol](blockchain/contracts/MedicalRecords.sol):
- `registerOrganization(bytes32 orgId, string name)` (`onlyAdmin`)
- `authorizeDoctor(address doctor, bytes32 orgId)` / `revokeDoctor(address doctor)` (`onlyAdmin`)
- `storeMedicalRecord(bytes32 recordId, bytes32 patientPseudoIdHash, bytes32 recordHash, bytes32 modelVersionHash)` (`onlyAuthorizedDoctor`)
- `verifyMedicalRecord(bytes32 recordId, bytes32 expectedRecordHash)`
- `getRecordMetadata(bytes32 recordId)`

---

## Running Backend & Frontend

### Backend Startup
```bash
cd backend
PYTHONPATH="..:." ../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```
- **API Base URL**: `http://localhost:8000/api`
- **Swagger / OpenAPI Documentation**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Frontend Startup
```bash
cd frontend
npm run dev -- --host 0.0.0.0 --port 5173
```
- **Frontend URL**: `http://localhost:5173`

Or run all local services together:
```bash
./scripts/dev_start.sh
```

### Seeded Demo Accounts
| Role | Email | Password |
| --- | --- | --- |
| **Doctor** | `doctor@medchain.org` | `Doctor123!` |
| **Admin** | `admin@medchain.org` | `Admin123!` |
| **Patient** | `patient@medchain.org` | `Patient123!` |

---

## Docker Startup

Run the full containerized stack (PostgreSQL, Hardhat node, FastAPI backend, Nginx-served React frontend):
```bash
docker compose up --build
```

---

## Testing Instructions

```bash
# 1. Solidity Smart Contract Tests (5 tests)
cd blockchain && npx hardhat test

# 2. AI Engine Unit Tests (4 tests)
PYTHONPATH="." .venv/bin/pytest ai_engine/tests -v

# 3. Backend Unit & Full E2E Integration Tests (5 tests; requires running Postgres & Hardhat)
PYTHONPATH=".:backend" .venv/bin/pytest backend/tests -v

# 4. Frontend Production Build & Vitest Component Tests (5 tests)
cd frontend && npm run build && npm test
```

---

## Application Views / Screenshots Overview

The React frontend implements 17 integrated routes across desktop and mobile viewports (light mode default + dark mode toggle):
1. **Authentication** (`/login`, `/register`) — JWT login with one-click synthetic demo accounts and role registration.
2. **Clinical Dashboard** (`/`) — Real database-backed KPIs and Recharts visualizations (monthly scans, prediction distribution, test-set model comparison, blockchain activity).
3. **Patient Management** (`/patients`, `/patients/new`, `/patients/:id`) — Synthetic patient directory, pseudonymous `PAT-SYNTH-*` registration, and chronological EHR timeline.
4. **AI Screening & Grad-CAM Workspace** (`/upload`, `/analysis`, `/analysis/:id/explainability`) — Validated X-ray upload, live `EfficientNet-B0`/`ResNet50` inference, Original/Heatmap/Overlay Grad-CAM viewer, and mandatory clinician review form.
5. **EHR, Reports & Blockchain Verification** (`/records`, `/records/:id/report`, `/blockchain/verify`, `/blockchain/transactions`) — Structured report + PDF export, live SHA-256 tamper verification, and transaction ledger.
6. **Administration & Settings** (`/admin/users`, `/admin/audit-logs`, `/settings`, `/profile`) — RBAC user management, security audit trail, model registry, and profile settings.

*(No static screenshot image binaries are committed in this repository; launch the live UI at `http://localhost:5173` after starting the services above.)*

---

## Security & Privacy Considerations

- **Zero PII On-Chain**: Only `bytes32` hashes and timestamps are stored on Ethereum; names, contact info, raw scans, and notes stay off-chain.
- **Authentication & RBAC**: Argon2id password hashing, short-lived HS256 JWTs, revocable SHA-256 refresh tokens, SlowAPI rate limiting, and backend-enforced role checks.
- **Upload Hardening**: Extension, MIME, size, magic-byte, and PIL validation with EXIF-stripping re-encoding; protected file serving requires valid Bearer JWT + RBAC check.
- See [docs/SECURITY.md](docs/SECURITY.md) for full security controls and production hardening requirements.

---

## Known Limitations

- **Academic Prototype Only**: Not clinically validated or regulatory-cleared (FDA/CE); never use with real patient data.
- **Untrained Future Modalities**: `brain_mri` and `skin_lesion` exist only as inactive extensible configuration slots in [registry.py](ai_engine/registry.py) and are strictly blocked until dedicated datasets and trained checkpoints are provided.
- **Local Ephemeral Hardhat Chain**: Local Hardhat node state resets on restart; re-run `npx hardhat run scripts/deploy.ts --network localhost` whenever restarting the node.
- **Large Artifacts Excluded from Git**: Train checkpoints locally using the AI training command above before running `/api/ai/analyze`.
