import os
import hashlib
import urllib.request
import zipfile
import shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "analytica-data-v2.zip"
URL = os.environ["DATA_BUNDLE_URL"]
EXPECTED_HASH = os.environ["DATA_BUNDLE_SHA256"].strip().lower()
EXPECTED_FILES = {
    "data_v2/analytics.duckdb",
    "data_v2/review_index/manifest.json",
    "data_v2/review_index/review_index.npz"
}
print("Downloading analytical database...", flush=True)
try:
    urllib.request.urlretrieve(URL, ARCHIVE)
    digest = hashlib.sha256()
    with ARCHIVE.open("rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024), b""
        ):
            digest.update(chunk)
    if digest.hexdigest() != EXPECTED_HASH:
        raise RuntimeError("Database checksum mismatch")
    print("Database checksum verified.", flush=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        members = {}
        for item in archive.infolist():
            normalized = item.filename.replace("\\", "/")
            if item.is_dir() or normalized.endswith("/"):
                continue
            print(
                f"Archive entry: {normalized}",
                flush=True
            )
            if normalized not in EXPECTED_FILES:
                raise RuntimeError(
                    f"Unexpected archive entry: {normalized}"
                )
            if normalized in members:
                raise RuntimeError(
                    f"Duplicate archive entry: {normalized}"
                )
            members[normalized] = item
        missing = EXPECTED_FILES - set(members)
        if missing:
            raise RuntimeError(
                f"Missing archive files: {missing}"
            )
        for name, item in members.items():
            destination = ROOT / name
            destination.parent.mkdir(
                parents=True,
                exist_ok=True
            )
            with archive.open(item) as source:
                with destination.open("wb") as target:
                    shutil.copyfileobj(source, target)
            print(
                f"Extracted: {name}",
                flush=True
            )
    print(
        "Analytical database provisioned successfully.",
        flush=True
    )
finally:
    ARCHIVE.unlink(missing_ok=True)
