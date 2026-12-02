# Blockchain Documentation — `MedicalRecords.sol`

## Overview

The smart contract `blockchain/contracts/MedicalRecords.sol` (Solidity `^0.8.24`) provides a tamper-evident audit registry deployed on a local private Hardhat Ethereum network (`chainId: 31337`).

## Security & Privacy Rules
- **Zero PII on-chain**: Patient names, phone numbers, emails, raw medical images, and clinical notes are NEVER written to the blockchain.
- **On-chain payload**: Only `bytes32` Keccak-256 identifiers (`recordId`, `patientPseudoIdHash`, `modelVersionHash`, `orgId`), the canonical `bytes32` SHA-256 `recordHash`, `submittedBy` address, and `block.timestamp`.
- **Immutability**: Once stored, a `recordId` cannot be overwritten (`RecordAlreadyExists` revert).
- **Access Control**:
  - `onlyAdmin`: `registerOrganization`, `setOrganizationActive`, `authorizeDoctor`, `revokeDoctor`.
  - `onlyAuthorizedDoctor`: `storeMedicalRecord` (requires both doctor authorization and active organization).

## Canonical SHA-256 Hashing Workflow
1. When a clinician confirms a record in `POST /api/records`, the backend constructs a deterministic JSON payload containing `record_id`, `record_code`, `patient_pseudo_id`, `image_id`, `image_sha256`, `scan_type`, `scan_date`, `ai_prediction`, `confidence_score`, `model_version`, `doctor_review_status`, `doctor_diagnosis`, `doctor_notes`, and `doctor_id`.
2. Keys are sorted (`json.dumps(..., sort_keys=True, separators=(",", ":"))`) and hashed with SHA-256.
3. During `GET /api/blockchain/verify/{id}`, the backend recomputes the SHA-256 hash from the live PostgreSQL row and calls `verifyMedicalRecord(recordId, recomputedHash)` on-chain. Any unauthorized off-chain modification immediately yields `TAMPERED`.

## Deployment & Testing
```bash
cd blockchain
npx hardhat compile
npx hardhat test
npx hardhat node --hostname 127.0.0.1 --port 8545
npx hardhat run scripts/deploy.ts --network localhost
```
