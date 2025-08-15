#!/usr/bin/env python3
"""
Database initialization script for Doomsday Clock Predictor

This script creates the database tables and sets up initial data.
"""

import sys
import os
import argparse
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import init_database, get_db_stats
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main function to initialize the database"""
    parser = argparse.ArgumentParser(description='Initialize the Doomsday Clock database')
    parser.add_argument(
        '--database-url', 
        type=str, 
        help='Database URL (defaults to SQLite in data directory)'
    )
    parser.add_argument(
        '--force-recreate', 
        action='store_true', 
        help='Drop existing tables and recreate them'
    )
    parser.add_argument(
        '--verbose', 
        action='store_true', 
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        logger.info("Starting database initialization...")
        
        # Initialize the database
        manager = init_database(
            database_url=args.database_url,
            force_recreate=args.force_recreate
        )
        
        logger.info("Database initialization completed successfully!")
        
        # Display table statistics
        stats = get_db_stats()
        logger.info("Database table statistics:")
        for table, count in stats.items():
            logger.info(f"  {table}: {count} rows")
        
        logger.info("Database is ready for use!")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()