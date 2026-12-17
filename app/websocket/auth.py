from dataclasses import dataclass

from sqlalchemy import select

from app.core.security import decode_token
from app.database.session import SessionLocal
from app.models.user import User


@dataclass
class WebSocketPrincipal:
    user_id: int
    expires_at: int


def authenticate_websocket(
    token: str | None,
    require_admin: bool = False,
) -> WebSocketPrincipal | None:

    if not token:
        return None

    try:
        payload = decode_token(token)

        if payload.get("type") != "access":
            return None

        user_id = int(payload.get("sub"))
        expires_at = int(payload.get("exp"))

        if user_id <= 0:
            return None

    except (ValueError, TypeError, KeyError, Exception):
        return None

    db = SessionLocal()

    try:
        user = db.scalar(
            select(User).where(User.id == user_id)
        )

        if not user or not user.is_active:
            return None

        if require_admin and not user.is_admin:
            return None

        return WebSocketPrincipal(
            user_id=user.id,
            expires_at=expires_at,
        )

    finally:
        db.close()