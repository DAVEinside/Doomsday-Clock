"""
Database module for Doomsday Clock Predictor

Provides database models, connection management, and utility functions.
"""

from .models import (
    Base,
    DoomsdayClockHistory,
    RiskFactorHistory,
    DataSource,
    RawDataCollection,
    ProcessedMetrics,
    FeatureStore,
    ModelPredictions,
    ModelMetadata,
    AlertLog,
    SystemLog
)

from .connection import (
    DatabaseManager,
    get_database_manager,
    init_database,
    get_db_session,
    get_db_stats
)

__all__ = [
    # Models
    'Base',
    'DoomsdayClockHistory',
    'RiskFactorHistory', 
    'DataSource',
    'RawDataCollection',
    'ProcessedMetrics',
    'FeatureStore',
    'ModelPredictions',
    'ModelMetadata',
    'AlertLog',
    'SystemLog',
    
    # Connection management
    'DatabaseManager',
    'get_database_manager',
    'init_database',
    'get_db_session',
    'get_db_stats'
]