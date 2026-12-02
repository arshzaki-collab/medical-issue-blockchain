"""Tamper-evident audit logging helper."""

from typing import Any, Dict, Optional
from fastapi import Request
from sqlalchemy.orm import Session

from app.models.entities import AuditLog, User


def log_audit_event(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: str = "",
    actor: Optional[User] = None,
    request: Optional[Request] = None,
    details: Optional[Dict[str, Any]] = None,
    commit: bool = False,
) -> AuditLog:
    ip_address = None
    if request is not None and request.client is not None:
        ip_address = request.client.host

    entry = AuditLog(
        actor_user_id=actor.id if actor else None,
        actor_email=actor.email if actor else "system",
        actor_role=actor.role.name if (actor and actor.role) else "SYSTEM",
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        ip_address=ip_address,
        details_json=details or {},
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry
