"""
Data processing modules for Doomsday Clock Predictor

Provides feature engineering, data preprocessing, and ML-ready dataset creation.
"""

from .feature_engineering import (
    FeatureEngineeringPipeline,
    TemporalFeatureEngine,
    RiskIndexCalculator,
    FeatureEngineeringError
)

__all__ = [
    'FeatureEngineeringPipeline',
    'TemporalFeatureEngine', 
    'RiskIndexCalculator',
    'FeatureEngineeringError'
]