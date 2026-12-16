from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import rates


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # create tables on startup
    yield


app = FastAPI(
    title="FX Rates API",
    description="Fetches exchange rates from a public API, stores them, and serves history and stats.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(rates.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
