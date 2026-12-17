from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(
    password: str,
    hashed_password: str,
) -> bool:
    return password_hash.verify(
        password,
        hashed_password,
    )

def Creaet_Two_Min_JWT(user_id: int) -> str:
    from datetime import datetime, timedelta
    from app.core.security import create_access_token

    expire = datetime.utcnow() + timedelta(minutes=2)
    token = jwt.encode(payload={"sub": str(user_id), "type": "access", "exp": expire}, key=settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token


# def create_access_token(user_id: int,expires_at:datetime = datetime.now(timezone.utc) + timedelta(
#         minutes=settings.access_token_expire_minutes
#     )) -> str:
   

#     payload = {
#         "sub": str(user_id),
#         "type": "access",
#         "exp": expires_at,
#     }

#     return jwt.encode(
#         payload,
#         settings.jwt_secret_key,
#         algorithm=settings.jwt_algorithm,
#     )


def create_access_token(
    user_id: int,
    expires_at: datetime | None = None,
) -> str:
    if expires_at is None:
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_expire_minutes
        )

    payload = {
        "sub": str(user_id),
        "type": "access",
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.refresh_token_expire_days
    )

    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise ValueError("Token has expired") from exc


def decode_refresh_token(token: str) -> dict:
    payload = decode_token(token)
    if payload.get("type") != "refresh":
        raise ValueError("Invalid refresh token")

    user_id = payload.get("sub")
    if not user_id:
        raise ValueError("Invalid refresh token payload")

    return int(user_id)
