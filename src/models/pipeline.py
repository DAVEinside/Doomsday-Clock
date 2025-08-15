"""
Model Training and Prediction Pipeline for Doomsday Clock Predictor

Orchestrates the complete ML workflow from feature engineering to predictions.
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import json
import warnings
warnings.filterwarnings('ignore')

from ..processors import FeatureEngineeringPipeline
from ..utils import get_logger, log_model_training, log_prediction, log_performance
from ..database import get_db_session, ModelMetadata, ModelPredictions
from ..config import get_settings

from .timeseries import (
    ARIMATimeSeriesModel, 
    RandomForestTimeSeriesModel, 
    LinearTrendModel,
    EnsembleTimeSeriesModel
)
from .classification import (
    ClockDirectionClassifier,
    RiskLevelClassifier,
    MultiClassClockPredictor
)
from .base import ModelError, ModelTrainingError, ModelPredictionError


class ModelPipeline:
    """Complete model training and prediction pipeline"""
    
    def __init__(self):
        self.logger = get_logger('models.pipeline')
        self.settings = get_settings()
        self.feature_pipeline = FeatureEngineeringPipeline()
        
        # Initialize models
        self.models = {}
        self._initialize_models()
        
        # Training data
        self.X_train = None
        self.y_train = None
        self.feature_names = []
        
        # Model performance tracking
        self.model_performances = {}
        
    def _initialize_models(self):
        """Initialize all available models"""
        self.logger.info("Initializing ML models")
        
        # Time series models
        self.models['arima'] = ARIMATimeSeriesModel()
        self.models['random_forest_ts'] = RandomForestTimeSeriesModel(n_estimators=100)
        self.models['linear_trend'] = LinearTrendModel()
        self.models['ensemble_ts'] = EnsembleTimeSeriesModel()
        
        # Classification models
        self.models['direction_rf'] = ClockDirectionClassifier('random_forest')
        self.models['direction_lr'] = ClockDirectionClassifier('logistic')
        self.models['risk_level'] = RiskLevelClassifier('random_forest')
        self.models['multiclass'] = MultiClassClockPredictor()
        
        self.logger.info(f"Initialized {len(self.models)} models")
    
    def prepare_data(self, target_column: str = 'next_minutes') -> Tuple[pd.DataFrame, pd.Series]:
        """Prepare training data using feature engineering pipeline"""
        start_time = datetime.now()
        
        self.logger.info("Preparing data for model training")
        
        try:
            # Run feature engineering
            X, y = self.feature_pipeline.get_ml_ready_data(target_column)
            
            # Store for later use
            self.X_train = X.copy()
            self.y_train = y.copy()
            self.feature_names = list(X.columns)
            
            duration = (datetime.now() - start_time).total_seconds()
            log_performance('data_preparation', duration, 
                           samples=len(X), features=len(X.columns))
            
            self.logger.info(f"Data preparation completed: {len(X)} samples, {len(X.columns)} features")
            
            return X, y
            
        except Exception as e:
            self.logger.error(f"Data preparation failed: {e}")
            raise ModelTrainingError(f"Failed to prepare data: {e}")
    
    def train_model(self, model_name: str, X: pd.DataFrame = None, y: pd.Series = None, 
                   save_model: bool = True) -> Dict[str, float]:
        """Train a specific model"""
        if model_name not in self.models:
            raise ValueError(f"Unknown model: {model_name}")
        
        # Use prepared data if not provided
        if X is None or y is None:
            if self.X_train is None or self.y_train is None:
                X, y = self.prepare_data()
            else:
                X, y = self.X_train, self.y_train
        
        model = self.models[model_name]
        
        try:
            self.logger.info(f"Training model: {model_name}")
            
            # Handle special cases
            if model_name == 'multiclass':
                # For multiclass, we need to add target information to features
                X_with_targets = X.copy()
                
                # Create next direction target if it doesn't exist
                if 'next_direction' not in X_with_targets.columns:
                    # Create direction labels from y changes
                    next_changes = y.diff().shift(-1)
                    next_direction = []
                    for change in next_changes:
                        if pd.isna(change):
                            next_direction.append('unknown')
                        elif change < -0.1:
                            next_direction.append('closer')
                        elif change > 0.1:
                            next_direction.append('further')
                        else:
                            next_direction.append('unchanged')
                    
                    X_with_targets['next_direction'] = next_direction
                
                metrics = model.train(X_with_targets, y)
            else:
                metrics = model.train(X, y)
            
            # Store performance
            self.model_performances[model_name] = metrics
            
            # Save model if requested
            if save_model:
                self._save_model(model_name, len(X))
            
            self.logger.info(f"Successfully trained {model_name}: {metrics}")
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Failed to train {model_name}: {e}")
            raise ModelTrainingError(f"Training failed for {model_name}: {e}")
    
    def train_all_models(self, models_to_train: List[str] = None, 
                        save_models: bool = True) -> Dict[str, Dict[str, float]]:
        """Train all or specified models"""
        if models_to_train is None:
            models_to_train = list(self.models.keys())
        
        # Prepare data once
        X, y = self.prepare_data()
        
        all_metrics = {}
        successful_models = []
        failed_models = []
        
        for model_name in models_to_train:
            try:
                metrics = self.train_model(model_name, X, y, save_models)
                all_metrics[model_name] = metrics
                successful_models.append(model_name)
            except Exception as e:
                self.logger.error(f"Training failed for {model_name}: {e}")
                failed_models.append(model_name)
                all_metrics[model_name] = {'error': str(e)}
        
        # Update ensemble model with successful models
        if 'ensemble_ts' in successful_models and len(successful_models) > 1:
            try:
                self._update_ensemble_models(successful_models)
            except Exception as e:
                self.logger.warning(f"Failed to update ensemble: {e}")
        
        summary = {
            'successful_models': successful_models,
            'failed_models': failed_models,
            'total_trained': len(successful_models),
            'total_attempted': len(models_to_train)
        }
        
        self.logger.info(f"Model training summary: {summary}")
        
        return all_metrics
    
    def _update_ensemble_models(self, successful_models: List[str]):
        """Update ensemble model with successfully trained models"""
        ensemble_components = []
        
        # Add time series models to ensemble
        ts_models = ['arima', 'random_forest_ts', 'linear_trend']
        for model_name in ts_models:
            if model_name in successful_models:
                ensemble_components.append(self.models[model_name])
        
        if len(ensemble_components) > 1:
            ensemble = self.models['ensemble_ts']
            ensemble.models = ensemble_components
            # Recalculate weights based on performance
            weights = []
            for model in ensemble_components:
                perf = self.model_performances.get(model.model_name, {})
                r2_score = perf.get('val_r2', perf.get('train_r2', 0.0))
                weights.append(max(0.1, r2_score))  # Minimum weight of 0.1
            
            # Normalize weights
            total_weight = sum(weights)
            if total_weight > 0:
                ensemble.weights = [w / total_weight for w in weights]
            
            self.logger.info(f"Updated ensemble with {len(ensemble_components)} models")
    
    def predict(self, model_name: str, steps_ahead: int = 1, 
                save_to_db: bool = False) -> Dict[str, Any]:
        """Make predictions with a specific model"""
        if model_name not in self.models:
            raise ValueError(f"Unknown model: {model_name}")
        
        model = self.models[model_name]
        
        if not model.is_trained:
            raise ModelPredictionError(f"Model {model_name} is not trained")
        
        try:
            # Create input features for prediction
            # For now, use the last row of training data as base
            if self.X_train is None or len(self.X_train) == 0:
                # If no training data available, prepare it
                X, y = self.prepare_data()
            
            # Get the most recent features
            X_recent = self.X_train.tail(1).copy()
            
            # For multi-step prediction, we need to create multiple rows
            if steps_ahead > 1:
                X_pred = pd.concat([X_recent] * steps_ahead, ignore_index=True)
                # Update time-based features
                for i in range(1, steps_ahead):
                    for col in X_pred.columns:
                        if 'time_index' in col and not 'squared' in col:
                            X_pred.iloc[i][col] += i
                        elif 'time_index_squared' in col:
                            base_time = X_pred.iloc[0][col.replace('_squared', '')] if col.replace('_squared', '') in X_pred.columns else 0
                            X_pred.iloc[i][col] = (base_time + i) ** 2
            else:
                X_pred = X_recent
            
            # Make prediction
            result = model.predict(X_pred, save_to_db=save_to_db)
            
            # Add prediction metadata
            result.update({
                'model_name': model_name,
                'steps_ahead': steps_ahead,
                'prediction_timestamp': datetime.utcnow(),
                'training_samples': len(self.X_train) if self.X_train is not None else 0
            })
            
            log_prediction(model_name, result['predictions'], result.get('confidence'))
            
            return result
            
        except Exception as e:
            self.logger.error(f"Prediction failed for {model_name}: {e}")
            raise ModelPredictionError(f"Prediction failed for {model_name}: {e}")
    
    def predict_all_models(self, steps_ahead: int = 1, 
                          models_to_use: List[str] = None) -> Dict[str, Dict[str, Any]]:
        """Make predictions with all trained models"""
        if models_to_use is None:
            models_to_use = [name for name, model in self.models.items() if model.is_trained]
        
        all_predictions = {}
        
        for model_name in models_to_use:
            try:
                prediction = self.predict(model_name, steps_ahead, save_to_db=False)
                all_predictions[model_name] = prediction
            except Exception as e:
                self.logger.warning(f"Prediction failed for {model_name}: {e}")
                all_predictions[model_name] = {'error': str(e)}
        
        return all_predictions
    
    def get_best_model(self, metric: str = 'val_r2') -> Tuple[str, Dict[str, float]]:
        """Get the best performing model based on a metric"""
        best_model = None
        best_score = -np.inf
        best_metrics = {}
        
        for model_name, metrics in self.model_performances.items():
            if isinstance(metrics, dict) and metric in metrics:
                score = metrics[metric]
                if score > best_score:
                    best_score = score
                    best_model = model_name
                    best_metrics = metrics
        
        if best_model is None:
            # Fallback to any available metric
            for model_name, metrics in self.model_performances.items():
                if isinstance(metrics, dict) and len(metrics) > 0:
                    # Try alternative metrics
                    for alt_metric in ['train_r2', 'val_accuracy', 'train_accuracy']:
                        if alt_metric in metrics:
                            score = metrics[alt_metric]
                            if score > best_score:
                                best_score = score
                                best_model = model_name
                                best_metrics = metrics
                            break
        
        return best_model, best_metrics
    
    def create_ensemble_prediction(self, steps_ahead: int = 1) -> Dict[str, Any]:
        """Create ensemble prediction from all trained models"""
        # Get predictions from all trained time series models
        ts_models = ['arima', 'random_forest_ts', 'linear_trend']
        trained_ts_models = [name for name in ts_models if self.models[name].is_trained]
        
        if not trained_ts_models:
            raise ModelPredictionError("No trained time series models available for ensemble")
        
        all_predictions = []
        model_weights = []
        model_names = []
        
        for model_name in trained_ts_models:
            try:
                prediction = self.predict(model_name, steps_ahead, save_to_db=False)
                all_predictions.append(prediction['predictions'])
                
                # Weight by model performance
                metrics = self.model_performances.get(model_name, {})
                weight = metrics.get('val_r2', metrics.get('train_r2', 0.5))
                model_weights.append(max(0.1, weight))
                model_names.append(model_name)
                
            except Exception as e:
                self.logger.warning(f"Failed to get prediction from {model_name}: {e}")
        
        if not all_predictions:
            raise ModelPredictionError("No valid predictions for ensemble")
        
        # Normalize weights
        total_weight = sum(model_weights)
        if total_weight > 0:
            model_weights = [w / total_weight for w in model_weights]
        else:
            model_weights = [1.0 / len(model_weights)] * len(model_weights)
        
        # Calculate weighted ensemble prediction
        ensemble_pred = np.zeros_like(all_predictions[0])
        for pred, weight in zip(all_predictions, model_weights):
            ensemble_pred += np.array(pred) * weight
        
        # Calculate ensemble confidence
        ensemble_confidence = np.mean(model_weights)  # Average of normalized weights
        
        result = {
            'predictions': ensemble_pred.tolist(),
            'confidence': ensemble_confidence,
            'model_name': 'ensemble',
            'component_models': model_names,
            'model_weights': model_weights,
            'steps_ahead': steps_ahead,
            'prediction_timestamp': datetime.utcnow()
        }
        
        return result
    
    def _save_model(self, model_name: str, training_samples: int):
        """Save model to disk and metadata to database"""
        try:
            model = self.models[model_name]
            
            # Save model file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            model_dir = "models"
            os.makedirs(model_dir, exist_ok=True)
            model_path = os.path.join(model_dir, f"{model_name}_{timestamp}.joblib")
            
            saved_path = model.save_model(model_path)
            
            # Save metadata to database
            model.save_metadata_to_db(saved_path, training_samples)
            
            self.logger.info(f"Saved model {model_name} to {saved_path}")
            
        except Exception as e:
            self.logger.warning(f"Failed to save model {model_name}: {e}")
    
    def load_latest_models(self) -> Dict[str, bool]:
        """Load the latest trained models from database"""
        loaded_models = {}
        
        try:
            with get_db_session() as session:
                # Get latest models for each model name
                latest_models = session.query(ModelMetadata).filter_by(is_active=True).all()
                
                for model_metadata in latest_models:
                    model_name = model_metadata.model_name
                    
                    if model_name in self.models and model_metadata.model_file_path:
                        try:
                            if os.path.exists(model_metadata.model_file_path):
                                self.models[model_name].load_model(model_metadata.model_file_path)
                                loaded_models[model_name] = True
                                self.logger.info(f"Loaded model {model_name} from {model_metadata.model_file_path}")
                            else:
                                loaded_models[model_name] = False
                                self.logger.warning(f"Model file not found: {model_metadata.model_file_path}")
                        except Exception as e:
                            loaded_models[model_name] = False
                            self.logger.error(f"Failed to load model {model_name}: {e}")
                    else:
                        loaded_models[model_name] = False
                        
        except Exception as e:
            self.logger.error(f"Failed to load models from database: {e}")
        
        return loaded_models
    
    def get_model_summary(self) -> Dict[str, Any]:
        """Get summary of all models and their status"""
        summary = {
            'total_models': len(self.models),
            'trained_models': sum(1 for model in self.models.values() if model.is_trained),
            'model_details': {}
        }
        
        for name, model in self.models.items():
            model_info = model.get_info()
            model_info['performance'] = self.model_performances.get(name, {})
            summary['model_details'][name] = model_info
        
        return summary
    
    def evaluate_models(self) -> Dict[str, Any]:
        """Evaluate all trained models on historical data"""
        if self.X_train is None or self.y_train is None:
            self.prepare_data()
        
        evaluation_results = {}
        
        for model_name, model in self.models.items():
            if model.is_trained:
                try:
                    # Make predictions on training data
                    predictions = model._predict_model(self.X_train)
                    
                    # Calculate metrics
                    if model.model_type == 'regression':
                        from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
                        
                        mse = mean_squared_error(self.y_train, predictions)
                        mae = mean_absolute_error(self.y_train, predictions)
                        r2 = r2_score(self.y_train, predictions)
                        
                        evaluation_results[model_name] = {
                            'mse': mse,
                            'rmse': np.sqrt(mse),
                            'mae': mae,
                            'r2': r2
                        }
                    
                except Exception as e:
                    self.logger.warning(f"Evaluation failed for {model_name}: {e}")
                    evaluation_results[model_name] = {'error': str(e)}
        
        return evaluation_results