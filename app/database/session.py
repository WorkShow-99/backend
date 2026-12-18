# # from sqlalchemy import create_engine
# from sqlalchemy import create_engine

# from sqlalchemy.orm import DeclarativeBase, sessionmaker

# # from sqlalchemy.orm import DeclarativeBase, sessionmaker

# from app.core.config import settings


# engine = create_engine(
#     settings.database_url,
#     pool_pre_ping=True,
#     pool_size=10,                               # Connection pool size (adjust based on traffic)
#     max_overflow=20,
#     echo=True,  # Temporary SQL debugging
# )

# # engine = create_engine(
# #     settings.database_url,
# #     pool_pre_ping=True,
# # )


# SessionLocal = sessionmaker(
#     bind=engine,
#     autoflush=False,
#     autocommit=False,
# )


# class Base(DeclarativeBase):
#     pass


# def get_db():
#     db = SessionLocal()



#     try:
#         yield db
#     finally:
#         db.close()













from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    echo=False,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
