import time
from datetime import datetime, timezone

from backend.v2.tools.registry import tool_registry


class BusinessInvestigationEngine:

    INVESTIGATIONS = {
        "cancellation": {
            "metric": "cancellation rate",
            "baseline": """
                Calculate overall cancellation rate percentage,
                total orders and cancelled orders.
            """,
            "geography": """
                Find the top 10 cities by cancelled order count.
                Include total orders, cancelled orders and
                cancellation rate percentage.
            """,
            "segments": """
                Find the top 10 cuisines by cancelled order count.
                Include total orders, cancelled orders and
                cancellation rate percentage.
            """,
            "trend": """
                Calculate monthly cancellation rate percentage,
                total orders and cancelled orders for the
                latest six calendar months in the dataset.
            """,
            "review_question": """
                Find customer complaints related to order
                cancellation, delivery delays and service.
            """
        },

        "revenue": {
            "metric": "delivered revenue",
            "baseline": """
                Calculate total delivered revenue,
                delivered orders and average order value.
            """,
            "geography": """
                Find the top 10 cities by delivered revenue.
                Include delivered order count and average
                order value.
            """,
            "segments": """
                Find the top 10 cuisines by delivered revenue.
                Include delivered orders and average order value.
            """,
            "trend": """
                Calculate monthly delivered revenue,
                delivered orders and average order value
                for the latest six calendar months.
            """,
            "review_question": """
                Find customer feedback concerning pricing,
                value for money and food quality.
            """
        },

        "delivery": {
            "metric": "delivery performance",
            "baseline": """
                Calculate average and median delivery time
                for delivered orders, and delivered order count.
            """,
            "geography": """
                Find the top 10 cities with the highest average
                delivery time, considering delivered orders
                and at least 1000 delivered orders per city.
                Include delivered order count.
            """,
            "segments": """
                Calculate average delivery time and delivered
                order count by cuisine, considering cuisines
                with at least 1000 delivered orders.
                Return the 10 highest average delivery times.
            """,
            "trend": """
                Calculate monthly average delivery time
                and delivered order count for the latest
                six calendar months.
            """,
            "review_question": """
                Find customer complaints about delivery
                delays, packaging and delivery experience.
            """
        }
    }

    def run_tool(self, name, arguments):

        try:
            return tool_registry.execute(
                name,
                arguments
            )

        except Exception as error:
            return {
                "status": "error",
                "error": type(error).__name__
            }

    def execute(self, investigation_type, city=None):

        start = time.perf_counter()

        if investigation_type not in self.INVESTIGATIONS:
            raise ValueError(
                "Unsupported investigation type"
            )

        if city is not None:

            if not isinstance(city, str):
                raise ValueError("City must be a string")

            city = city.strip()

            if not city or len(city) > 100:
                raise ValueError("Invalid city")

        config = self.INVESTIGATIONS[
            investigation_type
        ]

        evidence = []

        scope = (
            f"Restrict the analysis to the city {city}."
            if city else
            "Consider all cities in the historical dataset."
        )

        steps = [
            ("baseline", config["baseline"]),
            ("geography", config["geography"]),
            ("segments", config["segments"]),
            ("trend", config["trend"])
        ]

        if city:

            steps = [
                step for step in steps
                if step[0] != "geography"
            ]

        for label, question in steps:

            question = " ".join(question.split())

            result = self.run_tool(
                "execute_sql",
                {
                    "question": (
                        question + " " + scope
                    )
                }
            )

            evidence.append({
                "source_id": f"I{len(evidence) + 1}",
                "dimension": label,
                "tool": "execute_sql",
                "result": result
            })

            if result.get("status") != "success":

                error_text = str(result)

                if any(
                    error in error_text
                    for error in [
                        "RateLimitError",
                        "GatewayUnavailable"
                    ]
                ):
                    break

        review_arguments = {
            "question": " ".join(
                config["review_question"].split()
            ),
            "sentiment": "negative",
            "top_k": 8
        }

        if city:
            review_arguments["city"] = city

        review_result = self.run_tool(
            "search_reviews",
            review_arguments
        )

        evidence.append({
            "source_id": f"I{len(evidence) + 1}",
            "dimension": "customer_feedback",
            "tool": "search_reviews",
            "result": review_result
        })

        successful = sum(
            item["result"].get("status") == "success"
            for item in evidence
        )

        expected = len(steps) + 1

        status = (
            "success"
            if successful == expected
            else "partial"
            if successful > 0
            else "error"
        )

        result = {
            "status": status,
            "investigation_type": investigation_type,
            "metric": config["metric"],
            "scope": {
                "city": city or "All cities"
            },
            "expected_steps": expected,
            "completed_steps": len(evidence),
            "successful_steps": successful,
            "evidence": evidence,
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "total_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Analysis uses a historical dataset.",
                "Associations do not establish causation.",
                "Retrieved reviews do not establish topic prevalence.",
                "Review templates are highly repetitive.",
                "SQL execution does not guarantee analytical correctness."
            ]
        }

        # PHASE_16_EVIDENCE_VERIFICATION
        from backend.v2.verification.evidence import evidence_verifier
        return evidence_verifier.verify_investigation(result)


investigation_engine = BusinessInvestigationEngine()