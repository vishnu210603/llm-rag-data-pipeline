import json
from backend.v2.semantic.catalog import catalog
from backend.v2.connectors.weather import WeatherConnector
from backend.v2.tools.business_weather import BusinessWeatherTool
class ToolRegistry:
    def __init__(self):
        self._tools = {}
    def register(
        self,
        name,
        description,
        parameters,
        handler
    ):
        if name in self._tools:
            raise ValueError(
                f"Tool already registered: {name}"
            )
        self._tools[name] = {
            "description": description,
            "parameters": parameters,
            "handler": handler
        }
    def list_tools(self):
        return [
            {
                "name": name,
                "description": tool["description"],
                "parameters": tool["parameters"]
            }
            for name, tool in self._tools.items()
        ]
    def get_llm_tools(self):
        return [
            {
                "type": "function",
                "function": tool
            }
            for tool in self.list_tools()
        ]

    # PHASE_14_CACHED_EXECUTION
   
    def execute(self, name, arguments=None):

        arguments = arguments or {}

        if not isinstance(arguments, dict):
            raise ValueError(
                "Arguments must be an object"
            )

        if name not in self._tools:
            raise ValueError(
                "Unknown intelligence tool"
            )

        if name == "analyze_incoming_business":

            if arguments.get("data_kind") != "demo":

                raise ValueError(
                    "Only demonstration feeds are available"
                )

        from backend.v2.cache.executor import (
            cached_executor
        )

        return cached_executor.execute(
            tool_name=name,
            arguments=arguments,
            handler=lambda: self._execute_uncached(
                name,
                arguments
            )
        )

    def _execute_uncached(self, name, arguments=None):
        if name not in self._tools:
            raise ValueError(f"Unknown tool: {name}")
        arguments = arguments or {}
        if not isinstance(arguments, dict):
            raise ValueError("Arguments must be an object")
        tool = self._tools[name]
        schema = tool["parameters"]
        properties = schema.get("properties", {})
        unknown = set(arguments) - set(properties)
        if unknown:
            raise ValueError("Unknown tool arguments")
        for required in schema.get("required", []):
            if required not in arguments:
                raise ValueError(
                    f"Missing argument: {required}"
                )
        for key, value in arguments.items():
            rules = properties[key]
            if rules.get("type") == "integer":
                if type(value) is not int:
                    raise ValueError(
                        f"{key} must be an integer"
                    )
                if not (
                    rules.get("minimum", value)
                    <= value
                    <= rules.get("maximum", value)
                ):
                    raise ValueError(
                        f"{key} outside allowed range"
                    )
            elif rules.get("type") == "string":
                if not isinstance(value, str):
                    raise ValueError(
                        f"{key} must be a string"
                    )
                if not value.strip():
                    raise ValueError(
                        f"{key} cannot be empty"
                    )
                if len(value) > rules.get(
                    "maxLength", 200
                ):
                    raise ValueError(
                        f"{key} is too long"
                    )
        return tool["handler"](**arguments)
tool_registry = ToolRegistry()
tool_registry.register(
    name="discover_schema",
    description=(
        "Discover historical database tables, columns, "
        "business metrics and declared relationships."
    ),
    parameters={
        "type": "object",
        "properties": {},
        "additionalProperties": False
    },
    handler=catalog.discover
)
tool_registry.register(
    name="get_weather",
    description=(
        "Retrieve current weather and a three-day "
        "forecast for an Indian city."
    ),
    parameters={
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "maxLength": 100,
                "description": "Indian city name"
            }
        },
        "required": ["city"],
        "additionalProperties": False
    },
    handler=WeatherConnector().get_weather
)
tool_registry.register(
    name="business_weather",
    description=(
        "Combine historical metrics for top revenue "
        "cities with live rain forecasts and "
        "heuristic operational alerts."
    ),
    parameters={
        "type": "object",
        "properties": {
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10,
                "description": "Number of top cities"
            }
        },
        "additionalProperties": False
    },
    handler=BusinessWeatherTool().execute
)
if __name__ == "__main__":
    print("REGISTERED INTELLIGENCE TOOLS")
    print(
        json.dumps(
            tool_registry.get_llm_tools(),
            indent=2
        )
    )
    print("\nTESTING SCHEMA TOOL")
    result = tool_registry.execute(
        "discover_schema"
    )
    print(f"Tables: {result['table_count']}")
    print(f"Columns: {result['column_count']}")
    print("\nTESTING ARGUMENT VALIDATION")
    try:
        tool_registry.execute(
            "business_weather",
            {"limit": 100}
        )
    except ValueError as error:
        print(f"PASS: {error}")
    else:
        raise RuntimeError(
            "Argument validation failed"
        )
