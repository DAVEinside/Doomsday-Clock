"""
Base classes for data collectors

Provides common functionality for all data collection modules.
"""

import hashlib
import json
import time
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..config import get_settings
from ..utils import get_logger, log_data_collection, log_performance
from ..database import get_db_session, DataSource, RawDataCollection


class DataCollectorError(Exception):
    """Base exception for data collection errors"""
    pass


class RateLimitError(DataCollectorError):
    """Raised when rate limits are exceeded"""
    pass


class DataValidationError(DataCollectorError):
    """Raised when collected data fails validation"""
    pass


class BaseDataCollector(ABC):
    """Base class for all data collectors"""
    
    def __init__(self, source_name: str, category: str):
        self.source_name = source_name
        self.category = category
        self.settings = get_settings()
        self.logger = get_logger(f"collector.{category}.{source_name}")
        
        # Get source configuration
        self.config = self.settings.get_data_source_config(category, source_name)
        
        # Set up HTTP session with retries and timeouts
        self.session = self._create_session()
        
        # Rate limiting
        self.rate_limit = self.settings.get_rate_limit(source_name)
        self.last_request_time = 0
        
        self.logger.info(f"Initialized {category}.{source_name} collector")
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with retry strategy"""
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=self.settings.get('data_collection.max_retries', 3),
            backoff_factor=self.settings.get('data_collection.retry_delay', 5),
            status_forcelist=[429, 500, 502, 503, 504],
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default headers
        session.headers.update({
            'User-Agent': 'DoomsdayClockPredictor/1.0 (Educational Research)',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        return session
    
    def _enforce_rate_limit(self):
        """Enforce rate limiting between requests"""
        if self.rate_limit <= 0:
            return
        
        min_interval = 60.0 / self.rate_limit  # Minimum seconds between requests
        elapsed = time.time() - self.last_request_time
        
        if elapsed < min_interval:
            sleep_time = min_interval - elapsed
            self.logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, url: str, **kwargs) -> requests.Response:
        """Make an HTTP request with rate limiting and error handling"""
        self._enforce_rate_limit()
        
        timeout = kwargs.pop('timeout', self.settings.get_request_timeout())
        
        try:
            self.logger.debug(f"Making request to {url}")
            response = self.session.get(url, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                raise RateLimitError(f"Rate limit exceeded for {url}")
            else:
                raise DataCollectorError(f"HTTP error {e.response.status_code}: {e}")
        except requests.exceptions.Timeout:
            raise DataCollectorError(f"Request timeout for {url}")
        except requests.exceptions.RequestException as e:
            raise DataCollectorError(f"Request failed for {url}: {e}")
    
    def _generate_content_hash(self, content: str) -> str:
        """Generate a hash for content deduplication"""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    def _get_data_source_record(self) -> int:
        """Get or create the data source record in the database and return its ID"""
        with get_db_session() as session:
            # Try to find existing data source
            data_source = session.query(DataSource).filter_by(
                name=self.source_name,
                category=self.category
            ).first()
            
            if not data_source:
                # Create new data source record
                data_source = DataSource(
                    name=self.source_name,
                    category=self.category,
                    url=self.config.get('url'),
                    update_frequency=self.config.get('schedule', 'unknown'),
                    is_active=self.config.get('enabled', True),
                    notes=f"Auto-created for {self.category}.{self.source_name} collector"
                )
                session.add(data_source)
                session.commit()
                session.refresh(data_source)
                
                self.logger.info(f"Created new data source record: {data_source.id}")
                return data_source.id
            else:
                return data_source.id
    
    def _save_raw_data(self, content: str, data_date: Optional[datetime] = None) -> RawDataCollection:
        """Save raw collected data to the database"""
        data_source_id = self._get_data_source_record()
        content_hash = self._generate_content_hash(content)
        
        with get_db_session() as session:
            # Check for duplicates
            existing = session.query(RawDataCollection).filter_by(
                source_id=data_source_id,
                content_hash=content_hash
            ).first()
            
            if existing:
                self.logger.info(f"Duplicate content detected, skipping save")
                return existing
            
            # Create new raw data record
            raw_data = RawDataCollection(
                source_id=data_source_id,
                collection_date=datetime.utcnow(),
                data_date=data_date or datetime.utcnow(),
                raw_content=content,
                content_hash=content_hash,
                status='collected'
            )
            
            session.add(raw_data)
            session.commit()
            session.refresh(raw_data)
            
            self.logger.debug(f"Saved raw data record: {raw_data.id}")
            return raw_data
    
    def _validate_data(self, data: Any) -> bool:
        """Validate collected data (override in subclasses)"""
        return data is not None
    
    @abstractmethod
    def collect_data(self) -> Dict[str, Any]:
        """Collect data from the source (must be implemented by subclasses)"""
        pass
    
    def run_collection(self) -> Dict[str, Any]:
        """Run the data collection process with error handling and logging"""
        start_time = time.time()
        
        try:
            self.logger.info(f"Starting data collection from {self.source_name}")
            
            # Collect the data
            data = self.collect_data()
            
            # Validate the data
            if not self._validate_data(data):
                raise DataValidationError("Collected data failed validation")
            
            # Save raw data if it's a string (e.g., HTML, JSON)
            if isinstance(data.get('raw_content'), str):
                self._save_raw_data(
                    data['raw_content'],
                    data.get('data_date')
                )
            
            duration = time.time() - start_time
            log_performance('data_collection', duration, source=self.source_name)
            log_data_collection(self.source_name, 'success', data.get('count'))
            
            self.logger.info(f"Successfully collected data from {self.source_name}")
            return data
            
        except Exception as e:
            duration = time.time() - start_time
            log_performance('data_collection', duration, source=self.source_name, status='error')
            log_data_collection(self.source_name, 'error', error=str(e))
            
            self.logger.error(f"Data collection failed: {e}")
            
            # Save error information
            with get_db_session() as session:
                data_source_id = self._get_data_source_record()
                error_record = RawDataCollection(
                    source_id=data_source_id,
                    collection_date=datetime.utcnow(),
                    raw_content='',
                    content_hash='',
                    status='failed',
                    error_message=str(e)
                )
                session.add(error_record)
                session.commit()
            
            raise


class WebScrapingCollector(BaseDataCollector):
    """Base class for web scraping collectors"""
    
    def __init__(self, source_name: str, category: str):
        super().__init__(source_name, category)
        self.base_url = self.config.get('url', '')
    
    def fetch_page(self, url: str, **kwargs) -> str:
        """Fetch a web page and return the content"""
        response = self._make_request(url, **kwargs)
        return response.text
    
    def fetch_json(self, url: str, **kwargs) -> Dict[str, Any]:
        """Fetch JSON data from an API endpoint"""
        response = self._make_request(url, **kwargs)
        return response.json()


class APICollector(BaseDataCollector):
    """Base class for API-based collectors"""
    
    def __init__(self, source_name: str, category: str, api_key: Optional[str] = None):
        super().__init__(source_name, category)
        self.api_key = api_key
        self.base_url = self.config.get('api_endpoint', self.config.get('url', ''))
        
        # Add API key to session headers if provided
        if self.api_key:
            self.session.headers.update({'Authorization': f'Bearer {self.api_key}'})
    
    def make_api_call(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Make an API call and return JSON response"""
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        response = self._make_request(url, params=params)
        return response.json()