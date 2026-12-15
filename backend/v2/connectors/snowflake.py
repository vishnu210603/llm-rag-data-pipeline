from backend.v2.connectors.base import BaseConnector
class SnowflakeConnector(BaseConnector):
    @property
    def name(self):
        return "snowflake"
    @property
    def dialect(self):
        return "snowflake"
    def execute(self, query, params=None, max_rows=1000):
        from backend.database import execute_query
        return execute_query(
            query,
            params=params,
            max_rows=max_rows
        )
    def health_check(self):
        result = self.execute(
            "SELECT CURRENT_DATABASE() AS database, "
            "CURRENT_ROLE() AS role"
        )
        return {
            "source": self.name,
            "status": "connected",
            "details": result
        }
    def discover_schema(self):
        query = """
        SELECT
            TABLE_CATALOG,
            TABLE_SCHEMA,
            TABLE_NAME,
            COLUMN_NAME,
            DATA_TYPE,
            IS_NULLABLE,
            ORDINAL_POSITION
        FROM ZOMATO.INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA IN ('MARTS', 'STAGING', 'AI')
        AND TABLE_NAME IN (
            'API_FCT_ORDERS',
            'API_DIM_CUSTOMER',
            'DIM_RESTAURANTS',
            'MART_DAILY_CITY_REVENUE',
            'MART_RESTAURANT_PERFORMACE',
            'MART_DELIVERY_SLA',
            'API_REVIEWS',
            'API_REVIEW_ENRICHED'
        )
        ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION
        """
        return self.execute(query, max_rows=10000)
