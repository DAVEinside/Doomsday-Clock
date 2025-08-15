"""
Base classes for machine learning models in Doomsday Clock Predictor
"""

import joblib
import json
import numpy as np
import pandas as pd
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, Optional, Tuple, List
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import cross_val_score, TimeSeriesSplit

from ..database import get_db_session, ModelMetadata, ModelPredictions
from ..utils import get_logger, log_model_training, log_prediction
from ..config import get_settings


class ModelError(Exception):
    """Base exception for model-related errors"""
    pass


class ModelTrainingError(ModelError):
    """Raised when model training fails"""
    pass


class ModelPredictionError(ModelError):
    """Raised when model prediction fails"""
    pass


class BaseModel(ABC):
    """Base class for all machine learning models"""
    
    def __init__(self, model_name: str, model_type: str, version: str = "1.0"):
        self.model_name = model_name
        self.model_type = model_type  # 'regression', 'classification', 'timeseries'
        self.version = version
        self.model = None
        self.is_trained = False
        self.feature_names = None
        self.feature_importance = None
        self.training_metrics = {}
        
        self.logger = get_logger(f'models.{model_name}')
        self.settings = get_settings()
    
    @abstractmethod
    def _create_model(self) -> Any:
        """Create the underlying model instance (must be implemented by subclasses)"""
        pass
    
    @abstractmethod
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the model to training data (must be implemented by subclasses)"""
        pass
    
    @abstractmethod
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with the model (must be implemented by subclasses)"""
        pass
    
    def train(self, X: pd.DataFrame, y: pd.Series, 
              validation_split: float = 0.2, cv_folds: int = 5) -> Dict[str, float]:
        """Train the model and evaluate performance"""
        self.logger.info(f"Training {self.model_name} model")
        
        try:
            # Store feature names
            self.feature_names = list(X.columns)
            
            # Create model if not exists
            if self.model is None:
                self.model = self._create_model()
            
            # Split data for validation
            if validation_split > 0:
                split_idx = int(len(X) * (1 - validation_split))
                X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
                y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]
            else:
                X_train, X_val = X, None
                y_train, y_val = y, None
            
            # Train the model
            self._fit_model(X_train, y_train)
            self.is_trained = True
            
            # Calculate training metrics
            metrics = {}
            
            # Training set metrics
            y_train_pred = self._predict_model(X_train)
            train_metrics = self._calculate_metrics(y_train, y_train_pred)
            metrics.update({f'train_{k}': v for k, v in train_metrics.items()})
            
            # Validation set metrics
            if X_val is not None:
                y_val_pred = self._predict_model(X_val)
                val_metrics = self._calculate_metrics(y_val, y_val_pred)
                metrics.update({f'val_{k}': v for k, v in val_metrics.items()})
            
            # Cross-validation metrics
            if cv_folds > 1 and len(X) >= cv_folds:
                try:
                    if self.model_type == 'regression':
                        cv_scores = cross_val_score(self.model, X, y, 
                                                  cv=TimeSeriesSplit(n_splits=cv_folds),
                                                  scoring='neg_mean_squared_error')
                        metrics['cv_rmse'] = np.sqrt(-cv_scores.mean())
                        metrics['cv_rmse_std'] = cv_scores.std()
                    else:
                        cv_scores = cross_val_score(self.model, X, y,
                                                  cv=TimeSeriesSplit(n_splits=cv_folds),
                                                  scoring='accuracy')
                        metrics['cv_accuracy'] = cv_scores.mean()
                        metrics['cv_accuracy_std'] = cv_scores.std()
                except Exception as e:
                    self.logger.warning(f"Cross-validation failed: {e}")
            
            # Extract feature importance if available
            self._extract_feature_importance()
            
            self.training_metrics = metrics
            
            # Log training completion
            log_model_training(self.model_name, 'success', metrics)
            self.logger.info(f"Model training completed: {metrics}")
            
            return metrics
            
        except Exception as e:
            log_model_training(self.model_name, 'error', error=str(e))
            self.logger.error(f"Model training failed: {e}")
            raise ModelTrainingError(f"Failed to train {self.model_name}: {e}")
    
    def predict(self, X: pd.DataFrame, save_to_db: bool = False) -> Dict[str, Any]:
        """Make predictions with the trained model"""
        if not self.is_trained:
            raise ModelPredictionError(f"Model {self.model_name} is not trained")
        
        try:
            # Make predictions
            predictions = self._predict_model(X)
            
            # Calculate prediction confidence (if applicable)
            confidence = self._calculate_prediction_confidence(X)
            
            # Prepare result
            result = {
                'predictions': predictions,
                'confidence': confidence,
                'feature_importance': self.feature_importance,
                'model_name': self.model_name,
                'model_type': self.model_type,
                'prediction_date': datetime.utcnow()
            }
            
            # Log prediction
            if len(predictions) == 1:
                log_prediction(self.model_name, predictions[0], confidence)
            
            # Save to database if requested
            if save_to_db:
                self._save_prediction_to_db(result, X)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Prediction failed: {e}")
            raise ModelPredictionError(f"Failed to predict with {self.model_name}: {e}")
    
    def _calculate_metrics(self, y_true: pd.Series, y_pred: np.ndarray) -> Dict[str, float]:
        """Calculate appropriate metrics based on model type"""
        metrics = {}
        
        if self.model_type == 'regression':
            metrics['rmse'] = np.sqrt(mean_squared_error(y_true, y_pred))
            metrics['mae'] = mean_absolute_error(y_true, y_pred)
            metrics['r2'] = r2_score(y_true, y_pred)
            
        elif self.model_type == 'classification':
            # Handle different prediction formats
            if len(y_pred.shape) > 1:
                y_pred_class = np.argmax(y_pred, axis=1)
            else:
                y_pred_class = y_pred
            
            metrics['accuracy'] = accuracy_score(y_true, y_pred_class)
            
            try:
                metrics['precision'] = precision_score(y_true, y_pred_class, average='weighted')
                metrics['recall'] = recall_score(y_true, y_pred_class, average='weighted')
                metrics['f1'] = f1_score(y_true, y_pred_class, average='weighted')
            except:
                # Handle cases with single class or other issues
                pass
        
        return metrics
    
    def _extract_feature_importance(self):
        """Extract feature importance from the model if available"""
        try:
            if hasattr(self.model, 'feature_importances_'):
                # Tree-based models
                importances = self.model.feature_importances_
            elif hasattr(self.model, 'coef_'):
                # Linear models
                importances = np.abs(self.model.coef_)
                if len(importances.shape) > 1:
                    importances = importances.flatten()
            else:
                importances = None
            
            if importances is not None and self.feature_names is not None:
                self.feature_importance = dict(zip(self.feature_names, importances))
                
                # Sort by importance
                self.feature_importance = dict(
                    sorted(self.feature_importance.items(), 
                          key=lambda x: x[1], reverse=True)
                )
                
        except Exception as e:
            self.logger.warning(f"Could not extract feature importance: {e}")
            self.feature_importance = None
    
    def _calculate_prediction_confidence(self, X: pd.DataFrame) -> Optional[float]:
        """Calculate prediction confidence (override in subclasses for better estimates)"""
        # Basic confidence based on training metrics
        if 'val_r2' in self.training_metrics:
            return max(0, min(1, self.training_metrics['val_r2']))
        elif 'val_accuracy' in self.training_metrics:
            return self.training_metrics['val_accuracy']
        elif 'train_r2' in self.training_metrics:
            return max(0, min(1, self.training_metrics['train_r2']))
        else:
            return 0.5  # Default moderate confidence
    
    def save_model(self, filepath: str = None) -> str:
        """Save the trained model to disk"""
        if not self.is_trained:
            raise ModelError("Cannot save untrained model")
        
        if filepath is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"models/{self.model_name}_{self.version}_{timestamp}.joblib"
        
        # Create directory if it doesn't exist
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Save model data
        model_data = {
            'model': self.model,
            'model_name': self.model_name,
            'model_type': self.model_type,
            'version': self.version,
            'feature_names': self.feature_names,
            'feature_importance': self.feature_importance,
            'training_metrics': self.training_metrics,
            'is_trained': self.is_trained
        }
        
        joblib.dump(model_data, filepath)
        self.logger.info(f"Model saved to {filepath}")
        
        return filepath
    
    def load_model(self, filepath: str):
        """Load a trained model from disk"""
        try:
            model_data = joblib.load(filepath)
            
            self.model = model_data['model']
            self.model_name = model_data['model_name']
            self.model_type = model_data['model_type']
            self.version = model_data['version']
            self.feature_names = model_data['feature_names']
            self.feature_importance = model_data['feature_importance']
            self.training_metrics = model_data['training_metrics']
            self.is_trained = model_data['is_trained']
            
            self.logger.info(f"Model loaded from {filepath}")
            
        except Exception as e:
            raise ModelError(f"Failed to load model from {filepath}: {e}")
    
    def _save_prediction_to_db(self, result: Dict[str, Any], X: pd.DataFrame):
        """Save prediction results to database"""
        try:
            with get_db_session() as session:
                # Create prediction record
                prediction = ModelPredictions(
                    model_name=self.model_name,
                    model_version=self.version,
                    prediction_date=result['prediction_date'],
                    predicted_minutes=float(result['predictions'][0]) if len(result['predictions']) > 0 else None,
                    confidence_score=result.get('confidence'),
                    feature_importance=json.dumps(result.get('feature_importance', {})),
                    explanation=f"Prediction made using {self.model_name} model"
                )
                
                session.add(prediction)
                session.commit()
                
        except Exception as e:
            self.logger.warning(f"Failed to save prediction to database: {e}")
    
    def save_metadata_to_db(self, model_file_path: str, training_data_points: int):
        """Save model metadata to database"""
        try:
            with get_db_session() as session:
                # Check if metadata already exists
                existing = session.query(ModelMetadata).filter_by(
                    model_name=self.model_name,
                    model_version=self.version
                ).first()
                
                if existing:
                    # Update existing record
                    existing.training_end_date = datetime.utcnow()
                    existing.training_data_points = training_data_points
                    existing.feature_count = len(self.feature_names) if self.feature_names else 0
                    existing.model_file_path = model_file_path
                    existing.feature_list = json.dumps(self.feature_names or [])
                    
                    # Update metrics
                    for metric, value in self.training_metrics.items():
                        if metric == 'train_rmse' or metric == 'val_rmse':
                            existing.rmse_score = value
                        elif metric == 'train_r2' or metric == 'val_r2':
                            existing.accuracy_score = value
                        elif metric == 'train_accuracy' or metric == 'val_accuracy':
                            existing.accuracy_score = value
                        elif metric == 'train_precision' or metric == 'val_precision':
                            existing.precision_score = value
                        elif metric == 'train_recall' or metric == 'val_recall':
                            existing.recall_score = value
                        elif metric == 'train_f1' or metric == 'val_f1':
                            existing.f1_score = value
                    
                else:
                    # Create new record
                    metadata = ModelMetadata(
                        model_name=self.model_name,
                        model_version=self.version,
                        model_type=self.model_type,
                        training_start_date=datetime.utcnow(),
                        training_end_date=datetime.utcnow(),
                        training_data_points=training_data_points,
                        feature_count=len(self.feature_names) if self.feature_names else 0,
                        model_file_path=model_file_path,
                        feature_list=json.dumps(self.feature_names or []),
                        is_active=True
                    )
                    
                    # Set metrics
                    for metric, value in self.training_metrics.items():
                        if metric == 'train_rmse' or metric == 'val_rmse':
                            metadata.rmse_score = value
                        elif metric == 'train_r2' or metric == 'val_r2':
                            metadata.accuracy_score = value
                        elif metric == 'train_accuracy' or metric == 'val_accuracy':
                            metadata.accuracy_score = value
                        elif metric == 'train_precision' or metric == 'val_precision':
                            metadata.precision_score = value
                        elif metric == 'train_recall' or metric == 'val_recall':
                            metadata.recall_score = value
                        elif metric == 'train_f1' or metric == 'val_f1':
                            metadata.f1_score = value
                    
                    session.add(metadata)
                
                session.commit()
                self.logger.info("Model metadata saved to database")
                
        except Exception as e:
            self.logger.warning(f"Failed to save model metadata to database: {e}")
    
    def get_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            'model_name': self.model_name,
            'model_type': self.model_type,
            'version': self.version,
            'is_trained': self.is_trained,
            'num_features': len(self.feature_names) if self.feature_names else 0,
            'training_metrics': self.training_metrics,
            'feature_importance': self.feature_importance
        }