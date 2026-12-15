import time
from datetime import date

from backend.v2.analytics.anomaly import anomaly_engine


class ProactiveIntelligenceEngine:

    METRICS = [
        "revenue",
        "orders",
        "cancellation_rate",
        "delivery_time",
        "aov"
    ]

    ACTIONS = {
        "revenue": {
            "title": "Unusual revenue decline",
            "investigation": "revenue",
            "recommendations": [
                "Compare order volume and average order value.",
                "Identify contributing cities and cuisine segments.",
                "Check promotion, pricing and availability changes."
            ]
        },

        "orders": {
            "title": "Unusual decline in order volume",
            "investigation": "revenue",
            "recommendations": [
                "Compare delivered and cancelled order volumes.",
                "Examine city and cuisine-level demand changes.",
                "Check acquisition and conversion data if available."
            ]
        },

        "cancellation_rate": {
            "title": "Unusual cancellation spike",
            "investigation": "cancellation",
            "recommendations": [
                "Examine cancellation contributions by cuisine.",
                "Compare cancellation rates with order volumes.",
                "Obtain cancellation reason and fulfilment data."
            ]
        },

        "delivery_time": {
            "title": "Unusual increase in delivery time",
            "investigation": "delivery",
            "recommendations": [
                "Compare delivery performance across segments.",
                "Examine delivery SLA and order volume.",
                "Investigate preparation and dispatch delays."
            ]
        },

        "aov": {
            "title": "Unusual decline in average order value",
            "investigation": "revenue",
            "recommendations": [
                "Examine changes in cuisine and order mix.",
                "Compare discount and sales amount trends.",
                "Investigate pricing and basket-size changes."
            ]
        }
    }

    def calculate_priority(self, anomaly, reference_date):

        event_date = date.fromisoformat(
            anomaly["date"]
        )

        age_days = max(
            0,
            (reference_date - event_date).days
        )

        severity = min(
            abs(anomaly["anomaly_score"]) / 8,
            1.0
        )

        deviation = min(
            abs(anomaly.get("deviation_pct") or 0) / 50,
            1.0
        )

        recency = max(
            0,
            1 - age_days / 180
        )

        priority = 100 * (
            0.50 * severity
            + 0.30 * deviation
            + 0.20 * recency
        )

        return round(priority, 2), age_days

    def execute(
        self,
        city=None,
        days=180,
        max_alerts=10
    ):

        start = time.perf_counter()

        if type(max_alerts) is not int:
            raise ValueError("Invalid max_alerts")

        if not 1 <= max_alerts <= 20:
            raise ValueError("max_alerts must be 1 to 20")

        alerts = []
        scans = []
        failures = []

        for metric in self.METRICS:

            try:

                result = anomaly_engine.execute(
                    metric=metric,
                    city=city,
                    days=days,
                    window=28
                )

            except Exception as exc:

                failures.append({
                    "metric": metric,
                    "error": type(exc).__name__
                })

                continue

            if result.get("status") != "success":

                failures.append({
                    "metric": metric,
                    "error": result.get(
                        "reason",
                        "Scan unsuccessful"
                    )
                })

                continue

            scans.append({
                "metric": metric,
                "observations": result["observations"],
                "date_range": result["date_range"],
                "anomaly_count": result["anomaly_count"],
                "adverse_anomaly_count": (
                    result["adverse_anomaly_count"]
                ),
                "execution_seconds": result["total_seconds"]
            })

            reference_date = date.fromisoformat(
                result["date_range"]["end"]
            )

            for anomaly in result["anomalies"]:

                if anomaly["business_risk"] != "adverse":
                    continue

                priority, age_days = (
                    self.calculate_priority(
                        anomaly,
                        reference_date
                    )
                )

                severity = (
                    "high"
                    if priority >= 75
                    else "medium"
                    if priority >= 50
                    else "low"
                )

                config = self.ACTIONS[metric]

                alerts.append({
                    "metric": metric,
                    "unit": result["unit"],
                    "city": city or "All cities",
                    "title": config["title"],
                    "date": anomaly["date"],
                    "observed_value": anomaly["observed_value"],
                    "baseline_value": anomaly["baseline_value"],
                    "absolute_deviation": (
                        anomaly["absolute_deviation"]
                    ),
                    "relative_deviation_pct": (
                        anomaly["deviation_pct"]
                    ),
                    "anomaly_score": anomaly["anomaly_score"],
                    "order_count": anomaly["order_count"],
                    "priority_score": priority,
                    "priority": severity,
                    "age_at_snapshot_days": age_days,
                    "recommended_investigation": (
                        config["investigation"]
                    ),
                    "recommended_actions": (
                        config["recommendations"]
                    ),
                    "causal_status": "unverified"
                })

        alerts.sort(
            key=lambda item: (
                item["priority_score"],
                item["date"]
            ),
            reverse=True
        )

        selected = alerts[:max_alerts]

        for index, alert in enumerate(selected, 1):
            alert["alert_id"] = f"A{index}"

        status = (
            "success"
            if not failures
            else "partial"
            if scans
            else "error"
        )

        return {
            "status": status,
            "scope": city or "All cities",
            "metrics_requested": len(self.METRICS),
            "metrics_scanned": len(scans),
            "scan_results": scans,
            "failures": failures,
            "candidate_alerts": len(alerts),
            "returned_alerts": len(selected),
            "alerts": selected,
            "total_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Scans historical data, not live business activity.",
                "Priority scores are heuristic, not financial impact estimates.",
                "Alert recency is relative to the dataset end date.",
                "Anomalies do not establish root causes.",
                "Recommendations are suggested investigations.",
                "Candidate alerts use each metric's returned anomaly subset.",
                "No operational action is executed automatically."
            ]
        }


proactive_engine = ProactiveIntelligenceEngine()