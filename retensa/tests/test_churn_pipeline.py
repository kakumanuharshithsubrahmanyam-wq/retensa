"""Unit tests for RETENSA's churn data preparation and evaluation helpers."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.models.train_churn import calculate_metrics, load_and_prepare_data


def test_load_and_prepare_data_cleans_total_charges(tmp_path):
    csv_path = tmp_path / "telco.csv"
    pd.DataFrame(
        {
            "customerID": ["A", "B", "C", "D"],
            "tenure": [0, 5, 12, 24],
            "TotalCharges": ["", "50.5", "120", "240"],
            "Contract": ["Month-to-month", "One year", "Two year", "Month-to-month"],
            "Churn": ["Yes", "No", "No", "Yes"],
        }
    ).to_csv(csv_path, index=False)

    features, target = load_and_prepare_data(csv_path)

    assert "customerID" not in features.columns
    assert features["TotalCharges"].isna().sum() == 1
    assert target.tolist() == [1, 0, 0, 1]


def test_load_and_prepare_data_rejects_unknown_target(tmp_path):
    csv_path = tmp_path / "invalid.csv"
    pd.DataFrame({"feature": [1, 2], "Churn": ["Yes", "Maybe"]}).to_csv(
        csv_path, index=False
    )

    with pytest.raises(ValueError, match="other than"):
        load_and_prepare_data(csv_path)


def test_calculate_metrics_returns_expected_keys_and_ranges():
    y_true = pd.Series([0, 0, 1, 1])
    probabilities = np.array([0.1, 0.4, 0.8, 0.9])

    metrics = calculate_metrics(y_true, probabilities)

    assert set(metrics) == {"roc_auc", "f1", "precision", "recall", "accuracy"}
    assert all(0.0 <= value <= 1.0 for value in metrics.values())
    assert metrics["roc_auc"] == pytest.approx(1.0)
    assert metrics["f1"] == pytest.approx(1.0)
