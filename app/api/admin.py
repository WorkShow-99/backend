
# from typing import Annotated



# from sqlalchemy import func, or_, select
# from sqlalchemy.orm import Session
# from app.models.booking import Booking
# from app.core.dependencies import admin_get_current_user, get_current_user, require_admin
# from app.database.session import get_db
# from app.models.user import User

# from app.api.availability import admin_availability_router
# from fastapi import HTTPException

# from app.core.security import verify_password
# from datetime import datetime, timedelta,timezone
# from app.core.security import create_access_token
# from app.core.security import create_refresh_token

# from app.api.auth import set_auth_cookies,admin_set_auth_cookies



# from fastapi import APIRouter, Depends, HTTPException, Query, status,Response

# from app.schemas.admin import (
#     AdminOverviewResponse,
#     AdminUserResponse,
#     AdminUserListResponse,
#     AdminBookingResponse,
#     AdminUserBookingsResponse,
#     AdminUserStatusUpdate,
#     AdminLoginRequest,
#     AdminLoginResponse,
# )
# # Public admin authentication routes
# auth_routerr = APIRouter(
#     prefix="/admin/auth",
#     tags=["Admin Authentication"],
# )

# # Protected admin routes
# router = APIRouter(
#     prefix="/admin",
#     tags=["Admin"],
#     dependencies=[Depends(require_admin)],
# )



# def generate_admin_access_token(user: User) -> str:
#     expire = datetime.now(timezone.utc) + timedelta(minutes=30)

#     return create_access_token(
#         user_id=int(user.id),
#         expires_at=expire,
#     )


# # @auth_router.post("/login", response_model=AdminLoginResponse )
# # def login_admin(
# #     request: AdminLoginRequest,
# #     response: Response,
# #     db: Annotated[Session, Depends(get_db)],
# # ):
# #     print("helo")
# #     user  = db.scalar(select(User).where(User.email == request.email))
# #     try:
# #         print(f"User fetched from DB: {user.is_admin}")
# #         if not user or not user.is_admin:
# #             raise HTTPException(
# #                 status_code=401,
# #                 detail="Invalid credentials or not an admin.",
# #             )
# #         else:
         
# #             if not verify_password(request.password, user.password_hash):
# #                 print("Invalid credentials.")

# #                 raise HTTPException(
# #                     status_code=401,
# #                     detail="Invalid credentials.",
# #                 )
        
# #         # Placeholder for actual login logic
# #         print("Admin login successful.")
# #         access_token = Generate_Two_Min_JWT(user)
# #         refresh_token = create_refresh_token(user_id=int(user.id))
# #         set_auth_cookies(response, access_token, refresh_token)
# #         print(f"Generated Access Token: {access_token}")
# #         print(f"Generated Refresh Token: {refresh_token}")


# #         return AdminLoginResponse(
# #             access_token=access_token,
# #             token_type="bearer"
# #         )
# #     except Exception as e:
# #         raise HTTPException(
# #             status_code=401,
# #             detail=f"An error occurred during admin login: {str(e)}"
# #         )


# @router.get(
#     "/users/{user_id}",
#     response_model=AdminUserResponse,
# )
# def get_user_details(
#     user_id: int,
#     db: Annotated[Session, Depends(get_db)],
# ):
#     user = db.get(User, user_id)

#     if user is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="User not found",
#         )

#     return user

# @auth_routerr.post("/login", response_model=AdminLoginResponse)
# def login_admin(
#     request: AdminLoginRequest,
#     response: Response,
#     db: Annotated[Session, Depends(get_db)],
# ):
#     user = db.scalar(
#         select(User).where(User.email == request.email)
#     )

#     if (
#         not user
#         or not user.is_admin
#         or not user.is_active
#         or not verify_password(request.password, user.password_hash)
#     ):
#         raise HTTPException(
#             status_code=401,
#             detail="Invalid credentials.",
#         )

