#!/usr/bin/env python3
"""
Historical data collection script for Doomsday Clock Predictor

This script collects and stores historical Doomsday Clock data.
"""

import sys
import argparse
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.collectors import DoomsdayClockHistoricalCollector
from src.utils import setup_logging, get_logger
from src.config import get_settings
from src.database import init_database


def main():
    """Main function to collect historical data"""
    parser = argparse.ArgumentParser(description='Collect historical Doomsday Clock data')
    parser.add_argument(
        '--verbose', 
        action='store_true', 
        help='Enable verbose logging'
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Force re-collection even if data exists'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    logger = get_logger(__name__)
    
    if args.verbose:
        import logging
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        logger.info("Starting historical data collection...")
        
        # Initialize database if needed
        init_database()
        
        # Create collector and collect data
        collector = DoomsdayClockHistoricalCollector()
        
        # Save to database
        count = collector.save_to_database()
        
        if count > 0:
            logger.info(f"Successfully collected and saved {count} historical entries")
        else:
            logger.info("No new historical data to collect (already exists)")
        
        # Display latest entry as verification
        latest = collector.get_latest_entry()
        if latest:
            logger.info(f"Latest Clock position: {latest['minutes_to_midnight']} minutes "
                       f"to midnight ({latest['year']})")
        
        # Display timeline summary
        timeline = collector.get_clock_timeline()
        logger.info(f"Total historical entries in database: {len(timeline)}")
        
        if args.verbose and timeline:
            logger.info("Clock timeline:")
            for entry in timeline[-5:]:  # Show last 5 entries
                logger.info(f"  {entry['year']}: {entry['minutes_to_midnight']} minutes "
                           f"({entry['change_from_previous']:+.1f} change)")
        
        logger.info("Historical data collection completed successfully!")
        
    except Exception as e:
        logger.error(f"Historical data collection failed: {e}")
        if args.verbose:
            import traceback
            logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    main()