# API Documentation — MedChain AI-EHR

Interactive OpenAPI / Swagger UI is available at `http://localhost:8000/docs` (ReDoc at `http://localhost:8000/redoc`).

Base URL: `http://localhost:8000/api`

## Authentication & Profile
- `POST /api/auth/register` — Register a `DOCTOR` or `PATIENT` account (rate-limited: 15/min)
- `POST /api/auth/login` — Obtain JWT access token + revocable refresh token (rate-limited: 15/min)
- `POST /api/auth/refresh` — Rotate refresh token and issue new access token
- `POST /api/auth/logout` — Revoke refresh token
- `GET /api/auth/me` — Get current authenticated user profile
- `PUT /api/auth/me` — Update current user's name, specialty, or optional Ethereum address

## Patient Management
- `POST /api/patients` — Create synthetic patient (`ADMIN`, `DOCTOR`)
- `GET /api/patients?search=` — List/search patients (RBAC-scoped for `PATIENT`)
- `GET /api/patients/{id}` — Retrieve patient profile
- `PUT /api/patients/{id}` — Update permitted patient details (`ADMIN`, `DOCTOR`)
- `GET /api/patients/{id}/history` — Full chronological timeline (images, AI analyses, EHR records)

## Medical Images
- `POST /api/images/upload` — Upload & validate PNG/JPG/JPEG chest X-ray (`ADMIN`, `DOCTOR`)
- `GET /api/images` — List uploaded scan metadata
- `GET /api/images/{id}` — Get image metadata
- `GET /api/images/{id}/file` — Stream protected image file (Bearer JWT required)
- `DELETE /api/images/{id}` — Delete unreferenced image (`ADMIN`, `DOCTOR`)

## AI Inference & Explainability
- `GET /api/ai/models` — List active and planned imaging models with status
- `GET /api/ai/evaluations` — Real test-set evaluation metrics & comparison report
- `POST /api/ai/analyze` — Run PyTorch inference + Grad-CAM (`ADMIN`, `DOCTOR`, 20/min)
- `GET /api/ai/analyses` — List AI analyses
- `GET /api/ai/analyses/{id}` — Get analysis result
- `GET /api/ai/analyses/{id}/gradcam/{kind}` — Serve `original`, `heatmap`, or `overlay` PNG

## Electronic Health Records & PDF Reports
- `POST /api/records` — Save clinician-reviewed EHR record & optionally anchor on-chain (`ADMIN`, `DOCTOR`)
- `GET /api/records` — List confirmed EHR records
- `GET /api/records/{id}` — Get EHR record details
- `GET /api/records/{id}/report?format=json|pdf` — Structured JSON report or downloadable PDF report

## Blockchain Verification
- `GET /api/blockchain/status` — Live Hardhat RPC node & `MedicalRecords.sol` status
- `POST /api/blockchain/records` — Anchor an unsubmitted EHR record hash on-chain (`ADMIN`, `DOCTOR`)
- `GET /api/blockchain/records/{id}` — List blockchain transactions for an EHR record
- `GET /api/blockchain/verify/{id}` — Recompute canonical SHA-256 and verify against smart contract
- `GET /api/blockchain/transactions` — List all blockchain anchoring transactions

## Dashboard, Admin & Audit
- `GET /api/dashboard/overview` — Live database counts and recent audit activity
- `GET /api/dashboard/analytics` — Monthly scans, prediction distribution, model evals, blockchain activity
- `GET /api/audit/logs` — Filterable audit log (`ADMIN` only)
- `GET /api/users`, `POST /api/users`, `PUT /api/users/{id}` — Admin user management (`ADMIN` only)
- `GET /api/organizations` — List organizations (`ADMIN`, `DOCTOR`)
