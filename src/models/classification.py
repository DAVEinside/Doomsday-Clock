"""
Classification Models for Doomsday Clock Predictor
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.utils import class_weight
import warnings
warnings.filterwarnings('ignore')

from .base import BaseModel, ModelPredictionError


class ClockDirectionClassifier(BaseModel):
    """Classifies the direction of next Doomsday Clock movement"""
    
    def __init__(self, model_type: str = "random_forest", version: str = "1.0"):
        super().__init__(f"direction_classifier_{model_type}", "classification", version)
        self.model_type_name = model_type
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.class_weights = None
    
    def _create_model(self) -> Any:
        """Create classification model based on type"""
        if self.model_type_name == "random_forest":
            return RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=2,
                min_samples_leaf=1,
                class_weight='balanced',
                random_state=42
            )
        elif self.model_type_name == "logistic":
            return LogisticRegression(
                class_weight='balanced',
                random_state=42,
                max_iter=1000
            )
        elif self.model_type_name == "svm":
            return SVC(
                class_weight='balanced',
                random_state=42,
                probability=True  # Enable probability estimates
            )
        else:
            raise ValueError(f"Unknown model type: {self.model_type_name}")
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the classification model"""
        # Handle target encoding
        if y.dtype == 'object' or pd.api.types.is_categorical_dtype(y):
            y_encoded = self.label_encoder.fit_transform(y.astype(str))
        else:
            # Assume numeric target, create direction labels
            y_encoded = self._create_direction_labels(y)
            y_encoded = self.label_encoder.fit_transform(y_encoded)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X.fillna(0))
        
        # Calculate class weights
        self.class_weights = class_weight.compute_class_weight(
            'balanced',
            classes=np.unique(y_encoded),
            y=y_encoded
        )
        
        # Train the model
        self.model.fit(X_scaled, y_encoded)
        
        self.logger.info(f"Trained {self.model_type_name} classifier with {len(np.unique(y_encoded))} classes")
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make classification predictions"""
        X_scaled = self.scaler.transform(X.fillna(0))
        
        # Return class probabilities if available
        if hasattr(self.model, 'predict_proba'):
            return self.model.predict_proba(X_scaled)
        else:
            # Convert class predictions to one-hot encoding
            class_pred = self.model.predict(X_scaled)
            n_classes = len(self.label_encoder.classes_)
            proba = np.zeros((len(class_pred), n_classes))
            for i, pred in enumerate(class_pred):
                proba[i, pred] = 1.0
            return proba
    
    def _create_direction_labels(self, y: pd.Series) -> List[str]:
        """Create direction labels from numeric changes"""
        labels = []
        for val in y:
            if pd.isna(val):
                labels.append('unknown')
            elif val < -0.1:
                labels.append('closer')
            elif val > 0.1:
                labels.append('further')
            else:
                labels.append('unchanged')
        return labels
    
    def predict_direction(self, X: pd.DataFrame) -> Dict[str, Any]:
        """Predict clock movement direction with probabilities"""
        if not self.is_trained:
            raise ModelPredictionError("Model not trained")
        
        probabilities = self._predict_model(X)
        
        # Get class predictions
        class_indices = np.argmax(probabilities, axis=1)
        class_predictions = self.label_encoder.inverse_transform(class_indices)
        
        # Get confidence scores
        confidence_scores = np.max(probabilities, axis=1)
        
        result = {
            'predictions': class_predictions,
            'probabilities': probabilities,
            'confidence': confidence_scores,
            'class_labels': self.label_encoder.classes_.tolist()
        }
        
        return result
    
    def _calculate_prediction_confidence(self, X: pd.DataFrame) -> Optional[float]:
        """Calculate prediction confidence for classification"""
        if 'val_accuracy' in self.training_metrics:
            return self.training_metrics['val_accuracy']
        elif 'train_accuracy' in self.training_metrics:
            return self.training_metrics['train_accuracy']
        else:
            return 0.7  # Default moderate confidence


class RiskLevelClassifier(BaseModel):
    """Classifies current risk level based on features"""
    
    def __init__(self, model_type: str = "random_forest", version: str = "1.0"):
        super().__init__(f"risk_classifier_{model_type}", "classification", version)
        self.model_type_name = model_type
        self.scaler = StandardScaler()
        self.risk_thresholds = [0, 2, 5, 10, np.inf]  # Critical, High, Medium, Low
        self.risk_labels = ['Critical', 'High', 'Medium', 'Low']
    
    def _create_model(self) -> Any:
        """Create risk classification model"""
        if self.model_type_name == "random_forest":
            return RandomForestClassifier(
                n_estimators=100,
                max_depth=8,
                min_samples_split=3,
                min_samples_leaf=2,
                class_weight='balanced',
                random_state=42
            )
        elif self.model_type_name == "logistic":
            return LogisticRegression(
                class_weight='balanced',
                random_state=42,
                max_iter=1000
            )
        else:
            return RandomForestClassifier(
                n_estimators=100,
                class_weight='balanced',
                random_state=42
            )
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit the risk classification model"""
        # Create risk level labels from minutes to midnight
        risk_labels = self._minutes_to_risk_level(y)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X.fillna(0))
        
        # Train the model
        self.model.fit(X_scaled, risk_labels)
        
        self.logger.info(f"Trained risk classifier with labels: {set(risk_labels)}")
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make risk level predictions"""
        X_scaled = self.scaler.transform(X.fillna(0))
        
        if hasattr(self.model, 'predict_proba'):
            return self.model.predict_proba(X_scaled)
        else:
            class_pred = self.model.predict(X_scaled)
            # Convert to one-hot encoding
            n_classes = len(self.risk_labels)
            proba = np.zeros((len(class_pred), n_classes))
            label_to_idx = {label: i for i, label in enumerate(self.risk_labels)}
            for i, pred in enumerate(class_pred):
                if pred in label_to_idx:
                    proba[i, label_to_idx[pred]] = 1.0
            return proba
    
    def _minutes_to_risk_level(self, minutes: pd.Series) -> List[str]:
        """Convert minutes to midnight to risk level categories"""
        risk_levels = []
        for val in minutes:
            if pd.isna(val):
                risk_levels.append('Medium')  # Default
            elif val <= 2:
                risk_levels.append('Critical')
            elif val <= 5:
                risk_levels.append('High')
            elif val <= 10:
                risk_levels.append('Medium')
            else:
                risk_levels.append('Low')
        return risk_levels
    
    def predict_risk_level(self, X: pd.DataFrame) -> Dict[str, Any]:
        """Predict risk level with probabilities"""
        if not self.is_trained:
            raise ModelPredictionError("Model not trained")
        
        probabilities = self._predict_model(X)
        
        # Get class predictions
        class_indices = np.argmax(probabilities, axis=1)
        class_predictions = [self.risk_labels[i] for i in class_indices]
        
        # Get confidence scores
        confidence_scores = np.max(probabilities, axis=1)
        
        result = {
            'predictions': class_predictions,
            'probabilities': probabilities,
            'confidence': confidence_scores,
            'risk_levels': self.risk_labels
        }
        
        return result


class AnomalyDetectionClassifier(BaseModel):
    """Detects anomalous patterns that might indicate significant events"""
    
    def __init__(self, contamination: float = 0.1, version: str = "1.0"):
        super().__init__("anomaly_detector", "classification", version)
        self.contamination = contamination
        self.scaler = StandardScaler()
    
    def _create_model(self) -> Any:
        """Create anomaly detection model"""
        from sklearn.ensemble import IsolationForest
        return IsolationForest(
            contamination=self.contamination,
            random_state=42,
            n_estimators=100
        )
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit anomaly detection model"""
        # Scale features
        X_scaled = self.scaler.fit_transform(X.fillna(0))
        
        # Fit unsupervised model
        self.model.fit(X_scaled)
        
        # Calculate anomaly scores for training data
        anomaly_scores = self.model.decision_function(X_scaled)
        self.anomaly_threshold = np.percentile(anomaly_scores, self.contamination * 100)
        
        self.logger.info(f"Trained anomaly detector with contamination={self.contamination}")
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Predict anomalies"""
        X_scaled = self.scaler.transform(X.fillna(0))
        
        # Get anomaly scores
        anomaly_scores = self.model.decision_function(X_scaled)
        
        # Convert to binary predictions (1 = normal, -1 = anomaly)
        predictions = self.model.predict(X_scaled)
        
        # Convert to probabilities (higher score = more normal)
        # Normalize scores to [0, 1] range
        min_score = anomaly_scores.min()
        max_score = anomaly_scores.max()
        if max_score > min_score:
            normalized_scores = (anomaly_scores - min_score) / (max_score - min_score)
        else:
            normalized_scores = np.ones_like(anomaly_scores) * 0.5
        
        # Create probability matrix [anomaly_prob, normal_prob]
        proba = np.zeros((len(predictions), 2))
        for i, (pred, score) in enumerate(zip(predictions, normalized_scores)):
            if pred == 1:  # Normal
                proba[i] = [1 - score, score]
            else:  # Anomaly
                proba[i] = [score, 1 - score]
        
        return proba
    
    def detect_anomalies(self, X: pd.DataFrame) -> Dict[str, Any]:
        """Detect anomalies with scores"""
        if not self.is_trained:
            raise ModelPredictionError("Model not trained")
        
        X_scaled = self.scaler.transform(X.fillna(0))
        
        # Get predictions and scores
        predictions = self.model.predict(X_scaled)
        anomaly_scores = self.model.decision_function(X_scaled)
        
        # Convert predictions to boolean (True = anomaly)
        is_anomaly = predictions == -1
        
        result = {
            'is_anomaly': is_anomaly,
            'anomaly_scores': anomaly_scores,
            'threshold': self.anomaly_threshold,
            'anomaly_probability': 1 / (1 + np.exp(anomaly_scores))  # Sigmoid transformation
        }
        
        return result


class MultiClassClockPredictor(BaseModel):
    """Multi-class predictor combining different classification tasks"""
    
    def __init__(self, version: str = "1.0"):
        super().__init__("multiclass_predictor", "classification", version)
        
        self.direction_classifier = ClockDirectionClassifier("random_forest")
        self.risk_classifier = RiskLevelClassifier("random_forest")
        self.anomaly_detector = AnomalyDetectionClassifier(contamination=0.15)
        
        self.classifiers = {
            'direction': self.direction_classifier,
            'risk_level': self.risk_classifier,
            'anomaly': self.anomaly_detector
        }
    
    def _create_model(self) -> Any:
        """Return the collection of classifiers"""
        return self.classifiers
    
    def _fit_model(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Fit all classification models"""
        self.logger.info("Training multi-class predictor")
        
        # Train direction classifier (if we have next direction labels)
        try:
            if 'next_direction' in X.columns:
                direction_target = X['next_direction']
                feature_cols = [col for col in X.columns if not col.startswith('next_')]
                X_features = X[feature_cols]
            else:
                # Use y changes to create direction labels
                direction_target = y.diff().shift(-1)  # Next change
                X_features = X
            
            self.direction_classifier.train(X_features, direction_target, validation_split=0.0)
            self.logger.info("Direction classifier trained successfully")
        except Exception as e:
            self.logger.warning(f"Failed to train direction classifier: {e}")
        
        # Train risk level classifier
        try:
            self.risk_classifier.train(X_features, y, validation_split=0.0)
            self.logger.info("Risk level classifier trained successfully")
        except Exception as e:
            self.logger.warning(f"Failed to train risk level classifier: {e}")
        
        # Train anomaly detector
        try:
            self.anomaly_detector.train(X_features, y, validation_split=0.0)
            self.logger.info("Anomaly detector trained successfully")
        except Exception as e:
            self.logger.warning(f"Failed to train anomaly detector: {e}")
    
    def _predict_model(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with all classifiers"""
        results = {}
        
        # Direction prediction
        try:
            if self.direction_classifier.is_trained:
                direction_result = self.direction_classifier.predict_direction(X)
                results['direction'] = direction_result
        except Exception as e:
            self.logger.warning(f"Direction prediction failed: {e}")
        
        # Risk level prediction
        try:
            if self.risk_classifier.is_trained:
                risk_result = self.risk_classifier.predict_risk_level(X)
                results['risk_level'] = risk_result
        except Exception as e:
            self.logger.warning(f"Risk level prediction failed: {e}")
        
        # Anomaly detection
        try:
            if self.anomaly_detector.is_trained:
                anomaly_result = self.anomaly_detector.detect_anomalies(X)
                results['anomaly'] = anomaly_result
        except Exception as e:
            self.logger.warning(f"Anomaly detection failed: {e}")
        
        # Return combined results as a structured array
        return results
    
    def predict_comprehensive(self, X: pd.DataFrame) -> Dict[str, Any]:
        """Make comprehensive predictions"""
        if not any(classifier.is_trained for classifier in self.classifiers.values()):
            raise ModelPredictionError("No classifiers are trained")
        
        results = self._predict_model(X)
        
        # Combine results into comprehensive prediction
        comprehensive_result = {
            'timestamp': pd.Timestamp.now(),
            'num_samples': len(X),
            'predictions': results
        }
        
        # Calculate overall confidence
        confidences = []
        for task_results in results.values():
            if isinstance(task_results, dict) and 'confidence' in task_results:
                confidences.extend(task_results['confidence'])
        
        if confidences:
            comprehensive_result['overall_confidence'] = np.mean(confidences)
        else:
            comprehensive_result['overall_confidence'] = 0.5
        
        return comprehensive_result
    
    def get_info(self) -> Dict[str, Any]:
        """Get information about all classifiers"""
        base_info = super().get_info()
        
        classifier_info = {}
        for name, classifier in self.classifiers.items():
            classifier_info[name] = classifier.get_info()
        
        base_info['classifiers'] = classifier_info
        return base_info