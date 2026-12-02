"""Blockchain anchoring, integrity verification, and transaction history endpoints."""

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import (
    BlockchainTransaction,
    MedicalImage,
    MedicalRecord,
    Patient,
    User,
)
from app.schemas.schemas import (
    BlockchainAnchorRequest,
    BlockchainTransactionOut,
    BlockchainVerifyOut,
)
from app.security.dependencies import get_current_user, require_roles
from app.services.audit_service import log_audit_event
from app.services.blockchain_service import BlockchainService, BlockchainUnavailableError
from app.services.hashing_service import compute_record_hash


router = APIRouter(prefix="/blockchain", tags=["Blockchain Verification"])


@router.get("/status")
def get_blockchain_status(current_user: User = Depends(get_current_user)):
    return BlockchainService().get_status()


@router.post("/records", response_model=BlockchainTransactionOut, status_code=status.HTTP_201_CREATED)
def anchor_record_to_blockchain(
    request: Request,
    payload: BlockchainAnchorRequest,
    current_user: User = Depends(require_roles("ADMIN", "DOCTOR")),
    db: Session = Depends(get_db),
):
    record = db.query(MedicalRecord).filter(MedicalRecord.id == payload.record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical record not found.")

    if record.blockchain_tx_hash and record.blockchain_verification_status in ("ANCHORED", "VERIFIED"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Medical record is already anchored on-chain.",
        )

    patient = db.query(Patient).filter(Patient.id == record.patient_id).first()
    image = db.query(MedicalImage).filter(MedicalImage.id == record.image_id).first()
    if not patient or not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked patient or image missing.")

    record.record_hash = compute_record_hash(record, patient, image)
    bc = BlockchainService()
    try:
        receipt = bc.store_medical_record(
            record_id_str=record.record_code,
            patient_pseudo_id=patient.pseudo_id,
            record_hash_hex=record.record_hash,
            model_version=record.model_version,
        )
    except BlockchainUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    record.blockchain_tx_hash = receipt["tx_hash"]
    record.blockchain_verification_status = "ANCHORED"

    tx_entry = BlockchainTransaction(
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
    db.add(tx_entry)

    log_audit_event(
        db=db,
        action="BLOCKCHAIN_RECORD_ANCHORED",
        resource_type="medical_record",
        resource_id=str(record.id),
        actor=current_user,
        request=request,
        details={"tx_hash": receipt["tx_hash"], "block_number": receipt["block_number"]},
    )
    db.commit()
    db.refresh(tx_entry)
    return tx_entry


@router.get("/records/{record_id}", response_model=List[BlockchainTransactionOut])
def get_blockchain_records_for_medical_record(
    record_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.query(MedicalRecord).filter(MedicalRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical record not found.")

    if current_user.role.name.upper() == "PATIENT":
        patient = db.query(Patient).filter(Patient.id == record.patient_id).first()
        if not patient or patient.portal_user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    return (
        db.query(BlockchainTransaction)
        .filter(BlockchainTransaction.medical_record_id == record.id)
        .order_by(BlockchainTransaction.created_at.desc())
        .all()
    )


@router.get("/verify/{record_id}", response_model=BlockchainVerifyOut)
def verify_medical_record_integrity(
    record_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.query(MedicalRecord).filter(MedicalRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical record not found.")

    if current_user.role.name.upper() == "PATIENT":
        patient = db.query(Patient).filter(Patient.id == record.patient_id).first()
        if not patient or patient.portal_user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        patient = db.query(Patient).filter(Patient.id == record.patient_id).first()

    image = db.query(MedicalImage).filter(MedicalImage.id == record.image_id).first()
    if not patient or not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked record entities missing.")

    recomputed = compute_record_hash(record, patient, image)
    db_matches = recomputed == record.record_hash

    bc = BlockchainService()
    try:
        onchain = bc.verify_medical_record(record.record_code, recomputed)
    except BlockchainUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if onchain["onchain_exists"] and onchain["integrity_valid"] and db_matches:
        new_status = "VERIFIED"
        message = "Integrity verified: off-chain record SHA-256 matches on-chain immutable hash."
    elif onchain["onchain_exists"] and not onchain["integrity_valid"]:
        new_status = "TAMPERED"
        message = "TAMPER DETECTED: recomputed off-chain record hash does NOT match blockchain hash!"
    else:
        new_status = record.blockchain_verification_status
        message = "Record has not been anchored on the active blockchain node."

    record.blockchain_verification_status = new_status
    log_audit_event(
        db=db,
        action="BLOCKCHAIN_RECORD_VERIFIED",
        resource_type="medical_record",
        resource_id=str(record.id),
        actor=current_user,
        request=request,
        details={"verification_status": new_status, "onchain_valid": onchain["integrity_valid"]},
    )
    db.commit()

    return BlockchainVerifyOut(
        record_id=record.id,
        record_code=record.record_code,
        stored_db_hash=record.record_hash,
        recomputed_hash=recomputed,
        db_hash_matches=db_matches,
        onchain_exists=onchain["onchain_exists"],
        onchain_integrity_valid=onchain["integrity_valid"],
        onchain_stored_hash=onchain["stored_hash_hex"],
        onchain_timestamp=onchain["onchain_timestamp"],
        tx_hash=record.blockchain_tx_hash,
        contract_address=onchain["contract_address"],
        verification_status=new_status,
        message=message,
    )


@router.get("/transactions", response_model=List[BlockchainTransactionOut])
def list_blockchain_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(BlockchainTransaction)
    if current_user.role.name.upper() == "PATIENT":
        patient = db.query(Patient).filter(Patient.portal_user_id == current_user.id).first()
        if not patient:
            return []
        record_ids = [
            r.id for r in db.query(MedicalRecord.id).filter(MedicalRecord.patient_id == patient.id).all()
        ]
        if not record_ids:
            return []
        query = query.filter(BlockchainTransaction.medical_record_id.in_(record_ids))
    return query.order_by(BlockchainTransaction.created_at.desc()).all()
