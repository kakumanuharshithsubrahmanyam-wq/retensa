"""Download the public IBM Telco Customer Churn sample dataset.

The raw dataset is intentionally kept out of Git and downloaded on demand.
"""
from __future__ import annotations

import csv
import io
import urllib.request
from pathlib import Path

DATA_URL = (
    "https://raw.githubusercontent.com/IBM/"
    "telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
)
EXPECTED_COLUMNS = {"customerID", "Churn", "tenure", "TotalCharges"}


def download_dataset(destination: Path, *, force: bool = False) -> Path:
    """Download the IBM sample CSV and validate its expected schema."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not force:
        with destination.open("r", encoding="utf-8-sig", newline="") as handle:
            columns = set(next(csv.reader(handle), []))
        if EXPECTED_COLUMNS.issubset(columns):
            return destination
        raise ValueError(
            f"Existing dataset at {destination} does not match the expected "
            "IBM Telco CSV schema. Delete it or pass force=True."
        )

    request = urllib.request.Request(
        DATA_URL, headers={"User-Agent": "RETENSA-portfolio-experiment/1.0"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = response.read()

    try:
        header = set(next(csv.reader(io.StringIO(payload.decode("utf-8-sig"))), []))
    except UnicodeDecodeError as exc:
        raise ValueError("Dataset response was not valid UTF-8 CSV.") from exc
    if not EXPECTED_COLUMNS.issubset(header):
        raise ValueError(
            "Downloaded file did not contain the expected IBM Telco CSV columns. "
            "The upstream URL may have changed."
        )

    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_bytes(payload)
    temporary.replace(destination)
    return destination


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    path = download_dataset(project_root / "data" / "raw" / "Telco-Customer-Churn.csv")
    print(f"Dataset ready: {path}")
