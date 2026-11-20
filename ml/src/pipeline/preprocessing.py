"""Data cleaning, encoding, and scaling pipeline for student depression risk prediction."""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler

# Mappings for binary and ordinal categorical features
GENDER_MAP = {"Male": 0, "Female": 1}
BINARY_YES_NO_MAP = {"No": 0, "Yes": 1}
SLEEP_MAP = {
    "Less than 5 hours": 0,
    "5-6 hours": 1,
    "7-8 hours": 2,
    "More than 8 hours": 3,
}

NOMINAL_COLUMNS = ["City", "Degree", "Dietary Habits"]
COLUMNS_TO_DROP = ["id", "Profession", "Work Pressure", "Job Satisfaction"]
TARGET_COLUMN = "Depression"

FEATURE_COLUMNS = [
    "Gender",
    "Age",
    "City",
    "Academic Pressure",
    "CGPA",
    "Study Satisfaction",
    "Sleep Duration",
    "Dietary Habits",
    "Degree",
    "Have you ever had suicidal thoughts ?",
    "Work/Study Hours",
    "Financial Stress",
    "Family History of Mental Illness",
]


def clean_dataset(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Clean the raw survey dataset and filter for active university students.

    Applies median imputation, removes duplicates, and filters survey responses
    to retain authentic undergraduate and postgraduate student records.
    """
    df = df_raw.copy()

    # Fill missing numeric values with median
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        df[col] = df[col].fillna(df[col].median())

    df = df.dropna()
    df = df.drop_duplicates()

    # University student cohort filters
    df = df[df["Age"] < 35]
    df = df[df["Sleep Duration"] != "Others"]
    df = df[df["Profession"] == "Student"]

    # Filter out rare typographical anomalies in self-reported cities
    city_counts = df["City"].value_counts()
    valid_cities = city_counts[city_counts > 10].index
    df = df[df["City"].isin(valid_cities)]

    # Clean survey noise and confirm student status
    df = df[df["Dietary Habits"] != "Others"]
    df = df[df["Work Pressure"] == 0]
    df = df[df["Job Satisfaction"] == 0]
    df = df[df["Academic Pressure"] != 0]
    df = df[df["Study Satisfaction"] != 0]
    df = df[df["Degree"] != "Others"]

    return df


def encode_features(
    df: pd.DataFrame,
    label_encoders: Optional[Dict[str, LabelEncoder]] = None,
    fit_encoders: bool = True,
) -> Tuple[pd.DataFrame, Dict[str, LabelEncoder]]:
    """Encode categorical features to numeric representations.

    Converts binary categories to {0, 1}, maps sleep duration ordinally,
    and applies label encoding to nominal columns.
    """
    df_encoded = df.copy()

    # Binary mappings
    if "Gender" in df_encoded.columns and not pd.api.types.is_numeric_dtype(df_encoded["Gender"]):
        df_encoded["Gender"] = df_encoded["Gender"].map(GENDER_MAP)

    suicidal_col = "Have you ever had suicidal thoughts ?"
    if suicidal_col in df_encoded.columns and not pd.api.types.is_numeric_dtype(df_encoded[suicidal_col]):
        df_encoded[suicidal_col] = df_encoded[suicidal_col].map(BINARY_YES_NO_MAP)

    family_col = "Family History of Mental Illness"
    if family_col in df_encoded.columns and not pd.api.types.is_numeric_dtype(df_encoded[family_col]):
        df_encoded[family_col] = df_encoded[family_col].map(BINARY_YES_NO_MAP)

    # Ordinal mapping for sleep duration
    if "Sleep Duration" in df_encoded.columns and not pd.api.types.is_numeric_dtype(df_encoded["Sleep Duration"]):
        df_encoded["Sleep Duration"] = df_encoded["Sleep Duration"].map(SLEEP_MAP)

    # Label encoding for nominal categories
    if label_encoders is None:
        label_encoders = {}

    for col in NOMINAL_COLUMNS:
        if col in df_encoded.columns:
            if fit_encoders:
                le = LabelEncoder()
                df_encoded[col] = le.fit_transform(df_encoded[col].astype(str))
                label_encoders[col] = le
            elif col in label_encoders:
                le = label_encoders[col]
                known_classes = set(le.classes_)
                # Fallback to most frequent class if unseen during inference
                fallback_class = le.classes_[0]
                df_encoded[col] = df_encoded[col].apply(
                    lambda val: le.transform([str(val)])[0]
                    if str(val) in known_classes
                    else le.transform([fallback_class])[0]
                )

    # Drop non-predictive columns
    cols_to_drop = [c for c in COLUMNS_TO_DROP if c in df_encoded.columns]
    df_final = df_encoded.drop(columns=cols_to_drop)

    return df_final, label_encoders


def split_and_scale(
    X: pd.DataFrame,
    Y: pd.Series,
    test_size: float = 0.20,
    random_state: int = 42,
) -> Tuple[np.ndarray, np.ndarray, pd.Series, pd.Series, StandardScaler]:
    """Split dataset with stratification and standardize features using StandardScaler.

    Fits the scaler strictly on the training partition to prevent data leakage.
    """
    X_train, X_test, Y_train, Y_test = train_test_split(
        X, Y, test_size=test_size, random_state=random_state, stratify=Y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    return X_train_scaled, X_test_scaled, Y_train, Y_test, scaler


def load_and_preprocess(
    data_path: Path | str,
    test_size: float = 0.20,
    random_state: int = 42,
) -> Tuple[np.ndarray, np.ndarray, pd.Series, pd.Series, StandardScaler, Dict[str, LabelEncoder], List[str]]:
    """Execute end-to-end data loading, cleaning, encoding, and splitting pipeline."""
    df_raw = pd.read_csv(data_path)
    df_cleaned = clean_dataset(df_raw)
    df_final, label_encoders = encode_features(df_cleaned, fit_encoders=True)

    X = df_final.drop(columns=[TARGET_COLUMN])
    Y = df_final[TARGET_COLUMN]
    feature_names = list(X.columns)

    X_train_scaled, X_test_scaled, Y_train, Y_test, scaler = split_and_scale(
        X, Y, test_size=test_size, random_state=random_state
    )

    return (
        X_train_scaled,
        X_test_scaled,
        Y_train,
        Y_test,
        scaler,
        label_encoders,
        feature_names,
    )
