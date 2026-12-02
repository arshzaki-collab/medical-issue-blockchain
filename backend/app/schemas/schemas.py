"""Pydantic v2 request and response schemas."""

import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth & Users ---
class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: str = Field(default="DOCTOR", pattern="^(DOCTOR|PATIENT)$")
    specialty: Optional[str] = Field(default=None, max_length=120)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    organization_name: Optional[str] = None
    organization_code: Optional[str] = None
    specialty: Optional[str] = None
    wallet_address: Optional[str] = None
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut


class UserUpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    specialty: Optional[str] = Field(default=None, max_length=120)
    wallet_address: Optional[str] = Field(default=None, max_length=64)


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: str = Field(pattern="^(ADMIN|DOCTOR|PATIENT)$")
    specialty: Optional[str] = None


class AdminUserUpdateRequest(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(ADMIN|DOCTOR|PATIENT)$")
    is_active: Optional[bool] = None
    specialty: Optional[str] = None


# --- Organizations ---
class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    org_code: str
    name: str
    is_active: bool
    created_at: datetime


# --- Patients ---
class PatientCreateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    date_of_birth: Optional[date] = None
    sex: str = Field(default="Unknown", max_length=16)
    blood_group: Optional[str] = Field(default=None, max_length=8)
    contact_phone: Optional[str] = Field(default=None, max_length=40)
    clinical_notes: Optional[str] = None
    pseudo_id: Optional[str] = Field(default=None, max_length=64)


class PatientUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    date_of_birth: Optional[date] = None
    sex: Optional[str] = Field(default=None, max_length=16)
    blood_group: Optional[str] = Field(default=None, max_length=8)
    contact_phone: Optional[str] = Field(default=None, max_length=40)
    clinical_notes: Optional[str] = None


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pseudo_id: str
    full_name: str
    date_of_birth: Optional[date] = None
    sex: str
    blood_group: Optional[str] = None
    contact_phone: Optional[str] = None
    clinical_notes: Optional[str] = None
    assigned_doctor_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime


# --- Medical Images ---
class MedicalImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    patient_id: uuid.UUID
    uploaded_by_id: uuid.UUID
    modality: str
    body_part: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    width: int
    height: int
    sha256_hash: str
    scan_date: date
    created_at: datetime


# --- AI Analysis ---
class AIAnalyzeRequest(BaseModel):
    image_id: uuid.UUID
    architecture: str = Field(default="efficientnet_b0", pattern="^(efficientnet_b0|resnet50)$")
    modality: str = Field(default="chest_xray")


class AIAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    image_id: uuid.UUID
    patient_id: uuid.UUID
    architecture: str
    model_version: str
    predicted_class: str
    confidence: float
    probabilities_json: Dict[str, float]
    inference_time_ms: int
    status: str
    disclaimer: str = (
        "Academic research prototype only. Predictions and Grad-CAM heatmaps are "
        "decision-support explanations, not confirmed medical diagnoses."
    )
    created_at: datetime


# --- Medical Records ---
class MedicalRecordCreateRequest(BaseModel):
    analysis_id: uuid.UUID
    doctor_review_status: str = Field(
        default="CONFIRMED", pattern="^(CONFIRMED|OVERRIDDEN|NEEDS_FOLLOWUP)$"
    )
    doctor_diagnosis: str = Field(min_length=2, max_length=120)
    doctor_notes: str = Field(default="", max_length=4000)
    anchor_to_blockchain: bool = True


class MedicalRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    record_code: str
    patient_id: uuid.UUID
    patient_pseudo_id: Optional[str] = None
    image_id: uuid.UUID
    analysis_id: uuid.UUID
    doctor_id: uuid.UUID
    doctor_name: Optional[str] = None
    scan_type: str
    scan_date: date
    ai_prediction: str
    confidence_score: float
    model_version: str
    doctor_review_status: str
    doctor_diagnosis: str
    doctor_notes: str
    record_hash: str
    blockchain_tx_hash: Optional[str] = None
    blockchain_verification_status: str
    created_at: datetime
    updated_at: datetime


# --- Blockchain ---
class BlockchainAnchorRequest(BaseModel):
    record_id: uuid.UUID


class BlockchainTransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    medical_record_id: uuid.UUID
    tx_hash: str
    block_number: Optional[int] = None
    contract_address: str
    chain_record_id_hex: str
    patient_pseudo_id_hash_hex: str
    record_hash_hex: str
    submitted_by_address: str
    gas_used: Optional[int] = None
    status: str
    error_message: Optional[str] = None
    onchain_timestamp: Optional[int] = None
    created_at: datetime


class BlockchainVerifyOut(BaseModel):
    record_id: uuid.UUID
    record_code: str
    stored_db_hash: str
    recomputed_hash: str
    db_hash_matches: bool
    onchain_exists: bool
    onchain_integrity_valid: bool
    onchain_stored_hash: Optional[str] = None
    onchain_timestamp: Optional[int] = None
    tx_hash: Optional[str] = None
    contract_address: Optional[str] = None
    verification_status: str
    message: str


# --- Audit Logs ---
class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_email: str
    actor_role: str
    action: str
    resource_type: str
    resource_id: str
    ip_address: Optional[str] = None
    details_json: Optional[Dict[str, Any]] = None
    created_at: datetime
