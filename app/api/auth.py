


from fastapi import APIRouter, Depends, HTTPException, logger, status
from psycopg import IntegrityError
from sqlalchemy.orm import Session

from typing import Annotated, Any

from app.database.session import get_db,SessionLocal

from app.schemas.auth import RegisterRequest,GoogleLoginRequest,LoginRequest,UserResponse,TokenResponse,AccessTokenResponse,RefreshTokenRequest 

from app.models.user import User

from sqlalchemy.orm import Session

from sqlalchemy import select 

from fastapi import Cookie

from fastapi import Response


from sqlalchemy.exc import SQLAlchemyError

from app.core.firebase import verify_firebase_token

from app.core.dependencies import get_current_user








from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    decode_refresh_token,

)
from app.core.config import settings


router = APIRouter( prefix="", tags=["Authentication"]);




def admin_set_auth_cookies(response: Response, admin_access_token: str, admin_refresh_token: str) -> None:
    cookie_options = {
        "httponly": True,
        "secure": settings.app_env == "production",
        "samesite": "lax",
    }
    
    response.set_cookie(
        key="admin_access_token",
        value=admin_access_token,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
        **cookie_options,
    )

    response.set_cookie(
        key="admin_refresh_token",
        value=admin_refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
       path="/admin/auth",
        **cookie_options,
    )





def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    cookie_options = {
        "httponly": True,
        "secure": settings.app_env == "production",
        "samesite": "lax",
    }
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
        **cookie_options,
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path="/auth",
        **cookie_options,
    )


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Annotated[Session, Depends(get_db)]):
    # Check if the user already exists
    existing_user = db.execute(select(User).where(User.email == data.email)).scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists.",
        )

    # Create a new user
    new_user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        auth_provider="email",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user



@router.post("/google-login", status_code=status.HTTP_200_OK)
def google_login(
    data: GoogleLoginRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
):


    try:
        firebase_user = verify_firebase_token(data.firebaseToken)
    except Exception:
        # Log no token or sensitive authentication data.
        logger.warning("Firebase authentication failed")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Firebase token",
        ) from None

    uid = firebase_user.get("uid")
    email = firebase_user.get("email")
    name = firebase_user.get("name") or "Google User"

    print(f"Firebase user: {firebase_user}")
    if not uid or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Required identity claims are missing",
        )

    if not firebase_user.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Verified email is required",
        )


 # 3. Find or create the application user.
    print('db')
    try:
        db_user = db.scalar(
            select(User).where(User.firebase_uid == uid)
        )

        if db_user is None:
            # Never automatically link accounts just because
            # their email addresses match.
            existing_email_user = db.scalar(
                select(User).where(User.email == email)
            )

            if existing_email_user is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "An account with this email already exists. "
                        "Sign in using your existing method and "
                        "link Google securely."
                    ),
                )

            db_user = User(
                name=name,
                email=email,
                firebase_uid=uid,
                auth_provider="google",
                password_hash=None,
            )

            db.add(db_user)
            db.commit()
            db.refresh(db_user)

        else:
            # Update profile information from verified claims.
            db_user.name = name
            db_user.email = email

            db.commit()
            db.refresh(db_user)

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        # Could be a duplicate email/UID from a concurrent request.
        # Don't expose database details to the client.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account conflict. Please try signing in again.",
        ) from None

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database error during Google login")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to complete login",
        ) from None

    # 4. Issue your application's own tokens.
    access_token = create_access_token(db_user.id)
    refresh_token = create_refresh_token(db_user.id)

    # 5. Send tokens through secure cookies.
    set_auth_cookies(response, access_token, refresh_token)

    # Do not print or return tokens unnecessarily.
    print("Google login successful for user:", db_user.email)
    return {
        "access_token": access_token,
        "user": {
            "id": db_user.id,
            "name": db_user.name,
            "email": db_user.email,
        },
    }


@router.post("/login", response_model=AccessTokenResponse)
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == data.email)
    )

    if not user or not verify_password(
        data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="User account is inactive",
        )

    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    set_auth_cookies(response, access_token, refresh_token)

    return AccessTokenResponse(
        access_token=access_token,
    )




@router.get(
    "/me",
    response_model=UserResponse,)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user



# @router.post("/refresh", response_model=AccessTokenResponse)
# def refresh_access_token(
    # data: RefreshTokenRequest,
    # db: Annotated[Session, Depends(get_db)],
# ):
#     try:
#         user_id = decode_refresh_token(data.refresh_token)
#     except Exception as e:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail=str(e),
#         )

#     # Fetch the user from the database
#     user =  db.scalar(select(User).where(User.id == user_id))
#     if not user:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="User not found.",
#         )

#     if not user.is_active:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail="User account is inactive",
#         )

#     # Generate new tokens
#     access_token = create_access_token(user.id)
#     refresh_token = create_refresh_token(user.id)

#     return TokenResponse(
#         access_token=access_token,
#         refresh_token=refresh_token,
#     )



@router.post("/refresh", response_model=AccessTokenResponse)
def refresh_access_token(
    response: Response,
    refresh_token : Annotated[str|None,Cookie()]= None,
    # refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if not refresh_token:
        raise HTTPException(
            status_code=401,
            detail="Refresh token missing",
        )

    try:
        user_id = decode_refresh_token(refresh_token)
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        )

    user = db.scalar(
        select(User).where(User.id == user_id)
    )

    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="Invalid user",
        )

    access_token = create_access_token(user.id)
    new_refresh_token = create_refresh_token(user.id)
    set_auth_cookies(response, access_token, new_refresh_token)

    return AccessTokenResponse(
        access_token=access_token
    )


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(
        key="access_token",
        path="/",
    )
    response.delete_cookie(
        key="refresh_token",
        path="/auth"
    )
    response.status_code = 204
    return response