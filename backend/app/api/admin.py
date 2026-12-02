"""Admin user management, organizations, and audit log endpoints."""

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.api.auth import _to_user_out
from app.core.database import get_db
from app.models.entities import AuditLog, Organization, Role, User
from app.schemas.schemas import (
    AdminUserCreateRequest,
    AdminUserUpdateRequest,
    AuditLogOut,
    OrganizationOut,
    UserOut,
)
from app.security.dependencies import require_roles
from app.security.passwords import hash_password
from app.services.audit_service import log_audit_event


router = APIRouter(tags=["Administration & Audit"])


@router.get("/audit/logs", response_model=List[AuditLogOut])
def list_audit_logs(
    action: Optional[str] = Query(default=None, max_length=96),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action.strip()}%"))
    return query.order_by(AuditLog.created_at.desc()).limit(limit).all()


@router.get("/users", response_model=List[UserOut])
def list_users(
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    users = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.organization))
        .order_by(User.created_at.desc())
        .all()
    )
    return [_to_user_out(u) for u in users]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def admin_create_user(
    request: Request,
    payload: AdminUserCreateRequest,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")

    role = db.query(Role).filter(Role.name == payload.role.upper()).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role.")

    org = db.query(Organization).filter(Organization.is_active.is_(True)).first()
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=role.id,
        organization_id=org.id if org else None,
        specialty=payload.specialty,
        is_active=True,
    )
    db.add(user)
    db.flush()

    log_audit_event(
        db=db,
        action="ADMIN_USER_CREATED",
        resource_type="user",
        resource_id=str(user.id),
        actor=current_user,
        request=request,
        details={"role": role.name, "email": user.email},
    )
    db.commit()
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.organization))
        .filter(User.id == user.id)
        .first()
    )
    return _to_user_out(user)


@router.put("/users/{user_id}", response_model=UserOut)
def admin_update_user(
    user_id: uuid.UUID,
    request: Request,
    payload: AdminUserUpdateRequest,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.organization))
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if payload.role is not None:
        role = db.query(Role).filter(Role.name == payload.role.upper()).first()
        if not role:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role.")
        user.role_id = role.id

    if payload.is_active is not None:
        user.is_active = payload.is_active

    if payload.specialty is not None:
        user.specialty = payload.specialty.strip() or None

    log_audit_event(
        db=db,
        action="ADMIN_USER_UPDATED",
        resource_type="user",
        resource_id=str(user.id),
        actor=current_user,
        request=request,
    )
    db.commit()
    db.refresh(user)
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.organization))
        .filter(User.id == user.id)
        .first()
    )
    return _to_user_out(user)


@router.get("/organizations", response_model=List[OrganizationOut])
def list_organizations(
    current_user: User = Depends(require_roles("ADMIN", "DOCTOR")),
    db: Session = Depends(get_db),
):
    return db.query(Organization).order_by(Organization.created_at.asc()).all()
