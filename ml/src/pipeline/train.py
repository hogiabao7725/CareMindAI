"""Automated model training, benchmark comparison, and hyperparameter tuning pipeline."""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import os
import time
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from ml.src.pipeline.preprocessing import load_and_preprocess

# Project directory paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "Student_Depression_Dataset.csv"
OUTPUT_MODELS_DIR = BASE_DIR / "models" / "py"


def run_benchmark(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    X_train_scaled: np.ndarray,
    X_test_scaled: np.ndarray,
    Y_train: pd.Series,
    Y_test: pd.Series,
) -> Dict[str, Dict[str, Any]]:
    """Train and evaluate 6 baseline machine learning models."""
    models = {
        "Logistic Regression": (LogisticRegression(max_iter=1000, random_state=42), True),
        "Decision Tree": (DecisionTreeClassifier(random_state=42), False),
        "k-Nearest Neighbors": (KNeighborsClassifier(n_neighbors=5), True),
        "Random Forest": (RandomForestClassifier(n_estimators=100, random_state=42), False),
        "Multi-Layer Perceptron": (
            MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=500, random_state=42),
            True,
        ),
        "Support Vector Machine": (SVC(probability=True, random_state=42), True),
    }

    results = {}
    print("\n--- Benchmarking 6 Machine Learning Models ---")

    for name, (model, requires_scaling) in models.items():
        X_tr = X_train_scaled if requires_scaling else X_train
        X_te = X_test_scaled if requires_scaling else X_test

        start_time = time.time()
        model.fit(X_tr, Y_train)
        duration = time.time() - start_time

        y_pred = model.predict(X_te)
        acc = accuracy_score(Y_test, y_pred)
        prec = precision_score(Y_test, y_pred, average="weighted")
        rec = recall_score(Y_test, y_pred, average="weighted")
        f1 = f1_score(Y_test, y_pred, average="weighted")

        results[name] = {
            "model": model,
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1_score": f1,
            "train_time": duration,
        }
        print(f"  [{name:<22}] -> Acc: {acc:.4f} | Prec: {prec:.4f} | Rec: {rec:.4f} | F1: {f1:.4f} | Time: {duration:.2f}s")

    return results


def tune_logistic_regression(
    X_train_scaled: np.ndarray,
    Y_train: pd.Series,
) -> LogisticRegression:
    """Optimize Logistic Regression regularization and solver via 5-fold cross-validation."""
    param_grid = {
        "C": [0.001, 0.01, 0.1, 1.0, 10.0, 100.0],
        "solver": ["liblinear", "lbfgs"],
        "max_iter": [1000],
    }

    print("\n--- Hyperparameter Tuning with GridSearchCV ---")
    grid_search = GridSearchCV(
        estimator=LogisticRegression(random_state=42),
        param_grid=param_grid,
        cv=5,
        scoring="accuracy",
        n_jobs=-1,
    )

    start_tune = time.time()
    grid_search.fit(X_train_scaled, Y_train)
    tune_duration = time.time() - start_tune

    print(f"  Best Parameters: {grid_search.best_params_}")
    print(f"  Best 5-Fold Cross-Validation Accuracy: {grid_search.best_score_:.4f}")
    print(f"  Grid search completed in {tune_duration:.2f}s")

    return grid_search.best_estimator_


def evaluate_final_model(
    model: LogisticRegression,
    X_test_scaled: np.ndarray,
    Y_test: pd.Series,
    feature_names: list,
) -> None:
    """Evaluate final model performance, confusion matrix, and feature importances."""
    y_pred = model.predict(X_test_scaled)
    y_prob = model.predict_proba(X_test_scaled)[:, 1]

    acc = accuracy_score(Y_test, y_pred)
    prec = precision_score(Y_test, y_pred, average="weighted")
    rec = recall_score(Y_test, y_pred, average="weighted")
    f1 = f1_score(Y_test, y_pred, average="weighted")
    roc_auc = roc_auc_score(Y_test, y_prob)
    cm = confusion_matrix(Y_test, y_pred)

    print("\n--- Final Model Test Evaluation ---")
    print(f"  Accuracy:  {acc:.4f} ({acc*100:.2f}%)")
    print(f"  Precision: {prec:.4f}")
    print(f"  Recall:    {rec:.4f}")
    print(f"  F1-Score:  {f1:.4f}")
    print(f"  ROC-AUC:   {roc_auc:.4f}")
    print(f"  Confusion Matrix:\n{cm}")

    # Inspect top risk drivers and protective factors
    weights = model.coef_[0]
    weight_df = pd.DataFrame({"Feature": feature_names, "Weight": weights}).sort_values(
        by="Weight", ascending=False
    )

    print("\n--- Feature Impact Weights ---")
    print("  Top Risk Drivers (Positive Weights):")
    for _, row in weight_df.head(3).iterrows():
        print(f"    - {row['Feature']:<40} : +{row['Weight']:.4f}")

    print("  Top Protective Factors (Negative Weights):")
    for _, row in weight_df.tail(3).iterrows():
        print(f"    - {row['Feature']:<40} : {row['Weight']:.4f}")


