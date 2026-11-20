"""CareMindAI Machine Learning Package.

Core modules for dataset preprocessing, model training, and depression risk prediction.
"""

from ml.src.pipeline.predictor import DepressionPredictor
from ml.src.pipeline.preprocessing import clean_dataset, encode_features, split_and_scale
from ml.src.pipeline.train import train_pipeline

__all__ = [
    "clean_dataset",
    "encode_features",
    "split_and_scale",
    "train_pipeline",
    "DepressionPredictor",
]
