"""Authentication, registration, JWT refresh, and user profile endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.limiter import limiter
from app.models.entities import Organization, RefreshToken, Role, User
from app.schemas.schemas import (
    RefreshTokenRequest,
    TokenResponse,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
    UserUpdateProfileRequest,
)
from app.security.dependencies import get_current_user
from app.security.jwt import (
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
)
from app.security.passwords import hash_password, verify_password
from app.services.audit_service import log_audit_event


router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else "UNKNOWN",
        organization_name=user.organization.name if user.organization else None,
        organization_code=user.organization.org_code if user.organization else None,
        specialty=user.specialty,
        wallet_address=user.wallet_address,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def _issue_tokens_for_user(db: Session, user: User) -> TokenResponse:
    settings = get_settings()
    access_token = create_access_token(
        user_id=str(user.id),
        role=user.role.name,
        email=user.email,
    )
    raw_refresh, refresh_hash, expires_at = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=expires_at,
            revoked=False,
        )
    )
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=_to_user_out(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("15/minute")
def register(
    request: Request,
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    role_name = payload.role.upper()
    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Role '{role_name}' is not configured.",
        )

    default_org = db.query(Organization).filter(Organization.is_active.is_(True)).first()
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=role.id,
        organization_id=default_org.id if default_org else None,
        specialty=payload.specialty,
        is_active=True,
    )
    db.add(user)
    db.flush()

    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.organization))
        .filter(User.id == user.id)
        .first()
    )
    log_audit_event(
        db=db,
        action="USER_REGISTERED",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        request=request,
        details={"role": role_name},
    )
    return _issue_tokens_for_user(db, user)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("15/minute")
def login(
    request: Request,
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.organization))
        .filter(User.email == payload.email.lower())
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        log_audit_event(
            db=db,
            action="AUTH_LOGIN_FAILED",
            resource_type="auth",
            resource_id=payload.email.lower(),
            request=request,
            details={"reason": "invalid_credentials"},
            commit=True,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )

    log_audit_event(
        db=db,
        action="AUTH_LOGIN_SUCCESS",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        request=request,
    )
    return _issue_tokens_for_user(db, user)


@router.post("/refresh", response_model=TokenResponse)
def refresh_access_token(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    token_hash = hash_refresh_token(payload.refresh_token)
    stored = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash, RefreshToken.revoked.is_(False))
        .first()
    )
    if not stored or stored.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.organization))
        .filter(User.id == stored.user_id, User.is_active.is_(True))
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account unavailable.",
        )

    stored.revoked = True
    return _issue_tokens_for_user(db, user)


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    payload: RefreshTokenRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    token_hash = hash_refresh_token(payload.refresh_token)
    stored = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token_hash == token_hash,
            RefreshToken.user_id == current_user.id,
        )
        .first()
    )
    if stored:
        stored.revoked = True
    log_audit_event(
        db=db,
        action="AUTH_LOGOUT",
        resource_type="user",
        resource_id=str(current_user.id),
        actor=current_user,
        commit=True,
    )
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _to_user_out(current_user)


@router.put("/me", response_model=UserOut)
def update_me(
    payload: UserUpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.specialty is not None:
        current_user.specialty = payload.specialty.strip() or None
    if payload.wallet_address is not None:
        current_user.wallet_address = payload.wallet_address.strip() or None

    log_audit_event(
        db=db,
        action="PROFILE_UPDATED",
        resource_type="user",
        resource_id=str(current_user.id),
        actor=current_user,
    )
    db.commit()
    db.refresh(current_user)
    return _to_user_out(current_user)
