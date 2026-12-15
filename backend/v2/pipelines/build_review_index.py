import json
import time
import hashlib
import os
from datetime import datetime, timezone
import numpy as np
from fastembed import TextEmbedding
from backend.v2.config import DATA_DIR
from backend.v2.connectors.registry import registry
INDEX_DIR = DATA_DIR / "review_index"
INDEX_FILE = INDEX_DIR / "review_index.npz"
MANIFEST_FILE = INDEX_DIR / "manifest.json"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
def get_corpus():
    db = registry.get("duckdb")
    rows = db.execute("""
        SELECT
            LOWER(TRIM(comment)) AS text,
            COUNT(*) AS frequency
        FROM api_reviews
        WHERE comment IS NOT NULL
          AND TRIM(comment) != ''
        GROUP BY text
        ORDER BY text
    """)
    inventory = db.execute("""
        SELECT COUNT(*) AS total
        FROM api_reviews
        WHERE comment IS NOT NULL
          AND TRIM(comment) != ''
    """)
    expected = int(inventory[0]["total"])
    texts = [row["text"] for row in rows]
    frequencies = [
        int(row["frequency"])
        for row in rows
    ]
    if not texts:
        raise RuntimeError("Review corpus is empty")
    if sum(frequencies) != expected:
        raise RuntimeError(
            "Incomplete corpus retrieval"
        )
    return texts, frequencies
def corpus_hash(texts, frequencies):
    payload = json.dumps(
        list(zip(texts, frequencies)),
        ensure_ascii=False,
        separators=(",", ":")
    )
    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()
def main():
    INDEX_DIR.mkdir(
        parents=True,
        exist_ok=True
    )
    start = time.perf_counter()
    texts, frequencies = get_corpus()
    fingerprint = corpus_hash(
        texts,
        frequencies
    )
    print("REVIEW EMBEDDING PIPELINE")
    print(f"Original reviews: {sum(frequencies):,}")
    print(f"Unique texts: {len(texts):,}")
    print(f"Model: {MODEL_NAME}")
    if INDEX_FILE.exists() and MANIFEST_FILE.exists():
        try:
            manifest = json.loads(
                MANIFEST_FILE.read_text(
                    encoding="utf-8"
                )
            )
            if (
                manifest["corpus_hash"] == fingerprint
                and manifest["model"] == MODEL_NAME
            ):
                with np.load(
                    INDEX_FILE,
                    allow_pickle=False
                ) as index:
                    valid = (
                        index["embeddings"].shape
                        == (len(texts), 384)
                        and index["texts"].tolist() == texts
                        and index["frequencies"].tolist()
                            == frequencies
                        and np.isfinite(
                            index["embeddings"]
                        ).all()
                        and np.allclose(
                            np.linalg.norm(
                                index["embeddings"],
                                axis=1
                            ),
                            1.0,
                            atol=1e-4
                        )
                    )
                if valid:
                    print("INDEX ALREADY BUILT")
                    print("No new embeddings required")
                    return
        except Exception:
            print("Existing index invalid. Rebuilding.")
    print("\nLoading local embedding model...")
    model_start = time.perf_counter()
    model = TextEmbedding(
        model_name=MODEL_NAME,
        threads=2
    )
    model_seconds = (
        time.perf_counter() - model_start
    )
    print(f"Model loaded in {model_seconds:.2f}s")
    print("\nGenerating embeddings...")
    embed_start = time.perf_counter()
    embeddings = np.asarray(
        list(model.embed(
            texts,
            batch_size=32
        )),
        dtype=np.float32
    )
    embed_seconds = (
        time.perf_counter() - embed_start
    )
    if embeddings.shape != (len(texts), 384):
        raise RuntimeError(
            "Unexpected embedding dimensions"
        )
    if not np.isfinite(embeddings).all():
        raise RuntimeError(
            "Invalid embedding values"
        )
    norms = np.linalg.norm(
        embeddings,
        axis=1,
        keepdims=True
    )
    if np.any(norms <= 1e-12):
        raise RuntimeError("Zero-length embedding")
    embeddings = embeddings / norms
    temp_index = INDEX_DIR / "review_index.tmp.npz"
    np.savez_compressed(
        temp_index,
        embeddings=embeddings,
        texts=np.asarray(texts, dtype=str),
        frequencies=np.asarray(
            frequencies,
            dtype=np.int64
        )
    )
    os.replace(temp_index, INDEX_FILE)
    manifest = {
        "model": MODEL_NAME,
        "corpus_hash": fingerprint,
        "normalization": "lower_trim_v1",
        "total_reviews": sum(frequencies),
        "unique_texts": len(texts),
        "dimensions": embeddings.shape[1],
        "dtype": str(embeddings.dtype),
        "normalized": True,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "embedding_seconds": round(
            embed_seconds, 3
        ),
        "index_size_mb": round(
            INDEX_FILE.stat().st_size / 1024**2,
            4
        )
    }
    temp_manifest = INDEX_DIR / "manifest.tmp.json"
    temp_manifest.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )
    os.replace(
        temp_manifest,
        MANIFEST_FILE
    )
    print("\n" + "=" * 60)
    print("INDEX BUILD SUMMARY")
    print("=" * 60)
    print(json.dumps(manifest, indent=2))
    print(
        f"Embeddings per second: "
        f"{len(texts)/max(embed_seconds, 1e-9):.2f}"
    )
    print(
        f"Total execution time: "
        f"{time.perf_counter() - start:.2f}s"
    )
    print("INDEX BUILD SUCCESSFUL")
if __name__ == "__main__":
    main()