#     admin_access_token = generate_admin_access_token(user)
#     admin_refresh_token = create_refresh_token(user_id=int(user.id))
    
#     admin_set_auth_cookies(response, admin_access_token , admin_refresh_token)
#     print(f"Generated Admin Access Token: {admin_access_token}")
#     print(f"Generated Admin Refresh Token: {admin_refresh_token}")

#     return AdminLoginResponse(
#         admin_access_token=admin_access_token,
#         token_type="bearer",
#     )


# @router.get("/me")
# def get_admin_profile(
#     current_user: Annotated[User, Depends(admin_get_current_user)],
# ):
#     # The router-level dependency has already enforced admin access.
#     return {
#         "id": current_user.id,
#         "name": current_user.name,
#         "email": current_user.email,
#         "is_admin": current_user.is_admin,
#     }


# # @router.get("/overview", response_model=AdminOverviewResponse)
# # def get_admin_overview(
# #     db: Annotated[Session, Depends(get_db)],
# # ):
# #     total_users = db.scalar(
# #         select(func.count()).select_from(User)
# #     ) or 0

# #     active_users = db.scalar(
# #         select(func.count())
# #         .select_from(User)
# #         .where(User.is_active.is_(True))
# #     ) or 0

# #     admin_users = db.scalar(
# #         select(func.count())
# #         .select_from(User)
# #         .where(User.is_admin.is_(True))
# #     ) or 0

# #     return AdminOverviewResponse(
# #         total_users=total_users,
# #         active_users=active_users,
# #         admin_users=admin_users,
# #     )


# @router.get("/overview", response_model=AdminOverviewResponse)
# def get_admin_overview(
#     db: Annotated[Session, Depends(get_db)],
# ):
#     # -------------------------
#     # User statistics
#     # -------------------------

#     total_users = db.scalar(
#         select(func.count(User.id))
#     ) or 0

#     active_users = db.scalar(
#         select(func.count(User.id))
#         .where(User.is_active.is_(True))
#     ) or 0

#     admin_users = db.scalar(
#         select(func.count(User.id))
#         .where(User.is_admin.is_(True))
#     ) or 0

#     # -------------------------
#     # Booking statistics
#     # -------------------------

#     total_bookings = db.scalar(
#         select(func.count(Booking.id))
#     ) or 0

#     pending_bookings = db.scalar(
#         select(func.count(Booking.id))
#         .where(Booking.status == "pending")
#     ) or 0

#     confirmed_bookings = db.scalar(
#         select(func.count(Booking.id))
#         .where(Booking.status == "confirmed")
#     ) or 0

#     rejected_bookings = db.scalar(
#         select(func.count(Booking.id))
#         .where(Booking.status == "rejected")
#     ) or 0

#     cancelled_bookings = db.scalar(
#         select(func.count(Booking.id))
#         .where(Booking.status == "cancelled")
#     ) or 0

#     expired_bookings = db.scalar(
#         select(func.count(Booking.id))
#         .where(Booking.status == "expired")
#     ) or 0

#     over_bookings = db.scalar(
#         select(func.count(Booking.id))
#         .where(Booking.status == "over")
#     ) or 0

#     done_bookings = db.scalar(
#         select(func.count(Booking.id))
#         .where(Booking.status == "done")
#     ) or 0

#     return AdminOverviewResponse(
#         total_users=total_users,
#         active_users=active_users,
#         admin_users=admin_users,
#         total_bookings=total_bookings,
#         pending_bookings=pending_bookings,
#         confirmed_bookings=confirmed_bookings,
#         rejected_bookings=rejected_bookings,
#         cancelled_bookings=cancelled_bookings,
#         expired_bookings=expired_bookings,
#         over_bookings=over_bookings,
#         done_bookings=done_bookings,
#     )

