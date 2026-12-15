import time

from datetime import datetime, timezone

from backend.v2.analytics.freshness import (
    freshness_engine
)

from backend.v2.pipelines.incremental_ingestion import (
    ingestion_engine
)


class DataSourceCatalog:

    def execute(self):

        start = time.perf_counter()

        historical = freshness_engine.execute()

        incoming = ingestion_engine.get_status()

        sources = []

        if historical.get("status") == "success":

            business = historical["business_data"]

            sources.append({
                "source_id": "historical_warehouse",
                "type": "historical",
                "warehouse": "analytics.duckdb",
                "total_orders": business["total_orders"],
                "earliest_date": business["earliest_date"],
                "latest_date": business["latest_date"],
                "freshness": business["freshness"],
                "query_tool": "execute_sql",
                "continuous_ingestion_verified": False
            })

        for item in incoming.get("sources", []):

            sources.append({
                "source_id": item["source"],
                "type": item["data_kind"],
                "warehouse": "incoming_business.duckdb",
                "total_orders": item["total_orders"],
                "earliest_date": item["earliest_date"],
                "latest_date": item["latest_date"],
                "last_ingestion": item["last_ingestion"],
                "query_tool": "analyze_incoming_business",
                "continuous_ingestion_verified": False
            })

        return {
            "status": (
                "success"
                if historical.get("status") == "success"
                and incoming.get("status") == "success"
                else "partial"
            ),
            "source_count": len(sources),
            "sources": sources,
            "external_sources": [
                {
                    "source_id": "open_meteo_forecast",
                    "type": "live_external",
                    "query_tool": "get_weather",
                    "retrieval": "on_demand"
                },
                {
                    "source_id": "open_meteo_archive",
                    "type": "historical_external",
                    "query_tool": "get_historical_weather",
                    "retrieval": "on_demand"
                }
            ],
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "total_seconds": round(
                time.perf_counter() - start, 4
            ),
            "limitations": [
                "Sources are not automatically merged.",
                "Demo data must not be presented as actual transactions.",
                "No continuous business feed is currently verified.",
                "External API availability is not checked by this catalog."
            ]
        }


data_source_catalog = DataSourceCatalog()