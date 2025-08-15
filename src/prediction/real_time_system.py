"""
Real-Time Prediction System for Doomsday Clock Predictor

Integrates real data collection, enhanced ML models, and generates actual predictions.
"""

import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import logging
from pathlib import Path

from ..collectors.real_data_integration import RealDataIntegrator, EnhancedDataProcessor
from ..models.enhanced_models import create_enhanced_models
from ..processors.feature_engineering import FeatureEngineeringPipeline
from ..database.connection import DatabaseManager
from ..utils import get_logger


class RealTimePredictionSystem:
    """Main system for real-time Doomsday Clock predictions"""
    
    def __init__(self, db_manager: DatabaseManager = None):
        self.logger = get_logger('real_time_prediction')
        self.db_manager = db_manager or DatabaseManager()
        
        # Initialize components
        self.data_integrator = RealDataIntegrator()
        self.data_processor = EnhancedDataProcessor()
        self.feature_pipeline = FeatureEngineeringPipeline()
        
        # Models
        self.models = create_enhanced_models()
        self.best_model = None
        self.model_performance = {}
        
        # Prediction cache
        self.prediction_cache = {}
        self.cache_timestamp = None
        self.cache_duration = timedelta(hours=1)  # Cache predictions for 1 hour
        
        # System state
        self.is_initialized = False
        self.last_update = None
    
    async def initialize(self):
        """Initialize the prediction system"""
        self.logger.info("Initializing Real-Time Prediction System")
        
        try:
            # Load historical data for model training
            await self._load_historical_data()
            
            # Train/load models
            await self._initialize_models()
            
            # Select best model
            self._select_best_model()
            
            self.is_initialized = True
            self.logger.info("Real-Time Prediction System initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize prediction system: {e}")
            raise e
    
    async def _load_historical_data(self):
        """Load historical data for model training"""
        try:
            self.logger.info("Loading historical Doomsday Clock data")
            
            # Get historical data from database
            with self.db_manager.get_session() as session:
                from ..database.models import DoomsdayClockHistory
                
                historical_records = session.query(DoomsdayClockHistory).order_by(
                    DoomsdayClockHistory.year
                ).all()
                
                if not historical_records:
                    raise ValueError("No historical data found in database")
                
                # Convert to DataFrame
                self.historical_data = pd.DataFrame([
                    {
                        'year': record.year,
                        'minutes_to_midnight': record.minutes_to_midnight,
                        'change_from_previous': record.change_from_previous or 0,
                        'date_announced': record.date_announced
                    }
                    for record in historical_records
                ])
                
                self.logger.info(f"Loaded {len(self.historical_data)} historical records")
                
        except Exception as e:
            self.logger.error(f"Failed to load historical data: {e}")
            raise e
    
    async def _initialize_models(self):
        """Initialize and train models"""
        try:
            self.logger.info("Initializing machine learning models")
            
            # Generate features from historical data
            features_df = await self._generate_features()
            
            if len(features_df) < 5:
                self.logger.warning("Limited historical data - using simplified model training")
            
            # Prepare training data
            target = features_df['minutes_to_midnight']
            
            # Filter out non-numeric columns and target column
            exclude_columns = ['minutes_to_midnight', 'year', 'date_announced']
            numeric_columns = features_df.select_dtypes(include=[np.number]).columns
            feature_columns = [col for col in numeric_columns 
                             if col not in exclude_columns]
            
            X = features_df[feature_columns].fillna(0)
            y = target
            
            # Store feature columns for consistent prediction
            self.training_feature_columns = feature_columns
            
            self.logger.info(f"Training models with {len(X)} samples and {len(feature_columns)} features")
            
            # Train models - use list() to avoid dictionary size change during iteration
            model_names = list(self.models.keys())
            for name in model_names:
                try:
                    self.logger.info(f"Training model: {name}")
                    
                    model = self.models[name]
                    # Train model
                    metrics = model.train(X, y)
                    self.model_performance[name] = metrics
                    
                    self.logger.info(f"Model {name} trained successfully: RMSE={metrics.get('train_rmse', 0):.3f}")
                    
                except Exception as e:
                    self.logger.warning(f"Failed to train model {name}: {e}")
                    if name in self.models:
                        del self.models[name]
            
            if not self.models:
                raise ValueError("No models could be trained successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize models: {e}")
            raise e
    
    async def _generate_features(self) -> pd.DataFrame:
        """Generate features from historical and current data"""
        try:
            # Start with historical data
            base_features = self.historical_data.copy()
            
            # Collect current real data
            real_data = self.data_integrator.collect_all_real_data()
            
            # Process real data into risk scores
            current_risks = self.data_processor.process_real_data(real_data)
            
            # Add current risk scores to each historical row (for training)
            for risk_name, risk_value in current_risks.items():
                base_features[risk_name] = risk_value
            
            # Generate temporal and composite features manually (simplified)
            features_df = self._create_simple_features(base_features)
            
            return features_df
            
        except Exception as e:
            self.logger.error(f"Failed to generate features: {e}")
            raise e
    
    def _create_simple_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create simplified features for the real-time system"""
        try:
            features_df = data.copy()
            
            # Ensure we have a proper index
            if 'year' in features_df.columns:
                features_df['year_idx'] = features_df['year']
            
            # Basic temporal features
            features_df['decade'] = (features_df['year'] // 10) * 10
            features_df['years_since_start'] = features_df['year'] - features_df['year'].min()
            
            # Change and direction features
            if 'change_from_previous' in features_df.columns:
                features_df['minutes_change'] = features_df['change_from_previous']
                features_df['direction'] = np.where(
                    features_df['change_from_previous'] < 0, -1,
                    np.where(features_df['change_from_previous'] > 0, 1, 0)
                )
            else:
                features_df['minutes_change'] = 0
                features_df['direction'] = 0
            
            # Risk interaction features
            risk_cols = [col for col in features_df.columns if col.endswith('_risk')]
            if len(risk_cols) >= 2:
                features_df['total_risk_pressure'] = features_df[risk_cols].sum(axis=1)
                features_df['avg_risk_pressure'] = features_df[risk_cols].mean(axis=1)
                features_df['max_risk_pressure'] = features_df[risk_cols].max(axis=1)
                
                # Create some interaction features
                if 'nuclear_risk' in risk_cols and 'geopolitical_risk' in risk_cols:
                    features_df['nuclear_geopolitical_interaction'] = (
                        features_df['nuclear_risk'] * features_df['geopolitical_risk']
                    )
                
                if 'climate_risk' in risk_cols and 'technology_risk' in risk_cols:
                    features_df['climate_technology_interaction'] = (
                        features_df['climate_risk'] * features_df['technology_risk']
                    )
            
            # Distance from extreme values
            if 'minutes_to_midnight' in features_df.columns:
                features_df['distance_from_min'] = (
                    features_df['minutes_to_midnight'] - features_df['minutes_to_midnight'].min()
                )
                features_df['distance_from_max'] = (
                    features_df['minutes_to_midnight'].max() - features_df['minutes_to_midnight']
                )
            
            # Simple trend features (if we have enough data)
            if len(features_df) >= 5 and 'minutes_to_midnight' in features_df.columns:
                # 3-year trend
                features_df['trend_3y'] = features_df['minutes_to_midnight'].rolling(
                    window=min(3, len(features_df)), min_periods=1
                ).apply(lambda x: np.polyfit(range(len(x)), x, 1)[0] if len(x) > 1 else 0)
                
                # 5-year trend
                features_df['trend_5y'] = features_df['minutes_to_midnight'].rolling(
                    window=min(5, len(features_df)), min_periods=1
                ).apply(lambda x: np.polyfit(range(len(x)), x, 1)[0] if len(x) > 1 else 0)
            
            # Fill any NaN values
            features_df = features_df.fillna(0)
            
            self.logger.info(f"Created {len(features_df.columns)} simple features")
            return features_df
            
        except Exception as e:
            self.logger.error(f"Failed to create simple features: {e}")
            raise e
    
    def _select_best_model(self):
        """Select the best performing model"""
        if not self.model_performance:
            self.logger.warning("No model performance data available")
            return
        
        # Select model with lowest validation RMSE, fallback to train RMSE
        best_score = float('inf')
        best_model_name = None
        
        for name, metrics in self.model_performance.items():
            score = metrics.get('val_rmse', metrics.get('train_rmse', float('inf')))
            if score < best_score:
                best_score = score
                best_model_name = name
        
        if best_model_name:
            self.best_model = best_model_name
            self.logger.info(f"Selected best model: {best_model_name} (RMSE: {best_score:.3f})")
        else:
            self.logger.warning("Could not select best model")
    
    async def generate_prediction(self, steps_ahead: int = 1, 
                                model_name: str = None,
                                force_refresh: bool = False) -> Dict[str, Any]:
        """Generate real-time prediction"""
        if not self.is_initialized:
            await self.initialize()
        
        # Check cache
        cache_key = f"{model_name or 'best'}_{steps_ahead}"
        if (not force_refresh and 
            cache_key in self.prediction_cache and 
            self.cache_timestamp and 
            datetime.utcnow() - self.cache_timestamp < self.cache_duration):
            
            self.logger.info("Returning cached prediction")
            return self.prediction_cache[cache_key]
        
        try:
            self.logger.info(f"Generating prediction for {steps_ahead} steps ahead")
            
            # Use specified model or best model
            model_to_use = model_name or self.best_model
            if model_to_use not in self.models:
                raise ValueError(f"Model {model_to_use} not available")
            
            model = self.models[model_to_use]
            if not model.is_trained:
                raise ValueError(f"Model {model_to_use} is not trained")
            
            # Collect current real data
            real_data = self.data_integrator.collect_all_real_data()
            current_risks = self.data_processor.process_real_data(real_data)
            
            # Create prediction features
            prediction_features = await self._create_prediction_features(
                current_risks, steps_ahead
            )
            
            # Generate prediction
            prediction = model.predict(prediction_features)
            
            # Create comprehensive prediction result
            result = self._create_prediction_result(
                prediction, model_to_use, steps_ahead, current_risks, real_data
            )
            
            # Cache result
            self.prediction_cache[cache_key] = result
            self.cache_timestamp = datetime.utcnow()
            
            # Store in database
            await self._store_prediction(result)
            
            self.logger.info(f"Prediction generated: {prediction[0]:.2f} minutes to midnight")
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to generate prediction: {e}")
            raise e
    
    async def _create_prediction_features(self, current_risks: Dict[str, float], 
                                        steps_ahead: int) -> pd.DataFrame:
        """Create features for prediction"""
        try:
            # Get latest historical values
            latest_data = self.historical_data.iloc[-1:].copy()
            
            # Add current risk scores
            for risk_name, risk_value in current_risks.items():
                latest_data[risk_name] = risk_value
            
            # Project future year
            current_year = datetime.utcnow().year
            future_year = current_year + steps_ahead
            latest_data['year'] = future_year
            
            # Generate features using simplified approach
            features_df = self._create_simple_features(latest_data)
            
            # Use the same feature columns as training
            if hasattr(self, 'training_feature_columns'):
                # Ensure all training features are present, fill missing with 0
                for col in self.training_feature_columns:
                    if col not in features_df.columns:
                        features_df[col] = 0.0
                
                return features_df[self.training_feature_columns].fillna(0)
            else:
                # Fallback if training_feature_columns not set
                feature_columns = [col for col in features_df.columns 
                                 if col not in ['minutes_to_midnight', 'year', 'year_idx', 'date_announced']]
                return features_df[feature_columns].fillna(0)
            
        except Exception as e:
            self.logger.error(f"Failed to create prediction features: {e}")
            raise e
    
    def _create_prediction_result(self, prediction: np.ndarray, 
                                model_name: str, steps_ahead: int,
                                current_risks: Dict[str, float],
                                real_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive prediction result"""
        
        predicted_value = float(prediction[0])
        current_value = float(self.historical_data.iloc[-1]['minutes_to_midnight'])
        
        # Calculate confidence based on model performance
        model_metrics = self.model_performance.get(model_name, {})
        rmse = model_metrics.get('val_rmse', model_metrics.get('train_rmse', 1.0))
        confidence = max(0.1, min(0.95, 1.0 - (rmse / 5.0)))  # Scale RMSE to confidence
        
        # Determine risk level and direction
        risk_level = self._classify_risk_level(predicted_value)
        direction = 'stable'
        if predicted_value < current_value - 0.1:
            direction = 'improving'
        elif predicted_value > current_value + 0.1:
            direction = 'deteriorating'
        
        # Calculate change
        change = predicted_value - current_value
        
        result = {
            'prediction': {
                'minutes_to_midnight': predicted_value,
                'change_from_current': change,
                'direction': direction,
                'risk_level': risk_level,
                'confidence': confidence,
                'prediction_date': datetime.utcnow().isoformat(),
                'target_year': datetime.utcnow().year + steps_ahead,
                'steps_ahead': steps_ahead
            },
            'model_info': {
                'model_name': model_name,
                'model_performance': model_metrics,
                'all_models_performance': self.model_performance
            },
            'current_context': {
                'current_value': current_value,
                'last_update': self.historical_data.iloc[-1]['year'],
                'risk_factors': current_risks
            },
            'data_sources': {
                'nuclear_sources': len(real_data.get('nuclear', {}).get('arms_control_news', [])),
                'climate_sources': 1 if real_data.get('climate', {}).get('co2_levels') else 0,
                'biosecurity_sources': len(real_data.get('biosecurity', {}).get('disease_outbreaks', [])),
                'technology_sources': len(real_data.get('technology', {}).get('ai_developments', [])),
                'geopolitical_sources': len(real_data.get('geopolitical', {}).get('conflict_updates', [])),
                'total_data_points': sum([
                    len(real_data.get(domain, {}).get('arms_control_news', [])) +
                    len(real_data.get(domain, {}).get('disease_outbreaks', [])) +
                    len(real_data.get(domain, {}).get('ai_developments', [])) +
                    len(real_data.get(domain, {}).get('conflict_updates', []))
                    for domain in ['nuclear', 'biosecurity', 'technology', 'geopolitical']
                ])
            },
            'interpretation': self._generate_interpretation(
                predicted_value, current_value, risk_level, current_risks
            )
        }
        
        return result
    
    def _classify_risk_level(self, minutes_to_midnight: float) -> str:
        """Classify risk level based on minutes to midnight"""
        if minutes_to_midnight <= 2.0:
            return 'Critical'
        elif minutes_to_midnight <= 5.0:
            return 'High'
        elif minutes_to_midnight <= 10.0:
            return 'Medium' 
        else:
            return 'Low'
    
    def _generate_interpretation(self, predicted_value: float, current_value: float,
                               risk_level: str, current_risks: Dict[str, float]) -> Dict[str, Any]:
        """Generate human-readable interpretation of the prediction"""
        
        # Identify primary risk drivers
        risk_drivers = []
        for risk_name, risk_score in current_risks.items():
            if risk_score >= 7.0:
                risk_drivers.append(f"High {risk_name.replace('_', ' ')}")
            elif risk_score >= 5.0:
                risk_drivers.append(f"Moderate {risk_name.replace('_', ' ')}")
        
        # Generate trend description
        change = predicted_value - current_value
        if abs(change) < 0.1:
            trend = "remain stable"
        elif change > 0:
            trend = f"move closer to midnight by {change:.1f} minutes"
        else:
            trend = f"move away from midnight by {abs(change):.1f} minutes"
        
        # Generate summary
        summary = f"The Doomsday Clock is predicted to {trend}, "
        summary += f"resulting in a {risk_level.lower()} risk level at {predicted_value:.1f} minutes to midnight."
        
        if risk_drivers:
            summary += f" Primary risk factors include: {', '.join(risk_drivers[:3])}."
        
        return {
            'summary': summary,
            'trend_direction': 'deteriorating' if change > 0.1 else 'improving' if change < -0.1 else 'stable',
            'risk_level_description': self._get_risk_level_description(risk_level),
            'primary_risk_drivers': risk_drivers[:3],
            'historical_context': self._get_historical_context(predicted_value)
        }
    
    def _get_risk_level_description(self, risk_level: str) -> str:
        """Get description for risk level"""
        descriptions = {
            'Critical': 'Civilization faces acute existential threats requiring immediate global action',
            'High': 'Significant existential risks present, urgent coordinated response needed',
            'Medium': 'Moderate existential risks, sustained attention and action required',
            'Low': 'Manageable existential risks, continued vigilance important'
        }
        return descriptions.get(risk_level, 'Unknown risk level')
    
    def _get_historical_context(self, predicted_value: float) -> str:
        """Provide historical context for the prediction"""
        historical_values = self.historical_data['minutes_to_midnight'].values
        
        if predicted_value <= historical_values.min():
            return "This would be the closest to midnight in the Clock's history"
        elif predicted_value >= historical_values.max():
            return "This would be the furthest from midnight in recent history"
        else:
            # Find closest historical values
            closest_years = []
            for _, row in self.historical_data.iterrows():
                if abs(row['minutes_to_midnight'] - predicted_value) < 0.5:
                    closest_years.append(str(int(row['year'])))
            
            if closest_years:
                return f"Similar to levels seen in {', '.join(closest_years)}"
            else:
                return "Within the historical range of Clock settings"
    
    async def _store_prediction(self, prediction_result: Dict[str, Any]):
        """Store prediction in database"""
        try:
            with self.db_manager.get_session() as session:
                from ..database.models import ModelPredictions
                
                prediction_record = ModelPredictions(
                    model_name=prediction_result['model_info']['model_name'],
                    prediction_date=datetime.utcnow(),
                    target_year=prediction_result['prediction']['target_year'],
                    predicted_minutes=prediction_result['prediction']['minutes_to_midnight'],
                    confidence_score=prediction_result['prediction']['confidence'],
                    risk_level=prediction_result['prediction']['risk_level'],
                    input_features=str(prediction_result['current_context']['risk_factors']),
                    metadata=str(prediction_result)
                )
                
                session.add(prediction_record)
                session.commit()
                
                self.logger.info("Prediction stored in database")
                
        except Exception as e:
            self.logger.warning(f"Failed to store prediction: {e}")
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        return {
            'system_info': {
                'is_initialized': self.is_initialized,
                'last_update': self.last_update.isoformat() if self.last_update else None,
                'cache_timestamp': self.cache_timestamp.isoformat() if self.cache_timestamp else None
            },
            'models': {
                'total_models': len(self.models),
                'trained_models': len([m for m in self.models.values() if m.is_trained]),
                'best_model': self.best_model,
                'model_performance': self.model_performance
            },
            'data': {
                'historical_records': len(self.historical_data) if hasattr(self, 'historical_data') else 0,
                'cached_predictions': len(self.prediction_cache)
            }
        }
    
    async def refresh_models(self):
        """Refresh models with latest data"""
        self.logger.info("Refreshing models with latest data")
        
        try:
            # Clear cache
            self.prediction_cache.clear()
            self.cache_timestamp = None
            
            # Re-initialize models
            await self._initialize_models()
            self._select_best_model()
            
            self.last_update = datetime.utcnow()
            self.logger.info("Models refreshed successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to refresh models: {e}")
            raise e


# Factory function
def create_prediction_system(db_manager: DatabaseManager = None) -> RealTimePredictionSystem:
    """Create and configure real-time prediction system"""
    return RealTimePredictionSystem(db_manager)