# # @router.get("/users", response_model=list[AdminUserResponse] )
# # def list_users(
# #     db: Annotated[Session, Depends(get_db)],
# #     search: str | None = Query(default=None, max_length=100),
# #     skip: int = Query(default=0, ge=0),
# #     limit: int = Query(default=20, ge=1, le=100),
# # ):
# #     query = select(User)

# #     if search and search.strip():
# #         term = f"%{search.strip()}%"
# #         query = query.where(
# #             or_(
# #                 User.name.ilike(term),
# #                 User.email.ilike(term),
# #             )
# #         )

# #     users = db.scalars(
# #         query.order_by(User.id.desc())
# #         .offset(skip)
# #         .limit(limit)
# #     ).all()

# #     return users


# @router.get("/users", response_model=AdminUserListResponse)
# def list_users(
#     db: Annotated[Session, Depends(get_db)],
#     search: str | None = Query(default=None, max_length=100),
#     is_active: bool | None = Query(default=None),
#     skip: int = Query(default=0, ge=0),
#     limit: int = Query(default=20, ge=1, le=100),
# ):
#     query = select(User)

#     # Search by name or email
#     if search and search.strip():
#         term = f"%{search.strip()}%"
#         query = query.where(
#             or_(
#                 User.name.ilike(term),
#                 User.email.ilike(term),
#             )
#         )

#     # Filter active/inactive users
#     if is_active is not None:
#         query = query.where(User.is_active.is_(is_active))

#     # Count matching users before pagination
#     total = db.scalar(
#         select(func.count()).select_from(query.subquery())
#     ) or 0

#     # Fetch only the requested page
#     users = db.scalars(
#         query
#         .order_by(User.id.desc())
#         .offset(skip)
#         .limit(limit)
#     ).all()

#     return AdminUserListResponse(
#         total=total,
#         skip=skip,
#         limit=limit,
#         users=users,
#     )

# router.include_router(admin_availability_router)



# # -----------to get all the user bookings and detail related to booking 
# @router.get(
#     "/users/{user_id}/bookings",
#     response_model=AdminUserBookingsResponse,
# )
# def get_user_bookings(
#     user_id: int,
#     db: Annotated[Session, Depends(get_db)],
#     booking_status: str | None = Query(default=None, alias="status"),
#     skip: int = Query(default=0, ge=0),
#     limit: int = Query(default=20, ge=1, le=100),
# ):
#     # Check whether the user exists
#     user = db.get(User, user_id)

#     if user is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="User not found",
#         )

#     # Build booking query
#     query = select(Booking).where(Booking.user_id == user_id)

#     # Optional status filter
#     if booking_status:
#         allowed_statuses = {
#             "pending",
#             "confirmed",
#             "rejected",
#             "cancelled",
#             "expired",
#             "over",
#             "done",
#         }

#         if booking_status not in allowed_statuses:
#             raise HTTPException(
#                 status_code=400,
#                 detail="Invalid booking status",
#             )

#         query = query.where(Booking.status == booking_status)

#     # Count matching bookings before pagination
#     total = db.scalar(
#         select(func.count())
#         .select_from(query.subquery())
#     ) or 0

#     # Fetch bookings
#     bookings = db.scalars(
#         query
#         .order_by(Booking.created_at.desc(), Booking.id.desc())
#         .offset(skip)
#         .limit(limit)
#     ).all()

#     return AdminUserBookingsResponse(
#         total=total,
#         skip=skip,
#         limit=limit,
#         bookings=bookings,
#     )


# @router.patch(
#     "/users/{user_id}/status",
#     response_model=AdminUserResponse,
# )
# def update_user_status(
#     user_id: int,
#     request: AdminUserStatusUpdate,
#     db: Annotated[Session, Depends(get_db)],
#     current_admin: Annotated[User, Depends(admin_get_current_user)],
# ):

#     user = db.get(User, user_id)

#     if user is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="User not found",
#         )

#     # Prevent an admin from deactivating their own account
#     if user.id == current_admin.id and not request.is_active:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="You cannot deactivate your own account.",
#         )

