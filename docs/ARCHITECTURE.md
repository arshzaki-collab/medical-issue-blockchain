# System Architecture — MedChain AI-EHR

## 1. High-Level Overview

MedChain AI-EHR is a modular monorepo combining:
1. **React + TypeScript + Tailwind CSS Frontend** (`frontend/`)
2. **FastAPI + SQLAlchemy + PostgreSQL Backend** (`backend/`)
3. **PyTorch Deep Learning & Grad-CAM AI Engine** (`ai_engine/`)
4. **Hardhat + Solidity Private Ethereum Ledger** (`blockchain/`)

```mermaid
flowchart LR
    U["Clinician / Admin / Patient Browser"] --> FE["React + Vite Frontend (:5173)"]
    FE -->|"HTTPS / JWT Bearer REST API"| API["FastAPI Backend (:8000)"]
    API -->|"SQLAlchemy / psycopg"| DB[("PostgreSQL 16 (:5432)")]
    API -->|"Protected Local Filesystem"| ST["Storage (Images / Grad-CAM / PDF)"]
    API -->|"PyTorch Inference + Grad-CAM"| AI["AI Engine (EfficientNet-B0 / ResNet50)"]
    API -->|"Web3.py JSON-RPC"| BC["Hardhat Ethereum Node (:8545) / MedicalRecords.sol"]
```

## 2. End-to-End Clinical Screening & Integrity Workflow

```mermaid
sequenceDiagram
    actor Doctor
    participant UI as React Frontend
    participant API as FastAPI Backend
    participant AI as PyTorch AI Engine
    participant DB as PostgreSQL
    participant Chain as MedicalRecords.sol

    Doctor->>UI: Select Patient & Upload Chest X-Ray (PNG/JPEG)
    UI->>API: POST /api/images/upload
    API->>API: Validate extension, MIME, magic bytes, dimensions, strip EXIF
    API->>DB: Save MedicalImage metadata + image SHA-256
    Doctor->>UI: Run AI Analysis (EfficientNet-B0 or ResNet50)
    UI->>API: POST /api/ai/analyze
    API->>AI: Preprocess 224x224 + Forward/Backward Grad-CAM
    AI-->>API: Prediction, probabilities, Grad-CAM artifacts
    API->>DB: Save AIAnalysis
    Doctor->>UI: Review Grad-CAM, confirm/override diagnosis & notes
    UI->>API: POST /api/records
    API->>API: Compute canonical SHA-256 of PII-free record payload
    API->>DB: Save MedicalRecord
    API->>Chain: storeMedicalRecord(recordId, pseudoIdHash, recordHash, modelHash)
    Chain-->>API: Tx receipt + block number + timestamp
    API->>DB: Save BlockchainTransaction
    Doctor->>UI: Verify Integrity / Export PDF
```

## 3. Privacy & Off-Chain vs On-Chain Boundary

- **Off-Chain Protected Storage**: Patient demographics, clinical notes, raw medical radiographs, Grad-CAM images, and PDF reports reside strictly off-chain behind authenticated RBAC endpoints.
- **On-Chain Immutable Ledger**: Only `bytes32` Keccak-256 pseudonymous identifiers, SHA-256 record hashes, model version hashes, organization IDs, authorized clinician signer addresses, and block timestamps are stored in `MedicalRecords.sol`.