from backend.v2.intelligence.sql_engine import sql_engine
tool_registry.register(
    name="execute_sql",
    description=(
        "Answer quantitative business questions using "
        "dynamic SQL against the historical DuckDB warehouse."
    ),
    parameters={
        "type": "object",
        "properties": {
            "question": {
                "type": "string",
                "maxLength": 2000,
                "description": "Business analytics question"
            }
        },
        "required": ["question"],
        "additionalProperties": False
    },
    handler=sql_engine.execute
)
from backend.v2.retrieval.review_search import review_search
tool_registry.register(
    name="search_reviews",
    description=(
        "Retrieve relevant historical customer review "
        "evidence using semantic search, city filters "
        "and rating-based sentiment filters."
    ),
    parameters={
        "type": "object",
        "properties": {
            "question": {
                "type": "string",
                "maxLength": 2000
            },
            "city": {
                "type": "string",
                "maxLength": 100
            },
            "sentiment": {
                "type": "string",
                "enum": [
                    "auto", "all", "positive",
                    "negative", "neutral"
                ]
            },
            "top_k": {
                "type": "integer",
                "minimum": 1,
                "maximum": 15
            }
        },
        "required": ["question"],
        "additionalProperties": False
    },
    handler=review_search.execute
)

# PHASE_15_INVESTIGATION_TOOL
def _run_business_investigation(
    investigation_type,
    city=None
):
    from backend.v2.intelligence.investigation import (
        investigation_engine
    )
    return investigation_engine.execute(
        investigation_type=investigation_type,
        city=city
    )
tool_registry.register(
    name="investigate_business",
    description=(
        "Conduct a multi-dimensional historical business "
        "investigation for cancellations, revenue or delivery "
        "performance. Retrieves baseline metrics, segment "
        "contributions, historical trends and customer feedback. "
        "Use for diagnostic and root-cause investigation questions, "
        "not simple metric lookups. Findings establish associations "
        "and hypotheses, not proven causes."
    ),
    parameters={
        "type": "object",
        "properties": {
            "investigation_type": {
                "type": "string",
                "enum": [
                    "cancellation",
                    "revenue",
                    "delivery"
                ]
            },
            "city": {
                "type": "string",
                "maxLength": 100,
                "description": (
                    "Optional city to restrict the investigation"
                )
            }
        },
        "required": ["investigation_type"],
        "additionalProperties": False
    },
    handler=_run_business_investigation
)

# PHASE_17_PREDICTIVE_TOOLS
def _detect_anomalies(
    metric,
    city=None,
    days=180,
    window=28
):
    from backend.v2.analytics.anomaly import anomaly_engine
    result = anomaly_engine.execute(
        metric=metric,
        city=city,
        days=days,
        window=window
    )
    # Avoid sending the entire time series to the LLM.
    result.pop("series", None)
    return result
def _forecast_metric(
    metric,
    city=None,
    horizon=14,
    days=180
):
    from backend.v2.analytics.forecast import forecast_engine
    result = forecast_engine.execute(
        metric=metric,
        city=city,
        horizon=horizon,
        days=days
    )
    result.pop("historical_series", None)
    return result
_PREDICTIVE_METRICS = [
    "revenue",
    "orders",
    "cancellation_rate",
    "delivery_time",
    "aov"
]
tool_registry.register(
    name="detect_anomalies",
    description=(
        "Detect unusual historical business performance "
        "using rolling robust statistical baselines. "
        "Use for anomaly detection, unusual spikes, "
        "unexpected declines and abnormal business behaviour. "
        "Does not establish causes."
    ),
    parameters={
        "type": "object",
        "properties": {
            "metric": {
                "type": "string",
                "enum": _PREDICTIVE_METRICS
            },
            "city": {
                "type": "string",
                "maxLength": 100
            },
            "days": {
                "type": "integer",
                "minimum": 30,
                "maximum": 365
            },
            "window": {
                "type": "integer",
                "minimum": 14,
                "maximum": 90
            }
        },
        "required": ["metric"],
        "additionalProperties": False
    },
    handler=_detect_anomalies
)
tool_registry.register(
    name="forecast_metric",
    description=(
        "Forecast historical business metrics using "
        "statistical model selection and rolling backtests. "
        "Use for forecasting, projections and future "
        "metric estimates. Forecast dates begin after "
        "the latest available historical observation, "
        "not necessarily today's date."
    ),
    parameters={
        "type": "object",
        "properties": {
            "metric": {
                "type": "string",
                "enum": _PREDICTIVE_METRICS
            },
            "city": {
                "type": "string",
                "maxLength": 100
            },
            "horizon": {
                "type": "integer",
                "minimum": 1,
                "maximum": 30
            },
            "days": {
                "type": "integer",
                "minimum": 60,
                "maximum": 365
            }
        },
        "required": ["metric"],
        "additionalProperties": False
    },
    handler=_forecast_metric
)

