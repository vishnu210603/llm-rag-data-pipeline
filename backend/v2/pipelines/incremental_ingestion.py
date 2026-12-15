import csv
import json
import hashlib
import argparse
import time
import uuid

from pathlib import Path
from datetime import date, datetime, timezone
from decimal import Decimal

import duckdb

from backend.v2.config import DATA_DIR


class IncrementalIngestionEngine:

    REQUIRED_COLUMNS = [
        "order_id",
        "order_date",
        "restaurant_id",
        "city",
        "cuisine",
        "order_status",
        "sales_amount",
        "delivery_time_min"
    ]

    VALID_STATUSES = {
        "delivered",
        "cancelled",
        "pending"
    }

    MAX_ROWS = 100000
    MAX_FILE_BYTES = 25 * 1024 * 1024

    def __init__(self, db_path=None):

        self.db_path = Path(
            db_path or DATA_DIR / "incoming_business.duckdb"
        )

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    def connect(self):

        return duckdb.connect(
            str(self.db_path),
            config={
                "memory_limit": "512MB",
                "threads": 2,
                "enable_external_access": False
            }
        )

    def initialize(self, conn):

        conn.execute("""
            CREATE TABLE IF NOT EXISTS incoming_orders (
                source VARCHAR NOT NULL,
                order_id VARCHAR NOT NULL,
                order_date DATE NOT NULL,
                restaurant_id INTEGER NOT NULL,
                city VARCHAR NOT NULL,
                cuisine VARCHAR NOT NULL,
                order_status VARCHAR NOT NULL,
                sales_amount DECIMAL(18,2) NOT NULL,
                delivery_time_min INTEGER,
                data_kind VARCHAR NOT NULL,
                record_hash VARCHAR NOT NULL,
                ingested_at TIMESTAMPTZ NOT NULL,
                PRIMARY KEY (source, order_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ingestion_audit (
                batch_id VARCHAR PRIMARY KEY,
                source VARCHAR NOT NULL,
                filename VARCHAR NOT NULL,
                file_hash VARCHAR NOT NULL,
                data_kind VARCHAR NOT NULL,
                received_rows BIGINT,
                inserted_rows BIGINT,
                duplicate_rows BIGINT,
                status VARCHAR,
                ingested_at TIMESTAMPTZ
            )
        """)

    def validate_row(self, row):

        def required_text(key, max_length):

            value = str(row.get(key) or "").strip()

            if not value or len(value) > max_length:
                raise ValueError(f"Invalid {key}")

            return value

        order_id = required_text("order_id", 128)

        order_date = date.fromisoformat(
            required_text("order_date", 10)
        )

        if order_date > date.today():
            raise ValueError("Future order date")

        restaurant_id = int(row["restaurant_id"])

        if not 1 <= restaurant_id <= 2147483647:
            raise ValueError("Invalid restaurant_id")

        city = required_text("city", 100)
        cuisine = required_text("cuisine", 200)

        status = required_text(
            "order_status", 30
        ).lower()

        if status not in self.VALID_STATUSES:
            raise ValueError("Unsupported order status")

        amount = Decimal(
            required_text("sales_amount", 30)
        )

        if (
            not amount.is_finite()
            or amount < 0
            or amount > Decimal("10000000")
            or amount != amount.quantize(Decimal("0.01"))
        ):
            raise ValueError("Invalid sales amount")

        amount = amount.quantize(Decimal("0.01"))

        raw_delivery = str(
            row.get("delivery_time_min") or ""
        ).strip()

        delivery = (
            int(raw_delivery)
            if raw_delivery else None
        )

        if delivery is not None:
            if not 0 <= delivery <= 1440:
                raise ValueError("Invalid delivery time")

        if status == "delivered" and delivery is None:
            raise ValueError(
                "Delivered orders require delivery time"
            )

        return {
            "order_id": order_id,
            "order_date": order_date.isoformat(),
            "restaurant_id": restaurant_id,
            "city": city,
            "cuisine": cuisine,
            "order_status": status,
            "sales_amount": str(amount),
            "delivery_time_min": delivery
        }

    def record_hash(self, record):

        payload = json.dumps(
            record,
            sort_keys=True,
            ensure_ascii=False
        )

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

    def ingest_csv(
        self,
        file_path,
        source,
        data_kind="demo"
    ):

        start = time.perf_counter()

        if data_kind not in {"demo", "authorized"}:
            raise ValueError("Invalid data kind")

        source = source.strip()

        if not source or len(source) > 100:
            raise ValueError("Invalid source")

        path = Path(file_path)

        if path.suffix.lower() != ".csv":
            raise ValueError("Only CSV files supported")

        if not path.is_file():
            raise FileNotFoundError(path.name)

        if path.stat().st_size > self.MAX_FILE_BYTES:
            raise ValueError("File exceeds size limit")

        raw = path.read_bytes()

        if len(raw) > self.MAX_FILE_BYTES:
            raise ValueError("File exceeds size limit")

        file_hash = hashlib.sha256(raw).hexdigest()

        import io

        stream = io.StringIO(
            raw.decode("utf-8-sig"),
            newline=""
        )

        reader = csv.DictReader(stream)

        headers = reader.fieldnames or []

        if (
            len(headers) != len(set(headers))
            or set(headers) != set(self.REQUIRED_COLUMNS)
        ):
            raise ValueError(
                "CSV columns must match required schema"
            )

        records = []
        errors = []

        for line_number, row in enumerate(reader, 2):

            if line_number > self.MAX_ROWS + 1:
                raise ValueError("Maximum row limit exceeded")

            try:

                if None in row:
                    raise ValueError("Unexpected CSV fields")

                record = self.validate_row(row)

                records.append(record)

            except Exception as exc:

                errors.append({
                    "line": line_number,
                    "error": type(exc).__name__
                })

        if errors:

            return {
                "status": "rejected",
                "valid_rows": len(records),
                "invalid_rows": len(errors),
                "errors": errors[:20],
                "inserted_rows": 0
            }

        if not records:
            raise ValueError("CSV contains no orders")

        batch_id = str(uuid.uuid4())

        inserted = 0
        duplicates = 0

        conn = self.connect()

        try:

            self.initialize(conn)

            conn.execute("BEGIN TRANSACTION")

            now = datetime.now(timezone.utc)

            for record in records:

                fingerprint = self.record_hash(record)

                existing = conn.execute("""
                    SELECT record_hash, data_kind
                    FROM incoming_orders
                    WHERE source = ?
                    AND order_id = ?
                """, [
                    source,
                    record["order_id"]
                ]).fetchone()

                if existing:

                    if (
                        existing[0] != fingerprint
                        or existing[1] != data_kind
                    ):
                        raise ValueError(
                            "Conflicting order identifier"
                        )

                    duplicates += 1
                    continue

                conn.execute("""
                    INSERT INTO incoming_orders
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?
                    )
                """, [
                    source,
                    record["order_id"],
                    record["order_date"],
                    record["restaurant_id"],
                    record["city"],
                    record["cuisine"],
                    record["order_status"],
                    record["sales_amount"],
                    record["delivery_time_min"],
                    data_kind,
                    fingerprint,
                    now
                ])

                inserted += 1

            conn.execute("""
                INSERT INTO ingestion_audit
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                batch_id,
                source,
                path.name,
                file_hash,
                data_kind,
                len(records),
                inserted,
                duplicates,
                "success",
                now
            ])

            conn.execute("COMMIT")

        except Exception:

            conn.execute("ROLLBACK")
            raise

        finally:

            conn.close()

        return {
            "status": "success",
            "batch_id": batch_id,
            "source": source,
            "data_kind": data_kind,
            "received_rows": len(records),
            "inserted_rows": inserted,
            "duplicate_rows": duplicates,
            "file_hash": file_hash,
            "historical_warehouse_modified": False,
            "total_seconds": round(
                time.perf_counter() - start, 4
            )
        }

    def get_status(self):

        conn = self.connect()

        try:

            self.initialize(conn)

            rows = conn.execute("""
                SELECT
                    source,
                    data_kind,
                    COUNT(*) AS total_orders,
                    MIN(order_date) AS earliest_date,
                    MAX(order_date) AS latest_date,
                    MAX(ingested_at) AS last_ingestion,
                    SUM(
                        CASE
                            WHEN order_status = 'delivered'
                            THEN sales_amount
                            ELSE 0
                        END
                    ) AS delivered_revenue

                FROM incoming_orders

                GROUP BY source, data_kind
                ORDER BY source, data_kind
            """).fetchall()

            columns = [
                item[0] for item in conn.description
            ]

            batches = conn.execute("""
                SELECT COUNT(*)
                FROM ingestion_audit
            """).fetchone()[0]

            return {
                "status": "success",
                "total_batches": batches,
                "sources": [
                    dict(zip(columns, row))
                    for row in rows
                ],
                "historical_warehouse_modified": False
            }

        finally:

            conn.close()


ingestion_engine = IncrementalIngestionEngine()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--file")
    parser.add_argument("--source", default="demo_feed")

    parser.add_argument(
        "--kind",
        choices=["demo", "authorized"],
        default="demo"
    )

    parser.add_argument(
        "--status",
        action="store_true"
    )

    args = parser.parse_args()

    if args.status:

        result = ingestion_engine.get_status()

    elif args.file:

        result = ingestion_engine.ingest_csv(
            args.file,
            args.source,
            args.kind
        )

    else:

        parser.error("Provide --file or --status")

    print(json.dumps(result, indent=2, default=str))