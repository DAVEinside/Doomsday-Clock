import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
from typing import Generator
import logging

from .models import Base

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connections and operations"""
    
    def __init__(self, database_url: str = None):
        if database_url is None:
            # Default to SQLite in the data directory
            db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                                   'data', 'doomsday_clock.db')
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            database_url = f'sqlite:///{db_path}'
        
        self.database_url = database_url
        
        # Configure engine based on database type
        if database_url.startswith('sqlite'):
            # SQLite specific configuration
            self.engine = create_engine(
                database_url,
                poolclass=StaticPool,
                connect_args={
                    'check_same_thread': False,  # Allow multiple threads
                    'timeout': 30  # 30 second timeout
                },
                echo=False  # Set to True for SQL debugging
            )
        else:
            # PostgreSQL or other databases
            self.engine = create_engine(
                database_url,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
                echo=False
            )
        
        # Create session factory
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        logger.info(f"Database manager initialized with URL: {database_url}")
    
    def create_tables(self):
        """Create all tables in the database"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating database tables: {e}")
            raise
    
    def drop_tables(self):
        """Drop all tables in the database (use with caution!)"""
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.warning("All database tables dropped")
        except Exception as e:
            logger.error(f"Error dropping database tables: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get a database session with automatic cleanup"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def get_session_direct(self) -> Session:
        """Get a database session for manual management"""
        return self.SessionLocal()
    
    def test_connection(self) -> bool:
        """Test database connectivity"""
        try:
            with self.get_session() as session:
                session.execute(text("SELECT 1"))
            logger.info("Database connection test successful")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def get_table_stats(self) -> dict:
        """Get statistics about table row counts"""
        stats = {}
        try:
            with self.get_session() as session:
                # Get all table names from the models
                tables = [
                    'doomsday_clock_history',
                    'risk_factor_history', 
                    'data_sources',
                    'raw_data_collection',
                    'processed_metrics',
                    'feature_store',
                    'model_predictions',
                    'model_metadata',
                    'alert_log',
                    'system_log'
                ]
                
                for table in tables:
                    try:
                        result = session.execute(text(f"SELECT COUNT(*) FROM {table}"))
                        count = result.scalar()
                        stats[table] = count
                    except Exception as e:
                        stats[table] = f"Error: {e}"
                        
        except Exception as e:
            logger.error(f"Error getting table stats: {e}")
            stats = {"error": str(e)}
        
        return stats


# Global database manager instance
db_manager = None


def get_database_manager(database_url: str = None) -> DatabaseManager:
    """Get or create the global database manager instance"""
    global db_manager
    if db_manager is None:
        db_manager = DatabaseManager(database_url)
    return db_manager


def init_database(database_url: str = None, force_recreate: bool = False):
    """Initialize the database with tables"""
    manager = get_database_manager(database_url)
    
    if force_recreate:
        logger.warning("Force recreating database tables")
        manager.drop_tables()
    
    manager.create_tables()
    
    # Test the connection
    if not manager.test_connection():
        raise RuntimeError("Failed to establish database connection")
    
    logger.info("Database initialization completed successfully")
    return manager


# Convenience functions for common operations
@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Convenience function to get a database session"""
    manager = get_database_manager()
    with manager.get_session() as session:
        yield session


def get_db_stats() -> dict:
    """Convenience function to get database statistics"""
    manager = get_database_manager()
    return manager.get_table_stats()