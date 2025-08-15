#!/usr/bin/env python3
"""
API Server Script for Doomsday Clock Predictor

This script starts the FastAPI server.
"""

import sys
import os
import argparse
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils import setup_logging, get_logger
from src.config import get_settings
from src.database import init_database


def main():
    """Main function to start the API server"""
    parser = argparse.ArgumentParser(description='Start Doomsday Clock Predictor API server')
    parser.add_argument(
        '--host', 
        default='127.0.0.1',
        help='Host to bind to (default: 127.0.0.1)'
    )
    parser.add_argument(
        '--port', 
        type=int,
        default=8000,
        help='Port to bind to (default: 8000)'
    )
    parser.add_argument(
        '--reload', 
        action='store_true',
        help='Enable auto-reload for development'
    )
    parser.add_argument(
        '--verbose', 
        action='store_true', 
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    logger = get_logger(__name__)
    
    if args.verbose:
        import logging
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        logger.info("Starting Doomsday Clock Predictor API server...")
        
        # Initialize database
        init_database()
        logger.info("Database initialized successfully")
        
        # Start the server
        import uvicorn
        from src.api.main import app
        
        logger.info(f"Starting server on {args.host}:{args.port}")
        
        uvicorn.run(
            "src.api.main:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            log_level="info" if not args.verbose else "debug"
        )
        
    except Exception as e:
        logger.error(f"API server failed to start: {e}")
        if args.verbose:
            import traceback
            logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    main()