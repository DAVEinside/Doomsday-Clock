from sqlalchemy import Column, Integer, Float, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class DoomsdayClockHistory(Base):
    """Historical Doomsday Clock positions and changes"""
    __tablename__ = 'doomsday_clock_history'
    
    id = Column(Integer, primary_key=True)
    year = Column(Integer, nullable=False)
    date_announced = Column(DateTime, nullable=False)
    minutes_to_midnight = Column(Float, nullable=False)
    change_from_previous = Column(Float)  # Can be negative for moves closer to midnight
    reason_summary = Column(Text)
    detailed_statement = Column(Text)
    board_members = Column(Text)  # JSON string of board member names
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    risk_factors = relationship("RiskFactorHistory", back_populates="clock_event")


class RiskFactorHistory(Base):
    """Historical risk factor assessments for each clock movement"""
    __tablename__ = 'risk_factor_history'
    
    id = Column(Integer, primary_key=True)
    clock_event_id = Column(Integer, ForeignKey('doomsday_clock_history.id'))
    
    # Risk domain scores (0-10 scale)
    nuclear_risk = Column(Float)
    climate_risk = Column(Float)
    biosecurity_risk = Column(Float)
    technology_risk = Column(Float)
    geopolitical_risk = Column(Float)
    
    # Major events mentioned in statement
    nuclear_events = Column(Text)  # JSON string
    climate_events = Column(Text)  # JSON string
    biosecurity_events = Column(Text)  # JSON string
    technology_events = Column(Text)  # JSON string
    geopolitical_events = Column(Text)  # JSON string
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    clock_event = relationship("DoomsdayClockHistory", back_populates="risk_factors")


class DataSource(Base):
    """Configuration and metadata for data sources"""
    __tablename__ = 'data_sources'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    category = Column(String(50), nullable=False)  # nuclear, climate, bio, tech, geo
    url = Column(String(500))
    api_endpoint = Column(String(500))
    update_frequency = Column(String(50))  # daily, weekly, monthly, etc.
    last_updated = Column(DateTime)
    is_active = Column(Boolean, default=True)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class RawDataCollection(Base):
    """Raw data collected from various sources"""
    __tablename__ = 'raw_data_collection'
    
    id = Column(Integer, primary_key=True)
    source_id = Column(Integer, ForeignKey('data_sources.id'))
    collection_date = Column(DateTime, nullable=False)
    data_date = Column(DateTime)  # When the data is actually from
    raw_content = Column(Text)  # JSON string of raw data
    content_hash = Column(String(64))  # For deduplication
    status = Column(String(20), default='collected')  # collected, processed, failed
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    source = relationship("DataSource")


class ProcessedMetrics(Base):
    """Processed metrics extracted from raw data"""
    __tablename__ = 'processed_metrics'
    
    id = Column(Integer, primary_key=True)
    raw_data_id = Column(Integer, ForeignKey('raw_data_collection.id'))
    metric_name = Column(String(100), nullable=False)
    metric_category = Column(String(50), nullable=False)
    metric_value = Column(Float)
    metric_text_value = Column(Text)  # For non-numeric metrics
    data_date = Column(DateTime, nullable=False)
    confidence_score = Column(Float)  # 0-1 confidence in metric extraction
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    raw_data = relationship("RawDataCollection")


class FeatureStore(Base):
    """Engineered features for machine learning models"""
    __tablename__ = 'feature_store'
    
    id = Column(Integer, primary_key=True)
    feature_date = Column(DateTime, nullable=False)
    feature_name = Column(String(100), nullable=False)
    feature_category = Column(String(50), nullable=False)
    feature_value = Column(Float, nullable=False)
    
    # Feature metadata
    window_days = Column(Integer)  # For rolling features
    aggregation_method = Column(String(20))  # mean, sum, max, etc.
    source_metrics = Column(Text)  # JSON list of source metric IDs
    
    created_at = Column(DateTime, default=datetime.utcnow)


class ModelPredictions(Base):
    """Model predictions and assessments"""
    __tablename__ = 'model_predictions'
    
    id = Column(Integer, primary_key=True)
    model_name = Column(String(100), nullable=False)
    model_version = Column(String(20), nullable=False)
    prediction_date = Column(DateTime, nullable=False)
    prediction_for_date = Column(DateTime)  # Future date being predicted
    
    # Predictions
    predicted_minutes = Column(Float)
    predicted_direction = Column(String(20))  # closer, further, unchanged
    probability_change = Column(Float)  # 0-1 probability of any change
    probability_closer = Column(Float)  # 0-1 probability of moving closer
    
    # Risk breakdown
    nuclear_risk_score = Column(Float)
    climate_risk_score = Column(Float)
    biosecurity_risk_score = Column(Float)
    technology_risk_score = Column(Float)
    geopolitical_risk_score = Column(Float)
    
    # Model confidence and explanation
    confidence_score = Column(Float)  # 0-1 overall confidence
    feature_importance = Column(Text)  # JSON of feature importance scores
    explanation = Column(Text)  # Human-readable explanation
    
    created_at = Column(DateTime, default=datetime.utcnow)


class ModelMetadata(Base):
    """Metadata about trained models"""
    __tablename__ = 'model_metadata'
    
    id = Column(Integer, primary_key=True)
    model_name = Column(String(100), nullable=False)
    model_version = Column(String(20), nullable=False)
    model_type = Column(String(50), nullable=False)  # classification, regression, etc.
    
    # Training metadata
    training_start_date = Column(DateTime, nullable=False)
    training_end_date = Column(DateTime, nullable=False)
    training_data_points = Column(Integer)
    feature_count = Column(Integer)
    
    # Performance metrics
    accuracy_score = Column(Float)
    precision_score = Column(Float)
    recall_score = Column(Float)
    f1_score = Column(Float)
    rmse_score = Column(Float)
    
    # Model artifacts
    model_file_path = Column(String(500))  # Path to saved model
    feature_list = Column(Text)  # JSON list of features used
    hyperparameters = Column(Text)  # JSON of hyperparameters
    
    is_active = Column(Boolean, default=True)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class AlertLog(Base):
    """Log of alerts and anomalies detected"""
    __tablename__ = 'alert_log'
    
    id = Column(Integer, primary_key=True)
    alert_type = Column(String(50), nullable=False)  # anomaly, threshold, prediction
    alert_category = Column(String(50), nullable=False)  # nuclear, climate, etc.
    severity = Column(String(20), nullable=False)  # low, medium, high, critical
    
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    
    # Alert data
    trigger_value = Column(Float)
    threshold_value = Column(Float)
    metric_name = Column(String(100))
    data_source = Column(String(100))
    
    # Status tracking
    status = Column(String(20), default='active')  # active, resolved, false_positive
    resolved_at = Column(DateTime)
    resolved_by = Column(String(100))  # User or system that resolved
    resolution_notes = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class SystemLog(Base):
    """System operation logs"""
    __tablename__ = 'system_log'
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    level = Column(String(10), nullable=False)  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    module = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    
    # Optional context
    data_source_id = Column(Integer, ForeignKey('data_sources.id'))
    user_id = Column(String(50))
    request_id = Column(String(100))
    additional_data = Column(Text)  # JSON string for extra context
    
    # Relationships
    data_source = relationship("DataSource")