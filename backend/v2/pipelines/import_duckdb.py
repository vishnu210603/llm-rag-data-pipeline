import json
import time
import shutil
import duckdb
import pyarrow.parquet as pq
from backend.v2.config import DATA_DIR, DUCKDB_PATH
PARQUET_DIR = DATA_DIR / "parquet"
MANIFEST_PATH = PARQUET_DIR / "manifest.json"
EXPECTED_TABLES = {
    "AI.API_REVIEW_ENRICHED",
    "MARTS.API_DIM_CUSTOMER",
    "MARTS.MART_DELIVERY_SLA",
    "MARTS.DIM_RESTAURANTS",
    "MARTS.MART_RESTAURANT_PERFORMACE",
    "STAGING.API_REVIEWS",
    "MARTS.MART_DAILY_CITY_REVENUE",
    "MARTS.API_FCT_ORDERS",
}
def main():
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(
            "Export manifest not found."
        )
    manifest = json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8")
    )
    if set(manifest) != EXPECTED_TABLES:
        raise RuntimeError(
            "Export manifest is incomplete."
        )
    if shutil.disk_usage(DATA_DIR).free < 2 * 1024**3:
        raise RuntimeError("Insufficient disk space.")
    start = time.perf_counter()
    print("PARQUET TO DUCKDB MIGRATION")
    print(f"Database: {DUCKDB_PATH}")
    connection = duckdb.connect(
        str(DUCKDB_PATH),
        config={
            "memory_limit": "1GB",
            "threads": "2"
        }
    )
    total_rows = 0
    try:
        connection.execute("BEGIN TRANSACTION")
        for source, details in manifest.items():
            table_name = source.split(".")[-1].lower()
            parquet_path = (
                PARQUET_DIR / f"{table_name}.parquet"
            )
            expected_rows = details["rows"]
            if details["status"] != "completed":
                raise RuntimeError(
                    f"Incomplete export: {source}"
                )
            parquet_rows = pq.ParquetFile(
                parquet_path
            ).metadata.num_rows
            if parquet_rows != expected_rows:
                raise RuntimeError(
                    f"Invalid Parquet row count: {source}"
                )
            print("\n" + "=" * 55)
            print(f"IMPORTING: {table_name}")
            print(f"Expected rows: {expected_rows:,}")
            table_start = time.perf_counter()
            connection.execute(
                f"""
                CREATE OR REPLACE TABLE "{table_name}" AS
                SELECT *
                FROM read_parquet(?)
                """,
                [str(parquet_path)]
            )
            actual_rows = connection.execute(
                f'SELECT COUNT(*) FROM "{table_name}"'
            ).fetchone()[0]
            if actual_rows != expected_rows:
                raise RuntimeError(
                    f"Row count mismatch: {table_name}"
                )
            total_rows += actual_rows
            print(f"Imported rows: {actual_rows:,}")
            print(
                f"Time: "
                f"{time.perf_counter() - table_start:.2f}s"
            )
            print("VALIDATION PASSED")
        connection.execute(
            "DROP TABLE IF EXISTS connection_test"
        )
        connection.execute("COMMIT")
        connection.execute("CHECKPOINT")
    except Exception:
        try:
            connection.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        connection.close()
    print("\n" + "=" * 55)
    print("MIGRATION SUMMARY")
    print("=" * 55)
    print(f"Tables imported: {len(manifest)}")
    print(f"Total rows: {total_rows:,}")
    print(
        f"Database size: "
        f"{DUCKDB_PATH.stat().st_size / 1024**2:.2f} MB"
    )
    print(
        f"Total time: "
        f"{time.perf_counter() - start:.2f}s"
    )
    print("MIGRATION COMPLETED SUCCESSFULLY")
if __name__ == "__main__":
    main()
