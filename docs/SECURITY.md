# Security, Privacy & Academic Prototype Limitations

## Implemented Security Controls
- **Password Hashing**: Argon2id (`argon2-cffi`, time_cost=2, memory_cost=65536, parallelism=2).
- **Authentication**: Short-lived HS256 JWT access tokens (30m default) + SHA-256 hashed, revocable DB-persisted refresh tokens.
- **Backend RBAC**: Role enforcement (`ADMIN`, `DOCTOR`, `PATIENT`) on every API route and protected file/image endpoint.
- **Medical Image Validation**: Validates file extension (`.png`, `.jpg`, `.jpeg`), MIME type, size limit (10 MB), file magic bytes (`PNG`/`JPEG`), PIL image decoding, dimension bounds (64..8192 px), and re-encodes images to strip EXIF/embedded payloads.
- **Protected Storage**: Images, Grad-CAM maps, and PDF reports are stored outside public web roots and served exclusively via authenticated RBAC-checked FastAPI endpoints.
- **Rate Limiting**: SlowAPI rate limits on `/api/auth/login`, `/api/auth/register` (15/min), and `/api/ai/analyze` (20/min).
- **Audit Trail**: All auth events, patient edits, uploads, AI analyses, record confirmations, and blockchain transactions are logged to `audit_logs`.

## Academic Prototype Limitations & Production Requirements
This system is an **academic research prototype** and is **NOT** cleared for clinical deployment. Moving to a real healthcare setting would additionally require:
1. Regulatory medical device validation & clearance (e.g., FDA 510(k)/SaMD, CE-MDR) with multi-center prospective clinical trials.
2. HIPAA / GDPR / HITECH compliance controls, Business Associate Agreements, and formal DPIA.
3. Encryption-at-rest (KMS-managed AES-256) for PostgreSQL and DICOM/image object storage, plus TLS 1.3 everywhere.
4. Hardware Security Modules (HSM) or enterprise key management for clinician blockchain signing keys (never static local dev keys).
5. Full DICOM PACS/HL7 FHIR interoperability and institutional SSO/OIDC/MFA.
