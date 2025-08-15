"""
Time Series Forecasting Models for Doomsday Clock Predictor
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

from .base import BaseModel, ModelPredictionError


class ARIMATimeSeriesModel(BaseModel):
    """ARIMA-like time series model using regression approach"""
    
    def __init__(self, order: Tuple[int, int, int] = (2, 1, 2), version: str = "1.0"):
        super().__init__("arima_regressor", "regression", version)
        self.order = order  # (p, d, q) - AR, differencing, MA terms
        self.scaler = StandardScaler()
        self.lookback_window = max(order[0], order[2], 3)
    
    def _create_model(self) -> Any:
        """Create ARIMA-like regression model"""
        # Use Ridge regression for stability
        return Ridge(alpha=1.0, random_state=42)
    
    def _prepare_arima_features(self, y: pd.Series) -> pd.DataFrame:
        """Create ARIMA-like features from time series"""
        features = pd.DataFrame(index=y.index)
        
        # AR terms (autoregressive)
        p = self.order[0]
        for i in range(1, p + 1):
            features[f'ar_{i}'] = y.shift(i)
        
        # Differencing
        d = self.order[1]
        if d > 0:
            y_diff = y.copy()
            for i in range(d):
                y_diff = y_diff.diff()
            features['differenced'] = y_diff
        
        # MA terms (moving averages as proxy)
        q = self.order[2]
        for i in range(1, q + 1):
            features[f'ma_{i}'] = y.rolling(window=i, min_periods=1).mean()
        
        # Add trend component
        features['trend'] = np.arange(len(y))
        
        # Add seasonal components (assuming yearly patterns)
        if len(y) >= 3:
            features['seasonal_3y'] = y.shift(3) if len(y) > 3 else y.mean()
            features['seasonal_5y'] = y.shift(5) if len(y) > 5 else y.mean()
        
        return features
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the ARIMA-like model"""
        # Create time series features
        ts_features = self._prepare_arima_features(y)
        
        # Combine with external features
        if not X.empty:
            combined_features = pd.concat([X, ts_features], axis=1)
        else:
            combined_features = ts_features
        
        # Remove rows with NaN values
        valid_mask = ~combined_features.isnull().any(axis=1) & ~y.isnull()
        X_clean = combined_features[valid_mask]
        y_clean = y[valid_mask]
        
        if len(X_clean) < 3:
            raise ModelPredictionError("Insufficient data for ARIMA model training")
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X_clean)
        
        # Train the model
        self.model.fit(X_scaled, y_clean)
        
        # Store the last known values for prediction
        self.last_values = y.dropna().tail(self.lookback_window).values
        self.last_features = X_clean.tail(1)
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with the ARIMA-like model"""
        if X.empty:
            # If no external features, create dummy DataFrame
            X = pd.DataFrame(index=range(1))
        
        predictions = []
        
        for i in range(len(X)):
            # Create time series features for this prediction
            # Use the last known values and previous predictions
            current_values = list(self.last_values) if hasattr(self, 'last_values') else [2.0] * self.lookback_window
            
            # Create features
            ts_features = pd.DataFrame(index=[0])
            
            # AR terms
            p = self.order[0]
            for j in range(1, p + 1):
                if len(current_values) >= j:
                    ts_features[f'ar_{j}'] = current_values[-j]
                else:
                    ts_features[f'ar_{j}'] = 2.0  # Default value
            
            # Differencing
            if self.order[1] > 0:
                if len(current_values) >= 2:
                    ts_features['differenced'] = current_values[-1] - current_values[-2]
                else:
                    ts_features['differenced'] = 0.0
            
            # MA terms
            q = self.order[2]
            for j in range(1, q + 1):
                window_size = min(j, len(current_values))
                if window_size > 0:
                    ts_features[f'ma_{j}'] = np.mean(current_values[-window_size:])
                else:
                    ts_features[f'ma_{j}'] = 2.0
            
            # Trend
            ts_features['trend'] = len(current_values) + i
            
            # Seasonal
            if len(current_values) >= 3:
                ts_features['seasonal_3y'] = current_values[-3] if len(current_values) >= 3 else current_values[-1]
            else:
                ts_features['seasonal_3y'] = 2.0
                
            if len(current_values) >= 5:
                ts_features['seasonal_5y'] = current_values[-5] if len(current_values) >= 5 else current_values[-1]
            else:
                ts_features['seasonal_5y'] = 2.0
            
            # Combine with external features
            if not X.iloc[[i]].empty and len(X.columns) > 0:
                # Match feature names from training
                external_features = X.iloc[[i]].copy()
                # Only use features that were in training
                if hasattr(self, 'last_features') and not self.last_features.empty:
                    training_ext_features = [col for col in self.last_features.columns if col not in ts_features.columns]
                    for col in training_ext_features:
                        if col in external_features.columns:
                            ts_features[col] = external_features[col].iloc[0]
                        else:
                            ts_features[col] = 0.0  # Default value
            
            # Ensure we have all the features from training
            if hasattr(self, 'last_features') and not self.last_features.empty:
                for col in self.last_features.columns:
                    if col not in ts_features.columns:
                        ts_features[col] = 0.0
                
                # Reorder columns to match training
                ts_features = ts_features.reindex(columns=self.last_features.columns, fill_value=0.0)
            
            # Scale features
            features_scaled = self.scaler.transform(ts_features)
            
            # Make prediction
            pred = self.model.predict(features_scaled)[0]
            predictions.append(pred)
            
            # Update current values for next prediction
            current_values.append(pred)
            if len(current_values) > self.lookback_window:
                current_values.pop(0)
        
        return np.array(predictions)


class RandomForestTimeSeriesModel(BaseModel):
    """Random Forest model adapted for time series forecasting"""
    
    def __init__(self, n_estimators: int = 100, lookback_window: int = 5, version: str = "1.0"):
        super().__init__("random_forest_ts", "regression", version)
        self.n_estimators = n_estimators
        self.lookback_window = lookback_window
    
    def _create_model(self) -> Any:
        """Create Random Forest model"""
        return RandomForestRegressor(
            n_estimators=self.n_estimators,
            max_depth=10,
            min_samples_split=2,
            min_samples_leaf=1,
            random_state=42
        )
    
    def _create_lagged_features(self, y: pd.Series, X: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
        """Create lagged features for time series"""
        features_list = []
        
        # Add lagged target values
        for lag in range(1, self.lookback_window + 1):
            lagged = y.shift(lag)
            features_list.append(lagged.to_frame(f'target_lag_{lag}'))
        
        # Add rolling statistics
        for window in [2, 3, 5]:
            if window <= len(y):
                rolling_mean = y.rolling(window=window, min_periods=1).mean()
                rolling_std = y.rolling(window=window, min_periods=1).std()
                features_list.append(rolling_mean.to_frame(f'target_rolling_mean_{window}'))
                features_list.append(rolling_std.to_frame(f'target_rolling_std_{window}'))
        
        # Add trend features
        features_list.append(pd.DataFrame({
            'time_index': np.arange(len(y)),
            'time_index_squared': np.arange(len(y)) ** 2
        }, index=y.index))
        
        # Add external features if available
        if not X.empty:
            # Add lagged external features
            for col in X.columns:
                for lag in range(1, min(3, len(X)) + 1):
                    lagged_ext = X[col].shift(lag)
                    features_list.append(lagged_ext.to_frame(f'{col}_lag_{lag}'))
        
        # Combine all features
        combined_features = pd.concat(features_list, axis=1)
        
        # Remove rows with too many NaN values
        valid_mask = combined_features.isnull().sum(axis=1) < (len(combined_features.columns) * 0.5)
        combined_features = combined_features[valid_mask]
        y_aligned = y[valid_mask]
        
        # Fill remaining NaN values
        combined_features = combined_features.fillna(method='ffill').fillna(0)
        
        return combined_features, y_aligned
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the Random Forest model"""
        # Create lagged features
        X_lagged, y_aligned = self._create_lagged_features(y, X)
        
        if len(X_lagged) < 3:
            raise ModelPredictionError("Insufficient data for Random Forest training")
        
        # Train the model
        self.model.fit(X_lagged, y_aligned)
        
        # Store information needed for prediction
        self.training_features = X_lagged.columns.tolist()
        self.last_values = y.dropna().tail(self.lookback_window).values
        self.last_external_features = X.tail(self.lookback_window) if not X.empty else pd.DataFrame()
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with Random Forest model"""
        if not hasattr(self, 'training_features'):
            raise ModelPredictionError("Model not properly trained")
        
        predictions = []
        current_target_values = list(self.last_values) if hasattr(self, 'last_values') else [2.0] * self.lookback_window
        current_external = self.last_external_features.copy() if hasattr(self, 'last_external_features') and not self.last_external_features.empty else pd.DataFrame()
        
        for i in range(len(X) if not X.empty else 1):
            # Create feature vector for this prediction
            feature_dict = {}
            
            # Target lag features
            for lag in range(1, self.lookback_window + 1):
                if len(current_target_values) >= lag:
                    feature_dict[f'target_lag_{lag}'] = current_target_values[-lag]
                else:
                    feature_dict[f'target_lag_{lag}'] = 2.0
            
            # Rolling statistics
            for window in [2, 3, 5]:
                window_size = min(window, len(current_target_values))
                if window_size > 0:
                    feature_dict[f'target_rolling_mean_{window}'] = np.mean(current_target_values[-window_size:])
                    feature_dict[f'target_rolling_std_{window}'] = np.std(current_target_values[-window_size:]) if window_size > 1 else 0.0
                else:
                    feature_dict[f'target_rolling_mean_{window}'] = 2.0
                    feature_dict[f'target_rolling_std_{window}'] = 0.0
            
            # Time features
            feature_dict['time_index'] = len(current_target_values) + i
            feature_dict['time_index_squared'] = (len(current_target_values) + i) ** 2
            
            # External feature lags
            if not X.empty and not current_external.empty:
                for col in current_external.columns:
                    for lag in range(1, min(3, len(current_external)) + 1):
                        feature_name = f'{col}_lag_{lag}'
                        if len(current_external) >= lag:
                            feature_dict[feature_name] = current_external[col].iloc[-lag]
                        else:
                            feature_dict[feature_name] = 0.0
            
            # Create feature vector with all training features
            feature_vector = []
            for feature_name in self.training_features:
                feature_vector.append(feature_dict.get(feature_name, 0.0))
            
            # Make prediction
            pred = self.model.predict([feature_vector])[0]
            predictions.append(pred)
            
            # Update values for next prediction
            current_target_values.append(pred)
            if len(current_target_values) > self.lookback_window:
                current_target_values.pop(0)
            
            # Update external features if provided
            if not X.empty and i < len(X):
                new_external_row = X.iloc[[i]]
                if not current_external.empty:
                    current_external = pd.concat([current_external.tail(self.lookback_window - 1), new_external_row])
                else:
                    current_external = new_external_row
        
        return np.array(predictions)
    
    def _calculate_prediction_confidence(self, X: pd.DataFrame) -> Optional[float]:
        """Calculate prediction confidence using tree variance"""
        try:
            if hasattr(self.model, 'estimators_'):
                # Get predictions from all trees
                tree_predictions = []
                for i in range(len(X) if not X.empty else 1):
                    # This is a simplified confidence calculation
                    # In practice, you'd want to create the same features as in _predict_model
                    pass
                
                # Return confidence based on training R² for now
                return super()._calculate_prediction_confidence(X)
            else:
                return super()._calculate_prediction_confidence(X)
        except:
            return super()._calculate_prediction_confidence(X)


class LinearTrendModel(BaseModel):
    """Simple linear trend model for baseline comparison"""
    
    def __init__(self, version: str = "1.0"):
        super().__init__("linear_trend", "regression", version)
    
    def _create_model(self) -> Any:
        """Create linear regression model"""
        return LinearRegression()
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit linear trend model"""
        # Create time-based features
        features = pd.DataFrame({
            'time': np.arange(len(y)),
            'time_squared': np.arange(len(y)) ** 2
        })
        
        # Add external features if available
        if not X.empty:
            features = pd.concat([features, X], axis=1)
        
        # Fill any NaN values
        features = features.fillna(method='ffill').fillna(0)
        
        self.model.fit(features, y)
        self.last_time_index = len(y)
        self.last_external_features = X.tail(1) if not X.empty else pd.DataFrame()
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with linear trend model"""
        predictions = []
        
        for i in range(len(X) if not X.empty else 1):
            # Create features for this prediction
            features = pd.DataFrame({
                'time': [self.last_time_index + i],
                'time_squared': [(self.last_time_index + i) ** 2]
            })
            
            # Add external features if available
            if not X.empty and i < len(X):
                external_row = X.iloc[[i]]
                features = pd.concat([features, external_row], axis=1)
            elif hasattr(self, 'last_external_features') and not self.last_external_features.empty:
                # Use last known external features
                last_external = self.last_external_features.copy()
                last_external.index = features.index
                features = pd.concat([features, last_external], axis=1)
            
            # Fill any missing features with 0
            for col in self.model.feature_names_in_:
                if col not in features.columns:
                    features[col] = 0.0
            
            # Reorder columns to match training
            features = features.reindex(columns=self.model.feature_names_in_, fill_value=0.0)
            
            pred = self.model.predict(features)[0]
            predictions.append(pred)
        
        return np.array(predictions)


class EnsembleTimeSeriesModel(BaseModel):
    """Ensemble of multiple time series models"""
    
    def __init__(self, models: List[BaseModel] = None, weights: List[float] = None, version: str = "1.0"):
        super().__init__("ensemble_ts", "regression", version)
        
        if models is None:
            self.models = [
                ARIMATimeSeriesModel(),
                RandomForestTimeSeriesModel(n_estimators=50),
                LinearTrendModel()
            ]
        else:
            self.models = models
        
        if weights is None:
            self.weights = [1.0 / len(self.models)] * len(self.models)
        else:
            self.weights = weights
            
        self.model_performances = {}
    
    def _create_model(self) -> Any:
        """Return the ensemble (models are already created)"""
        return self.models
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train all models in the ensemble"""
        self.model_performances = {}
        
        for i, model in enumerate(self.models):
            try:
                self.logger.info(f"Training ensemble model {i+1}/{len(self.models)}: {model.model_name}")
                
                # Train the model
                metrics = model.train(X, y, validation_split=0.0, cv_folds=0)
                
                # Store performance for dynamic weighting
                self.model_performances[i] = metrics
                
            except Exception as e:
                self.logger.warning(f"Failed to train model {model.model_name}: {e}")
                self.model_performances[i] = {'train_r2': 0.0}
        
        # Update weights based on performance
        self._update_weights_by_performance()
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make ensemble predictions"""
        all_predictions = []
        valid_weights = []
        
        for i, model in enumerate(self.models):
            try:
                if model.is_trained:
                    pred = model._predict_model(X)
                    all_predictions.append(pred)
                    valid_weights.append(self.weights[i])
                else:
                    self.logger.warning(f"Model {model.model_name} not trained, skipping")
            except Exception as e:
                self.logger.warning(f"Prediction failed for {model.model_name}: {e}")
        
        if not all_predictions:
            raise ModelPredictionError("No valid predictions from ensemble models")
        
        # Normalize weights
        if valid_weights:
            total_weight = sum(valid_weights)
            valid_weights = [w / total_weight for w in valid_weights]
        
        # Weighted average of predictions
        ensemble_pred = np.zeros_like(all_predictions[0])
        for pred, weight in zip(all_predictions, valid_weights):
            ensemble_pred += pred * weight
        
        return ensemble_pred
    
    def _update_weights_by_performance(self):
        """Update model weights based on training performance"""
        # Use R² scores to determine weights
        r2_scores = []
        for i in range(len(self.models)):
            perf = self.model_performances.get(i, {})
            r2 = perf.get('train_r2', perf.get('val_r2', 0.0))
            r2_scores.append(max(0, r2))  # Ensure non-negative
        
        if sum(r2_scores) > 0:
            # Softmax-like weighting
            exp_scores = [np.exp(score * 2) for score in r2_scores]  # Amplify differences
            total_exp = sum(exp_scores)
            self.weights = [score / total_exp for score in exp_scores]
        
        self.logger.info(f"Updated ensemble weights: {[f'{w:.3f}' for w in self.weights]}")
    
    def _calculate_prediction_confidence(self, X: pd.DataFrame) -> Optional[float]:
        """Calculate ensemble prediction confidence"""
        # Average the confidence of individual models
        confidences = []
        for model in self.models:
            if model.is_trained:
                try:
                    conf = model._calculate_prediction_confidence(X)
                    if conf is not None:
                        confidences.append(conf)
                except:
                    pass
        
        if confidences:
            return np.mean(confidences)
        else:
            return super()._calculate_prediction_confidence(X)
    
    def get_info(self) -> Dict[str, Any]:
        """Get ensemble information"""
        base_info = super().get_info()
        
        model_info = []
        for i, model in enumerate(self.models):
            model_info.append({
                'name': model.model_name,
                'weight': self.weights[i],
                'is_trained': model.is_trained,
                'performance': self.model_performances.get(i, {})
            })
        
        base_info['ensemble_models'] = model_info
        return base_info