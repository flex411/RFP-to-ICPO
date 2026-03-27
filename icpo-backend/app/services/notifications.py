"""Notification service — creates and queries in-app notifications."""

import json
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.notification import Notification


def create_notification(
    db: Session,
    type: str,
    recipient_role: str | None = None,
    recipient_email: str | None = None,
    payload: dict | None = None,
    proposal_id: int | None = None,
) -> Notification:
    """Create and persist a new notification."""
    n = Notification(
        type=type,
        recipient_role=recipient_role,
        recipient_email=recipient_email,
        payload=payload,
        delivery_status="pending",
        related_proposal_id=proposal_id,
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return n


def get_notifications_for_user(
    db: Session,
    user_role: str,
    user_email: str,
    limit: int = 50,
) -> list[Notification]:
    """Get notifications relevant to a user by role or email."""
    return (
        db.query(Notification)
        .filter(
            (Notification.recipient_role == user_role)
            | (Notification.recipient_email == user_email)
            | (Notification.recipient_role == None)  # noqa: E711 — broadcast
        )
        .order_by(Notification.id.desc())
        .limit(limit)
        .all()
    )


def get_unread_count(db: Session, user_role: str, user_email: str) -> int:
    """Count unread (pending) notifications for a user."""
    return (
        db.query(Notification)
        .filter(
            (Notification.recipient_role == user_role)
            | (Notification.recipient_email == user_email)
            | (Notification.recipient_role == None)  # noqa: E711
        )
        .filter(Notification.delivery_status == "pending")
        .count()
    )


def mark_read(db: Session, notification_id: int) -> None:
    """Mark a single notification as read/sent."""
    n = db.query(Notification).filter(Notification.id == notification_id).first()
    if n:
        n.delivery_status = "sent"
        n.sent_at = datetime.utcnow()
        db.commit()
