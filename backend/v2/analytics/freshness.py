import time

from datetime import datetime, timezone, date

from backend.v2.connectors.registry import registry
from backend.v2.cache.version import get_data_version


class DataFreshnessEngine:

    def __init__(self):

        self.db = registry.get("duckdb")

    def execute(self):

        start = time.perf_counter()

        rows = self.db.execute("""
            SELECT
                MIN(order_date) AS earliest_date,
                MAX(order_date) AS latest_date,
                COUNT(*) AS total_orders
            FROM api_fct_orders
        """)

        if not rows or rows[0]["latest_date"] is None:

            return {
                "status": "no_evidence",
                "reason": "No business records available"
            }

        row = rows[0]

        latest = date.fromisoformat(
            str(row["latest_date"])
        )

        today = datetime.now(
            timezone.utc
        ).date()

        age_days = (today - latest).days

        if age_days < 0:
            freshness = "future_dated"
        elif age_days <= 1:
            freshness = "recent"
        elif age_days <= 7:
            freshness = "delayed"
        else:
            freshness = "historical"

        reviews = self.db.execute("""
            SELECT COUNT(*) AS total_reviews
            FROM api_reviews
        """)

        enriched = self.db.execute("""
            SELECT COUNT(*) AS enriched_reviews
            FROM api_review_enriched
        """)

        total_reviews = int(
            reviews[0]["total_reviews"]
        )

        enriched_reviews = int(
            enriched[0]["enriched_reviews"]
        )

        return {
            "status": "success",
            "source": "duckdb",
            "business_data": {
                "earliest_date": str(row["earliest_date"]),
                "latest_date": latest.isoformat(),
                "total_orders": int(row["total_orders"]),
                "age_days": age_days,
                "freshness": freshness,
                "continuous_ingestion_verified": False
            },
            "customer_intelligence": {
                "total_reviews": total_reviews,
                "enriched_review_records": enriched_reviews,
                "enrichment_coverage_pct": (
                    100 * enriched_reviews / total_reviews
                    if total_reviews else 0
                ),
                "review_date_available": False
            },
            "external_sources": {
                "current_weather": {
                    "available": True,
                    "retrieval": "on_demand",
                    "source": "Open-Meteo"
                },
                "historical_weather": {
                    "configured": True,
                    "retrieval": "on_demand",
                    "source": "Open-Meteo Archive"
                }
            },
            "data_version": get_data_version(),
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "total_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Freshness measures the latest business event date.",
                "Recent event dates do not prove continuous ingestion.",
                "Review dates are unavailable in the analytical snapshot.",
                "External source availability is not a live health check."
            ]
        }


freshness_engine = DataFreshnessEngine()