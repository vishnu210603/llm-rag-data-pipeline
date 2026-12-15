
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import ALLOWED_ORIGINS
from backend.v2.api.routes import router as v2_router


IS_PRODUCTION = (
    os.getenv("APP_ENV", "development").lower()
    == "production"
)


app = FastAPI(
    title="Analytica Lab Intelligence API",
    description=(
        "Autonomous business intelligence, "
        "historical analytics, semantic retrieval, "
        "forecasting and external intelligence."
    ),
    version="2.0.0",
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"]
)


@app.get("/")
def root():

    return {
        "name": "Analytica Lab Intelligence API",
        "version": "2.0.0",
        "engine": "duckdb",
        "status": "available"
    }


@app.get("/api/live")
def liveness():

    return {
        "status": "alive",
        "version": "2.0.0"
    }


app.include_router(v2_router)
