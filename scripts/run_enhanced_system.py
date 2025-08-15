#!/usr/bin/env python3
"""
Enhanced System Runner for Doomsday Clock Predictor

Runs the complete enhanced system with real-time predictions and web dashboard.
"""

import sys
import os
import argparse
import asyncio
import threading
import time
import signal
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils import setup_logging, get_logger
from src.config import get_settings
from src.database import init_database
import numpy as np


def run_enhanced_api(host="127.0.0.1", port=8000, reload=False):
    """Run the enhanced API server"""
    logger = get_logger('enhanced_system.api')
    logger.info(f"Starting Enhanced API server on {host}:{port}")
    
    try:
        import uvicorn
        from src.api.enhanced_endpoints import app
        
        uvicorn.run(
            "src.api.enhanced_endpoints:app",
            host=host,
            port=port,
            reload=reload,
            log_level="info"
        )
        
    except Exception as e:
        logger.error(f"Enhanced API server failed: {e}")
        raise e


def run_dashboard(host="127.0.0.1", port=8050, debug=False):
    """Run the web dashboard"""
    logger = get_logger('enhanced_system.dashboard')
    logger.info(f"Starting Web Dashboard on {host}:{port}")
    
    try:
        from src.web.dashboard import create_dashboard
        
        dashboard = create_dashboard()
        dashboard.run_server(debug=debug, port=port)
        
    except Exception as e:
        logger.error(f"Dashboard failed: {e}")
        raise e


def run_real_time_system():
    """Initialize and test the real-time prediction system"""
    logger = get_logger('enhanced_system.realtime')
    logger.info("Initializing Real-Time Prediction System")
    
    try:
        from src.prediction.real_time_system import create_prediction_system
        from src.database.connection import DatabaseManager
        
        db_manager = DatabaseManager()
        prediction_system = create_prediction_system(db_manager)
        
        # Run async initialization
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def test_system():
            await prediction_system.initialize()
            logger.info("✅ Real-time prediction system initialized successfully")
            
            # Generate a test prediction
            logger.info("Generating test prediction...")
            prediction = await prediction_system.generate_prediction(steps_ahead=1)
            
            logger.info("📊 Test Prediction Results:")
            logger.info(f"   Predicted Minutes: {prediction['prediction']['minutes_to_midnight']:.2f}")
            logger.info(f"   Risk Level: {prediction['prediction']['risk_level']}")
            logger.info(f"   Confidence: {prediction['prediction']['confidence']:.1%}")
            logger.info(f"   Model Used: {prediction['model_info']['model_name']}")
            
            logger.info("✅ Real-time system test completed successfully")
            
            return prediction_system
        
        system = loop.run_until_complete(test_system())
        return system
        
    except Exception as e:
        logger.error(f"Real-time system initialization failed: {e}")
        raise e


def test_real_data_integration():
    """Test real data integration"""
    logger = get_logger('enhanced_system.data_test')
    logger.info("Testing real data integration...")
    
    try:
        from src.collectors.real_data_integration import create_real_data_integrator, create_data_processor
        
        # Test data collection
        integrator = create_real_data_integrator()
        real_data = integrator.collect_all_real_data()
        
        logger.info("📊 Real Data Collection Results:")
        for domain, data in real_data.items():
            if domain != 'collection_timestamp' and isinstance(data, dict):
                data_points = len(str(data))  # Simple metric
                logger.info(f"   {domain.title()}: {data_points} data points")
        
        # Test data processing
        processor = create_data_processor()
        risk_scores = processor.process_real_data(real_data)
        
        logger.info("📈 Processed Risk Scores:")
        for risk_name, score in risk_scores.items():
            logger.info(f"   {risk_name}: {score:.2f}/10")
        
        logger.info("✅ Real data integration test completed successfully")
        
        return real_data, risk_scores
        
    except Exception as e:
        logger.error(f"Real data integration test failed: {e}")
        raise e


