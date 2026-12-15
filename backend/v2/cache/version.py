import hashlib
import json

from backend.v2.config import (
    DUCKDB_PATH,
    DATA_DIR
)


def get_data_version():

    paths = [
        DUCKDB_PATH,
        DATA_DIR / "review_index" / "manifest.json",
        DATA_DIR / "review_index" / "review_index.npz"
    ]

    metadata = []

    for path in paths:

        if path.exists():

            stat = path.stat()

            metadata.append({
                "file": str(path),
                "size": stat.st_size,
                "modified": stat.st_mtime_ns
            })

        else:

            metadata.append({
                "file": str(path),
                "exists": False
            })

    serialized = json.dumps(
        metadata,
        sort_keys=True
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()