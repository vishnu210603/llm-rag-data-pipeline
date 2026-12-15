import time

from datetime import datetime, timezone

from backend.v2.pipelines.incremental_ingestion import (
    ingestion_engine
)


class IncomingBusinessAnalytics:

    def execute(
        self,
        source="demo_feed",
        city=None,
        data_kind="demo"
    ):

        start = time.perf_counter()

        if data_kind not in {"demo", "authorized"}:
            raise ValueError("Invalid data kind")

        if not isinstance(source, str):
            raise ValueError("Invalid source")

        source = source.strip()

        if not source or len(source) > 100:
            raise ValueError("Invalid source")

        filters = [
            "source = ?",
            "data_kind = ?"
        ]

        params = [source, data_kind]

        if city is not None:

            if not isinstance(city, str):
                raise ValueError("Invalid city")

            city = city.strip()

            if not city or len(city) > 100:
                raise ValueError("Invalid city")

            aliases = {
                "bengaluru": "Bangalore",
                "bombay": "Mumbai",
                "calcutta": "Kolkata",
                "madras": "Chennai"
            }

            city = aliases.get(city.lower(), city)

            filters.append("LOWER(city) = LOWER(?)")

            params.append(city)

        where = " AND ".join(filters)

        conn = ingestion_engine.connect()

        try:

            ingestion_engine.initialize(conn)

            metrics_sql = f"""
                SELECT
                    COUNT(*) AS total_orders,

                    COUNT(*) FILTER (
                        WHERE order_status = 'delivered'
                    ) AS delivered_orders,

                    COUNT(*) FILTER (
                        WHERE order_status = 'cancelled'
                    ) AS cancelled_orders,

                    COUNT(*) FILTER (
                        WHERE order_status = 'pending'
                    ) AS pending_orders,

                    COALESCE(
                        SUM(sales_amount) FILTER (
                            WHERE order_status = 'delivered'
                        ), 0
                    ) AS revenue,

                    AVG(sales_amount) FILTER (
                        WHERE order_status = 'delivered'
                    ) AS aov,

                    100.0 * COUNT(*) FILTER (
                        WHERE order_status = 'cancelled'
                    ) / NULLIF(COUNT(*), 0)
                    AS cancellation_rate_pct,

                    AVG(delivery_time_min) FILTER (
                        WHERE order_status = 'delivered'
                    ) AS avg_delivery_minutes,

                    MIN(order_date) AS earliest_date,

                    MAX(order_date) AS latest_date,

                    MAX(ingested_at) AS last_ingestion

                FROM incoming_orders

                WHERE {where}
            """

            cursor = conn.execute(
                metrics_sql,
                params
            )

            columns = [
                item[0] for item in cursor.description
            ]

            metrics = dict(
                zip(columns, cursor.fetchone())
            )

            if metrics["total_orders"] == 0:

                return {
                    "status": "no_evidence",
                    "source": source,
                    "data_kind": data_kind,
                    "city": city,
                    "reason": "No matching incoming records"
                }

            city_sql = f"""
                SELECT
                    city,
                    COUNT(*) AS total_orders,

                    COUNT(*) FILTER (
                        WHERE order_status = 'delivered'
                    ) AS delivered_orders,

                    COUNT(*) FILTER (
                        WHERE order_status = 'cancelled'
                    ) AS cancelled_orders,

                    COALESCE(
                        SUM(sales_amount) FILTER (
                            WHERE order_status = 'delivered'
                        ), 0
                    ) AS revenue,

                    100.0 * COUNT(*) FILTER (
                        WHERE order_status = 'cancelled'
                    ) / NULLIF(COUNT(*), 0)
                    AS cancellation_rate_pct

                FROM incoming_orders

                WHERE {where}

                GROUP BY city

                ORDER BY revenue DESC, city

                LIMIT 100
            """

            cursor = conn.execute(
                city_sql,
                params
            )

            columns = [
                item[0] for item in cursor.description
            ]

            city_breakdown = [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

            daily_sql = f"""
                SELECT
                    order_date,
                    COUNT(*) AS total_orders,

                    COALESCE(
                        SUM(sales_amount) FILTER (
                            WHERE order_status = 'delivered'
                        ), 0
                    ) AS revenue,

                    100.0 * COUNT(*) FILTER (
                        WHERE order_status = 'cancelled'
                    ) / NULLIF(COUNT(*), 0)
                    AS cancellation_rate_pct

                FROM incoming_orders

                WHERE {where}

                GROUP BY order_date

                ORDER BY order_date DESC

                LIMIT 90
            """

            cursor = conn.execute(
                daily_sql,
                params
            )

            columns = [
                item[0] for item in cursor.description
            ]

            daily_trend = [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

            daily_trend.reverse()

            return {
                "status": "success",
                "source": source,
                "data_kind": data_kind,
                "warehouse": "incoming_business.duckdb",
                "city": city or "All cities",
                "is_demo": data_kind == "demo",
                "continuous_ingestion_verified": False,
                "metrics": metrics,
                "city_breakdown": city_breakdown,
                "daily_trend": daily_trend,
                "checked_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "total_seconds": round(
                    time.perf_counter() - start, 4
                ),
                "limitations": [
                    "Incoming records are separate from historical records.",
                    "Demo records are synthetic.",
                    "Recently imported data is not necessarily live.",
                    "No cross-source deduplication has been performed.",
                    "Cancellation rate includes pending orders in the denominator.",
                    "City breakdown is limited to 100 cities.",
                    "Daily trend contains at most 90 observed dates."
                ]
            }

        finally:

            conn.close()


incoming_analytics = IncomingBusinessAnalytics()