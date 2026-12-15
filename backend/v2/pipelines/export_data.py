import json
import time
import shutil

from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import snowflake.connector

from backend.config import get_snowflake_config
from backend.v2.config import DATA_DIR


EXPORT_DIR = DATA_DIR / "parquet"
MANIFEST_PATH = EXPORT_DIR / "manifest.json"

BATCH_SIZE = 50_000
MIN_FREE_BYTES = 2 * 1024**3

TABLES = {
    "AI.API_REVIEW_ENRICHED": 25,
    "MARTS.API_DIM_CUSTOMER": 20,
    "MARTS.MART_DELIVERY_SLA": 12816,
    "MARTS.DIM_RESTAURANTS": 148541,
    "MARTS.MART_RESTAURANT_PERFORMACE": 148541,
    "STAGING.API_REVIEWS": 300000,
    "MARTS.MART_DAILY_CITY_REVENUE": 427221,
    "MARTS.API_FCT_ORDERS": 10000000,
}


def check_disk_space():

    free = shutil.disk_usage(EXPORT_DIR).free

    if free < MIN_FREE_BYTES:
        raise RuntimeError(
            "Disk space below 2 GB. Export stopped."
        )


def load_manifest():

    if MANIFEST_PATH.exists():
        return json.loads(
            MANIFEST_PATH.read_text(encoding="utf-8")
        )

    return {}


def save_manifest(manifest):

    temp = MANIFEST_PATH.with_suffix(".tmp")

    temp.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    temp.replace(MANIFEST_PATH)


def get_connection():

    config = get_snowflake_config()

    config["session_parameters"] = {
        **config.get("session_parameters", {}),
        "STATEMENT_TIMEOUT_IN_SECONDS": 1800
    }

    config["client_prefetch_threads"] = 1
    config["arrow_number_to_decimal"] = True

    return snowflake.connector.connect(**config)


def export_table(connection, table, manifest):

    table_name = table.split(".")[-1].lower()

    output = EXPORT_DIR / f"{table_name}.parquet"
    temporary = EXPORT_DIR / f"{table_name}.parquet.part"

    full_name = f"ZOMATO.{table}"

    check_disk_space()

    cursor = connection.cursor()

    writer = None
    rows_written = 0
    start = time.perf_counter()

    try:

        cursor.execute(
            f"SELECT COUNT(*) FROM {full_name}"
        )

        expected_rows = cursor.fetchone()[0]

        previous = manifest.get(table, {})

        if (
            output.exists()
            and previous.get("status") == "completed"
            and previous.get("rows") == expected_rows
            and pq.ParquetFile(output).metadata.num_rows
                == expected_rows
        ):
            print(f"SKIPPED: {table} - already exported")
            return

        temporary.unlink(missing_ok=True)

        print("\n" + "=" * 60)
        print(f"EXPORTING: {full_name}")
        print(f"Expected rows: {expected_rows:,}")
        print("=" * 60)

        cursor.execute(
            f"SELECT * FROM {full_name}"
        )

        for arrow_table in cursor.fetch_arrow_batches():

            if arrow_table is None:
                continue

            arrow_table = arrow_table.rename_columns(
                [
                    name.lower()
                    for name in arrow_table.column_names
                ]
            )

            if writer is None:

                writer = pq.ParquetWriter(
                    temporary,
                    arrow_table.schema,
                    compression="zstd"
                )

            for batch in arrow_table.to_batches(
                max_chunksize=BATCH_SIZE
            ):

                check_disk_space()

                batch_table = pa.Table.from_batches(
                    [batch]
                )

                if batch_table.schema != writer.schema:
                    batch_table = batch_table.cast(
                        writer.schema
                    )

                writer.write_table(batch_table)

                rows_written += batch.num_rows

                percentage = (
                    rows_written / expected_rows * 100
                    if expected_rows else 100
                )

                print(
                    f"\rRows: {rows_written:,} / "
                    f"{expected_rows:,} "
                    f"({percentage:.2f}%)",
                    end="",
                    flush=True
                )

        if writer is None:
            raise RuntimeError(
                "No Arrow batches returned."
            )

        writer.close()
        writer = None

        actual_rows = pq.ParquetFile(
            temporary
        ).metadata.num_rows

        if actual_rows != expected_rows:
            raise RuntimeError(
                f"Row count mismatch: "
                f"{actual_rows} != {expected_rows}"
            )

        temporary.replace(output)

        size_mb = output.stat().st_size / 1024**2

        elapsed = time.perf_counter() - start

        manifest[table] = {
            "status": "completed",
            "file": output.name,
            "rows": actual_rows,
            "size_mb": round(size_mb, 2),
            "elapsed_seconds": round(elapsed, 2),
            "exported_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        save_manifest(manifest)

        print(
            f"\nCOMPLETED: {table_name}"
            f"\nRows: {actual_rows:,}"
            f"\nSize: {size_mb:.2f} MB"
            f"\nTime: {elapsed:.2f} seconds"
        )

    except BaseException:

        if writer is not None:
            writer.close()
            writer = None

        temporary.unlink(missing_ok=True)

        raise

    finally:

        cursor.close()


def main():

    EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    manifest = load_manifest()

    start = time.perf_counter()

    print("SNOWFLAKE TO PARQUET EXPORT")
    print(f"Destination: {EXPORT_DIR}")

    check_disk_space()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        try:
            cursor.execute(
                "USE SECONDARY ROLES NONE"
            )
        finally:
            cursor.close()

        for table in TABLES:

            export_table(
                connection,
                table,
                manifest
            )

    finally:

        connection.close()

    total_rows = sum(
        item["rows"]
        for item in manifest.values()
        if item["status"] == "completed"
    )

    total_mb = sum(
        item["size_mb"]
        for item in manifest.values()
        if item["status"] == "completed"
    )

    print("\n" + "=" * 60)
    print("EXPORT SUMMARY")
    print("=" * 60)

    print(f"Datasets: {len(manifest)}")
    print(f"Total rows: {total_rows:,}")
    print(f"Total size: {total_mb:.2f} MB")
    print(
        f"Total time: "
        f"{time.perf_counter() - start:.2f}s"
    )


if __name__ == "__main__":
    main()
