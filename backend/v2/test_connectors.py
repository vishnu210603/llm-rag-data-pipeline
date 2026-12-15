import json
import time
from backend.v2.connectors.registry import registry
def main():
    print("\nREGISTERED DATA SOURCES")
    print(json.dumps(
        registry.list_sources(),
        indent=2
    ))
    for source in registry.list_sources():
        name = source["name"]
        connector = registry.get(name)
        print("\n" + "=" * 50)
        print(f"TESTING: {name.upper()}")
        print("=" * 50)
        try:
            start = time.perf_counter()
            health = connector.health_check()
            elapsed = time.perf_counter() - start
            print(json.dumps(health, indent=2, default=str))
            print(f"Connection latency: {elapsed:.2f}s")
            start = time.perf_counter()
            schema = connector.discover_schema()
            elapsed = time.perf_counter() - start
            print(f"Discovered columns: {len(schema)}")
            print(f"Schema discovery time: {elapsed:.2f}s")
            tables = sorted({
                (
                    row["table_schema"],
                    row["table_name"]
                )
                for row in schema
            })
            print("\nAVAILABLE TABLES")
            for table_schema, table_name in tables:
                print(f" - {table_schema}.{table_name}")
            print("\nTEST PASSED")
        except Exception as exc:
            print(f"TEST FAILED: {type(exc).__name__}")
            print("Check local connection configuration.")
if __name__ == "__main__":
    main()
