# RETENSA

## Customer churn modeling experiment

RETENSA is being developed as a customer-retention analytics platform. The first reproducible ML milestone is a churn-classification experiment comparing a Logistic Regression baseline with XGBoost, with SHAP-based model explanations.

### Implemented experiment

- Downloads the public IBM Telco Customer Churn sample dataset on demand and validates its expected CSV schema.
- Cleans blank `TotalCharges` values, removes the customer identifier, and validates the binary churn target.
- Uses a stratified 80/20 train/test split with a fixed random seed.
- Fits preprocessing on the training split only: median imputation and scaling for numeric columns, most-frequent imputation and one-hot encoding for categorical columns.
- Compares class-weighted Logistic Regression with XGBoost.
- Reports ROC-AUC, F1, precision, recall and accuracy on the same held-out test split.
- Generates ROC curves, a confusion matrix, a classification report, a SHAP summary plot and a serialized XGBoost pipeline.

### Dataset

The experiment uses IBM's public [Telco Customer Churn sample](https://github.com/IBM/telco-customer-churn-on-icp4d), commonly distributed with 7,043 customer records. The raw CSV is downloaded into `data/raw/` and is intentionally excluded from Git.

**Limitations:** This is an educational sample dataset, not live customer data. Its cross-sectional labels do not support temporal backtesting or causal claims about retention actions. A random holdout score should not be described as production performance.

### Run locally

From this directory:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/models/train_churn.py
pytest -q
```

Or open `notebooks/retensa_churn_model.ipynb` and run all cells.

### Outputs

Generated artifacts are written locally and are not committed by default:

- `reports/retensa_churn/metrics.json`
- `reports/retensa_churn/classification_report.txt`
- `reports/retensa_churn/confusion_matrix.csv`
- `reports/retensa_churn/roc_curves.png`
- `reports/retensa_churn/shap_summary.png`
- `models/trained/retensa_xgboost_pipeline.joblib`

Only update the resume with metrics from a successful run and preserve the corresponding dataset, split and configuration details for reproducibility.

## Technology

Python, pandas, scikit-learn, XGBoost, SHAP, matplotlib and Jupyter.
