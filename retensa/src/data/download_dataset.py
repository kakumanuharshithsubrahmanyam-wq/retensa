"""Download the public IBM Telco Customer Churn sample dataset.

The raw dataset is intentionally kept out of Git. It is downloaded on demand
into data/raw/ and used only for this reproducible portfolio experiment.
"""
from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

DATA_URL = (
    "https://raw.githubusercontent.com/IBM/"
    "telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
)
DATA_SHA256 = "16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91"


def download_dataset(destination: Path, *, force: bool = False) -> Path:
    """Download the IBM sample CSV and verify its SHA-256 digest."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not force:
        digest = hashlib.sha256(destination.read_bytes()).hexdigest()
        if digest == DATA_SHA256:
            return destination
        raise ValueError(
            f"Existing dataset checksum mismatch at {destination}. "
            "Delete it or call download_dataset(..., force=True)."
        )

    request = urllib.request.Request(
        DATA_URL, headers={"User-Agent": "RETENSA-portfolio-experiment/1.0"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = response.read()

    digest = hashlib.sha256(payload).hexdigest()
    if digest != DATA_SHA256:
        raise ValueError(
            "Downloaded dataset checksum did not match the documented IBM "
            f"sample digest (expected {DATA_SHA256}, received {digest})."
        )

    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_bytes(payload)
    temporary.replace(destination)
    return destination


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    path = download_dataset(project_root / "data" / "raw" / "Telco-Customer-Churn.csv")
    print(f"Dataset ready: {path}")
