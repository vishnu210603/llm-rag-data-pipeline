from backend.v2.config import DEFAULT_DATABASE
from backend.v2.connectors.snowflake import SnowflakeConnector
from backend.v2.connectors.duckdb import DuckDBConnector
class ConnectorRegistry:
    def __init__(self):
        self._connectors = {}
    def register(self, connector):
        self._connectors[connector.name] = connector
    def get(self, name=None):
        name = name or DEFAULT_DATABASE
        if name not in self._connectors:
            raise ValueError(f"Unknown data source: {name}")
        return self._connectors[name]
    def list_sources(self):
        return [
            {
                "name": connector.name,
                "dialect": connector.dialect
            }
            for connector in self._connectors.values()
        ]
registry = ConnectorRegistry()
registry.register(SnowflakeConnector())
registry.register(DuckDBConnector())