def save_artifacts(
    model: LogisticRegression,
    scaler: Any,
    label_encoders: Dict[str, Any],
    feature_names: list,
    output_dir: Path,
) -> None:
    """Serialize model artifacts to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)

    model_path = output_dir / "best_model.pkl"
    scaler_path = output_dir / "scaler.pkl"
    encoders_path = output_dir / "encoders.pkl"
    features_path = output_dir / "feature_names.pkl"

    joblib.dump(model, model_path)
    joblib.dump(scaler, scaler_path)
    joblib.dump(label_encoders, encoders_path)
    joblib.dump(feature_names, features_path)

    print(f"\n[SUCCESS] Artifacts exported to: {output_dir}")
    print(f"  - Model:     {model_path} ({os.path.getsize(model_path)/1024:.2f} KB)")
    print(f"  - Scaler:    {scaler_path} ({os.path.getsize(scaler_path)/1024:.2f} KB)")
    print(f"  - Encoders:  {encoders_path} ({os.path.getsize(encoders_path)/1024:.2f} KB)")
    print(f"  - Features:  {features_path} ({os.path.getsize(features_path)/1024:.2f} KB)")


def train_pipeline(skip_benchmark: bool = False) -> None:
    """Execute full data loading, benchmarking, tuning, and artifact serialization."""
    print("=" * 70)
    print(" CareMindAI - Machine Learning Pipeline Training")
    print("=" * 70)

    print(f"Loading raw dataset from: {RAW_DATA_PATH}")
    (
        X_train_scaled,
        X_test_scaled,
        Y_train,
        Y_test,
        scaler,
        label_encoders,
        feature_names,
    ) = load_and_preprocess(RAW_DATA_PATH)

    print(f"Preprocessing completed: {X_train_scaled.shape[0]:,} train samples, {X_test_scaled.shape[0]:,} test samples.")

    # 1. Benchmark comparison (optional)
    if not skip_benchmark:
        run_benchmark(
            X_train=pd.DataFrame(X_train_scaled, columns=feature_names),
            X_test=pd.DataFrame(X_test_scaled, columns=feature_names),
            X_train_scaled=X_train_scaled,
            X_test_scaled=X_test_scaled,
            Y_train=Y_train,
            Y_test=Y_test,
        )

    # 2. Hyperparameter tuning on Logistic Regression
    best_model = tune_logistic_regression(X_train_scaled, Y_train)

    # 3. Final test set evaluation
    evaluate_final_model(best_model, X_test_scaled, Y_test, feature_names)

    # 4. Save artifacts to ml/models/py/
    save_artifacts(best_model, scaler, label_encoders, feature_names, OUTPUT_MODELS_DIR)

    # 5. Verify live inference simulation
    print("\n--- Verifying Live Inference via Predictor ---")
    from ml.src.pipeline.predictor import DepressionPredictor

    predictor = DepressionPredictor(model_dir=OUTPUT_MODELS_DIR)

    profile_healthy = {
        "Gender": 1,
        "Age": 20,
        "City": "Kolkata",
        "Academic Pressure": 2,
        "CGPA": 8.5,
        "Study Satisfaction": 4,
        "Sleep Duration": "7-8 hours",
        "Dietary Habits": "Healthy",
        "Degree": "B.Tech",
        "Have you ever had suicidal thoughts ?": "No",
        "Work/Study Hours": 6,
        "Financial Stress": 1,
        "Family History of Mental Illness": "No",
    }
    result_healthy = predictor.predict(profile_healthy)
    print(f"  [Healthy Student] -> Result: {result_healthy['verdict']} | Risk: {result_healthy['risk_percentage']}")

    profile_at_risk = {
        "Gender": 0,
        "Age": 22,
        "City": "Delhi",
        "Academic Pressure": 5,
        "CGPA": 6.2,
        "Study Satisfaction": 1,
        "Sleep Duration": "Less than 5 hours",
        "Dietary Habits": "Unhealthy",
        "Degree": "B.Tech",
        "Have you ever had suicidal thoughts ?": "Yes",
        "Work/Study Hours": 11,
        "Financial Stress": 5,
        "Family History of Mental Illness": "Yes",
    }
    result_at_risk = predictor.predict(profile_at_risk)
    print(f"  [At-Risk Student] -> Result: {result_at_risk['verdict']} | Risk: {result_at_risk['risk_percentage']}")

    print("\n[DONE] Full pipeline execution completed successfully!")


if __name__ == "__main__":
    train_pipeline(skip_benchmark=False)
