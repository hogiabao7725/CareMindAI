"""CareMindAI Machine Learning Package.

Core modules for dataset preprocessing, model training, and depression risk prediction.
"""

from ml.src.predictor import DepressionPredictor
from ml.src.preprocessing import clean_dataset, encode_features, split_and_scale
from ml.src.train import train_pipeline

__all__ = [
    "clean_dataset",
    "encode_features",
    "split_and_scale",
    "train_pipeline",
    "DepressionPredictor",
]
