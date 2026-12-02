"""Real database-backed dashboard overview and analytics endpoints."""

from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.ai import get_predictor
from app.core.database import get_db
from app.models.entities import (
    AIAnalysis,
    AuditLog,
    BlockchainTransaction,
    MedicalImage,
    MedicalRecord,
    Patient,
    User,
)
from app.security.dependencies import get_current_user


router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"])


@router.get("/overview")
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = current_user.role.name.upper()
    if role == "PATIENT":
        patient = db.query(Patient).filter(Patient.portal_user_id == current_user.id).first()
        if not patient:
            return {
                "total_patients": 0,
                "total_scans": 0,
                "ai_analyses_completed": 0,
                "doctor_reviewed_records": 0,
                "blockchain_records": 0,
                "verified_records": 0,
                "recent_activity": [],
            }
        total_patients = 1
        total_scans = db.query(MedicalImage).filter(MedicalImage.patient_id == patient.id).count()
        ai_analyses = db.query(AIAnalysis).filter(AIAnalysis.patient_id == patient.id).count()
        reviewed = db.query(MedicalRecord).filter(MedicalRecord.patient_id == patient.id).count()
        bc_records = (
            db.query(MedicalRecord)
            .filter(
                MedicalRecord.patient_id == patient.id,
                MedicalRecord.blockchain_tx_hash.isnot(None),
            )
            .count()
        )
        verified = (
            db.query(MedicalRecord)
            .filter(
                MedicalRecord.patient_id == patient.id,
                MedicalRecord.blockchain_verification_status == "VERIFIED",
            )
            .count()
        )
        recent = (
            db.query(AuditLog)
            .filter(AuditLog.actor_user_id == current_user.id)
            .order_by(AuditLog.created_at.desc())
            .limit(8)
            .all()
        )
    else:
        total_patients = db.query(Patient).count()
        total_scans = db.query(MedicalImage).count()
        ai_analyses = db.query(AIAnalysis).filter(AIAnalysis.status == "completed").count()
        reviewed = db.query(MedicalRecord).count()
        bc_records = db.query(MedicalRecord).filter(MedicalRecord.blockchain_tx_hash.isnot(None)).count()
        verified = (
            db.query(MedicalRecord)
            .filter(MedicalRecord.blockchain_verification_status == "VERIFIED")
            .count()
        )
        recent = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(10).all()

    return {
        "total_patients": total_patients,
        "total_scans": total_scans,
        "ai_analyses_completed": ai_analyses,
        "doctor_reviewed_records": reviewed,
        "blockchain_records": bc_records,
        "verified_records": verified,
        "recent_activity": [
            {
                "id": str(item.id),
                "action": item.action,
                "actor_email": item.actor_email,
                "actor_role": item.actor_role,
                "resource_type": item.resource_type,
                "resource_id": item.resource_id,
                "created_at": item.created_at.isoformat(),
            }
            for item in recent
        ],
    }


@router.get("/analytics")
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = current_user.role.name.upper()
    images_q = db.query(MedicalImage)
    analyses_q = db.query(AIAnalysis)
    records_q = db.query(MedicalRecord)
    tx_q = db.query(BlockchainTransaction)

    if role == "PATIENT":
        patient = db.query(Patient).filter(Patient.portal_user_id == current_user.id).first()
        if patient:
            images_q = images_q.filter(MedicalImage.patient_id == patient.id)
            analyses_q = analyses_q.filter(AIAnalysis.patient_id == patient.id)
            records_q = records_q.filter(MedicalRecord.patient_id == patient.id)
            rec_ids = [r.id for r in records_q.all()]
            tx_q = tx_q.filter(BlockchainTransaction.medical_record_id.in_(rec_ids)) if rec_ids else tx_q.filter(False)
        else:
            images_q = images_q.filter(False)
            analyses_q = analyses_q.filter(False)
            records_q = records_q.filter(False)
            tx_q = tx_q.filter(False)

    monthly_counts = defaultdict(int)
    for img in images_q.all():
        monthly_counts[img.scan_date.strftime("%Y-%m")] += 1
    monthly_scans = [{"month": m, "scans": monthly_counts[m]} for m in sorted(monthly_counts.keys())]

    pred_counts = defaultdict(int)
    for a in analyses_q.all():
        pred_counts[a.predicted_class] += 1
    prediction_distribution = [{"name": k, "value": v} for k, v in pred_counts.items()]

    diag_counts = defaultdict(int)
    for r in records_q.all():
        diag_counts[r.doctor_diagnosis] += 1
    diagnosis_distribution = [{"name": k, "value": v} for k, v in diag_counts.items()]

    tx_daily = defaultdict(int)
    for tx in tx_q.all():
        tx_daily[tx.created_at.strftime("%Y-%m-%d")] += 1
    blockchain_activity = [{"date": d, "transactions": tx_daily[d]} for d in sorted(tx_daily.keys())]

    evaluations = get_predictor().get_evaluations()

    return {
        "monthly_scans": monthly_scans,
        "prediction_distribution": prediction_distribution,
        "diagnosis_distribution": diagnosis_distribution,
        "blockchain_activity": blockchain_activity,
        "model_evaluations": evaluations,
    }
