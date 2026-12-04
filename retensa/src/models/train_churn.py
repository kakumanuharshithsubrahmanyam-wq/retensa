"""Train and evaluate RETENSA churn models on the IBM Telco sample.

Run from any working directory:
    python src/models/train_churn.py

The script downloads the raw dataset when needed, fits a Logistic Regression
baseline and an XGBoost classifier, evaluates both on one stratified holdout
set, writes machine-readable metrics, and generates a SHAP summary plot.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path
from typing import Any

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    RocCurveDisplay,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.download_dataset import download_dataset  # noqa: E402

RANDOM_STATE = 42
TEST_SIZE = 0.20
DATASET_NAME = "IBM Telco Customer Churn sample"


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


def build_preprocessor(features: pd.DataFrame) -> ColumnTransformer:
    """Create leakage-safe imputing and encoding transformations."""
    numeric_columns = features.select_dtypes(include=["number", "bool"]).columns.tolist()
    categorical_columns = [
        column for column in features.columns if column not in numeric_columns
    ]

    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_columns),
            ("categorical", categorical_pipeline, categorical_columns),
        ],
        remainder="drop",
    )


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


def main() -> dict[str, Any]:
    project_root = Path(__file__).resolve().parents[2]
    raw_path = project_root / "data" / "raw" / "Telco-Customer-Churn.csv"
    output_dir = project_root / "reports" / "retensa_churn"
    model_dir = project_root / "models" / "trained"
    output_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    if not raw_path.exists():
        download_dataset(raw_path)

    X, y = load_and_prepare_data(raw_path)
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    preprocessor = build_preprocessor(X_train)
    X_train_transformed = preprocessor.fit_transform(X_train)
    X_test_transformed = preprocessor.transform(X_test)

    logistic = LogisticRegression(
        max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE
    )
    logistic.fit(X_train_transformed, y_train)
    logistic_probabilities = logistic.predict_proba(X_test_transformed)[:, 1]

    xgb = XGBClassifier(
        n_estimators=400,
        max_depth=3,
        learning_rate=0.03,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_lambda=1.0,
        min_child_weight=2,
        scale_pos_weight=float((y_train == 0).sum() / (y_train == 1).sum()),
        objective="binary:logistic",
        eval_metric="logloss",
        random_state=RANDOM_STATE,
        n_jobs=-1,
        tree_method="hist",
    )
    xgb.fit(X_train_transformed, y_train)
    xgb_probabilities = xgb.predict_proba(X_test_transformed)[:, 1]

    results: dict[str, Any] = {
        "experiment": {
            "dataset": DATASET_NAME,
            "dataset_rows": int(len(X)),
            "original_feature_count": int(X.shape[1]),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "churn_rate": float(y.mean()),
            "random_state": RANDOM_STATE,
            "test_size": TEST_SIZE,
            "decision_threshold": 0.5,
            "note": (
                "Cross-sectional educational sample with a stratified random "
                "holdout; not a temporal forecast or causal intervention study."
            ),
        },
        "models": {
            "logistic_regression_baseline": calculate_metrics(
                y_test, logistic_probabilities
            ),
            "xgboost": calculate_metrics(y_test, xgb_probabilities),
        },
    }

    with (output_dir / "metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)

    report = classification_report(
        y_test,
        (xgb_probabilities >= 0.5).astype(int),
        target_names=["No churn", "Churn"],
        zero_division=0,
    )
    (output_dir / "classification_report.txt").write_text(report, encoding="utf-8")
    np.savetxt(
        output_dir / "confusion_matrix.csv",
        confusion_matrix(y_test, (xgb_probabilities >= 0.5).astype(int)),
        delimiter=",",
        fmt="%d",
    )

    figure, axis = plt.subplots(figsize=(7, 6))
    RocCurveDisplay.from_predictions(
        y_test, logistic_probabilities, name="Logistic Regression", ax=axis
    )
    RocCurveDisplay.from_predictions(y_test, xgb_probabilities, name="XGBoost", ax=axis)
    axis.set_title("RETENSA — Holdout ROC curves")
    figure.tight_layout()
    figure.savefig(output_dir / "roc_curves.png", dpi=160)
    plt.close(figure)

    feature_names = preprocessor.get_feature_names_out()
    explain_rows = min(200, X_test_transformed.shape[0])
    explain_data = X_test_transformed[:explain_rows]
    if hasattr(explain_data, "toarray"):
        explain_data = explain_data.toarray()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        explainer = shap.TreeExplainer(xgb)
        shap_values = explainer.shap_values(explain_data)
    shap.summary_plot(
        shap_values,
        explain_data,
        feature_names=feature_names,
        show=False,
        max_display=20,
    )
    plt.title("RETENSA — XGBoost SHAP summary")
    plt.tight_layout()
    plt.savefig(output_dir / "shap_summary.png", dpi=160, bbox_inches="tight")
    plt.close()

    joblib.dump(
        {"preprocessor": preprocessor, "model": xgb},
        model_dir / "retensa_xgboost_pipeline.joblib",
    )
    print(json.dumps(results, indent=2))
    print(f"Artifacts written to: {output_dir}")
    return results


if __name__ == "__main__":
    main()