#     user.is_active = request.is_active

#     db.commit()
#     db.refresh(user)

#     return user













# app/api/admin.py  -- replace the top part of your file (everything above
# `get_user_details`) with this, and delete the commented-out old code.
# NOTE: the three helpers marked "ADAPT" depend on code I could not see
# (app/core/security.py and app/api/auth.py). Match them to your project.

from datetime import datetime, timedelta, timezone
from typing import Annotated
from urllib import response

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.auth import admin_set_auth_cookies
from app.api.availability import admin_availability_router
from app.core.dependencies import admin_get_current_user, require_admin
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,  # ADAPT: whatever you use to validate a refresh JWT
    verify_password,
)
from app.api.bookings import expire_overdue_and_commit
from app.database.session import get_db
from app.models.booking import Booking
from app.models.user import User
from app.schemas.admin import (
    AdminBookingResponse,
    AdminLoginRequest,
    AdminLoginResponse,
    AdminOverviewResponse,
    AdminUserBookingsResponse,
    AdminUserListResponse,
    AdminUserResponse,
    AdminUserStatusUpdate,
)

# Public admin authentication routes (login / refresh / logout)
auth_routerr = APIRouter(prefix="/admin/auth", tags=["Admin Authentication"])

# Protected admin routes
router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)

# ADAPT: use the exact cookie names that admin_set_auth_cookies() sets.
ADMIN_ACCESS_COOKIE = "admin_access_token"
ADMIN_REFRESH_COOKIE = "admin_refresh_token"


def generate_admin_access_token(user: User) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    return create_access_token(user_id=int(user.id), expires_at=expire)



@auth_routerr.post("/login", response_model=AdminLoginResponse)
def login_admin(
    request: AdminLoginRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
):
    user = db.scalar(select(User).where(User.email == request.email))

    # One generic error so attackers can't tell which check failed.
    if (
        not user
        or not user.is_admin
        or not user.is_active
        or not verify_password(request.password, user.password_hash)
    ):
        raise HTTPException(status_code=401, detail="Invalid credentials.")

    access_token = generate_admin_access_token(user)
    refresh_token = create_refresh_token(user_id=int(user.id))

    admin_set_auth_cookies(response, access_token, refresh_token)

    # Never print or log tokens.
    return AdminLoginResponse(admin_access_token=access_token, token_type="bearer")


@auth_routerr.post("/refresh")
def refresh_admin_session(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
):
    """Issue a new access token from the admin refresh cookie."""
    token = request.cookies.get(ADMIN_REFRESH_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Missing refresh token.")

    try:
        user_id = decode_refresh_token(token)  # ADAPT: should return the user id
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid refresh token.")

    user = db.get(User, int(user_id))
    if not user or not user.is_admin or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid refresh token.")

    new_access = generate_admin_access_token(user)
    new_refresh = create_refresh_token(user_id=int(user.id))  # rotate
    admin_set_auth_cookies(response, new_access, new_refresh)

    return {"detail": "Session refreshed."}



@auth_routerr.post("/logout")
def logout_admin(response: Response):
    cookie_options = {
        "secure": settings.app_env == "production",
        "httponly": True,
        "samesite": "lax",
    }

    response.delete_cookie(
        ADMIN_ACCESS_COOKIE,
        path="/",
        **cookie_options,
    )

    response.delete_cookie(
        ADMIN_REFRESH_COOKIE,
        path="/admin/auth",
        **cookie_options,
    )

    return {"detail": "Logged out."}


# ---- keep the rest of your file unchanged below this line ----
# (get_user_details, /me, /overview, /users, include_router, bookings, status)
#
# 1) In your main app file you registered `auth_routerr`; rename it to
#    `auth_router` there too:  app.include_router(admin.auth_router)
#
# 2) CORS must allow credentials and your exact frontend origin (not "*"):
#    app.add_middleware(
#        CORSMiddleware,
#        allow_origins=["http://localhost:5173"],
#        allow_credentials=True,
#        allow_methods=["*"],
#        allow_headers=["*"],
#    )
#
# 3) Cookie flags in admin_set_auth_cookies: httponly=True; secure=True in
#    production; samesite="lax" (use "none"+secure only if frontend/API are
#    on different sites).
#
# 4) `admin_get_current_user` must read ADMIN_ACCESS_COOKIE (not the normal
#    user cookie), so admin and user sessions don't overwrite each other.



@router.get("/me")
def get_admin_profile(
    current_user: Annotated[User, Depends(admin_get_current_user)],
):
    # The router-level dependency has already enforced admin access.
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "is_admin": current_user.is_admin,
    }