# PHASE_18_PROACTIVE_TOOLS
def _scan_business_health(
    city=None,
    days=180,
    max_alerts=10
):
    from backend.v2.analytics.proactive import proactive_engine
    return proactive_engine.execute(
        city=city,
        days=days,
        max_alerts=max_alerts
    )
def _investigate_alert(
    metric,
    event_date,
    city=None
):
    from backend.v2.analytics.alert_investigation import (
        alert_investigation_engine
    )
    return alert_investigation_engine.execute(
        metric=metric,
        event_date=event_date,
        city=city
    )
tool_registry.register(
    name="scan_business_health",
    description=(
        "Automatically scan revenue, orders, cancellation rate, "
        "delivery time and AOV for adverse historical anomalies. "
        "Returns prioritized alerts and suggested investigations. "
        "Use when asked about business health, major risks, "
        "proactive insights or areas requiring attention."
    ),
    parameters={
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "maxLength": 100
            },
            "days": {
                "type": "integer",
                "minimum": 30,
                "maximum": 365
            },
            "max_alerts": {
                "type": "integer",
                "minimum": 1,
                "maximum": 20
            }
        },
        "required": [],
        "additionalProperties": False
    },
    handler=_scan_business_health
)
tool_registry.register(
    name="investigate_alert",
    description=(
        "Investigate a specific historical anomaly date. "
        "Compare event-day metrics against previous matching "
        "weekdays and examine cuisine-level performance. "
        "Use after discovering an anomaly or business alert. "
        "Does not establish causal explanations."
    ),
    parameters={
        "type": "object",
        "properties": {
            "metric": {
                "type": "string",
                "enum": _PREDICTIVE_METRICS
            },
            "event_date": {
                "type": "string",
                "maxLength": 10,
                "description": "Historical date in YYYY-MM-DD format"
            },
            "city": {
                "type": "string",
                "maxLength": 100
            }
        },
        "required": ["metric", "event_date"],
        "additionalProperties": False
    },
    handler=_investigate_alert
)

# PHASE_19_EXTERNAL_INTELLIGENCE
def _get_historical_weather(
    city,
    event_date,
    comparison_days=7
):
    from backend.v2.connectors.historical_weather import (
        historical_weather
    )
    return historical_weather.execute(
        city=city,
        event_date=event_date,
        comparison_days=comparison_days
    )
def _get_data_freshness():
    from backend.v2.analytics.freshness import (
        freshness_engine
    )
    return freshness_engine.execute()
tool_registry.register(
    name="get_historical_weather",
    description=(
        "Retrieve historical weather for an Indian city "
        "on a specific past date and compare it with "
        "preceding days. Use for historical business "
        "anomaly investigations. Does not establish causation."
    ),
    parameters={
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "maxLength": 100
            },
            "event_date": {
                "type": "string",
                "maxLength": 10,
                "description": "Date in YYYY-MM-DD format"
            },
            "comparison_days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 30
            }
        },
        "required": ["city", "event_date"],
        "additionalProperties": False
    },
    handler=_get_historical_weather
)
tool_registry.register(
    name="get_data_freshness",
    description=(
        "Check historical business data coverage, "
        "latest available order date, dataset age, "
        "review enrichment coverage and ingestion status. "
        "Use when asked about data freshness, availability "
        "or whether business metrics are current."
    ),
    parameters={
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False
    },
    handler=_get_data_freshness
)

# PHASE_19_SOURCE_AWARE_TOOLS
def _list_data_sources():
    from backend.v2.analytics.data_sources import (
        data_source_catalog
    )
    return data_source_catalog.execute()
def _analyze_incoming_business(
    source,
    data_kind,
    city=None
):
    from backend.v2.analytics.incoming_business import (
        incoming_analytics
    )
    return incoming_analytics.execute(
        source=source,
        city=city,
        data_kind=data_kind
    )
tool_registry.register(
    name="list_data_sources",
    description=(
        "List available historical, incoming and external "
        "data sources with provenance, record counts "
        "and freshness information."
    ),
    parameters={
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False
    },
    handler=_list_data_sources
)
tool_registry.register(
    name="analyze_incoming_business",
    description=(
        "Analyze an explicitly selected incoming business "
        "feed. Returns revenue, orders, cancellations, "
        "AOV, city breakdown and daily trends. "
        "Never confuse demonstration data with real orders."
    ),
    parameters={
        "type": "object",
        "properties": {
            "source": {
                "type": "string",
                "maxLength": 100
            },
            "data_kind": {
                "type": "string",
                "enum": ["demo"]
            },
            "city": {
                "type": "string",
                "maxLength": 100
            }
        },
        "required": ["source", "data_kind"],
        "additionalProperties": False
    },
    handler=_analyze_incoming_business
)
