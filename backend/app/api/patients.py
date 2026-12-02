"""Patient management and EHR timeline endpoints with RBAC."""

import secrets
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import AIAnalysis, MedicalImage, MedicalRecord, Patient, User
from app.schemas.schemas import (
    AIAnalysisOut,
    MedicalImageOut,
    MedicalRecordOut,
    PatientCreateRequest,
    PatientOut,
    PatientUpdateRequest,
)
from app.security.dependencies import get_current_user, require_roles
from app.services.audit_service import log_audit_event


router = APIRouter(prefix="/patients", tags=["Patients"])


def _generate_pseudo_id() -> str:
    return f"PAT-SYNTH-{secrets.token_hex(4).upper()}"


def _ensure_patient_access(patient: Patient, user: User) -> None:
    role = user.role.name.upper()
    if role == "ADMIN":
        return
    if role == "DOCTOR":
        return
    if role == "PATIENT" and patient.portal_user_id == user.id:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access this patient's records.",
    )


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def create_patient(
    request: Request,
    payload: PatientCreateRequest,
    current_user: User = Depends(require_roles("ADMIN", "DOCTOR")),
    db: Session = Depends(get_db),
):
    pseudo_id = (payload.pseudo_id or "").strip().upper() or _generate_pseudo_id()
    if db.query(Patient).filter(Patient.pseudo_id == pseudo_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Patient pseudonymous ID '{pseudo_id}' already exists.",
        )

    patient = Patient(
        pseudo_id=pseudo_id,
        full_name=payload.full_name.strip(),
        date_of_birth=payload.date_of_birth,
        sex=payload.sex,
        blood_group=payload.blood_group,
        contact_phone=payload.contact_phone,
        clinical_notes=payload.clinical_notes,
        organization_id=current_user.organization_id,
        assigned_doctor_id=current_user.id,
    )
    db.add(patient)
    db.flush()

    log_audit_event(
        db=db,
        action="PATIENT_CREATED",
        resource_type="patient",
        resource_id=str(patient.id),
        actor=current_user,
        request=request,
        details={"pseudo_id": patient.pseudo_id},
    )
    db.commit()
    db.refresh(patient)
    return patient


@router.get("", response_model=List[PatientOut])
def list_patients(
    search: Optional[str] = Query(default=None, max_length=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Patient)
    if current_user.role.name.upper() == "PATIENT":
        query = query.filter(Patient.portal_user_id == current_user.id)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(Patient.full_name.ilike(term), Patient.pseudo_id.ilike(term))
        )

    return query.order_by(Patient.created_at.desc()).all()


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
    _ensure_patient_access(patient, current_user)
    return patient


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: uuid.UUID,
    request: Request,
    payload: PatientUpdateRequest,
    current_user: User = Depends(require_roles("ADMIN", "DOCTOR")),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    for field in ("full_name", "date_of_birth", "sex", "blood_group", "contact_phone", "clinical_notes"):
        val = getattr(payload, field)
        if val is not None:
            setattr(patient, field, val.strip() if isinstance(val, str) else val)

    log_audit_event(
        db=db,
        action="PATIENT_UPDATED",
        resource_type="patient",
        resource_id=str(patient.id),
        actor=current_user,
        request=request,
        details={"pseudo_id": patient.pseudo_id},
    )
    db.commit()
    db.refresh(patient)
    return patient


@router.get("/{patient_id}/history")
def get_patient_history(
    patient_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
    _ensure_patient_access(patient, current_user)

    images = (
        db.query(MedicalImage)
        .filter(MedicalImage.patient_id == patient.id)
        .order_by(MedicalImage.created_at.desc())
        .all()
    )
    analyses = (
        db.query(AIAnalysis)
        .filter(AIAnalysis.patient_id == patient.id)
        .order_by(AIAnalysis.created_at.desc())
        .all()
    )
    records = (
        db.query(MedicalRecord)
        .filter(MedicalRecord.patient_id == patient.id)
        .order_by(MedicalRecord.created_at.desc())
        .all()
    )

    return {
        "patient": PatientOut.model_validate(patient),
        "images": [MedicalImageOut.model_validate(img) for img in images],
        "analyses": [AIAnalysisOut.model_validate(a) for a in analyses],
        "records": [
            MedicalRecordOut(
                **MedicalRecordOut.model_validate(r).model_dump(
                    exclude={"patient_pseudo_id", "doctor_name"}
                ),
                patient_pseudo_id=patient.pseudo_id,
                doctor_name=None,
            )
            for r in records
        ],
    }