# @router.get("/me")
# def get_admin_profile(
#     current_user: Annotated[User, Depends(admin_get_current_user)],
# ):
#     # The router-level dependency has already enforced admin access.
#     return {
#         "id": current_user.id,
#         "name": current_user.name,
#         "email": current_user.email,
#         "is_admin": current_user.is_admin,
#     }


# @router.get("/overview", response_model=AdminOverviewResponse)
# def get_admin_overview(
#     db: Annotated[Session, Depends(get_db)],
# ):
#     total_users = db.scalar(
#         select(func.count()).select_from(User)
#     ) or 0

#     active_users = db.scalar(
#         select(func.count())
#         .select_from(User)
#         .where(User.is_active.is_(True))
#     ) or 0

#     admin_users = db.scalar(
#         select(func.count())
#         .select_from(User)
#         .where(User.is_admin.is_(True))
#     ) or 0

#     return AdminOverviewResponse(
#         total_users=total_users,
#         active_users=active_users,
#         admin_users=admin_users,
#     )


@router.get("/overview", response_model=AdminOverviewResponse)
def get_admin_overview(
    db: Annotated[Session, Depends(get_db)],
):
    # -------------------------
    # User statistics
    # -------------------------

    total_users = db.scalar(
        select(func.count(User.id))
    ) or 0

    active_users = db.scalar(
        select(func.count(User.id))
        .where(User.is_active.is_(True))
    ) or 0

    admin_users = db.scalar(
        select(func.count(User.id))
        .where(User.is_admin.is_(True))
    ) or 0

    # -------------------------
    # Booking statistics
    # -------------------------

    total_bookings = db.scalar(
        select(func.count(Booking.id))
    ) or 0

    pending_bookings = db.scalar(
        select(func.count(Booking.id))
        .where(Booking.status == "pending")
    ) or 0

    confirmed_bookings = db.scalar(
        select(func.count(Booking.id))
        .where(Booking.status == "confirmed")
    ) or 0

    rejected_bookings = db.scalar(
        select(func.count(Booking.id))
        .where(Booking.status == "rejected")
    ) or 0

    cancelled_bookings = db.scalar(
        select(func.count(Booking.id))
        .where(Booking.status == "cancelled")
    ) or 0

    expired_bookings = db.scalar(
        select(func.count(Booking.id))
        .where(Booking.status == "expired")
    ) or 0

    over_bookings = db.scalar(
        select(func.count(Booking.id))
        .where(Booking.status == "over")
    ) or 0

    done_bookings = db.scalar(
        select(func.count(Booking.id))
        .where(Booking.status == "done")
    ) or 0

    return AdminOverviewResponse(
        total_users=total_users,
        active_users=active_users,
        admin_users=admin_users,
        total_bookings=total_bookings,
        pending_bookings=pending_bookings,
        confirmed_bookings=confirmed_bookings,
        rejected_bookings=rejected_bookings,
        cancelled_bookings=cancelled_bookings,
        expired_bookings=expired_bookings,
        over_bookings=over_bookings,
        done_bookings=done_bookings,
    )

