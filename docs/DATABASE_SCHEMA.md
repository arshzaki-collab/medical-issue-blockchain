# Database Schema — MedChain AI-EHR

PostgreSQL 16 normalized schema managed via SQLAlchemy 2.0 (`backend/app/models/entities.py`) and Alembic (`backend/alembic/versions/0001_initial_schema.py`).

## Entity-Relationship Diagram

```mermaid
erDiagram
    ROLES ||--o{ USERS : assigns
    ORGANIZATIONS ||--o{ USERS : employs
    ORGANIZATIONS ||--o{ PATIENTS : registers
    USERS ||--o{ REFRESH_TOKENS : owns
    USERS ||--o{ PATIENTS : assigned_doctor
    USERS ||--o{ AUDIT_LOGS : triggers
    PATIENTS ||--o{ MEDICAL_IMAGES : has
    PATIENTS ||--o{ AI_ANALYSES : has
    PATIENTS ||--o{ MEDICAL_RECORDS : has
    MEDICAL_IMAGES ||--o{ AI_ANALYSES : analyzed_by
    MEDICAL_IMAGES ||--o{ MEDICAL_RECORDS : referenced_by
    AI_MODELS ||--o{ AI_ANALYSES : produces
    AI_ANALYSES ||--o| MEDICAL_RECORDS : reviewed_into
    MEDICAL_RECORDS ||--o{ BLOCKCHAIN_TRANSACTIONS : anchored_by
```

## Table Summary

| Table | Primary Key | Purpose |
| --- | --- | --- |
| `roles` | `id` (int) | RBAC roles (`ADMIN`, `DOCTOR`, `PATIENT`) |
| `organizations` | `id` (UUID) | Healthcare organizations & on-chain org ID mapping |
| `users` | `id` (UUID) | Clinicians, administrators, and patient portal accounts |
| `refresh_tokens` | `id` (UUID) | SHA-256 hashed revocable refresh tokens |
| `patients` | `id` (UUID) | Synthetic patient profiles with unique `pseudo_id` |
| `medical_images` | `id` (UUID) | Validated scan metadata, dimensions, and image SHA-256 |
| `ai_models` | `id` (UUID) | Registered model architectures, versions, and test metrics |
| `ai_analyses` | `id` (UUID) | AI prediction, class probabilities, Grad-CAM paths, latency |
| `medical_records` | `id` (UUID) | Clinician-reviewed EHR records, canonical SHA-256, tx ref |
| `blockchain_transactions` | `id` (UUID) | Immutable Ethereum transaction receipts & gas metadata |
| `audit_logs` | `id` (UUID) | Security and clinical event trail |
