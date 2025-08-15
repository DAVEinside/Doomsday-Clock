"""
Configuration management for Doomsday Clock Predictor

Handles loading and validation of configuration from YAML files and environment variables.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Raised when there are configuration-related errors"""
    pass


class Settings:
    """Main configuration class that loads settings from YAML and environment variables"""
    
    def __init__(self, config_path: Optional[str] = None, env_file: Optional[str] = None):
        self.config_path = config_path or self._get_default_config_path()
        self.env_file = env_file or self._get_default_env_path()
        
        # Load environment variables first
        self._load_env_file()
        
        # Load YAML configuration
        self.config = self._load_yaml_config()
        
        # Override with environment variables
        self._apply_env_overrides()
        
        # Validate configuration
        self._validate_config()
        
        logger.info(f"Configuration loaded from {self.config_path}")
    
    def _get_default_config_path(self) -> str:
        """Get the default configuration file path"""
        return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                           'config', 'config.yaml')
    
    def _get_default_env_path(self) -> str:
        """Get the default .env file path"""
        return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                           '.env')
    
    def _load_env_file(self):
        """Load environment variables from .env file if it exists"""
        if os.path.exists(self.env_file):
            load_dotenv(self.env_file)
            logger.info(f"Loaded environment variables from {self.env_file}")
        else:
            logger.info("No .env file found, using system environment variables only")
    
    def _load_yaml_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            return config
        except FileNotFoundError:
            raise ConfigurationError(f"Configuration file not found: {self.config_path}")
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Error parsing YAML configuration: {e}")
    
    def _apply_env_overrides(self):
        """Apply environment variable overrides to configuration"""
        # Database URL override
        database_url = os.getenv('DATABASE_URL')
        if database_url:
            self.config['database']['url'] = database_url
        
        # Debug mode override
        debug = os.getenv('DEBUG', '').lower() in ('true', '1', 'yes', 'on')
        if debug:
            self.config['development']['debug'] = True
            self.config['api']['debug'] = True
            self.config['logging']['level'] = 'DEBUG'
        
        # Log level override
        log_level = os.getenv('LOG_LEVEL')
        if log_level:
            self.config['logging']['level'] = log_level.upper()
        
        # API host and port overrides
        api_host = os.getenv('API_HOST')
        if api_host:
            self.config['api']['host'] = api_host
        
        api_port = os.getenv('API_PORT')
        if api_port:
            try:
                self.config['api']['port'] = int(api_port)
            except ValueError:
                logger.warning(f"Invalid API_PORT value: {api_port}")
        
        # Rate limiting override
        max_requests = os.getenv('MAX_REQUESTS_PER_MINUTE')
        if max_requests:
            try:
                self.config['api']['rate_limit']['requests_per_minute'] = int(max_requests)
            except ValueError:
                logger.warning(f"Invalid MAX_REQUESTS_PER_MINUTE value: {max_requests}")
    
    def _validate_config(self):
        """Validate the loaded configuration"""
        required_sections = ['database', 'data_collection', 'data_sources', 'logging']
        
        for section in required_sections:
            if section not in self.config:
                raise ConfigurationError(f"Missing required configuration section: {section}")
        
        # Validate database configuration
        if not self.config['database'].get('url'):
            # Set default SQLite database URL
            db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                                   'data', 'doomsday_clock.db')
            self.config['database']['url'] = f'sqlite:///{db_path}'
        
        # Validate logging configuration
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        log_level = self.config['logging']['level'].upper()
        if log_level not in valid_log_levels:
            logger.warning(f"Invalid log level: {log_level}, using INFO")
            self.config['logging']['level'] = 'INFO'
        
        # Create log directory if needed
        if self.config['logging']['file']['enabled']:
            log_path = self.config['logging']['file']['path']
            log_dir = os.path.dirname(log_path)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value using dot notation (e.g., 'database.url')"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_database_url(self) -> str:
        """Get the database URL"""
        return self.get('database.url')
    
    def get_log_level(self) -> str:
        """Get the logging level"""
        return self.get('logging.level', 'INFO')
    
    def get_api_config(self) -> Dict[str, Any]:
        """Get API configuration"""
        return self.get('api', {})
    
    def get_data_source_config(self, category: str, source: str) -> Dict[str, Any]:
        """Get configuration for a specific data source"""
        return self.get(f'data_sources.{category}.{source}', {})
    
    def get_enabled_data_sources(self) -> Dict[str, Dict[str, Any]]:
        """Get all enabled data sources"""
        enabled_sources = {}
        
        for category, sources in self.get('data_sources', {}).items():
            for source_name, source_config in sources.items():
                if source_config.get('enabled', False):
                    if category not in enabled_sources:
                        enabled_sources[category] = {}
                    enabled_sources[category][source_name] = source_config
        
        return enabled_sources
    
    def is_debug_mode(self) -> bool:
        """Check if debug mode is enabled"""
        return self.get('development.debug', False)
    
    def is_mock_data_enabled(self) -> bool:
        """Check if mock data mode is enabled"""
        return self.get('development.mock_data', False)
    
    def get_request_timeout(self) -> int:
        """Get request timeout in seconds"""
        return self.get('data_collection.request_timeout', 30)
    
    def get_rate_limit(self, source: str = 'default') -> int:
        """Get rate limit for a specific source"""
        return self.get(f'data_collection.rate_limits.{source}', 
                       self.get('data_collection.rate_limits.default', 60))
    
    def to_dict(self) -> Dict[str, Any]:
        """Return the full configuration as a dictionary"""
        return self.config.copy()


# Global settings instance
_settings: Optional[Settings] = None


def get_settings(config_path: Optional[str] = None, env_file: Optional[str] = None) -> Settings:
    """Get or create the global settings instance"""
    global _settings
    if _settings is None:
        _settings = Settings(config_path, env_file)
    return _settings


def reload_settings(config_path: Optional[str] = None, env_file: Optional[str] = None):
    """Reload the global settings instance"""
    global _settings
    _settings = Settings(config_path, env_file)
    return _settings