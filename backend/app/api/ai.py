"""AI inference, model listing, evaluation metrics, and Grad-CAM serving endpoints."""

import uuid
from functools import lru_cache
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ai_engine.inference.predictor import MedicalImagePredictor, ModelNotReadyError
from app.core.config import get_settings
from app.core.database import get_db
from app.core.limiter import limiter
from app.models.entities import AIAnalysis, AIModel, MedicalImage, Patient, User
from app.schemas.schemas import AIAnalysisOut, AIAnalyzeRequest
from app.security.dependencies import get_current_user, require_roles
from app.services.audit_service import log_audit_event


router = APIRouter(prefix="/ai", tags=["AI Inference & Explainability"])


@lru_cache
def get_predictor() -> MedicalImagePredictor:
    settings = get_settings()
    return MedicalImagePredictor(
        artifacts_dir=settings.ai_artifacts_path,
        device_name=settings.AI_DEVICE,
    )


@router.get("/models")
def list_models(
    current_user: User = Depends(get_current_user),
):
    predictor = get_predictor()
    return {"models": predictor.list_models()}


@router.get("/evaluations")
def get_evaluations(
    current_user: User = Depends(get_current_user),
):
    predictor = get_predictor()
    return predictor.get_evaluations()


@router.post("/analyze", response_model=AIAnalysisOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
def analyze_image(
    request: Request,
    payload: AIAnalyzeRequest,
    current_user: User = Depends(require_roles("ADMIN", "DOCTOR")),
    db: Session = Depends(get_db),
):
    image = db.query(MedicalImage).filter(MedicalImage.id == payload.image_id).first()
    if not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical image not found.")

    img_path = Path(image.file_path)
    if not img_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored image file missing.")

    settings = get_settings()
    analysis_id = uuid.uuid4()
    gradcam_dir = settings.storage_path / "gradcam"

    predictor = get_predictor()
    try:
        result = predictor.predict(
            image_path=img_path,
            gradcam_dir=gradcam_dir,
            analysis_id=str(analysis_id),
            architecture=payload.architecture,
            modality=payload.modality,
        )
    except ModelNotReadyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    ai_model = (
        db.query(AIModel)
        .filter(
            AIModel.architecture == result["architecture"],
            AIModel.version == result["model_version"],
        )
        .first()
    )

    analysis = AIAnalysis(
        id=analysis_id,
        image_id=image.id,
        patient_id=image.patient_id,
        requested_by_id=current_user.id,
        ai_model_id=ai_model.id if ai_model else None,
        architecture=result["architecture"],
        model_version=result["model_version"],
        predicted_class=result["predicted_class"],
        confidence=result["confidence"],
        probabilities_json=result["probabilities"],
        gradcam_original_path=result["gradcam"]["original_path"],
        gradcam_heatmap_path=result["gradcam"]["heatmap_path"],
        gradcam_overlay_path=result["gradcam"]["overlay_path"],
        inference_time_ms=result["inference_time_ms"],
        status="completed",
    )
    db.add(analysis)

    log_audit_event(
        db=db,
        action="AI_ANALYSIS_EXECUTED",
        resource_type="ai_analysis",
        resource_id=str(analysis.id),
        actor=current_user,
        request=request,
        details={
            "image_id": str(image.id),
            "architecture": result["architecture"],
            "model_version": result["model_version"],
            "predicted_class": result["predicted_class"],
            "confidence": result["confidence"],
        },
    )
    db.commit()
    db.refresh(analysis)
    return analysis


@router.get("/analyses", response_model=List[AIAnalysisOut])
def list_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(AIAnalysis)
    if current_user.role.name.upper() == "PATIENT":
        patient = db.query(Patient).filter(Patient.portal_user_id == current_user.id).first()
        if not patient:
            return []
        query = query.filter(AIAnalysis.patient_id == patient.id)
    return query.order_by(AIAnalysis.created_at.desc()).all()


@router.get("/analyses/{analysis_id}", response_model=AIAnalysisOut)
def get_analysis(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = db.query(AIAnalysis).filter(AIAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI analysis not found.")

    if current_user.role.name.upper() == "PATIENT":
        patient = db.query(Patient).filter(Patient.id == analysis.patient_id).first()
        if not patient or patient.portal_user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    return analysis


@router.get("/analyses/{analysis_id}/gradcam/{kind}")
def get_gradcam_image(
    analysis_id: uuid.UUID,
    kind: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if kind not in {"original", "heatmap", "overlay"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Grad-CAM kind must be one of: original, heatmap, overlay.",
        )
    analysis = db.query(AIAnalysis).filter(AIAnalysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI analysis not found.")

    if current_user.role.name.upper() == "PATIENT":
        patient = db.query(Patient).filter(Patient.id == analysis.patient_id).first()
        if not patient or patient.portal_user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    path_map = {
        "original": analysis.gradcam_original_path,
        "heatmap": analysis.gradcam_heatmap_path,
        "overlay": analysis.gradcam_overlay_path,
    }
    file_path = Path(path_map[kind])
    if not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grad-CAM artifact missing.")
    return FileResponse(path=file_path, media_type="image/png", filename=file_path.name)
