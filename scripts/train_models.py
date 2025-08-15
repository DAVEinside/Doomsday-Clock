#!/usr/bin/env python3
"""
Model Training Script for Doomsday Clock Predictor

This script trains and evaluates all machine learning models.
"""

import sys
import argparse
from pathlib import Path
import json

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.pipeline import ModelPipeline
from src.utils import setup_logging, get_logger
from src.database import init_database
import warnings
warnings.filterwarnings('ignore')


def main():
    """Main function to train models"""
    parser = argparse.ArgumentParser(description='Train Doomsday Clock prediction models')
    parser.add_argument(
        '--models', 
        nargs='+',
        help='Specific models to train (default: all)',
        choices=['arima', 'random_forest_ts', 'linear_trend', 'ensemble_ts', 
                'direction_rf', 'direction_lr', 'risk_level', 'multiclass']
    )
    parser.add_argument(
        '--no-save',
        action='store_true',
        help='Do not save trained models to disk'
    )
    parser.add_argument(
        '--evaluate',
        action='store_true',
        help='Evaluate models after training'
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
        logger.info("Starting model training pipeline...")
        
        # Initialize database
        init_database()
        
        # Create pipeline
        pipeline = ModelPipeline()
        
        # Train models
        models_to_train = args.models if args.models else None
        save_models = not args.no_save
        
        logger.info(f"Training models: {models_to_train or 'all'}")
        
        # Train all models
        training_results = pipeline.train_all_models(
            models_to_train=models_to_train,
            save_models=save_models
        )
        
        # Display results
        logger.info("Training Results:")
        logger.info("=" * 50)
        
        successful_models = []
        failed_models = []
        
        for model_name, metrics in training_results.items():
            if 'error' in metrics:
                logger.error(f"{model_name}: FAILED - {metrics['error']}")
                failed_models.append(model_name)
            else:
                logger.info(f"{model_name}: SUCCESS")
                successful_models.append(model_name)
                
                # Show key metrics
                for metric_name, value in metrics.items():
                    if isinstance(value, (int, float)):
                        logger.info(f"  {metric_name}: {value:.4f}")
        
        logger.info(f"\nSummary: {len(successful_models)} successful, {len(failed_models)} failed")
        
        # Get best model
        if successful_models:
            best_model, best_metrics = pipeline.get_best_model()
            if best_model:
                logger.info(f"Best performing model: {best_model}")
                for metric, value in best_metrics.items():
                    if isinstance(value, (int, float)):
                        logger.info(f"  {metric}: {value:.4f}")
        
        # Evaluate models if requested
        if args.evaluate and successful_models:
            logger.info("\nEvaluating trained models...")
            evaluation_results = pipeline.evaluate_models()
            
            logger.info("Evaluation Results:")
            for model_name, eval_metrics in evaluation_results.items():
                logger.info(f"{model_name}:")
                if 'error' in eval_metrics:
                    logger.error(f"  Evaluation failed: {eval_metrics['error']}")
                else:
                    for metric, value in eval_metrics.items():
                        if isinstance(value, (int, float)):
                            logger.info(f"  {metric}: {value:.4f}")
        
        # Make sample predictions
        if successful_models:
            logger.info("\nMaking sample predictions...")
            try:
                # Predict with best model
                if best_model:
                    prediction = pipeline.predict(best_model, steps_ahead=1)
                    pred_value = prediction['predictions'][0] if prediction['predictions'] else 'N/A'
                    confidence = prediction.get('confidence', 'N/A')
                    logger.info(f"Prediction from {best_model}: {pred_value:.2f} minutes (confidence: {confidence:.3f})")
                
                # Ensemble prediction if multiple models trained
                if len(successful_models) >= 2:
                    try:
                        ensemble_pred = pipeline.create_ensemble_prediction(steps_ahead=1)
                        pred_value = ensemble_pred['predictions'][0] if ensemble_pred['predictions'] else 'N/A'
                        confidence = ensemble_pred.get('confidence', 'N/A')
                        logger.info(f"Ensemble prediction: {pred_value:.2f} minutes (confidence: {confidence:.3f})")
                        logger.info(f"Component models: {', '.join(ensemble_pred['component_models'])}")
                    except Exception as e:
                        logger.warning(f"Ensemble prediction failed: {e}")
                        
            except Exception as e:
                logger.warning(f"Sample predictions failed: {e}")
        
        # Save model summary
        model_summary = pipeline.get_model_summary()
        logger.info(f"\nFinal Summary:")
        logger.info(f"Total models: {model_summary['total_models']}")
        logger.info(f"Successfully trained: {model_summary['trained_models']}")
        
        logger.info("Model training completed successfully!")
        
    except Exception as e:
        logger.error(f"Model training failed: {e}")
        if args.verbose:
            import traceback
            logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    main()