"""
Feature Engineering for Doomsday Clock Predictor

Creates temporal features, composite indices, and ML-ready datasets from historical data.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import json
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.decomposition import PCA

from ..database import get_db_session, DoomsdayClockHistory, RiskFactorHistory, FeatureStore
from ..utils import get_logger, log_performance
from ..config import get_settings
import warnings
warnings.filterwarnings('ignore')


class FeatureEngineeringError(Exception):
    """Raised when feature engineering fails"""
    pass


class TemporalFeatureEngine:
    """Creates time-based features from historical data"""
    
    def __init__(self):
        self.logger = get_logger('feature_engineering.temporal')
        self.settings = get_settings()
        self.rolling_windows = self.settings.get('features.rolling_windows', [7, 30, 90, 365])
        self.lag_periods = self.settings.get('features.lag_periods', [1, 7, 30, 90])
    
    def extract_temporal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract temporal features from time series data"""
        self.logger.info("Extracting temporal features from historical data")
        
        # Ensure datetime index
        if 'year' in df.columns:
            df['date'] = pd.to_datetime(df['year'], format='%Y')
            df = df.set_index('date').sort_index()
        
        features_df = df.copy()
        
        # 1. Basic temporal features
        features_df['year'] = features_df.index.year
        features_df['decade'] = (features_df.index.year // 10) * 10
        features_df['years_since_start'] = features_df.index.year - features_df.index.year.min()
        
        # 2. Clock movement features
        if 'minutes_to_midnight' in features_df.columns:
            # Direction of change
            features_df['minutes_change'] = features_df['minutes_to_midnight'].diff()
            features_df['direction'] = np.where(
                features_df['minutes_change'] < 0, -1,  # Closer to midnight
                np.where(features_df['minutes_change'] > 0, 1, 0)  # Further from midnight
            )
            
            # Cumulative changes
            features_df['cumulative_change'] = features_df['minutes_change'].fillna(0).cumsum()
            
            # Time since last change
            change_mask = features_df['minutes_change'] != 0
            features_df['time_since_last_change'] = (
                features_df.index.to_series().groupby(change_mask.cumsum()).cumcount()
            )
            
            # Volatility measures
            for window in [3, 5, 10]:
                if len(features_df) >= window:
                    features_df[f'volatility_{window}y'] = (
                        features_df['minutes_to_midnight'].rolling(window).std()
                    )
        
        # 3. Trend features
        if len(features_df) >= 3:
            # Linear trend over different periods
            for window in [3, 5, 10]:
                if len(features_df) >= window:
                    trend_col = f'trend_{window}y'
                    features_df[trend_col] = 0.0
                    
                    for i in range(window-1, len(features_df)):
                        y_vals = features_df['minutes_to_midnight'].iloc[i-window+1:i+1].values
                        x_vals = np.arange(len(y_vals))
                        if len(y_vals) > 1:
                            slope = np.polyfit(x_vals, y_vals, 1)[0]
                            features_df.iloc[i, features_df.columns.get_loc(trend_col)] = slope
        
        # 4. Acceleration features (second derivative)
        if 'minutes_change' in features_df.columns:
            features_df['acceleration'] = features_df['minutes_change'].diff()
        
        # 5. Distance from extreme values
        if 'minutes_to_midnight' in features_df.columns:
            features_df['distance_from_min'] = (
                features_df['minutes_to_midnight'] - features_df['minutes_to_midnight'].min()
            )
            features_df['distance_from_max'] = (
                features_df['minutes_to_midnight'].max() - features_df['minutes_to_midnight']
            )
        
        self.logger.info(f"Generated {len(features_df.columns)} temporal features")
        return features_df
    
    def create_lag_features(self, df: pd.DataFrame, target_col: str) -> pd.DataFrame:
        """Create lagged versions of target variable"""
        features_df = df.copy()
        
        for lag in self.lag_periods:
            lag_col = f'{target_col}_lag_{lag}'
            if lag < len(df):
                features_df[lag_col] = features_df[target_col].shift(lag)
        
        return features_df
    
    def create_rolling_features(self, df: pd.DataFrame, target_col: str) -> pd.DataFrame:
        """Create rolling statistics features"""
        features_df = df.copy()
        
        for window in self.rolling_windows:
            if window <= len(df):
                prefix = f'{target_col}_rolling_{window}'
                
                # Rolling statistics
                rolling = features_df[target_col].rolling(window=window, min_periods=1)
                features_df[f'{prefix}_mean'] = rolling.mean()
                features_df[f'{prefix}_std'] = rolling.std()
                features_df[f'{prefix}_min'] = rolling.min()
                features_df[f'{prefix}_max'] = rolling.max()
                features_df[f'{prefix}_median'] = rolling.median()
                
                # Rolling changes
                features_df[f'{prefix}_change'] = (
                    features_df[target_col] - features_df[f'{prefix}_mean']
                )
        
        return features_df


class RiskIndexCalculator:
    """Calculates composite risk indices from historical events"""
    
    def __init__(self):
        self.logger = get_logger('feature_engineering.risk_indices')
        
        # Risk event weights (based on historical impact analysis)
        self.risk_weights = {
            'nuclear': {
                'nuclear arms race': 0.9,
                'nuclear test': 0.8,
                'nuclear threats': 0.9,
                'nuclear proliferation': 0.8,
                'arms control': -0.6,  # Positive for humanity
                'nuclear cooperation': -0.5,
                'nuclear modernization': 0.7,
                'nuclear facility attacks': 0.9,
                'nuclear blackmail': 0.8
            },
            'climate': {
                'climate change': 0.8,
                'extreme weather': 0.7,
                'climate tipping points': 0.9,
                'emissions': 0.6,
                'climate action': -0.5,
                'climate commitments': -0.4,
                'fossil fuel expansion': 0.7,
                'climate emergency': 0.9
            },
            'biosecurity': {
                'pandemic': 0.9,
                'outbreak': 0.7,
                'bioterrorism': 0.8,
                'lab safety': 0.6,
                'preparedness gaps': 0.7,
                'biosafety': -0.4
            },
            'technology': {
                'ai': 0.6,
                'autonomous weapons': 0.8,
                'cyber': 0.6,
                'disinformation': 0.5,
                'deepfakes': 0.5,
                'technology risks': 0.7
            },
            'geopolitical': {
                'war': 0.9,
                'conflict': 0.7,
                'tensions': 0.6,
                'diplomacy': -0.4,
                'cooperation': -0.5,
                'arms race': 0.8,
                'nuclear war': 1.0
            }
        }
    
    def calculate_risk_scores(self, risk_events: Dict[str, List[str]]) -> Dict[str, float]:
        """Calculate risk scores for each domain based on events"""
        risk_scores = {}
        
        for domain, events in risk_events.items():
            if not events:
                risk_scores[domain] = 0.0
                continue
            
            domain_weights = self.risk_weights.get(domain, {})
            total_score = 0.0
            event_count = 0
            
            for event in events:
                event_lower = event.lower()
                
                # Find matching keywords and apply weights
                for keyword, weight in domain_weights.items():
                    if keyword in event_lower:
                        total_score += weight
                        event_count += 1
                        break
                else:
                    # Default weight for unmatched events
                    total_score += 0.5
                    event_count += 1
            
            # Normalize by event count and scale to 0-10
            if event_count > 0:
                avg_score = total_score / event_count
                # Convert to 0-10 scale (assuming weights are roughly -1 to 1)
                risk_scores[domain] = max(0, min(10, (avg_score + 1) * 5))
            else:
                risk_scores[domain] = 0.0
        
        return risk_scores
    
    def calculate_composite_index(self, risk_scores: Dict[str, float]) -> float:
        """Calculate overall composite risk index"""
        # Domain weights for overall index
        domain_weights = {
            'nuclear': 0.35,      # Highest weight - existential threat
            'climate': 0.25,      # Major long-term threat
            'geopolitical': 0.20, # Affects all other risks
            'technology': 0.12,   # Emerging threat
            'biosecurity': 0.08   # Periodic but severe threat
        }
        
        weighted_sum = 0.0
        total_weight = 0.0
        
        for domain, score in risk_scores.items():
            weight = domain_weights.get(domain, 0.1)
            weighted_sum += score * weight
            total_weight += weight
        
        if total_weight > 0:
            return weighted_sum / total_weight
        return 0.0


class FeatureEngineeringPipeline:
    """Main feature engineering pipeline"""
    
    def __init__(self):
        self.logger = get_logger('feature_engineering.pipeline')
        self.temporal_engine = TemporalFeatureEngine()
        self.risk_calculator = RiskIndexCalculator()
    
    def load_historical_data(self) -> pd.DataFrame:
        """Load historical data from database"""
        with get_db_session() as session:
            # Get clock history with risk factors
            query = session.query(
                DoomsdayClockHistory.year,
                DoomsdayClockHistory.date_announced,
                DoomsdayClockHistory.minutes_to_midnight,
                DoomsdayClockHistory.change_from_previous,
                DoomsdayClockHistory.reason_summary,
                RiskFactorHistory.nuclear_events,
                RiskFactorHistory.climate_events,
                RiskFactorHistory.biosecurity_events,
                RiskFactorHistory.technology_events,
                RiskFactorHistory.geopolitical_events
            ).join(
                RiskFactorHistory,
                DoomsdayClockHistory.id == RiskFactorHistory.clock_event_id
            ).order_by(DoomsdayClockHistory.year)
            
            data = []
            for row in query.all():
                # Parse event JSON strings
                events = {}
                for domain in ['nuclear', 'climate', 'biosecurity', 'technology', 'geopolitical']:
                    events_json = getattr(row, f'{domain}_events')
                    try:
                        events[domain] = json.loads(events_json) if events_json else []
                    except json.JSONDecodeError:
                        events[domain] = []
                
                # Calculate risk scores
                risk_scores = self.risk_calculator.calculate_risk_scores(events)
                composite_index = self.risk_calculator.calculate_composite_index(risk_scores)
                
                data.append({
                    'year': row.year,
                    'date_announced': row.date_announced,
                    'minutes_to_midnight': row.minutes_to_midnight,
                    'change_from_previous': row.change_from_previous or 0,
                    'reason_summary': row.reason_summary or '',
                    'nuclear_risk': risk_scores.get('nuclear', 0),
                    'climate_risk': risk_scores.get('climate', 0),
                    'biosecurity_risk': risk_scores.get('biosecurity', 0),
                    'technology_risk': risk_scores.get('technology', 0),
                    'geopolitical_risk': risk_scores.get('geopolitical', 0),
                    'composite_risk': composite_index,
                    **events  # Include raw events for analysis
                })
            
            return pd.DataFrame(data)
    
    def create_features(self, save_to_db: bool = True) -> pd.DataFrame:
        """Create comprehensive feature set"""
        start_time = datetime.now()
        self.logger.info("Starting feature engineering pipeline")
        
        # Load historical data
        df = self.load_historical_data()
        if df.empty:
            raise FeatureEngineeringError("No historical data available")
        
        self.logger.info(f"Loaded {len(df)} historical records")
        
        # 1. Create temporal features
        features_df = self.temporal_engine.extract_temporal_features(df)
        
        # 2. Create lag features for key variables
        for col in ['minutes_to_midnight', 'composite_risk']:
            if col in features_df.columns:
                features_df = self.temporal_engine.create_lag_features(features_df, col)
        
        # 3. Create rolling features
        for col in ['minutes_to_midnight', 'composite_risk']:
            if col in features_df.columns:
                features_df = self.temporal_engine.create_rolling_features(features_df, col)
        
        # 4. Create interaction features
        features_df = self._create_interaction_features(features_df)
        
        # 5. Create target variables for ML
        features_df = self._create_target_variables(features_df)
        
        # 6. Clean and validate features
        features_df = self._clean_features(features_df)
        
        # 7. Save to database if requested
        if save_to_db:
            try:
                self._save_features_to_db(features_df)
            except Exception as e:
                self.logger.error(f"Failed to save features to database: {e}")
                # Continue without saving to database
                pass
        
        duration = (datetime.now() - start_time).total_seconds()
        log_performance('feature_engineering', duration, 
                       features=len(features_df.columns), samples=len(features_df))
        
        self.logger.info(f"Feature engineering completed: {len(features_df.columns)} features, "
                        f"{len(features_df)} samples")
        
        return features_df
    
    def _create_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create interaction features between risk domains"""
        features_df = df.copy()
        
        risk_cols = ['nuclear_risk', 'climate_risk', 'biosecurity_risk', 
                    'technology_risk', 'geopolitical_risk']
        
        # Risk interactions (multiplicative)
        risk_pairs = [
            ('nuclear_risk', 'geopolitical_risk'),  # Nuclear tensions
            ('climate_risk', 'geopolitical_risk'),  # Climate conflicts
            ('technology_risk', 'nuclear_risk'),    # Tech-enabled nuclear risks
            ('biosecurity_risk', 'technology_risk') # Bio-tech risks
        ]
        
        for risk1, risk2 in risk_pairs:
            if risk1 in features_df.columns and risk2 in features_df.columns:
                interaction_name = f'{risk1}_{risk2}_interaction'
                features_df[interaction_name] = features_df[risk1] * features_df[risk2]
        
        # Total risk pressure
        available_risks = [col for col in risk_cols if col in features_df.columns]
        if available_risks:
            features_df['total_risk_pressure'] = features_df[available_risks].sum(axis=1)
            features_df['avg_risk_pressure'] = features_df[available_risks].mean(axis=1)
            features_df['max_risk_pressure'] = features_df[available_risks].max(axis=1)
        
        return features_df
    
    def _create_target_variables(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create target variables for machine learning"""
        features_df = df.copy()
        
        # 1. Future clock position (regression target)
        features_df['next_minutes'] = features_df['minutes_to_midnight'].shift(-1)
        
        # 2. Direction of next change (classification target)
        if 'minutes_change' in features_df.columns:
            next_change = features_df['minutes_change'].shift(-1)
            features_df['next_direction'] = np.where(
                next_change < -0.1, 'closer',
                np.where(next_change > 0.1, 'further', 'unchanged')
            )
        
        # 3. Magnitude of change (regression target)
        features_df['next_change_magnitude'] = abs(features_df['minutes_change'].shift(-1))
        
        # 4. Time to next change (regression target) 
        features_df['years_to_next_change'] = features_df['time_since_last_change'].shift(-1)
        
        # 5. Risk level categories (classification target)
        if 'minutes_to_midnight' in features_df.columns:
            # Create risk categories as numeric codes instead of categorical
            risk_categories = []
            for val in features_df['minutes_to_midnight']:
                if pd.isna(val):
                    risk_categories.append(2)  # Medium as default
                elif val <= 2:
                    risk_categories.append(0)  # Critical
                elif val <= 5:
                    risk_categories.append(1)  # High
                elif val <= 10:
                    risk_categories.append(2)  # Medium
                else:
                    risk_categories.append(3)  # Low
            
            features_df['risk_category'] = risk_categories
        
        return features_df
    
    def _clean_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and validate feature data"""
        features_df = df.copy()
        
        # Remove infinite values
        features_df = features_df.replace([np.inf, -np.inf], np.nan)
        
        # Fill NaN values strategically
        numeric_cols = features_df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if col.endswith('_mean') or col.endswith('_median'):
                # Forward fill for rolling means/medians
                features_df[col] = features_df[col].fillna(method='ffill')
            elif col.endswith('_std') or col.endswith('_volatility'):
                # Fill volatility measures with 0
                features_df[col] = features_df[col].fillna(0)
            elif 'lag_' in col:
                # Don't fill lag features (preserve missing for early periods)
                pass
            else:
                # Forward fill other numeric features
                features_df[col] = features_df[col].fillna(method='ffill')
        
        # Drop features with too many missing values (>50%)
        missing_threshold = 0.5
        cols_to_drop = []
        for col in features_df.columns:
            missing_ratio = features_df[col].isnull().sum() / len(features_df)
            if missing_ratio > missing_threshold:
                cols_to_drop.append(col)
        
        if cols_to_drop:
            self.logger.info(f"Dropping {len(cols_to_drop)} features with >50% missing values")
            features_df = features_df.drop(columns=cols_to_drop)
        
        return features_df
    
    def _save_features_to_db(self, df: pd.DataFrame):
        """Save features to the database"""
        self.logger.info("Saving features to database")
        
        with get_db_session() as session:
            # Clear existing features
            session.query(FeatureStore).delete()
            
            for idx, row in df.iterrows():
                feature_date = row.get('date_announced', datetime(row['year'], 1, 1))
                
                for col in df.columns:
                    if col in ['date_announced', 'year', 'reason_summary']:
                        continue  # Skip non-feature columns
                    
                    value = row[col]
                    if pd.isna(value) or (isinstance(value, np.ndarray) and len(value) == 0):
                        continue
                    
                    # Handle numpy arrays and complex types
                    if hasattr(value, '__len__') and not isinstance(value, (str, bytes)):
                        if len(value) > 1:
                            continue  # Skip multi-element arrays
                        elif len(value) == 1:
                            value = float(value[0])
                        else:
                            continue
                    
                    if not isinstance(value, (int, float)) or np.isinf(value):
                        continue
                    
                    # Determine feature category
                    if 'risk' in col:
                        category = 'risk_score'
                    elif 'rolling' in col:
                        category = 'rolling_statistic'
                    elif 'lag' in col:
                        category = 'lag_feature'
                    elif 'trend' in col or 'volatility' in col:
                        category = 'temporal_pattern'
                    elif 'interaction' in col:
                        category = 'interaction'
                    else:
                        category = 'derived'
                    
                    feature = FeatureStore(
                        feature_date=feature_date,
                        feature_name=col,
                        feature_category=category,
                        feature_value=float(value)
                    )
                    session.add(feature)
            
            session.commit()
        
        self.logger.info(f"Saved {len(df.columns)} features to database")
    
    def get_ml_ready_data(self, target_col: str = 'next_minutes') -> Tuple[pd.DataFrame, pd.Series]:
        """Get cleaned feature matrix and target for ML models"""
        df = self.create_features(save_to_db=False)
        
        # Select numeric features only
        feature_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Remove target columns from features
        target_cols = ['next_minutes', 'next_direction', 'next_change_magnitude', 
                      'years_to_next_change']
        feature_cols = [col for col in feature_cols if col not in target_cols]
        
        # Remove any columns with future info that would cause data leakage
        leakage_keywords = ['next_', 'future_', 'target_']
        feature_cols = [col for col in feature_cols 
                       if not any(keyword in col for keyword in leakage_keywords)]
        
        X = df[feature_cols].copy()
        y = df[target_col].copy()
        
        # Remove rows where target is missing
        valid_mask = ~y.isnull()
        X = X[valid_mask]
        y = y[valid_mask]
        
        # Fill remaining NaN values in features
        X = X.fillna(X.mean())
        
        self.logger.info(f"Prepared ML data: {X.shape[0]} samples, {X.shape[1]} features")
        
        return X, y