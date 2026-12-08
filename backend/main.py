
import logging

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.config import ALLOWED_ORIGINS
from backend.database import execute_query
from backend.security import protect_api

from backend.sql_engine import (
    answer_question as sql_answer
)

from backend.rag_engine import (
    answer_question as rag_answer
)


logger = logging.getLogger(__name__)

app = FastAPI(
    title="LLM & RAG Data Intelligence API",
    description=(
        "Business analytics and customer intelligence "
        "powered by Snowflake and LLMs."
    ),
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000
    )


@app.get("/")
def root():
    return {
        "name": "Data Intelligence API",
        "version": "1.0.0",
        "documentation": "/docs"
    }

@app.get("/api/health", dependencies=[Depends(protect_api)])
def health():
    try:
        execute_query("SELECT 1 AS status")

        return {
            "status": "healthy",
            "snowflake": "connected"
        }

    except Exception:
        logger.exception("Snowflake health check failed")

        raise HTTPException(
            status_code=503,
            detail="Snowflake connection unavailable"
        )


@app.get("/api/metrics", dependencies=[Depends(protect_api)])
def metrics():
    try:
        result = execute_query("""
            SELECT
                COUNT(*) AS total_orders,

                COALESCE(
                    SUM(
                        CASE WHEN IS_DELIVERED
                        THEN SALES_AMOUNT ELSE 0 END
                    ), 0
                ) AS gmv,

                COALESCE(
                    AVG(
                        CASE WHEN IS_DELIVERED
                        THEN SALES_AMOUNT END
                    ), 0
                ) AS aov,

                COALESCE(
                    100.0 * COUNT_IF(
                        LOWER(ORDER_STATUS) IN (
                            'cancelled', 'canceled'
                        )
                    ) / NULLIF(COUNT(*), 0), 0
                ) AS cancellation_rate

            FROM API_FCT_ORDERS
        """)

        return result[0]

    except Exception:
        logger.exception("Metrics query failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve metrics"
        )


@app.get("/api/dashboard", dependencies=[Depends(protect_api)])
def dashboard():
    try:
        cities = execute_query("""
            SELECT
                CITY,
                ROUND(
                    SUM(GMV) / 100000, 2
                ) AS gmv
            FROM MART_DAILY_CITY_REVENUE
            GROUP BY CITY
            ORDER BY gmv DESC
            LIMIT 10
        """)

        revenue_trend = execute_query("""
            SELECT
                ORDER_DATE,
                SUM(GMV) AS revenue
            FROM MART_DAILY_CITY_REVENUE
            GROUP BY ORDER_DATE
            ORDER BY ORDER_DATE DESC
            LIMIT 90
        """)

        cuisines = execute_query("""
            SELECT
                CUISINE,
                COUNT(*) AS orders,
                SUM(SALES_AMOUNT) AS revenue
            FROM API_FCT_ORDERS
            WHERE IS_DELIVERED = TRUE
            GROUP BY CUISINE
            ORDER BY revenue DESC
            LIMIT 10
        """)

        return {
            "metrics": metrics(),
            "cities": cities,
            "revenue_trend": revenue_trend[::-1],
            "cuisines": cuisines
        }

    except Exception:
        logger.exception("Dashboard query failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve dashboard"
        )


@app.post("/api/chat/sql", dependencies=[Depends(protect_api)])
def chat_sql(request: ChatRequest):
    try:
        return sql_answer(request.question)

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Unable to generate a valid query."
        )

    except Exception:
        logger.exception("Text-to-SQL failed")

        raise HTTPException(
            status_code=500,
            detail="Business query failed."
        )


@app.post("/api/chat/rag", dependencies=[Depends(protect_api)])
def chat_rag(request: ChatRequest):
    try:
        return rag_answer(request.question)

    except Exception:
        logger.exception("RAG request failed")

        raise HTTPException(
            status_code=500,
            detail="Customer intelligence query failed."
        )


@app.get("/api/live")
def liveness():
    return {
        "status": "alive"
    }