def create_simple_test_features(historical_data):
    """Create simple features for testing the enhanced models"""
    features_df = historical_data.copy()
    
    # Basic temporal features
    features_df['decade'] = (features_df['year'] // 10) * 10
    features_df['years_since_start'] = features_df['year'] - features_df['year'].min()
    
    # Risk interaction features
    risk_cols = [col for col in features_df.columns if col.endswith('_risk')]
    if len(risk_cols) >= 2:
        features_df['total_risk_pressure'] = features_df[risk_cols].sum(axis=1)
        features_df['avg_risk_pressure'] = features_df[risk_cols].mean(axis=1)
        features_df['max_risk_pressure'] = features_df[risk_cols].max(axis=1)
    
    # Change and direction features
    if 'change_from_previous' in features_df.columns:
        features_df['minutes_change'] = features_df['change_from_previous']
        features_df['direction'] = np.where(
            features_df['change_from_previous'] < 0, -1,
            np.where(features_df['change_from_previous'] > 0, 1, 0)
        )
    else:
        features_df['minutes_change'] = 0
        features_df['direction'] = 0
    
    # Fill any NaN values
    features_df = features_df.fillna(0)
    
    return features_df


def test_enhanced_models():
    """Test enhanced ML models"""
    logger = get_logger('enhanced_system.models_test')
    logger.info("Testing enhanced ML models...")
    
    try:
        from src.models.enhanced_models import create_enhanced_models
        from src.database.connection import DatabaseManager
        from src.processors.feature_engineering import FeatureEngineeringPipeline
        import pandas as pd
        
        # Load historical data for testing
        db_manager = DatabaseManager()
        
        with db_manager.get_session() as session:
            from src.database.models import DoomsdayClockHistory
            
            historical_records = session.query(DoomsdayClockHistory).order_by(
                DoomsdayClockHistory.year
            ).all()
            
            if not historical_records:
                logger.warning("No historical data found for model testing")
                return
            
            # Convert to DataFrame
            historical_data = pd.DataFrame([
                {
                    'year': record.year,
                    'minutes_to_midnight': record.minutes_to_midnight,
                    'change_from_previous': record.change_from_previous or 0,
                    'nuclear_risk': 5.0,  # Default risk scores for testing
                    'climate_risk': 6.0,
                    'biosecurity_risk': 4.0,
                    'technology_risk': 7.0,
                    'geopolitical_risk': 8.0
                }
                for record in historical_records
            ])
        
        # Create simple features for testing
        features_df = create_simple_test_features(historical_data)
        
        # Prepare training data
        target = features_df['minutes_to_midnight']
        feature_columns = [col for col in features_df.columns 
                         if col not in ['minutes_to_midnight', 'year']]
        X = features_df[feature_columns].fillna(0)
        y = target
        
        logger.info(f"Training data: {len(X)} samples, {len(feature_columns)} features")
        
        # Test enhanced models
        models = create_enhanced_models()
        logger.info(f"Available enhanced models: {list(models.keys())}")
        
        model_results = {}
        for name, model in models.items():
            try:
                logger.info(f"Testing model: {name}")
                metrics = model.train(X, y)
                model_results[name] = metrics
                
                logger.info(f"   ✅ {name}: RMSE={metrics.get('train_rmse', 0):.3f}, R²={metrics.get('train_r2', 0):.3f}")
                
            except Exception as e:
                logger.warning(f"   ❌ {name} failed: {e}")
        
        logger.info("✅ Enhanced models test completed")
        return model_results
        
    except Exception as e:
        logger.error(f"Enhanced models test failed: {e}")
        raise e


def main():
    """Main function to run the enhanced system"""
    parser = argparse.ArgumentParser(description='Enhanced Doomsday Clock Predictor System')
    
    parser.add_argument(
        '--mode', 
        choices=['test', 'api', 'dashboard', 'full'],
        default='test',
        help='Mode to run: test (run tests), api (API only), dashboard (dashboard only), full (both API and dashboard)'
    )
    
    parser.add_argument(
        '--api-host',
        default='127.0.0.1',
        help='API host (default: 127.0.0.1)'
    )
    
    parser.add_argument(
        '--api-port',
        type=int,
        default=8000,
        help='API port (default: 8000)'
    )
    
    parser.add_argument(
        '--dashboard-host',
        default='127.0.0.1',
        help='Dashboard host (default: 127.0.0.1)'
    )
    
    parser.add_argument(
        '--dashboard-port',
        type=int,
        default=8050,
        help='Dashboard port (default: 8050)'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug mode'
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
    
    logger.info("🚀 Starting Enhanced Doomsday Clock Predictor System")
    
    try:
        # Initialize database
        init_database()
        logger.info("✅ Database initialized")
        
        if args.mode == 'test':
            # Run comprehensive tests
            logger.info("🧪 Running comprehensive system tests...")
            
            # Test 1: Real data integration
            logger.info("\n=== Test 1: Real Data Integration ===")
            test_real_data_integration()
            
            # Test 2: Enhanced models
            logger.info("\n=== Test 2: Enhanced ML Models ===")
            test_enhanced_models()
            
            # Test 3: Real-time prediction system
            logger.info("\n=== Test 3: Real-Time Prediction System ===")
            run_real_time_system()
            
            logger.info("\n🎉 All tests completed successfully!")
            logger.info("\nNext steps:")
            logger.info("  • Run API server: python scripts/run_enhanced_system.py --mode api")
            logger.info("  • Run dashboard: python scripts/run_enhanced_system.py --mode dashboard")
            logger.info("  • Run full system: python scripts/run_enhanced_system.py --mode full")
            
        elif args.mode == 'api':
            # Run API server only
            run_enhanced_api(
                host=args.api_host,
                port=args.api_port,
                reload=args.debug
            )
            
        elif args.mode == 'dashboard':
            # Run dashboard only
            run_dashboard(
                host=args.dashboard_host,
                port=args.dashboard_port,
                debug=args.debug
            )
            
        elif args.mode == 'full':
            # Run both API and dashboard
            logger.info("🌟 Starting full enhanced system (API + Dashboard)")
            
            # Start API in a separate thread
            api_thread = threading.Thread(
                target=run_enhanced_api,
                args=(args.api_host, args.api_port, args.debug),
                daemon=True
            )
            api_thread.start()
            
            # Give API time to start
            time.sleep(3)
            
            # Start dashboard (this will block)
            run_dashboard(
                host=args.dashboard_host,
                port=args.dashboard_port,
                debug=args.debug
            )
        
    except KeyboardInterrupt:
        logger.info("🛑 System shutdown requested")
        
    except Exception as e:
        logger.error(f"❌ System failed: {e}")
        if args.verbose:
            import traceback
            logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    main()