# @router.get("/users", response_model=list[AdminUserResponse] )
# def list_users(
#     db: Annotated[Session, Depends(get_db)],
#     search: str | None = Query(default=None, max_length=100),
#     skip: int = Query(default=0, ge=0),
#     limit: int = Query(default=20, ge=1, le=100),
# ):
#     query = select(User)

#     if search and search.strip():
#         term = f"%{search.strip()}%"
#         query = query.where(
#             or_(
#                 User.name.ilike(term),
#                 User.email.ilike(term),
#             )
#         )

#     users = db.scalars(
#         query.order_by(User.id.desc())
#         .offset(skip)
#         .limit(limit)
#     ).all()

#     return users


@router.get("/users", response_model=AdminUserListResponse)
def list_users(
    db: Annotated[Session, Depends(get_db)],
    search: str | None = Query(default=None, max_length=100),
    is_active: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    query = select(User)

    # Search by name or email
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.where(
            or_(
                User.name.ilike(term),
                User.email.ilike(term),
            )
        )

    # Filter active/inactive users
    if is_active is not None:
        query = query.where(User.is_active.is_(is_active))

    # Count matching users before pagination
    total = db.scalar(
        select(func.count()).select_from(query.subquery())
    ) or 0

    # Fetch only the requested page
    users = db.scalars(
        query
        .order_by(User.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    return AdminUserListResponse(
        total=total,
        skip=skip,
        limit=limit,
        users=users,
    )

router.include_router(admin_availability_router)



# -----------to get all the user bookings and detail related to booking 
@router.get(
    "/users/{user_id}/bookings",
    response_model=AdminUserBookingsResponse,
)
def get_user_bookings(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    booking_status: str | None = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    # Check whether the user exists
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Build booking query
    query = select(Booking).where(Booking.user_id == user_id)

    # Optional status filter
    if booking_status:
        allowed_statuses = {
            "pending",
            "confirmed",
            "rejected",
            "cancelled",
            "expired",
            "over",
            "done",
        }

        if booking_status not in allowed_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid booking status",
            )

        query = query.where(Booking.status == booking_status)

    # Count matching bookings before pagination
    total = db.scalar(
        select(func.count())
        .select_from(query.subquery())
    ) or 0

    # Fetch bookings
    bookings = db.scalars(
        query
        .order_by(Booking.created_at.desc(), Booking.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    return AdminUserBookingsResponse(
        total=total,
        skip=skip,
        limit=limit,
        bookings=bookings,
    )


@router.patch(
    "/users/{user_id}/status",
    response_model=AdminUserResponse,
)
def update_user_status(
    user_id: int,
    request: AdminUserStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_admin: Annotated[User, Depends(admin_get_current_user)],
):

    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Prevent an admin from deactivating their own account
    if user.id == current_admin.id and not request.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account.",
        )

    user.is_active = request.is_active

    db.commit()
    db.refresh(user)

    return user






ALLOWED_BOOKING_STATUSES = {
    "pending",
    "confirmed",
    "rejected",
    "cancelled",
    "expired",
    "over",
    "done",
}


# @router.get("/bookings", response_model=AdminUserBookingsResponse)
# def list_all_bookings(
#     db: Annotated[Session, Depends(get_db)],
#     booking_status: str | None = Query(default=None, alias="status"),
#     skip: int = Query(default=0, ge=0),
#     limit: int = Query(default=20, ge=1, le=100),
# ):
#     query = select(Booking)

#     if booking_status:
#         if booking_status not in ALLOWED_BOOKING_STATUSES:
#             raise HTTPException(status_code=400, detail="Invalid booking status")
#         query = query.where(Booking.status == booking_status)

#     total = db.scalar(select(func.count()).select_from(query.subquery())) or 0

#     bookings = db.scalars(
#         query.order_by(Booking.created_at.desc(), Booking.id.desc())
#         .offset(skip)
#         .limit(limit)
#     ).all()

#     return AdminUserBookingsResponse(
#         total=total,
#         skip=skip,
#         limit=limit,
#         bookings=bookings,
#     )