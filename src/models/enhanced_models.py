"""
Enhanced Machine Learning Models for Doomsday Clock Predictor

Advanced models including deep learning, gradient boosting, and ensemble methods.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import joblib
import warnings
warnings.filterwarnings('ignore')

# Core ML libraries
from sklearn.ensemble import GradientBoostingRegressor, ExtraTreesRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

# Time series libraries
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False

# Deep learning
try:
    from tensorflow import keras
    from tensorflow.keras import layers
    import tensorflow as tf
    tf.random.set_seed(42)
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False

from .base import BaseModel
from ..utils import get_logger


class XGBoostTimeSeriesModel(BaseModel):
    """XGBoost model for time series prediction"""
    
    def __init__(self):
        super().__init__('xgboost_ts', 'regression', '1.0')
        self.logger = get_logger(f'models.{self.model_name}')
        self.model = None
        self.scaler = StandardScaler()
        self.feature_importance_ = {}
    
    def train(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, float]:
        """Train XGBoost model"""
        if not XGBOOST_AVAILABLE:
            raise ImportError("XGBoost not available. Install with: pip install xgboost")
        
        self.logger.info(f"Training {self.model_name} model")
        
        try:
            # Scale features
            X_scaled = pd.DataFrame(
                self.scaler.fit_transform(X), 
                columns=X.columns, 
                index=X.index
            )
            
            # Configure XGBoost for time series
            self.model = xgb.XGBRegressor(
                n_estimators=200,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                n_jobs=-1,
                early_stopping_rounds=20,
                eval_metric='rmse'
            )
            
            # Time series cross-validation
            tscv = TimeSeriesSplit(n_splits=3)
            
            # Split for training and validation
            train_size = int(0.8 * len(X_scaled))
            X_train, X_val = X_scaled[:train_size], X_scaled[train_size:]
            y_train, y_val = y[:train_size], y[train_size:]
            
            # Train model
            self.model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                verbose=False
            )
            
            # Calculate metrics
            train_pred = self.model.predict(X_train)
            val_pred = self.model.predict(X_val) if len(X_val) > 0 else train_pred
            
            # Cross-validation
            cv_scores = cross_val_score(
                self.model, X_scaled, y, 
                cv=tscv, scoring='neg_root_mean_squared_error'
            )
            
            # Feature importance
            if hasattr(self.model, 'feature_importances_'):
                self.feature_importance_ = dict(zip(
                    X.columns, 
                    self.model.feature_importances_
                ))
            
            metrics = {
                'train_rmse': np.sqrt(mean_squared_error(y_train, train_pred)),
                'train_mae': mean_absolute_error(y_train, train_pred),
                'train_r2': r2_score(y_train, train_pred),
                'val_rmse': np.sqrt(mean_squared_error(y_val, val_pred)) if len(X_val) > 0 else 0.0,
                'val_mae': mean_absolute_error(y_val, val_pred) if len(X_val) > 0 else 0.0,
                'val_r2': r2_score(y_val, val_pred) if len(X_val) > 0 else 0.0,
                'cv_rmse': -cv_scores.mean(),
                'cv_rmse_std': cv_scores.std()
            }
            
            self.is_trained = True
            self.num_features = len(X.columns)
            self.training_metrics = metrics
            
            self.logger.info(f"Model training completed: {metrics}")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Model training failed: {e}")
            raise e
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        try:
            X_scaled = pd.DataFrame(
                self.scaler.transform(X), 
                columns=X.columns, 
                index=X.index
            )
            
            return self._predict_model(X_scaled)
            
        except Exception as e:
            self.logger.error(f"Prediction failed: {e}")
            raise e
    
    def _create_model(self) -> Any:
        """Create the XGBoost model"""
        if not XGBOOST_AVAILABLE:
            raise ImportError("XGBoost not available. Install with: pip install xgboost")
        
        return xgb.XGBRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            n_jobs=-1,
            early_stopping_rounds=20,
            eval_metric='rmse'
        )
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the XGBoost model to training data"""
        # Scale features
        X_scaled = pd.DataFrame(
            self.scaler.fit_transform(X), 
            columns=X.columns, 
            index=X.index
        )
        
        # Split for training and validation
        train_size = int(0.8 * len(X_scaled))
        X_train, X_val = X_scaled[:train_size], X_scaled[train_size:]
        y_train, y_val = y[:train_size], y[train_size:]
        
        # Train model
        if len(X_val) > 0:
            self.model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                verbose=False
            )
        else:
            self.model.fit(X_train, y_train)
        
        # Feature importance
        if hasattr(self.model, 'feature_importances_'):
            self.feature_importance_ = dict(zip(
                X.columns, 
                self.model.feature_importances_
            ))
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with the XGBoost model"""
        predictions = self.model.predict(X)
        return predictions


class ProphetTimeSeriesModel(BaseModel):
    """Facebook Prophet model for time series forecasting"""
    
    def __init__(self):
        super().__init__('prophet_ts', 'regression', '1.0')
        self.logger = get_logger(f'models.{self.model_name}')
        self.model = None
        self.regressors = []
    
    def train(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, float]:
        """Train Prophet model"""
        if not PROPHET_AVAILABLE:
            raise ImportError("Prophet not available. Install with: pip install prophet")
        
        self.logger.info(f"Training {self.model_name} model")
        
        try:
            # Prepare data for Prophet (requires 'ds' and 'y' columns)
            prophet_data = pd.DataFrame({
                'ds': pd.date_range(start='1947-01-01', periods=len(y), freq='YS'),
                'y': y.values
            })
            
            # Add regressors from feature set
            important_features = ['nuclear_risk', 'climate_risk', 'biosecurity_risk', 
                                'technology_risk', 'geopolitical_risk']
            
            for feature in important_features:
                if feature in X.columns:
                    prophet_data[feature] = X[feature].values
                    self.regressors.append(feature)
            
            # Configure Prophet
            self.model = Prophet(
                yearly_seasonality=False,
                weekly_seasonality=False,
                daily_seasonality=False,
                changepoint_prior_scale=0.05,
                seasonality_prior_scale=0.1,
                holidays_prior_scale=0.1,
                mcmc_samples=0,
                uncertainty_samples=1000
            )
            
            # Add regressors
            for regressor in self.regressors:
                self.model.add_regressor(regressor)
            
            # Train model
            self.model.fit(prophet_data)
            
            # Calculate metrics using cross-validation
            train_size = int(0.8 * len(prophet_data))
            train_data = prophet_data[:train_size]
            val_data = prophet_data[train_size:]
            
            # Train on subset
            temp_model = Prophet(
                yearly_seasonality=False,
                weekly_seasonality=False,
                daily_seasonality=False,
                changepoint_prior_scale=0.05
            )
            
            for regressor in self.regressors:
                temp_model.add_regressor(regressor)
            
            temp_model.fit(train_data)
            
            # Validate
            if len(val_data) > 0:
                val_forecast = temp_model.predict(val_data[['ds'] + self.regressors])
                val_pred = val_forecast['yhat'].values
                val_true = val_data['y'].values
            else:
                val_pred = val_true = np.array([])
            
            # Full model predictions for training metrics
            train_forecast = self.model.predict(prophet_data[['ds'] + self.regressors])
            train_pred = train_forecast['yhat'].values
            
            metrics = {
                'train_rmse': np.sqrt(mean_squared_error(y, train_pred)),
                'train_mae': mean_absolute_error(y, train_pred),
                'train_r2': r2_score(y, train_pred),
                'val_rmse': np.sqrt(mean_squared_error(val_true, val_pred)) if len(val_pred) > 0 else 0.0,
                'val_mae': mean_absolute_error(val_true, val_pred) if len(val_pred) > 0 else 0.0,
                'val_r2': r2_score(val_true, val_pred) if len(val_pred) > 0 else 0.0
            }
            
            self.is_trained = True
            self.num_features = len(self.regressors)
            self.training_metrics = metrics
            
            self.logger.info(f"Model training completed: {metrics}")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Model training failed: {e}")
            raise e
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        try:
            # Create future dataframe
            future_data = pd.DataFrame({
                'ds': [pd.Timestamp.now() + timedelta(days=i*365) for i in range(len(X))]
            })
            
            # Add regressors
            for regressor in self.regressors:
                if regressor in X.columns:
                    future_data[regressor] = X[regressor].values
                else:
                    future_data[regressor] = X.iloc[:, 0].values  # Use first available feature
            
            return self._predict_model(X)
            
        except Exception as e:
            self.logger.error(f"Prediction failed: {e}")
            raise e
    
    def _create_model(self) -> Any:
        """Create the Prophet model"""
        if not PROPHET_AVAILABLE:
            raise ImportError("Prophet not available. Install with: pip install prophet")
        
        return Prophet(
            yearly_seasonality=False,
            weekly_seasonality=False,
            daily_seasonality=False,
            changepoint_prior_scale=0.05,
            seasonality_prior_scale=0.1,
            holidays_prior_scale=0.1,
            mcmc_samples=0,
            uncertainty_samples=1000
        )
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the Prophet model to training data"""
        # Prepare data for Prophet (requires 'ds' and 'y' columns)
        prophet_data = pd.DataFrame({
            'ds': pd.date_range(start='1947-01-01', periods=len(y), freq='YS'),
            'y': y.values
        })
        
        # Add regressors from feature set
        important_features = ['nuclear_risk', 'climate_risk', 'biosecurity_risk', 
                            'technology_risk', 'geopolitical_risk']
        
        for feature in important_features:
            if feature in X.columns:
                prophet_data[feature] = X[feature].values
                self.regressors.append(feature)
        
        # Add regressors to model
        for regressor in self.regressors:
            self.model.add_regressor(regressor)
        
        # Train model
        self.model.fit(prophet_data)
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with the Prophet model"""
        # Create future dataframe
        future_data = pd.DataFrame({
            'ds': [pd.Timestamp.now() + timedelta(days=i*365) for i in range(len(X))]
        })
        
        # Add regressors
        for regressor in self.regressors:
            if regressor in X.columns:
                future_data[regressor] = X[regressor].values
            else:
                future_data[regressor] = X.iloc[:, 0].values  # Use first available feature
        
        forecast = self.model.predict(future_data)
        predictions = forecast['yhat'].values
        return predictions


class NeuralNetworkModel(BaseModel):
    """Deep neural network for time series prediction"""
    
    def __init__(self):
        super().__init__('neural_network', 'regression', '1.0')
        self.logger = get_logger(f'models.{self.model_name}')
        self.model = None
        self.scaler = RobustScaler()
        self.history = None
    
    def train(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, float]:
        """Train neural network model"""
        if not TENSORFLOW_AVAILABLE:
            # Fallback to sklearn MLPRegressor
            return self._train_sklearn_mlp(X, y)
        
        self.logger.info(f"Training {self.model_name} model with TensorFlow")
        
        try:
            # Scale features and target
            X_scaled = self.scaler.fit_transform(X)
            y_scaled = (y - y.mean()) / y.std()
            self.y_mean = y.mean()
            self.y_std = y.std()
            
            # Split data
            train_size = int(0.8 * len(X_scaled))
            X_train, X_val = X_scaled[:train_size], X_scaled[train_size:]
            y_train, y_val = y_scaled[:train_size], y_scaled[train_size:]
            
            # Build model
            self.model = keras.Sequential([
                layers.Dense(128, activation='relu', input_shape=(X.shape[1],)),
                layers.Dropout(0.3),
                layers.Dense(64, activation='relu'),
                layers.Dropout(0.2),
                layers.Dense(32, activation='relu'),
                layers.Dropout(0.1),
                layers.Dense(16, activation='relu'),
                layers.Dense(1)
            ])
            
            # Compile model
            self.model.compile(
                optimizer=keras.optimizers.Adam(learning_rate=0.001),
                loss='mse',
                metrics=['mae']
            )
            
            # Callbacks
            early_stopping = keras.callbacks.EarlyStopping(
                monitor='val_loss', patience=20, restore_best_weights=True
            )
            
            reduce_lr = keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss', factor=0.5, patience=10, min_lr=0.0001
            )
            
            # Train model
            self.history = self.model.fit(
                X_train, y_train,
                validation_data=(X_val, y_val) if len(X_val) > 0 else None,
                epochs=200,
                batch_size=min(8, len(X_train)),
                callbacks=[early_stopping, reduce_lr],
                verbose=0
            )
            
            # Calculate metrics
            train_pred_scaled = self.model.predict(X_train, verbose=0).flatten()
            train_pred = train_pred_scaled * self.y_std + self.y_mean
            
            if len(X_val) > 0:
                val_pred_scaled = self.model.predict(X_val, verbose=0).flatten()
                val_pred = val_pred_scaled * self.y_std + self.y_mean
            else:
                val_pred = train_pred
                y_val = y_train
            
            metrics = {
                'train_rmse': np.sqrt(mean_squared_error(y_train * self.y_std + self.y_mean, train_pred)),
                'train_mae': mean_absolute_error(y_train * self.y_std + self.y_mean, train_pred),
                'train_r2': r2_score(y_train * self.y_std + self.y_mean, train_pred),
                'val_rmse': np.sqrt(mean_squared_error(y_val * self.y_std + self.y_mean, val_pred)) if len(X_val) > 0 else 0.0,
                'val_mae': mean_absolute_error(y_val * self.y_std + self.y_mean, val_pred) if len(X_val) > 0 else 0.0,
                'val_r2': r2_score(y_val * self.y_std + self.y_mean, val_pred) if len(X_val) > 0 else 0.0
            }
            
            self.is_trained = True
            self.num_features = X.shape[1]
            self.training_metrics = metrics
            
            self.logger.info(f"Model training completed: {metrics}")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Model training failed: {e}")
            raise e
    
    def _train_sklearn_mlp(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, float]:
        """Fallback training with sklearn MLPRegressor"""
        self.logger.info("Training with sklearn MLPRegressor (TensorFlow not available)")
        
        try:
            # Scale features
            X_scaled = pd.DataFrame(
                self.scaler.fit_transform(X), 
                columns=X.columns, 
                index=X.index
            )
            
            # Configure MLP
            self.model = MLPRegressor(
                hidden_layer_sizes=(100, 50, 25),
                activation='relu',
                solver='adam',
                alpha=0.001,
                learning_rate='adaptive',
                max_iter=1000,
                early_stopping=True,
                validation_fraction=0.2,
                random_state=42
            )
            
            # Train model
            self.model.fit(X_scaled, y)
            
            # Calculate metrics
            train_pred = self.model.predict(X_scaled)
            
            # Time series cross-validation
            tscv = TimeSeriesSplit(n_splits=3)
            cv_scores = cross_val_score(
                self.model, X_scaled, y, 
                cv=tscv, scoring='neg_root_mean_squared_error'
            )
            
            metrics = {
                'train_rmse': np.sqrt(mean_squared_error(y, train_pred)),
                'train_mae': mean_absolute_error(y, train_pred),
                'train_r2': r2_score(y, train_pred),
                'cv_rmse': -cv_scores.mean(),
                'cv_rmse_std': cv_scores.std()
            }
            
            self.is_trained = True
            self.num_features = X.shape[1]
            self.training_metrics = metrics
            self.tensorflow_model = False
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"sklearn MLP training failed: {e}")
            raise e
    
    def _create_model(self) -> Any:
        """Create the underlying neural network model"""
        if not TENSORFLOW_AVAILABLE:
            # Create sklearn MLPRegressor as fallback
            self.tensorflow_model = False
            return MLPRegressor(
                hidden_layer_sizes=(100, 50, 25),
                activation='relu',
                solver='adam',
                alpha=0.001,
                learning_rate='adaptive',
                max_iter=1000,
                early_stopping=True,
                validation_fraction=0.2,
                random_state=42
            )
        else:
            # Create TensorFlow/Keras model
            self.tensorflow_model = True
            return None  # Will be created in _fit_model when we know input shape
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the neural network model to training data"""
        if not TENSORFLOW_AVAILABLE:
            # sklearn model
            X_scaled = pd.DataFrame(
                self.scaler.fit_transform(X), 
                columns=X.columns, 
                index=X.index
            )
            self.model.fit(X_scaled, y)
        else:
            # TensorFlow model - create and train
            # Scale features and target
            X_scaled = self.scaler.fit_transform(X)
            y_scaled = (y - y.mean()) / y.std()
            self.y_mean = y.mean()
            self.y_std = y.std()
            
            # Build model with known input shape
            self.model = keras.Sequential([
                layers.Dense(128, activation='relu', input_shape=(X.shape[1],)),
                layers.Dropout(0.3),
                layers.Dense(64, activation='relu'),
                layers.Dropout(0.2),
                layers.Dense(32, activation='relu'),
                layers.Dropout(0.1),
                layers.Dense(16, activation='relu'),
                layers.Dense(1)
            ])
            
            # Compile model
            self.model.compile(
                optimizer=keras.optimizers.Adam(learning_rate=0.001),
                loss='mse',
                metrics=['mae']
            )
            
            # Split data for validation
            train_size = int(0.8 * len(X_scaled))
            X_train, X_val = X_scaled[:train_size], X_scaled[train_size:]
            y_train, y_val = y_scaled[:train_size], y_scaled[train_size:]
            
            # Callbacks
            early_stopping = keras.callbacks.EarlyStopping(
                monitor='val_loss', patience=20, restore_best_weights=True
            )
            
            reduce_lr = keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss', factor=0.5, patience=10, min_lr=0.0001
            )
            
            # Train model
            self.history = self.model.fit(
                X_train, y_train,
                validation_data=(X_val, y_val) if len(X_val) > 0 else None,
                epochs=200,
                batch_size=min(8, len(X_train)),
                callbacks=[early_stopping, reduce_lr],
                verbose=0
            )
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with the neural network model"""
        X_scaled = self.scaler.transform(X)
        
        if not TENSORFLOW_AVAILABLE or not self.tensorflow_model:
            # sklearn model
            predictions = self.model.predict(X_scaled)
        else:
            # TensorFlow model
            pred_scaled = self.model.predict(X_scaled, verbose=0).flatten()
            predictions = pred_scaled * self.y_std + self.y_mean
        
        return predictions

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        try:
            return self._predict_model(X)
            
        except Exception as e:
            self.logger.error(f"Prediction failed: {e}")
            raise e
    
    def save_model(self, filepath: str):
        """Save model to file"""
        if hasattr(self, 'tensorflow_model') and not self.tensorflow_model:
            # sklearn model
            super().save_model(filepath)
        else:
            # TensorFlow model - save separately
            model_data = {
                'model_name': self.model_name,
                'model_type': self.model_type,
                'version': self.version,
                'is_trained': self.is_trained,
                'num_features': self.num_features,
                'training_metrics': self.training_metrics,
                'scaler': self.scaler,
                'y_mean': getattr(self, 'y_mean', 0),
                'y_std': getattr(self, 'y_std', 1)
            }
            
            # Save model architecture and weights
            if self.model is not None:
                tf_model_path = filepath.replace('.joblib', '_tf_model')
                self.model.save(tf_model_path)
                model_data['tf_model_path'] = tf_model_path
            
            joblib.dump(model_data, filepath)
            self.logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """Load model from file"""
        try:
            model_data = joblib.load(filepath)
            
            self.model_name = model_data['model_name']
            self.model_type = model_data['model_type']
            self.version = model_data['version']
            self.is_trained = model_data['is_trained']
            self.num_features = model_data['num_features']
            self.training_metrics = model_data['training_metrics']
            self.scaler = model_data['scaler']
            
            # Load TensorFlow model if available
            if 'tf_model_path' in model_data and TENSORFLOW_AVAILABLE:
                self.model = keras.models.load_model(model_data['tf_model_path'])
                self.y_mean = model_data.get('y_mean', 0)
                self.y_std = model_data.get('y_std', 1)
            else:
                # sklearn model
                self.model = model_data.get('model')
                self.tensorflow_model = False
            
            self.logger.info(f"Model loaded from {filepath}")
            
        except Exception as e:
            self.logger.error(f"Failed to load model: {e}")
            raise e


class AdvancedEnsembleModel(BaseModel):
    """Advanced ensemble combining multiple model types"""
    
    def __init__(self):
        super().__init__('advanced_ensemble', 'regression', '1.0')
        self.logger = get_logger(f'models.{self.model_name}')
        self.base_models = {}
        self.model_weights = {}
        self.meta_model = None
        self.scaler = StandardScaler()
    
    def train(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, float]:
        """Train advanced ensemble model"""
        self.logger.info(f"Training {self.model_name} with multiple base models")
        
        try:
            # Initialize base models
            self.base_models = {
                'xgboost': XGBoostTimeSeriesModel() if XGBOOST_AVAILABLE else None,
                'neural_net': NeuralNetworkModel(),
                'gradient_boost': self._create_gradient_boost_model(),
                'extra_trees': self._create_extra_trees_model()
            }
            
            # Remove unavailable models
            self.base_models = {k: v for k, v in self.base_models.items() if v is not None}
            
            # Train base models and collect predictions
            base_predictions = pd.DataFrame(index=X.index)
            base_metrics = {}
            
            for name, model in self.base_models.items():
                try:
                    self.logger.info(f"Training base model: {name}")
                    metrics = model.train(X, y)
                    base_metrics[name] = metrics
                    
                    # Get out-of-fold predictions for meta-learning
                    predictions = self._get_oof_predictions(model, X, y)
                    base_predictions[name] = predictions
                    
                except Exception as e:
                    self.logger.warning(f"Failed to train {name}: {e}")
                    if name in self.base_models:
                        del self.base_models[name]
            
            if len(self.base_models) == 0:
                raise ValueError("No base models could be trained")
            
            # Train meta-model (simple weighted average for now)
            self._train_meta_model(base_predictions, y)
            
            # Calculate ensemble metrics
            ensemble_pred = self.predict(X)
            
            metrics = {
                'train_rmse': np.sqrt(mean_squared_error(y, ensemble_pred)),
                'train_mae': mean_absolute_error(y, ensemble_pred),
                'train_r2': r2_score(y, ensemble_pred),
                'num_base_models': len(self.base_models),
                'base_model_metrics': base_metrics
            }
            
            self.is_trained = True
            self.num_features = X.shape[1]
            self.training_metrics = metrics
            
            self.logger.info(f"Advanced ensemble training completed: {metrics}")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Ensemble training failed: {e}")
            raise e
    
    def _create_gradient_boost_model(self) -> BaseModel:
        """Create gradient boosting base model"""
        class GradientBoostWrapper(BaseModel):
            def __init__(self):
                super().__init__('gradient_boost_wrapper', 'regression', '1.0')
                self.model = GradientBoostingRegressor(
                    n_estimators=100,
                    max_depth=4,
                    learning_rate=0.1,
                    random_state=42
                )
                self.scaler = StandardScaler()
            
            def train(self, X, y):
                X_scaled = self.scaler.fit_transform(X)
                self.model.fit(X_scaled, y)
                self.is_trained = True
                pred = self.model.predict(X_scaled)
                return {
                    'train_rmse': np.sqrt(mean_squared_error(y, pred)),
                    'train_r2': r2_score(y, pred)
                }
            
            def predict(self, X):
                X_scaled = self.scaler.transform(X)
                return self.model.predict(X_scaled)
        
        return GradientBoostWrapper()
    
    def _create_extra_trees_model(self) -> BaseModel:
        """Create extra trees base model"""
        class ExtraTreesWrapper(BaseModel):
            def __init__(self):
                super().__init__('extra_trees_wrapper', 'regression', '1.0')
                self.model = ExtraTreesRegressor(
                    n_estimators=100,
                    max_depth=6,
                    random_state=42,
                    n_jobs=-1
                )
                self.scaler = StandardScaler()
            
            def train(self, X, y):
                X_scaled = self.scaler.fit_transform(X)
                self.model.fit(X_scaled, y)
                self.is_trained = True
                pred = self.model.predict(X_scaled)
                return {
                    'train_rmse': np.sqrt(mean_squared_error(y, pred)),
                    'train_r2': r2_score(y, pred)
                }
            
            def predict(self, X):
                X_scaled = self.scaler.transform(X)
                return self.model.predict(X_scaled)
        
        return ExtraTreesWrapper()
    
    def _get_oof_predictions(self, model: BaseModel, X: pd.DataFrame, y: pd.Series) -> pd.Series:
        """Get out-of-fold predictions for meta-learning"""
        from sklearn.model_selection import TimeSeriesSplit
        
        tscv = TimeSeriesSplit(n_splits=3)
        oof_pred = np.zeros(len(y))
        
        for train_idx, val_idx in tscv.split(X):
            X_train_fold = X.iloc[train_idx]
            y_train_fold = y.iloc[train_idx]
            X_val_fold = X.iloc[val_idx]
            
            # Create new model instance for fold
            fold_model = type(model)()
            fold_model.train(X_train_fold, y_train_fold)
            
            # Predict validation fold
            oof_pred[val_idx] = fold_model.predict(X_val_fold)
        
        return pd.Series(oof_pred, index=X.index)
    
    def _train_meta_model(self, base_predictions: pd.DataFrame, y: pd.Series):
        """Train meta-model for ensemble combination"""
        # For simplicity, use performance-based weighting
        weights = {}
        total_weight = 0
        
        for col in base_predictions.columns:
            # Calculate inverse RMSE as weight (better models get higher weight)
            rmse = np.sqrt(mean_squared_error(y, base_predictions[col]))
            weight = 1.0 / (rmse + 1e-6)  # Add small epsilon to avoid division by zero
            weights[col] = weight
            total_weight += weight
        
        # Normalize weights
        self.model_weights = {k: v / total_weight for k, v in weights.items()}
        self.logger.info(f"Model weights: {self.model_weights}")
    
    def _create_model(self) -> Any:
        """Create the ensemble model structure"""
        # For ensemble, we don't create a single model but manage multiple base models
        return {}
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the ensemble model to training data"""
        # The actual fitting is done in the train method
        # This is just a placeholder to satisfy the abstract method requirement
        pass
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with the ensemble model"""
        predictions = np.zeros(len(X))
        
        for name, model in self.base_models.items():
            if model.is_trained:
                pred = model.predict(X)
                weight = self.model_weights.get(name, 0)
                predictions += pred * weight
        
        return predictions
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make ensemble predictions"""
        if not self.is_trained:
            raise ValueError("Ensemble model not trained")
        
        try:
            return self._predict_model(X)
            
        except Exception as e:
            self.logger.error(f"Ensemble prediction failed: {e}")
            raise e


# Factory functions
def create_enhanced_models() -> Dict[str, BaseModel]:
    """Create all available enhanced models"""
    models = {
        'neural_network': NeuralNetworkModel(),
        'advanced_ensemble': AdvancedEnsembleModel()
    }
    
    if XGBOOST_AVAILABLE:
        models['xgboost_ts'] = XGBoostTimeSeriesModel()
    
    if PROPHET_AVAILABLE:
        models['prophet_ts'] = ProphetTimeSeriesModel()
    
    return models