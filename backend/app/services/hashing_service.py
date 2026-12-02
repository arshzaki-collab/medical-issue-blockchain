"""Canonical cryptographic SHA-256 hashing for medical records and blockchain verification."""

import hashlib
import json
from typing import Any, Dict

from app.models.entities import MedicalImage, MedicalRecord, Patient


def canonical_json_bytes(payload: Dict[str, Any]) -> bytes:
    """Serialize dictionary deterministically with sorted keys and compact separators."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return serialized.encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_canonical_record_payload(
    record: MedicalRecord,
    patient: Patient,
    image: MedicalImage,
) -> Dict[str, Any]:
    """
    Build PII-free canonical payload for deterministic SHA-256 record hashing.
    Never includes patient full_name, phone, or email.
    """
    return {
        "record_id": str(record.id),
        "record_code": record.record_code,
        "patient_pseudo_id": patient.pseudo_id,
        "image_id": str(image.id),
        "image_sha256": image.sha256_hash,
        "scan_type": record.scan_type,
        "scan_date": record.scan_date.isoformat(),
        "ai_prediction": record.ai_prediction,
        "confidence_score": round(float(record.confidence_score), 6),
        "model_version": record.model_version,
        "doctor_review_status": record.doctor_review_status,
        "doctor_diagnosis": record.doctor_diagnosis,
        "doctor_notes": record.doctor_notes,
        "doctor_id": str(record.doctor_id),
    }


def compute_record_hash(
    record: MedicalRecord,
    patient: Patient,
    image: MedicalImage,
) -> str:
    payload = build_canonical_record_payload(record, patient, image)
    return sha256_hex(canonical_json_bytes(payload))
