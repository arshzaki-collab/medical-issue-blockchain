"""Medical record creation (doctor-confirmed), retrieval, and PDF report export."""

import secrets
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import (
    AIAnalysis,
    BlockchainTransaction,
    MedicalImage,
    MedicalRecord,
    Patient,
    User,
)
from app.schemas.schemas import MedicalRecordCreateRequest, MedicalRecordOut
from app.security.dependencies import get_current_user, require_roles
from app.services.audit_service import log_audit_event
from app.services.blockchain_service import BlockchainService, BlockchainUnavailableError
from app.services.hashing_service import compute_record_hash
from app.services.pdf_service import generate_record_pdf


router = APIRouter(prefix="/records", tags=["Electronic Health Records"])


def _enrich_record(record: MedicalRecord, db: Session) -> MedicalRecordOut:
    patient = db.query(Patient).filter(Patient.id == record.patient_id).first()
    doctor = db.query(User).filter(User.id == record.doctor_id).first()
    return MedicalRecordOut(
        id=record.id,
        record_code=record.record_code,
        patient_id=record.patient_id,
        patient_pseudo_id=patient.pseudo_id if patient else None,
        image_id=record.image_id,
        analysis_id=record.analysis_id,
        doctor_id=record.doctor_id,
        doctor_name=doctor.full_name if doctor else None,
        scan_type=record.scan_type,
        scan_date=record.scan_date,
        ai_prediction=record.ai_prediction,
        confidence_score=record.confidence_score,
        model_version=record.model_version,
        doctor_review_status=record.doctor_review_status,
        doctor_diagnosis=record.doctor_diagnosis,
        doctor_notes=record.doctor_notes,
        record_hash=record.record_hash,
        blockchain_tx_hash=record.blockchain_tx_hash,
        blockchain_verification_status=record.blockchain_verification_status,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _check_record_access(record: MedicalRecord, user: User, db: Session) -> None:
    role = user.role.name.upper()
    if role in ("ADMIN", "DOCTOR"):
        return
    if role == "PATIENT":
        patient = db.query(Patient).filter(Patient.id == record.patient_id).first()
        if patient and patient.portal_user_id == user.id:
            return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")


@router.post("", response_model=MedicalRecordOut, status_code=status.HTTP_201_CREATED)
def create_medical_record(
    request: Request,
    payload: MedicalRecordCreateRequest,
    current_user: User = Depends(require_roles("ADMIN", "DOCTOR")),
    db: Session = Depends(get_db),
):
    analysis = db.query(AIAnalysis).filter(AIAnalysis.id == payload.analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI analysis not found.")

    existing = db.query(MedicalRecord).filter(MedicalRecord.analysis_id == analysis.id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A confirmed medical record already exists for this AI analysis.",
        )

    patient = db.query(Patient).filter(Patient.id == analysis.patient_id).first()
    image = db.query(MedicalImage).filter(MedicalImage.id == analysis.image_id).first()
    if not patient or not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked patient or image missing.")

    record_id = uuid.uuid4()
    record_code = f"REC-{secrets.token_hex(4).upper()}"

    record = MedicalRecord(
        id=record_id,
        record_code=record_code,
        patient_id=patient.id,
        image_id=image.id,
        analysis_id=analysis.id,
        doctor_id=current_user.id,
        organization_id=current_user.organization_id,
        scan_type=image.modality,
        scan_date=image.scan_date,
        ai_prediction=analysis.predicted_class,
        confidence_score=analysis.confidence,
        model_version=analysis.model_version,
        doctor_review_status=payload.doctor_review_status,
        doctor_diagnosis=payload.doctor_diagnosis.strip(),
        doctor_notes=payload.doctor_notes.strip(),
        record_hash="",
        blockchain_verification_status="NOT_SUBMITTED",
    )
    record.record_hash = compute_record_hash(record, patient, image)
    db.add(record)
    db.flush()

    if payload.anchor_to_blockchain:
        bc = BlockchainService()
        try:
            receipt = bc.store_medical_record(
                record_id_str=record.record_code,
                patient_pseudo_id=patient.pseudo_id,
                record_hash_hex=record.record_hash,
                model_version=record.model_version,
            )
            record.blockchain_tx_hash = receipt["tx_hash"]
            record.blockchain_verification_status = "ANCHORED"
            db.add(
                BlockchainTransaction(
                    medical_record_id=record.id,
                    tx_hash=receipt["tx_hash"],
                    block_number=receipt["block_number"],
                    contract_address=receipt["contract_address"],
                    chain_record_id_hex=receipt["chain_record_id_hex"],
                    patient_pseudo_id_hash_hex=receipt["patient_pseudo_id_hash_hex"],
                    record_hash_hex=receipt["record_hash_hex"],
                    submitted_by_address=receipt["submitted_by_address"],
                    gas_used=receipt["gas_used"],
                    status="CONFIRMED",
                    onchain_timestamp=receipt["onchain_timestamp"],
                )
            )
        except (BlockchainUnavailableError, RuntimeError) as exc:
            record.blockchain_verification_status = "FAILED"
            log_audit_event(
                db=db,
                action="BLOCKCHAIN_ANCHOR_FAILED",
                resource_type="medical_record",
                resource_id=str(record.id),
                actor=current_user,
                request=request,
                details={"error": str(exc)},
            )

    log_audit_event(
        db=db,
        action="MEDICAL_RECORD_CREATED",
        resource_type="medical_record",
        resource_id=str(record.id),
        actor=current_user,
        request=request,
        details={
            "record_code": record.record_code,
            "doctor_review_status": record.doctor_review_status,
            "blockchain_status": record.blockchain_verification_status,
        },
    )
    db.commit()
    db.refresh(record)
    return _enrich_record(record, db)


@router.get("", response_model=List[MedicalRecordOut])
def list_records(
    patient_id: Optional[uuid.UUID] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(MedicalRecord)
    if current_user.role.name.upper() == "PATIENT":
        patient = db.query(Patient).filter(Patient.portal_user_id == current_user.id).first()
        if not patient:
            return []
        query = query.filter(MedicalRecord.patient_id == patient.id)
    elif patient_id:
        query = query.filter(MedicalRecord.patient_id == patient_id)

    records = query.order_by(MedicalRecord.created_at.desc()).all()
    return [_enrich_record(r, db) for r in records]


@router.get("/{record_id}", response_model=MedicalRecordOut)
def get_record(
    record_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.query(MedicalRecord).filter(MedicalRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical record not found.")
    _check_record_access(record, current_user, db)
    return _enrich_record(record, db)


@router.get("/{record_id}/report")
def get_record_report_data(
    record_id: uuid.UUID,
    format: str = "json",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.query(MedicalRecord).filter(MedicalRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical record not found.")
    _check_record_access(record, current_user, db)

    patient = db.query(Patient).filter(Patient.id == record.patient_id).first()
    image = db.query(MedicalImage).filter(MedicalImage.id == record.image_id).first()
    analysis = db.query(AIAnalysis).filter(AIAnalysis.id == record.analysis_id).first()
    doctor = db.query(User).filter(User.id == record.doctor_id).first()

    if format.lower() == "pdf":
        pdf_path = generate_record_pdf(record, patient, image, analysis, doctor)
        record.report_path = str(pdf_path)
        db.commit()
        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename=f"{record.record_code}_diagnostic_report.pdf",
        )

    return {
        "application": "MedChain AI-EHR (Academic Research Prototype)",
        "disclaimer": (
            "This report is generated by an academic decision-support prototype and is NOT a "
            "clinically validated diagnosis. AI predictions and Grad-CAM heatmaps require "
            "independent clinician evaluation."
        ),
        "record": _enrich_record(record, db),
        "patient_pseudo_id": patient.pseudo_id,
        "patient_sex": patient.sex,
        "patient_blood_group": patient.blood_group,
        "image": {
            "id": str(image.id),
            "modality": image.modality,
            "body_part": image.body_part,
            "width": image.width,
            "height": image.height,
            "sha256_hash": image.sha256_hash,
            "scan_date": image.scan_date.isoformat(),
        },
        "ai_findings": {
            "analysis_id": str(analysis.id),
            "architecture": analysis.architecture,
            "model_version": analysis.model_version,
            "predicted_class": analysis.predicted_class,
            "confidence": analysis.confidence,
            "probabilities": analysis.probabilities_json,
            "inference_time_ms": analysis.inference_time_ms,
        },
        "clinician_review": {
            "doctor_name": doctor.full_name if doctor else "Unknown",
            "status": record.doctor_review_status,
            "confirmed_assessment": record.doctor_diagnosis,
            "notes": record.doctor_notes,
        },
    }
