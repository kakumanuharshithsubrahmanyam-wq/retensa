"""Data preparation and evaluation helpers for RETENSA churn experiments."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def load_and_prepare_data(csv_path: Path) -> tuple[pd.DataFrame, pd.Series]:
    """Load the CSV, clean TotalCharges, and separate the binary target."""
    frame = pd.read_csv(csv_path)
    if "Churn" not in frame.columns:
        raise ValueError("Expected a 'Churn' target column in the dataset.")

    frame.columns = [column.strip() for column in frame.columns]
    frame = frame.drop_duplicates()
    if "customerID" in frame.columns:
        if frame["customerID"].duplicated().any():
            raise ValueError("Duplicate customerID values found in the dataset.")
        frame = frame.drop(columns=["customerID"])

    if "TotalCharges" in frame.columns:
        frame["TotalCharges"] = pd.to_numeric(
            frame["TotalCharges"].astype(str).str.strip().replace("", np.nan),
            errors="coerce",
        )

    target = frame.pop("Churn").astype(str).str.strip().map({"No": 0, "Yes": 1})
    if target.isna().any():
        raise ValueError("Churn contains values other than 'Yes' and 'No'.")
    if target.nunique() != 2:
        raise ValueError("Churn target must contain both classes.")

    return frame, target.astype("int64")


def calculate_metrics(
    y_true: pd.Series, probabilities: np.ndarray, threshold: float = 0.5
) -> dict[str, float]:
    """Calculate commonly used binary classification metrics."""
    predictions = (probabilities >= threshold).astype(int)
    return {
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "accuracy": float(accuracy_score(y_true, predictions)),
    }


