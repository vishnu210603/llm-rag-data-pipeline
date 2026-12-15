import math
from copy import deepcopy


class EvidenceVerifier:

    @staticmethod
    def number(value):

        if isinstance(value, bool):
            return None

        try:
            result = float(value)

            return result if math.isfinite(result) else None

        except (TypeError, ValueError):
            return None

    def verify_investigation(self, investigation):

        result = deepcopy(investigation)

        findings = []
        warnings = []
        checks = []

        dimensions = {
            item["dimension"]: item
            for item in result.get("evidence", [])
            if item.get("result", {}).get("status") == "success"
        }

        baseline = dimensions.get("baseline", {})
        baseline_rows = baseline.get(
            "result", {}
        ).get("rows", [])

        baseline_row = (
            baseline_rows[0]
            if baseline_rows else {}
        )

        total_orders = self.number(
            baseline_row.get("total_orders")
        )

        total_cancelled = self.number(
            baseline_row.get("cancelled_orders")
        )

        reported_rate = self.number(
            baseline_row.get("cancellation_rate_pct")
        )

        if (
            total_orders is not None
            and total_orders > 0
            and total_cancelled is not None
        ):

            calculated_rate = (
                100 * total_cancelled / total_orders
            )

            passed = (
                reported_rate is not None
                and abs(
                    calculated_rate - reported_rate
                ) < 0.00001
                and 0 <= total_cancelled <= total_orders
            )

            checks.append({
                "check": "baseline_cancellation_rate",
                "passed": passed
            })

            if passed:
                findings.append({
                    "metric": "cancellation_rate_pct",
                    "value": calculated_rate,
                    "source": baseline["source_id"]
                })

        segments = dimensions.get("segments", {})
        segment_rows = segments.get(
            "result", {}
        ).get("rows", [])

        if (
            total_cancelled is not None
            and total_cancelled > 0
            and segment_rows
        ):

            valid_rows = []

            for row in segment_rows:

                count = self.number(
                    row.get("cancelled_orders")
                )

                if count is not None and count >= 0:
                    valid_rows.append((row, count))

            if len(valid_rows) == len(segment_rows):

                segment_total = sum(
                    count for _, count in valid_rows
                )

                passed = segment_total <= total_cancelled

                checks.append({
                    "check": "segment_contribution_bounds",
                    "passed": passed
                })

                if passed:

                    for row, count in valid_rows:

                        row["cancellation_share_pct"] = (
                            100 * count / total_cancelled
                        )

                    findings.append({
                        "metric": (
                            "returned_segment_cancellation_share_pct"
                        ),
                        "value": (
                            100 * segment_total / total_cancelled
                        ),
                        "segment_count": len(valid_rows),
                        "source": segments["source_id"]
                    })

        trend = dimensions.get("trend", {})
        trend_rows = trend.get(
            "result", {}
        ).get("rows", [])

        valid_trends = []

        for row in trend_rows:

            rate = self.number(
                row.get("cancellation_rate_pct")
            )

            orders = self.number(
                row.get("total_orders")
            )

            cancelled = self.number(
                row.get("cancelled_orders")
            )

            if (
                rate is not None
                and orders is not None
                and orders > 0
                and cancelled is not None
            ):

                passed = (
                    0 <= cancelled <= orders
                    and abs(
                        rate - 100 * cancelled / orders
                    ) < 0.00001
                )

                checks.append({
                    "check": "monthly_cancellation_rate",
                    "month": row.get("month_start"),
                    "passed": passed
                })

                if passed:
                    valid_trends.append((row, rate))

        if valid_trends:

            valid_trends.sort(
                key=lambda item: str(
                    item[0].get("month_start", "")
                )
            )

            highest = max(
                valid_trends,
                key=lambda item: item[1]
            )

            findings.append({
                "metric": "highest_observed_monthly_rate",
                "month": highest[0].get("month_start"),
                "value": highest[1],
                "source": trend["source_id"]
            })

            if len(valid_trends) >= 2:

                previous = valid_trends[-2]
                latest = valid_trends[-1]

                findings.append({
                    "metric": (
                        "latest_month_rate_change_percentage_points"
                    ),
                    "value": latest[1] - previous[1],
                    "source": trend["source_id"]
                })

        warnings.extend([
            "Retrieved review frequency is not topic prevalence.",
            "Reviews cannot establish cancellation causes.",
            "Historical trends do not establish staffing shortages.",
            "High cancellation volume is not the same as high risk.",
            "Recommendations are proposed experiments, not proven outcomes.",
            "Proposed KPI targets are not forecasts."
        ])

        result["verification"] = {
            "status": (
                "failed"
                if any(not check["passed"] for check in checks)
                else "passed"
                if checks
                else "not_evaluated"
            ),
            "checks": checks,
            "verified_calculations": findings,
            "warnings": warnings
        }

        return result


evidence_verifier = EvidenceVerifier()