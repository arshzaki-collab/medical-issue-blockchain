"""Comprehensive backend unit, integration, RBAC, security, AI, and blockchain E2E tests."""

import io
import uuid
import numpy as np
from PIL import Image
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.entities import MedicalRecord
from app.services.hashing_service import canonical_json_bytes, sha256_hex
from tests.conftest import auth_headers


def _make_synthetic_xray_bytes(fmt: str = "PNG") -> bytes:
    """Create a synthetic 224x224 grayscale-like radiograph PNG/JPEG for upload tests."""
    arr = np.linspace(30, 210, 224 * 224, dtype=np.uint8).reshape(224, 224)
    img = Image.fromarray(arr, mode="L").convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


def test_canonical_hashing_determinism():
    a = canonical_json_bytes({"b": 2, "a": 1})
    b = canonical_json_bytes({"a": 1, "b": 2})
    assert a == b
    assert sha256_hex(a) == sha256_hex(b)


def test_auth_and_rbac_enforcement(client):
    # Unauthenticated access rejected
    assert client.get("/api/patients").status_code == 401

    # Login as patient, doctor, admin
    patient_hdrs = auth_headers(client, "patient@medchain.org", "Patient123!")
    doctor_hdrs = auth_headers(client, "doctor@medchain.org", "Doctor123!")
    admin_hdrs = auth_headers(client, "admin@medchain.org", "Admin123!")

    # Patient cannot access admin audit logs or create patients
    assert client.get("/api/audit/logs", headers=patient_hdrs).status_code == 403
    assert (
        client.post(
            "/api/patients",
            json={"full_name": "Unauthorized Attempt", "sex": "Female"},
            headers=patient_hdrs,
        ).status_code
        == 403
    )

    # Doctor cannot access admin audit logs or user management
    assert client.get("/api/audit/logs", headers=doctor_hdrs).status_code == 403
    assert client.get("/api/users", headers=doctor_hdrs).status_code == 403

    # Admin can access audit logs and users
    assert client.get("/api/audit/logs", headers=admin_hdrs).status_code == 200
    assert client.get("/api/users", headers=admin_hdrs).status_code == 200


def test_image_upload_security_rejects_malicious_files(client):
    doctor_hdrs = auth_headers(client, "doctor@medchain.org", "Doctor123!")
    patients = client.get("/api/patients", headers=doctor_hdrs).json()
    patient_id = patients[0]["id"]

    # Reject executable disguised as .png
    resp_exe = client.post(
        "/api/images/upload",
        data={"patient_id": patient_id, "modality": "chest_xray"},
        files={"file": ("malware.png", b"MZ\x90\x00\x03\x00\x00\x00evil", "image/png")},
        headers=doctor_hdrs,
    )
    assert resp_exe.status_code == 400

    # Reject unsupported extension (.sh)
    resp_sh = client.post(
        "/api/images/upload",
        data={"patient_id": patient_id, "modality": "chest_xray"},
        files={"file": ("script.sh", b"#!/bin/bash\necho hi", "text/plain")},
        headers=doctor_hdrs,
    )
    assert resp_sh.status_code == 400

    # Reject unactivated modality (brain_mri)
    valid_png = _make_synthetic_xray_bytes("PNG")
    resp_mod = client.post(
        "/api/images/upload",
        data={"patient_id": patient_id, "modality": "brain_mri"},
        files={"file": ("mri.png", valid_png, "image/png")},
        headers=doctor_hdrs,
    )
    assert resp_mod.status_code == 400


