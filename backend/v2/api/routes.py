import logging
import time
import os

from datetime import datetime, timezone
from threading import BoundedSemaphore

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from backend.security import protect_api

from backend.v2.api.schemas import (
    ChatRequest,
    AlertRequest,
    ForecastRequest,
    AnomalyRequest,
    InvestigationRequest,
    IncomingBusinessRequest
)

from backend.v2.connectors.registry import registry

from backend.v2.analytics.freshness import (
    freshness_engine
)

from backend.v2.analytics.data_sources import (
    data_source_catalog
)

from backend.v2.analytics.proactive import (
    proactive_engine
)

from backend.v2.analytics.anomaly import (
    anomaly_engine
)

from backend.v2.analytics.forecast import (
    forecast_engine
)

from backend.v2.analytics.alert_investigation import (
    alert_investigation_engine
)

from backend.v2.analytics.incoming_business import (
    incoming_analytics
)

from backend.v2.analytics.city_catalog import (
    city_catalog
)

from backend.v2.tools.registry import tool_registry

from backend.v2.memory.session import ConversationManager


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v2",
    tags=["V2 Intelligence"],
    dependencies=[Depends(protect_api)]
)


conversation_manager = ConversationManager()

# Prevent simultaneous expensive chat requests
# from overwhelming the local analytical server.

chat_slots = BoundedSemaphore(1)

analytics_slots = BoundedSemaphore(2)


def timestamp():

    return datetime.now(
        timezone.utc
    ).isoformat()


def execute_safely(handler, **kwargs):

    if not analytics_slots.acquire(blocking=False):

        raise HTTPException(
            status_code=429,
            detail="Analytics server is busy. Retry shortly.",
            headers={"Retry-After": "5"}
        )

    try:

        return handler(**kwargs)

    except HTTPException:

        raise

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid analytical request"
        )

    except Exception:

        logger.exception(
            "V2 analytical execution failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Analytical execution failed"
        )

    finally:

        analytics_slots.release()


@router.get("/health")
def health():

    try:

        db = registry.get("duckdb")

        rows = db.execute(
            "SELECT 1 AS healthy"
        )

        if not rows or rows[0]["healthy"] != 1:

            raise RuntimeError(
                "Database health check failed"
            )

        return {
            "status": "success",
            "version": "2.0",
            "database": "duckdb",
            "database_connected": True,
            "intelligence_tools": len(
                tool_registry.get_llm_tools()
            ),
            "checked_at": timestamp()
        }

    except Exception:

        logger.exception("V2 health check failed")

        raise HTTPException(
            status_code=503,
            detail="V2 analytical database unavailable"
        )


@router.get("/tools")
def tools():

    available = tool_registry.get_llm_tools()

    return {
        "status": "success",
        "total_tools": len(available),
        "tools": available
    }


@router.get("/freshness")
def freshness():

    return execute_safely(
        freshness_engine.execute
    )


@router.get("/sources")
def sources():

    return execute_safely(
        data_source_catalog.execute
    )


def build_overview():

    start = time.perf_counter()

    db = registry.get("duckdb")

    metrics = db.execute("""
        SELECT
            COUNT(*) AS total_orders,

            COUNT(*) FILTER (
                WHERE is_delivered
            ) AS delivered_orders,

            COUNT(*) FILTER (
                WHERE LOWER(order_status) = 'cancelled'
            ) AS cancelled_orders,

            SUM(
                CASE WHEN is_delivered
                THEN sales_amount
                ELSE 0 END
            ) AS revenue,

            AVG(sales_amount) FILTER (
                WHERE is_delivered
            ) AS aov,

            100.0 * COUNT(*) FILTER (
                WHERE LOWER(order_status) = 'cancelled'
            ) / NULLIF(COUNT(*), 0)
            AS cancellation_rate_pct,

            AVG(delivery_time_min) FILTER (
                WHERE is_delivered
            ) AS avg_delivery_minutes,

            MIN(order_date) AS earliest_date,

            MAX(order_date) AS latest_date

        FROM api_fct_orders
    """)[0]

    top_cities = db.execute("""
        SELECT
            city,
            COUNT(*) AS total_orders,

            SUM(
                CASE WHEN is_delivered
                THEN sales_amount
                ELSE 0 END
            ) AS revenue,

            100.0 * COUNT(*) FILTER (
                WHERE LOWER(order_status) = 'cancelled'
            ) / NULLIF(COUNT(*), 0)
            AS cancellation_rate_pct

        FROM api_fct_orders

        GROUP BY city

        ORDER BY revenue DESC, city

        LIMIT 10
    """)

    daily_trend = db.execute("""
        WITH latest AS (
            SELECT MAX(order_date) AS max_date
            FROM api_fct_orders
        )

        SELECT
            order_date,
            COUNT(*) AS total_orders,

            SUM(
                CASE WHEN is_delivered
                THEN sales_amount
                ELSE 0 END
            ) AS revenue,

            100.0 * COUNT(*) FILTER (
                WHERE LOWER(order_status) = 'cancelled'
            ) / NULLIF(COUNT(*), 0)
            AS cancellation_rate_pct

        FROM api_fct_orders, latest

        WHERE order_date >=
            max_date - INTERVAL '89 days'

        GROUP BY order_date

        ORDER BY order_date
    """)

    reviews = db.execute("""
        SELECT COUNT(*) AS total_reviews
        FROM api_reviews
    """)[0]

    restaurants = db.execute("""
        SELECT COUNT(*) AS total_restaurants
        FROM dim_restaurants
    """)[0]

    metrics.update(reviews)
    metrics.update(restaurants)

    return {
        "status": "success",
        "source": "historical_warehouse",
        "database": "duckdb",
        "metrics": metrics,
        "top_cities": top_cities,
        "daily_trend": daily_trend,
        "generated_at": timestamp(),
        "total_seconds": round(
            time.perf_counter() - start, 4
        ),
        "limitations": [
            "Historical analytical snapshot.",
            "Incoming demonstration data is excluded.",
            "The trend is anchored to the latest dataset date."
        ]
    }


