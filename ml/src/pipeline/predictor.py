"""Inference service for student depression risk assessment."""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import joblib
import numpy as np
import pandas as pd

from ml.src.pipeline.preprocessing import (
    BINARY_YES_NO_MAP,
    FEATURE_COLUMNS,
    GENDER_MAP,
    NOMINAL_COLUMNS,
    SLEEP_MAP,
)


class DepressionPredictor:
    """Loads trained artifacts and provides depression risk predictions."""

    def __init__(self, model_dir: Optional[Union[Path, str]] = None) -> None:
        if model_dir is None:
            # Default to ml/models/py/
            base_dir = Path(__file__).resolve().parent.parent.parent
            model_dir = base_dir / "models" / "py"
        else:
            model_dir = Path(model_dir)

        self.model_dir = model_dir
        self.model = joblib.load(model_dir / "best_model.pkl")
        self.scaler = joblib.load(model_dir / "scaler.pkl")

        encoders_file = model_dir / "encoders.pkl"
        self.encoders = joblib.load(encoders_file) if encoders_file.exists() else {}

        features_file = model_dir / "feature_names.pkl"
        self.feature_names = (
            joblib.load(features_file) if features_file.exists() else FEATURE_COLUMNS
        )

    def _prepare_features(self, data: Union[Dict[str, Any], pd.Series]) -> pd.DataFrame:
        """Convert raw student input into the encoded, 13-feature DataFrame."""
        record = dict(data)

        # Map binary attributes if strings are provided
        if "Gender" in record and isinstance(record["Gender"], str):
            record["Gender"] = GENDER_MAP.get(record["Gender"], 0)

        suicidal_key = "Have you ever had suicidal thoughts ?"
        if suicidal_key in record and isinstance(record[suicidal_key], str):
            record[suicidal_key] = BINARY_YES_NO_MAP.get(record[suicidal_key], 0)

        family_key = "Family History of Mental Illness"
        if family_key in record and isinstance(record[family_key], str):
            record[family_key] = BINARY_YES_NO_MAP.get(record[family_key], 0)

        # Map ordinal sleep duration
        if "Sleep Duration" in record and isinstance(record["Sleep Duration"], str):
            record["Sleep Duration"] = SLEEP_MAP.get(record["Sleep Duration"], 1)

        # Encode nominal columns if string values are provided
        for col in NOMINAL_COLUMNS:
            if col in record and isinstance(record[col], str):
                if col in self.encoders:
                    le = self.encoders[col]
                    val = record[col]
                    record[col] = (
                        le.transform([val])[0]
                        if val in set(le.classes_)
                        else le.transform([le.classes_[0]])[0]
                    )

        df_single = pd.DataFrame([record])

        # Ensure exact column ordering matching the trained pipeline
        for col in self.feature_names:
            if col not in df_single.columns:
                df_single[col] = 0

        return df_single[self.feature_names]

    def predict(self, student_data: Union[Dict[str, Any], pd.Series]) -> Dict[str, Any]:
        """Assess depression risk for a single student profile."""
        input_df = self._prepare_features(student_data)
        scaled_features = self.scaler.transform(input_df)

        prediction = int(self.model.predict(scaled_features)[0])
        risk_score = float(self.model.predict_proba(scaled_features)[0][1])

        if prediction == 1:
            verdict = "HIGH DEPRESSION RISK (Action Recommended)"
            action = "Recommend 4-7-8 breathing exercise & school counseling hotline."
        else:
            verdict = "LOW DEPRESSION RISK (Healthy)"
            action = "Show positive daily message & sleep maintenance tips."

        return {
            "prediction": prediction,
            "risk_score": round(risk_score, 4),
            "risk_percentage": f"{risk_score * 100:.1f}%",
            "verdict": verdict,
            "recommended_action": action,
        }

    def predict_batch(self, students: Union[pd.DataFrame, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Assess depression risk across multiple student records."""
        if isinstance(students, pd.DataFrame):
            records = students.to_dict(orient="records")
        else:
            records = students

        return [self.predict(rec) for rec in records]


if __name__ == "__main__":
    import json

    # Demonstration matching Stage 11.5 in main.ipynb
    profiles = [
        {
            "Profile": "Profile A: Healthy Balanced Student",
            "Gender": 1,
            "Age": 20,
            "City": 4,
            "Academic Pressure": 2,
            "CGPA": 8.5,
            "Study Satisfaction": 4,
            "Sleep Duration": 2,  # 7-8 hours
            "Dietary Habits": 0,  # Healthy
            "Degree": 4,
            "Have you ever had suicidal thoughts ?": 0,
            "Work/Study Hours": 6,
            "Financial Stress": 1,
            "Family History of Mental Illness": 0,
        },
        {
            "Profile": "Profile B: Acute Stress & Sleep-Deprived Student",
            "Gender": 0,
            "Age": 22,
            "City": 12,
            "Academic Pressure": 5,
            "CGPA": 6.2,
            "Study Satisfaction": 1,
            "Sleep Duration": 0,  # <5 hours
            "Dietary Habits": 2,  # Unhealthy
            "Degree": 4,
            "Have you ever had suicidal thoughts ?": 1,
            "Work/Study Hours": 11,
            "Financial Stress": 5,
            "Family History of Mental Illness": 1,
        },
    ]

    predictor = DepressionPredictor()
    print("=== Live Prediction Simulation ===\n")
    for profile in profiles:
        name = profile.pop("Profile")
        result = predictor.predict(profile)
        print(f"[{name}]")
        print(f"  -> Result:     {result['verdict']}")
        print(f"  -> Risk Score: {result['risk_percentage']}")
        print(f"  -> Action:     {result['recommended_action']}")
        print("-" * 70)
