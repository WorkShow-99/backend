from fastapi import FastAPI  # pyright: ignore[reportMissingImports]

# from fastapi.response import PlainTextResponse  # pyright: ignore[reportMissingImports]
from starlette.responses  import PlainTextResponse  # pyright: ignore[reportMissingImports]

from pydantic import BaseModel  # pyright: ignore[reportMissingImports]

from app.database.session import engine, get_db  # pyright: ignore[reportMissingImports]

from sqlalchemy import text 

from app.api.auth import router as auth_router  # pyright: ignore[reportMissingImports]


from app.api.test import router as test_router


app = FastAPI(
    title="Meet Pritam API",
    description="This is the backend API for Meet Pritam application",
    version="1.0.0",
    docs_url="/docs",
    
)
app.port = 8000


app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(test_router)

class books():
    def __init__(self, title: str, author: str, year: int):
        self.title = title
        self.author = author
        self.year = year



@app.get("/")
async def root(documentation: bool = True, response_class = PlainTextResponse, include_in_schema: bool = True , response_model=None ):
    """this is root endpoint of the API, it returns a simple message."""
    return PlainTextResponse("Welcome to the Meet Pritam API! Visit /docs for API documentation.")


@app.get("/health")
async def health_check():
    return books(title="The Great Gatsby", author="F. Scott Fitzgerald", year=1925)


class Item(BaseModel):
    name: str
    price: float

@app.post("/items/{item_id}")
async def update_item(
    item_id: int,          # Path parameter (matches {item_id})
    item: Item,            # Request body payload (Pydantic model)
    importance: int = 1    # Query parameter (not in path, default value given)
):
    return {
        "item_id": item_id,
        "importance": importance,
        "item": item
    }




@app.get("/health/database")
async def database_health_check():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))

        return {
            "database": "connected",
            "result": result.scalar(),
        }