@router.get("/overview")
def overview():

    return execute_safely(build_overview)



@router.get("/cities")
def cities():

    return execute_safely(
        city_catalog.execute
    )
    

@router.post("/chat")
def chat(request: ChatRequest):

    # Session ownership is not implemented yet.
    # Keep persistent chat disabled in production.


    if os.getenv("APP_ENV", "").lower() == "production":
        from backend.v2.intelligence.agent import agent
        if not chat_slots.acquire(blocking=False):
            raise HTTPException(
                status_code=429,
                detail="Intelligence agent is busy."
            )
        try:
            start = time.perf_counter()
            result = agent.execute(
                request.question,
                conversation_context=None
            )
            return {
                **result,
                "answer": result.get("answer") or "Analysis could not be completed.",
                "session_id": None,
                "new_session": True,
                "memory": {
                    "enabled": False,
                    "is_follow_up": False,
                    "history_messages": 0,
                    "previous_cities": [],
                    "previous_metrics": [],
                    "requested_metrics": [],
                    "stored_cities": [],
                    "stored_metrics": [],
                    "context_characters": 0
                },
                "conversation_total_seconds": round(
                    time.perf_counter() - start, 4
                ),
                "limitations": [
                    *(result.get("limitations") or []),
                    "Production conversation memory is disabled."
                ]
            }
        finally:
            chat_slots.release()


    if not chat_slots.acquire(blocking=False):

        raise HTTPException(
            status_code=429,
            detail="Intelligence agent is busy. Retry shortly.",
            headers={"Retry-After": "10"}
        )

    try:

        return conversation_manager.chat(
            question=request.question,
            session_id=(
                str(request.session_id)
                if request.session_id
                else None
            )
        )

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid question or session"
        )

    except Exception:

        logger.exception("V2 chat failed")

        raise HTTPException(
            status_code=500,
            detail="Intelligence agent execution failed"
        )

    finally:

        chat_slots.release()


@router.post("/alerts")
def alerts(request: AlertRequest):

    return execute_safely(
        proactive_engine.execute,
        **request.model_dump()
    )


@router.post("/forecast")
def forecast(request: ForecastRequest):

    return execute_safely(
        forecast_engine.execute,
        **request.model_dump()
    )


@router.post("/anomalies")
def anomalies(request: AnomalyRequest):

    return execute_safely(
        anomaly_engine.execute,
        **request.model_dump()
    )


@router.post("/investigate")
def investigate(request: InvestigationRequest):

    arguments = request.model_dump()

    arguments["event_date"] = (
        request.event_date.isoformat()
    )

    return execute_safely(
        alert_investigation_engine.execute,
        **arguments
    )


@router.post("/incoming")
def incoming(request: IncomingBusinessRequest):

    # Do not expose imported private business feeds
    # through the existing shared API credential.

    if request.data_kind == "authorized":

        raise HTTPException(
            status_code=403,
            detail="Authorized business feeds require separate access controls"
        )

    return execute_safely(
        incoming_analytics.execute,
        **request.model_dump()
    )