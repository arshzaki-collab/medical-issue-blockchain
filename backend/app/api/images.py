"""Medical image upload, protected retrieval, and deletion endpoints."""

import uuid
from datetime import date
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import MedicalImage, MedicalRecord, Patient, User
from app.schemas.schemas import MedicalImageOut
from app.security.dependencies import get_current_user, require_roles
from app.services.audit_service import log_audit_event
from app.services.image_service import validate_and_store_medical_image


router = APIRouter(prefix="/images", tags=["Medical Images"])


def _can_access_image(image: MedicalImage, user: User, db: Session) -> bool:
    role = user.role.name.upper()
    if role in ("ADMIN", "DOCTOR"):
        return True
    if role == "PATIENT":
        patient = db.query(Patient).filter(Patient.id == image.patient_id).first()
        return bool(patient and patient.portal_user_id == user.id)
    return False


@router.post("/upload", response_model=MedicalImageOut, status_code=status.HTTP_201_CREATED)
async def upload_medical_image(
    request: Request,
    patient_id: uuid.UUID = Form(...),
    modality: str = Form("chest_xray"),
    body_part: str = Form("Chest"),
    scan_date: Optional[date] = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("ADMIN", "DOCTOR")),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    if modality != "chest_xray":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Modality '{modality}' is not currently activated. "
                "Only 'chest_xray' is trained and supported."
            ),
        )

    stored = await validate_and_store_medical_image(file)
    image = MedicalImage(
        patient_id=patient.id,
        uploaded_by_id=current_user.id,
        modality=modality,
        body_part=body_part.strip() or "Chest",
        original_filename=stored["original_filename"],
        stored_filename=stored["stored_filename"],
        file_path=stored["file_path"],
        mime_type=stored["mime_type"],
        file_size_bytes=stored["file_size_bytes"],
        width=stored["width"],
        height=stored["height"],
        sha256_hash=stored["sha256_hash"],
        scan_date=scan_date or date.today(),
    )
    db.add(image)
    db.flush()

    log_audit_event(
        db=db,
        action="MEDICAL_IMAGE_UPLOADED",
        resource_type="medical_image",
        resource_id=str(image.id),
        actor=current_user,
        request=request,
        details={
            "patient_pseudo_id": patient.pseudo_id,
            "modality": modality,
            "sha256": image.sha256_hash,
        },
    )
    db.commit()
    db.refresh(image)
    return image


@router.get("", response_model=List[MedicalImageOut])
def list_images(
    patient_id: Optional[uuid.UUID] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(MedicalImage)
    if current_user.role.name.upper() == "PATIENT":
        patient = db.query(Patient).filter(Patient.portal_user_id == current_user.id).first()
        if not patient:
            return []
        query = query.filter(MedicalImage.patient_id == patient.id)
    elif patient_id:
        query = query.filter(MedicalImage.patient_id == patient_id)
    return query.order_by(MedicalImage.created_at.desc()).all()


@router.get("/{image_id}", response_model=MedicalImageOut)
def get_image_metadata(
    image_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    image = db.query(MedicalImage).filter(MedicalImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.")
    if not _can_access_image(image, current_user, db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return image


@router.get("/{image_id}/file")
def get_image_file(
    image_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    image = db.query(MedicalImage).filter(MedicalImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.")
    if not _can_access_image(image, current_user, db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    file_path = Path(image.file_path)
    if not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file missing.")
    return FileResponse(path=file_path, media_type=image.mime_type, filename=image.original_filename)


@router.delete("/{image_id}", status_code=status.HTTP_200_OK)
def delete_image(
    image_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "DOCTOR")),
    db: Session = Depends(get_db),
):
    image = db.query(MedicalImage).filter(MedicalImage.id == image_id).first()
    if not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.")

    linked_record = db.query(MedicalRecord).filter(MedicalRecord.image_id == image.id).first()
    if linked_record:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete image referenced by an anchored/saved medical record.",
        )

    file_path = Path(image.file_path)
    if file_path.is_file():
        file_path.unlink()

    db.delete(image)
    log_audit_event(
        db=db,
        action="MEDICAL_IMAGE_DELETED",
        resource_type="medical_image",
        resource_id=str(image_id),
        actor=current_user,
        request=request,
    )
    db.commit()
    return {"message": "Medical image deleted."}