def test_full_end_to_end_clinical_ai_and_blockchain_workflow(client):
    doctor_hdrs = auth_headers(client, "doctor@medchain.org", "Doctor123!")

    # 1. Create synthetic patient
    unique_suffix = uuid.uuid4().hex[:6].upper()
    pt_resp = client.post(
        "/api/patients",
        json={
            "full_name": f"E2E Synthetic Patient {unique_suffix}",
            "sex": "Female",
            "blood_group": "A+",
            "clinical_notes": "Synthetic E2E test case.",
        },
        headers=doctor_hdrs,
    )
    assert pt_resp.status_code == 201, pt_resp.text
    patient_id = pt_resp.json()["id"]

    # 2. Upload valid chest X-ray PNG
    img_bytes = _make_synthetic_xray_bytes("PNG")
    up_resp = client.post(
        "/api/images/upload",
        data={"patient_id": patient_id, "modality": "chest_xray", "body_part": "Chest"},
        files={"file": ("chest_e2e.png", img_bytes, "image/png")},
        headers=doctor_hdrs,
    )
    assert up_resp.status_code == 201, up_resp.text
    image_id = up_resp.json()["id"]

    # 3. Verify image file is served through authenticated endpoint
    file_resp = client.get(f"/api/images/{image_id}/file", headers=doctor_hdrs)
    assert file_resp.status_code == 200
    assert client.get(f"/api/images/{image_id}/file").status_code == 401

    # 4. Run AI inference (requires trained checkpoint; verify real prediction & Grad-CAM)
    ai_resp = client.post(
        "/api/ai/analyze",
        json={"image_id": image_id, "architecture": "efficientnet_b0", "modality": "chest_xray"},
        headers=doctor_hdrs,
    )
    assert ai_resp.status_code == 201, ai_resp.text
    analysis = ai_resp.json()
    assert analysis["predicted_class"] in ("Normal", "Pneumonia")
    assert 0.0 <= analysis["confidence"] <= 1.0
    analysis_id = analysis["id"]

    # 5. Fetch Grad-CAM artifacts (original, heatmap, overlay)
    for kind in ("original", "heatmap", "overlay"):
        gc_resp = client.get(
            f"/api/ai/analyses/{analysis_id}/gradcam/{kind}", headers=doctor_hdrs
        )
        assert gc_resp.status_code == 200
        assert gc_resp.headers["content-type"].startswith("image/png")

    # 6. Clinician confirms review & saves medical record + anchors to Hardhat blockchain
    rec_resp = client.post(
        "/api/records",
        json={
            "analysis_id": analysis_id,
            "doctor_review_status": "CONFIRMED",
            "doctor_diagnosis": analysis["predicted_class"],
            "doctor_notes": "Reviewed Grad-CAM and confirmed screening result.",
            "anchor_to_blockchain": True,
        },
        headers=doctor_hdrs,
    )
    assert rec_resp.status_code == 201, rec_resp.text
    record = rec_resp.json()
    record_id = record["id"]
    assert record["blockchain_tx_hash"] is not None
    assert record["blockchain_verification_status"] == "ANCHORED"

    # 7. Verify integrity against blockchain
    ver_resp = client.get(f"/api/blockchain/verify/{record_id}", headers=doctor_hdrs)
    assert ver_resp.status_code == 200, ver_resp.text
    ver_data = ver_resp.json()
    assert ver_data["db_hash_matches"] is True
    assert ver_data["onchain_exists"] is True
    assert ver_data["onchain_integrity_valid"] is True
    assert ver_data["verification_status"] == "VERIFIED"

    # 8. Open patient history & verify record is present
    hist_resp = client.get(f"/api/patients/{patient_id}/history", headers=doctor_hdrs)
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()["records"]) == 1

    # 9. Export PDF diagnostic report
    pdf_resp = client.get(f"/api/records/{record_id}/report?format=pdf", headers=doctor_hdrs)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # 10. Simulate off-chain DB tampering & verify blockchain catches it!
    db: Session = SessionLocal()
    try:
        rec_row = db.query(MedicalRecord).filter(MedicalRecord.id == uuid.UUID(record_id)).first()
        original_notes = rec_row.doctor_notes
        rec_row.doctor_notes = "TAMPERED UNAUTHORIZED EDIT"
        db.commit()

        tamper_resp = client.get(f"/api/blockchain/verify/{record_id}", headers=doctor_hdrs)
        assert tamper_resp.status_code == 200
        tamper_data = tamper_resp.json()
        assert tamper_data["onchain_integrity_valid"] is False
        assert tamper_data["verification_status"] == "TAMPERED"

        # Restore original notes and re-verify
        rec_row.doctor_notes = original_notes
        db.commit()
        restore_resp = client.get(f"/api/blockchain/verify/{record_id}", headers=doctor_hdrs)
        assert restore_resp.json()["verification_status"] == "VERIFIED"
    finally:
        db.close()

    # 11. Dashboard telemetry reflects real DB counts
    ov_resp = client.get("/api/dashboard/overview", headers=doctor_hdrs)
    assert ov_resp.status_code == 200
    assert ov_resp.json()["verified_records"] >= 1

    # 12. Verify both trained models & evaluations are exposed, and ResNet50 inference works
    models_resp = client.get("/api/ai/models", headers=doctor_hdrs)
    assert models_resp.status_code == 200
    ready_archs = {m["architecture"] for m in models_resp.json()["models"] if m["active"]}
    assert {"efficientnet_b0", "resnet50"}.issubset(ready_archs)

    evals_resp = client.get("/api/ai/evaluations", headers=doctor_hdrs)
    assert evals_resp.status_code == 200
    assert "resnet50" in evals_resp.json()["models"]
    assert "efficientnet_b0" in evals_resp.json()["models"]

    rn_resp = client.post(
        "/api/ai/analyze",
        json={"image_id": image_id, "architecture": "resnet50", "modality": "chest_xray"},
        headers=doctor_hdrs,
    )
    assert rn_resp.status_code == 201, rn_resp.text
    assert rn_resp.json()["predicted_class"] in ("Normal", "Pneumonia")
