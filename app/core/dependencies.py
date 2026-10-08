

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import Annotated
from app.database.session import get_db
from app.models.user import User
from app.core.security import verify_password, create_access_token, create_refresh_token, decode_token



from fastapi.security import OAuth2PasswordBearer, HTTPBearer ,OAuth2PasswordBearer,HTTPAuthorizationCredentials



security = HTTPBearer()


def get_current_user(
        credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
        db:Annotated[Session,Depends(get_db)]
):
    schema = credentials.scheme
    token = credentials.credentials
    print(schema )
    print(token)

    try:
        payload = decode_token(token )
    except:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    user = db.scalar(select(User).where(User.id == int(user_id)))
    if not user :
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )


    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    return user
