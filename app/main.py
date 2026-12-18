

from fastapi import FastAPI
from starlette.responses import PlainTextResponse
from sqlalchemy import text

from app.database.session import engine
from app.schemas.UseFull import Item
import asyncio
from contextlib import asynccontextmanager

from app.services.presence_event_service import (
    listen_for_presence_events,
)
from app.api.auth import router as auth_router
from app.api.admin import router as admin_router
from app.api.availability import public_router as availability_router
from app.api.bookings import (admin_router as admin_bookings_router)

from app.api.public import public_route_viewer,client_router as bookings_router


from app.core.redis import redis_client

# from app.api.test import router as test_router

from fastapi.middleware.cors import CORSMiddleware

from app.api.admin import auth_routerr as admin_auth_router
from app.api.chat import client_router as chat_client_router

from app.api.chat import admin_router as admin_chat_router


# from celery.app import Celery

from app.services.presence_sweeper import presence_sweeper
from app.core.config import settings
from app.api.websocket import router as websocket_router

# redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")

# celery_app = Celery(__name__, broker=redis_url, backend=redis_url)

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     presence_listener_task = asyncio.create_task(
#         listen_for_presence_events()
#     )

#     presence_sweeper_task = asyncio.create_task(
#         presence_sweeper()
#     )

#     try:
#         yield

#     finally:
#         presence_listener_task.cancel()
#         presence_sweeper_task.cancel()

#         await asyncio.gather(
#             presence_listener_task,
#             presence_sweeper_task,
#             return_exceptions=True,
#         )



@asynccontextmanager
async def lifespan(app: FastAPI):
    presence_listener_task = asyncio.create_task(
        listen_for_presence_events()
    )

    presence_sweeper_task = asyncio.create_task(
        presence_sweeper()
    )

    try:
        yield
    finally:
        presence_listener_task.cancel()
        presence_sweeper_task.cancel()

        await asyncio.gather(
            presence_listener_task,
            presence_sweeper_task,
            return_exceptions=True,
        )

        await redis_client.aclose()

app = FastAPI(
    title="Meet Pritam API",
    description="This is the backend API for Meet Pritam application",
    version="1.0.0",
    docs_url="/docs",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,

    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(chat_client_router)

app.include_router(websocket_router)


# Authentication
app.include_router(
    auth_router,
    prefix="/auth",
    tags=["Authentication"],
)

# Admin endpoints, including nested admin availability endpoints


# Public availability
app.include_router(availability_router)
app.include_router(admin_chat_router)
app.include_router(admin_auth_router, tags=["Admin Authentication"],include_in_schema=True)
app.include_router(admin_router)
# Client and admin bookings
app.include_router(bookings_router)
app.include_router(admin_bookings_router)


# app.include_router(public_router, prefix="/availability", tags=["Availability"])
app.include_router(public_route_viewer, prefix="/public", tags=["Public Availability"])

# Test endpoints
# app.include_router(test_router)


# class books:
#     def __init__(self, title: str, author: str, year: int):
#         self.title = title
#         self.author = author
#         self.year = year


@app.get("/")
async def root():
    return PlainTextResponse(
        "Welcome to the Meet Pritam API!"
    )


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": "Meet Pritam API",
    }


@app.get("/health/database")
async def database_health_check():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "database": "connected",
            "result": result.scalar(),
        }
@app.post("/items/{item_id}")
async def update_item(
    item_id: int,
    item: Item,
    importance: int = 1,
):
    return {
        "item_id": item_id,
        "importance": importance,
        "item": item,
    }


@app.get("/health/database")
async def database_health_check():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        return {
            "database": "connected",
            "result": result.scalar(),
        }