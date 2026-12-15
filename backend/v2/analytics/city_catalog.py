from functools import lru_cache

from backend.v2.connectors.registry import registry
from backend.v2.cache.version import get_data_version


class CityCatalog:

    def __init__(self):
        self.connector = registry.get("duckdb")

    @lru_cache(maxsize=2)
    def _load_cities(self, data_version: str):

        rows = self.connector.execute(
            """
            SELECT DISTINCT city
            FROM api_fct_orders
            WHERE city IS NOT NULL
              AND TRIM(city) <> ''
            ORDER BY city
            """
        )

        return tuple(
            sorted(
                {str(row["city"]) for row in rows},
                key=str.casefold
            )
        )

    def execute(self):

        cities = self._load_cities(
            get_data_version()
        )

        return {
            "status": "success",
            "source": "duckdb",
            "total_cities": len(cities),
            "cities": list(cities),
        }


city_catalog = CityCatalog()