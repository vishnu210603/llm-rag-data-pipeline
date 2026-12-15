import os
import hashlib
import urllib.request
import zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "analytica-data-v2.zip"
URL = os.environ["DATA_BUNDLE_URL"]
EXPECTED_HASH = os.environ["DATA_BUNDLE_SHA256"].lower()
print("Downloading analytical database...")
try:
    urllib.request.urlretrieve(URL, ARCHIVE)
    digest = hashlib.sha256()
    with ARCHIVE.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != EXPECTED_HASH:
        raise RuntimeError("Database checksum mismatch")
    print("Database checksum verified.")
    expected_files = {
        "data_v2/analytics.duckdb",
        "data_v2/review_index/manifest.json",
        "data_v2/review_index/review_index.npz"
    }
    with zipfile.ZipFile(ARCHIVE) as archive:
        actual_files = {
            item.filename
            for item in archive.infolist()
            if not item.is_dir()
        }
        if actual_files != expected_files:
            raise RuntimeError("Unexpected database archive contents")
        archive.extractall(ROOT)
    print("Analytical database provisioned successfully.")
finally:
    ARCHIVE.unlink(missing_ok=True)
