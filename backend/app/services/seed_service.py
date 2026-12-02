"""Database seeding for roles, default organization, synthetic demo users, and AI models."""

import json
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import AIModel, Organization, Patient, Role, User
from app.security.passwords import hash_password


def seed_initial_data(db: Session) -> None:
    """Idempotently seed roles, default organization, demo accounts, and AI model registry."""
    roles_spec = {
        "ADMIN": "System administrator: manages users, organizations, and audit logs",
        "DOCTOR": "Authorized clinician: manages patients, uploads scans, runs AI & signs records",
        "PATIENT": "Patient portal user: views own records and verifies blockchain integrity",
    }
    role_map = {}
    for role_name, desc in roles_spec.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(name=role_name, description=desc)
            db.add(role)
            db.flush()
        role_map[role_name] = role

    settings = get_settings()
    org = db.query(Organization).filter(
        Organization.org_code == settings.BLOCKCHAIN_DEFAULT_ORG_ID
    ).first()
    if not org:
        org = Organization(
            org_code=settings.BLOCKCHAIN_DEFAULT_ORG_ID,
            name="Metro General Academic Medical Center",
            is_active=True,
        )
        db.add(org)
        db.flush()

    demo_users = [
        (
            "admin@medchain.org",
            "Admin123!",
            "Dr. Elena Vance (Admin)",
            "ADMIN",
            "Medical Informatics & Governance",
        ),
        (
            "doctor@medchain.org",
            "Doctor123!",
            "Dr. Marcus Chen, MD",
            "DOCTOR",
            "Thoracic Radiology & Pulmonology",
        ),
        (
            "patient@medchain.org",
            "Patient123!",
            "Alex Rivera (Synthetic Demo)",
            "PATIENT",
            None,
        ),
    ]

    user_map = {}
    for email, pwd, full_name, role_name, specialty in demo_users:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                full_name=full_name,
                password_hash=hash_password(pwd),
                role_id=role_map[role_name].id,
                organization_id=org.id,
                specialty=specialty,
                is_active=True,
            )
            db.add(user)
            db.flush()
        user_map[email] = user

    # Seed one synthetic patient linked to the demo doctor & patient portal user
    demo_patient = db.query(Patient).filter(Patient.pseudo_id == "PAT-SYNTH-2026-0001").first()
    if not demo_patient:
        demo_patient = Patient(
            pseudo_id="PAT-SYNTH-2026-0001",
            full_name="Alex Rivera (Synthetic)",
            sex="Male",
            blood_group="O+",
            contact_phone="+1-555-0100",
            clinical_notes="Synthetic demonstration patient for thoracic screening workflow.",
            organization_id=org.id,
            assigned_doctor_id=user_map["doctor@medchain.org"].id,
            portal_user_id=user_map["patient@medchain.org"].id,
        )
        db.add(demo_patient)

    sync_ai_models_from_registry(db)
    db.commit()


def sync_ai_models_from_registry(db: Session) -> None:
    """Sync trained AI model entries from ai_engine/artifacts/model_registry.json."""
    settings = get_settings()
    reg_path = settings.ai_artifacts_path / "model_registry.json"
    if not reg_path.is_file():
        return
    data = json.loads(reg_path.read_text(encoding="utf-8"))
    for arch, entry in data.get("models", {}).items():
        version = entry.get("model_version", f"{arch}_v1.0.0")
        existing = (
            db.query(AIModel)
            .filter(AIModel.architecture == arch, AIModel.version == version)
            .first()
        )
        ckpt_exists = Path(entry.get("checkpoint_path", "")).is_file()
        status = "ready" if ckpt_exists else "not_trained"
        if not existing:
            db.add(
                AIModel(
                    name=f"{arch.upper()} Chest X-Ray",
                    architecture=arch,
                    version=version,
                    modality=entry.get("modality", "chest_xray"),
                    status=status,
                    metrics_json=entry.get("test_metrics"),
                    checkpoint_path=entry.get("checkpoint_path"),
                )
            )
        else:
            existing.status = status
            existing.metrics_json = entry.get("test_metrics")
            existing.checkpoint_path = entry.get("checkpoint_path")
