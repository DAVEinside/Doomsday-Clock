"""
Logging utilities for Doomsday Clock Predictor

Provides centralized logging configuration and database logging capabilities.
"""

import logging
import logging.handlers
import os
from datetime import datetime
from typing import Optional, Dict, Any
from contextlib import contextmanager

from ..config import get_settings
from ..database import get_db_session, SystemLog


class DatabaseLogHandler(logging.Handler):
    """Custom logging handler that writes logs to the database"""
    
    def __init__(self, level=logging.WARNING):
        super().__init__(level)
        self.formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def emit(self, record):
        """Emit a log record to the database"""
        try:
            # Format the record
            formatted_message = self.formatter.format(record)
            
            # Extract additional context if available
            additional_data = {}
            if hasattr(record, 'extra'):
                additional_data.update(record.extra)
            
            # Create database log entry
            with get_db_session() as session:
                log_entry = SystemLog(
                    timestamp=datetime.fromtimestamp(record.created),
                    level=record.levelname,
                    module=record.name,
                    message=record.getMessage(),
                    additional_data=str(additional_data) if additional_data else None
                )
                session.add(log_entry)
                session.commit()
                
        except Exception:
            # Don't let logging errors break the application
            # Use handleError to log the exception through the standard logging system
            self.handleError(record)


class LoggerManager:
    """Manages logging configuration for the application"""
    
    def __init__(self):
        self.settings = get_settings()
        self.configured = False
        self.db_handler: Optional[DatabaseLogHandler] = None
    
    def setup_logging(self, force_reconfigure: bool = False):
        """Set up logging configuration based on settings"""
        if self.configured and not force_reconfigure:
            return
        
        # Get logging configuration
        log_level = getattr(logging, self.settings.get_log_level())
        log_format = self.settings.get('logging.format', 
                                      '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)
        
        # Clear existing handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_formatter = logging.Formatter(log_format)
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
        
        # File handler (if enabled)
        if self.settings.get('logging.file.enabled', False):
            self._setup_file_handler(log_level, log_format)
        
        # Database handler (if enabled)
        if self.settings.get('logging.database.enabled', False):
            self._setup_database_handler()
        
        self.configured = True
        logging.getLogger(__name__).info("Logging configuration completed")
    
    def _setup_file_handler(self, log_level: int, log_format: str):
        """Set up file logging handler with rotation"""
        log_path = self.settings.get('logging.file.path', 'logs/doomsday_clock.log')
        max_size_mb = self.settings.get('logging.file.max_size_mb', 100)
        backup_count = self.settings.get('logging.file.backup_count', 5)
        
        # Create log directory if it doesn't exist
        log_dir = os.path.dirname(log_path)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        
        # Create rotating file handler
        file_handler = logging.handlers.RotatingFileHandler(
            log_path,
            maxBytes=max_size_mb * 1024 * 1024,  # Convert MB to bytes
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)
        
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)
        
        logging.getLogger().addHandler(file_handler)
    
    def _setup_database_handler(self):
        """Set up database logging handler"""
        try:
            db_log_level = self.settings.get('logging.database.level', 'WARNING')
            level = getattr(logging, db_log_level)
            
            self.db_handler = DatabaseLogHandler(level)
            logging.getLogger().addHandler(self.db_handler)
            
        except Exception as e:
            # If database logging setup fails, log to console
            logging.getLogger(__name__).warning(f"Failed to setup database logging: {e}")
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get a logger instance with the given name"""
        if not self.configured:
            self.setup_logging()
        return logging.getLogger(name)
    
    @contextmanager
    def log_context(self, **context):
        """Context manager for adding extra context to log messages"""
        class ContextFilter(logging.Filter):
            def filter(self, record):
                for key, value in context.items():
                    setattr(record, key, value)
                return True
        
        # Add context filter to all handlers
        context_filter = ContextFilter()
        root_logger = logging.getLogger()
        
        for handler in root_logger.handlers:
            handler.addFilter(context_filter)
        
        try:
            yield
        finally:
            # Remove context filter
            for handler in root_logger.handlers:
                handler.removeFilter(context_filter)


# Global logger manager instance
_logger_manager: Optional[LoggerManager] = None


def get_logger_manager() -> LoggerManager:
    """Get or create the global logger manager instance"""
    global _logger_manager
    if _logger_manager is None:
        _logger_manager = LoggerManager()
    return _logger_manager


def setup_logging(force_reconfigure: bool = False):
    """Setup logging configuration"""
    manager = get_logger_manager()
    manager.setup_logging(force_reconfigure)


def get_logger(name: str) -> logging.Logger:
    """Get a configured logger instance"""
    manager = get_logger_manager()
    return manager.get_logger(name)


@contextmanager
def log_context(**context):
    """Add context to log messages within the context manager"""
    manager = get_logger_manager()
    with manager.log_context(**context):
        yield


def log_function_call(func_name: str, **kwargs):
    """Log a function call with parameters"""
    logger = get_logger(__name__)
    logger.debug(f"Calling {func_name} with parameters: {kwargs}")


def log_performance(operation: str, duration: float, **context):
    """Log performance metrics"""
    logger = get_logger('performance')
    context_str = ', '.join(f"{k}={v}" for k, v in context.items())
    logger.info(f"Operation '{operation}' completed in {duration:.3f}s [{context_str}]")


def log_data_collection(source: str, status: str, count: int = None, error: str = None):
    """Log data collection results"""
    logger = get_logger('data_collection')
    
    if status == 'success':
        message = f"Successfully collected data from {source}"
        if count is not None:
            message += f" ({count} items)"
        logger.info(message)
    elif status == 'error':
        message = f"Failed to collect data from {source}"
        if error:
            message += f": {error}"
        logger.error(message)
    else:
        logger.warning(f"Data collection from {source} completed with status: {status}")


def log_model_training(model_name: str, status: str, metrics: Dict[str, float] = None, error: str = None):
    """Log model training results"""
    logger = get_logger('model_training')
    
    if status == 'success':
        message = f"Successfully trained model {model_name}"
        if metrics:
            metrics_str = ', '.join(f"{k}={v:.3f}" for k, v in metrics.items())
            message += f" (metrics: {metrics_str})"
        logger.info(message)
    elif status == 'error':
        message = f"Failed to train model {model_name}"
        if error:
            message += f": {error}"
        logger.error(message)
    else:
        logger.warning(f"Model training for {model_name} completed with status: {status}")


def log_prediction(model_name: str, prediction: Any, confidence: float = None, **context):
    """Log model predictions"""
    logger = get_logger('predictions')
    
    message = f"Model {model_name} prediction: {prediction}"
    if confidence is not None:
        message += f" (confidence: {confidence:.3f})"
    
    context_str = ', '.join(f"{k}={v}" for k, v in context.items())
    if context_str:
        message += f" [{context_str}]"
    
    logger.info(message)