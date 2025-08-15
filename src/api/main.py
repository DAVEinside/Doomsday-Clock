"""
FastAPI application for Doomsday Clock Predictor

Provides REST API endpoints for predictions and data access.
"""

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging

from ..models.pipeline import ModelPipeline
from ..collectors import DoomsdayClockHistoricalCollector
from ..processors import FeatureEngineeringPipeline
from ..database import get_db_session, DoomsdayClockHistory, ModelPredictions
from ..utils import setup_logging, get_logger
from ..config import get_settings

# Setup logging
setup_logging()
logger = get_logger('api.main')

# Get settings
settings = get_settings()
api_config = settings.get_api_config()

# Create FastAPI app
app = FastAPI(
    title="Doomsday Clock Predictor API",
    description="API for predicting Doomsday Clock movements using machine learning",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
cors_config = api_config.get('cors', {})
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_config.get('allow_origins', ['*']),
    allow_credentials=True,
    allow_methods=cors_config.get('allow_methods', ['GET', 'POST']),
    allow_headers=cors_config.get('allow_headers', ['*']),
)

# Global pipeline instance
pipeline: Optional[ModelPipeline] = None


def get_pipeline() -> ModelPipeline:
    """Get or create the global pipeline instance"""
    global pipeline
    if pipeline is None:
        pipeline = ModelPipeline()
        # Load existing models
        pipeline.load_latest_models()
    return pipeline


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Doomsday Clock Predictor API")
    
    # Initialize pipeline
    try:
        get_pipeline()
        logger.info("Model pipeline initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize pipeline: {e}")


@app.get("/", tags=["General"])
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Doomsday Clock Predictor API",
        "version": "1.0.0",
        "description": "Machine learning predictions for Doomsday Clock movements",
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "prediction": "/api/v1/predict",
            "history": "/api/v1/history",
            "models": "/api/v1/models"
        }
    }


@app.get("/health", tags=["General"])
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        with get_db_session() as session:
            session.execute("SELECT 1")
        
        # Check if models are available
        pipeline_instance = get_pipeline()
        model_count = len([m for m in pipeline_instance.models.values() if m.is_trained])
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "database": "connected",
            "trained_models": model_count
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e)
            }
        )


@app.get("/api/v1/predict", tags=["Predictions"])
async def predict(
    model: str = Query("best", description="Model to use for prediction"),
    steps: int = Query(1, ge=1, le=10, description="Number of steps ahead to predict"),
    ensemble: bool = Query(False, description="Use ensemble prediction"),
    pipeline_instance: ModelPipeline = Depends(get_pipeline)
):
    """Make a prediction using trained models"""
    try:
        if ensemble:
            # Ensemble prediction
            result = pipeline_instance.create_ensemble_prediction(steps_ahead=steps)
            
            return {
                "prediction_type": "ensemble",
                "predicted_minutes": result['predictions'][0] if result['predictions'] else None,
                "confidence": result.get('confidence'),
                "steps_ahead": steps,
                "component_models": result.get('component_models', []),
                "model_weights": result.get('model_weights', []),
                "prediction_timestamp": result.get('prediction_timestamp'),
                "metadata": {
                    "total_component_models": len(result.get('component_models', [])),
                    "prediction_method": "weighted_ensemble"
                }
            }
        
        else:
            # Single model prediction
            if model == "best":
                best_model, _ = pipeline_instance.get_best_model()
                if not best_model:
                    raise HTTPException(status_code=404, detail="No trained models available")
                model_name = best_model
            else:
                if model not in pipeline_instance.models:
                    raise HTTPException(status_code=404, detail=f"Model '{model}' not found")
                model_name = model
            
            result = pipeline_instance.predict(model_name, steps_ahead=steps)
            
            return {
                "prediction_type": "single_model",
                "model_name": model_name,
                "predicted_minutes": result['predictions'][0] if result['predictions'] else None,
                "confidence": result.get('confidence'),
                "steps_ahead": steps,
                "prediction_timestamp": result.get('prediction_timestamp'),
                "metadata": {
                    "training_samples": result.get('training_samples'),
                    "model_type": pipeline_instance.models[model_name].model_type
                }
            }
    
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.get("/api/v1/history", tags=["Data"])
async def get_history(
    limit: int = Query(20, ge=1, le=100, description="Number of records to return"),
    start_year: Optional[int] = Query(None, description="Start year filter"),
    end_year: Optional[int] = Query(None, description="End year filter")
):
    """Get historical Doomsday Clock data"""
    try:
        with get_db_session() as session:
            query = session.query(DoomsdayClockHistory).order_by(
                DoomsdayClockHistory.year.desc()
            )
            
            # Apply filters
            if start_year:
                query = query.filter(DoomsdayClockHistory.year >= start_year)
            if end_year:
                query = query.filter(DoomsdayClockHistory.year <= end_year)
            
            entries = query.limit(limit).all()
            
            history_data = []
            for entry in entries:
                history_data.append({
                    "year": entry.year,
                    "date_announced": entry.date_announced.isoformat() if entry.date_announced else None,
                    "minutes_to_midnight": entry.minutes_to_midnight,
                    "change_from_previous": entry.change_from_previous,
                    "reason_summary": entry.reason_summary,
                    "detailed_statement": entry.detailed_statement
                })
            
            return {
                "total_records": len(history_data),
                "limit": limit,
                "filters": {
                    "start_year": start_year,
                    "end_year": end_year
                },
                "data": history_data
            }
    
    except Exception as e:
        logger.error(f"Failed to get history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history: {str(e)}")


@app.get("/api/v1/history/{year}", tags=["Data"])
async def get_history_detail(year: int):
    """Get detailed information for a specific year"""
    try:
        with get_db_session() as session:
            entry = session.query(DoomsdayClockHistory).filter_by(year=year).first()
            
            if not entry:
                raise HTTPException(status_code=404, detail=f"No data found for year {year}")
            
            # Get risk factors
            from ..database.models import RiskFactorHistory
            import json
            
            risk_factors = session.query(RiskFactorHistory).filter_by(
                clock_event_id=entry.id
            ).first()
            
            risk_events = {}
            if risk_factors:
                for domain in ['nuclear', 'climate', 'biosecurity', 'technology', 'geopolitical']:
                    events_json = getattr(risk_factors, f'{domain}_events')
                    try:
                        risk_events[domain] = json.loads(events_json) if events_json else []
                    except json.JSONDecodeError:
                        risk_events[domain] = []
            
            return {
                "year": entry.year,
                "date_announced": entry.date_announced.isoformat() if entry.date_announced else None,
                "minutes_to_midnight": entry.minutes_to_midnight,
                "change_from_previous": entry.change_from_previous,
                "reason_summary": entry.reason_summary,
                "detailed_statement": entry.detailed_statement,
                "risk_events": risk_events
            }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get history detail: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history detail: {str(e)}")


@app.get("/api/v1/models", tags=["Models"])
async def get_models_info(pipeline_instance: ModelPipeline = Depends(get_pipeline)):
    """Get information about available models"""
    try:
        summary = pipeline_instance.get_model_summary()
        
        # Get best model
        best_model, best_metrics = pipeline_instance.get_best_model()
        
        return {
            "total_models": summary['total_models'],
            "trained_models": summary['trained_models'],
            "best_model": best_model,
            "best_model_metrics": best_metrics,
            "models": summary['model_details']
        }
    
    except Exception as e:
        logger.error(f"Failed to get models info: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve models information: {str(e)}")


@app.get("/api/v1/models/{model_name}", tags=["Models"])
async def get_model_detail(model_name: str, pipeline_instance: ModelPipeline = Depends(get_pipeline)):
    """Get detailed information about a specific model"""
    try:
        if model_name not in pipeline_instance.models:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        
        model = pipeline_instance.models[model_name]
        model_info = model.get_info()
        
        # Add performance data
        performance = pipeline_instance.model_performances.get(model_name, {})
        model_info['performance'] = performance
        
        return model_info
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get model detail: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve model detail: {str(e)}")


@app.post("/api/v1/models/train", tags=["Models"])
async def train_models(
    models: Optional[List[str]] = None,
    pipeline_instance: ModelPipeline = Depends(get_pipeline)
):
    """Train models (requires authentication in production)"""
    try:
        logger.info(f"Training request for models: {models or 'all'}")
        
        # Train models
        results = pipeline_instance.train_all_models(
            models_to_train=models,
            save_models=True
        )
        
        # Summarize results
        successful = []
        failed = []
        
        for model_name, metrics in results.items():
            if 'error' in metrics:
                failed.append({
                    "model": model_name,
                    "error": metrics['error']
                })
            else:
                successful.append({
                    "model": model_name,
                    "metrics": metrics
                })
        
        return {
            "training_completed": datetime.utcnow().isoformat(),
            "successful_models": successful,
            "failed_models": failed,
            "summary": {
                "total_requested": len(models) if models else len(pipeline_instance.models),
                "successful": len(successful),
                "failed": len(failed)
            }
        }
    
    except Exception as e:
        logger.error(f"Model training failed: {e}")
        raise HTTPException(status_code=500, detail=f"Model training failed: {str(e)}")


@app.get("/api/v1/features", tags=["Data"])
async def generate_features():
    """Generate features from historical data"""
    try:
        feature_pipeline = FeatureEngineeringPipeline()
        features_df = feature_pipeline.create_features(save_to_db=True)
        
        # Feature summary
        feature_categories = {}
        for col in features_df.columns:
            if 'risk' in col:
                category = 'Risk Scores'
            elif 'rolling' in col:
                category = 'Rolling Statistics'
            elif 'lag' in col:
                category = 'Lag Features'
            elif 'trend' in col or 'volatility' in col:
                category = 'Temporal Patterns'
            elif 'interaction' in col:
                category = 'Interactions'
            else:
                category = 'Other'
            
            if category not in feature_categories:
                feature_categories[category] = 0
            feature_categories[category] += 1
        
        return {
            "feature_generation_completed": datetime.utcnow().isoformat(),
            "total_features": len(features_df.columns),
            "total_samples": len(features_df),
            "feature_categories": feature_categories,
            "saved_to_database": True
        }
    
    except Exception as e:
        logger.error(f"Feature generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Feature generation failed: {str(e)}")


@app.get("/api/v1/current", tags=["Current Status"])
async def current_status(pipeline_instance: ModelPipeline = Depends(get_pipeline)):
    """Get current Doomsday Clock status and latest prediction"""
    try:
        # Get latest historical entry
        collector = DoomsdayClockHistoricalCollector()
        latest_entry = collector.get_latest_entry()
        
        if not latest_entry:
            raise HTTPException(status_code=404, detail="No historical data available")
        
        # Try to get prediction
        prediction_data = None
        try:
            best_model, _ = pipeline_instance.get_best_model()
            if best_model:
                result = pipeline_instance.predict(best_model, steps_ahead=1)
                prediction_data = {
                    "model_name": best_model,
                    "predicted_minutes": result['predictions'][0] if result['predictions'] else None,
                    "confidence": result.get('confidence'),
                    "prediction_timestamp": result.get('prediction_timestamp')
                }
        except Exception as e:
            logger.warning(f"Prediction failed for current status: {e}")
        
        return {
            "current_status": {
                "year": latest_entry['year'],
                "minutes_to_midnight": latest_entry['minutes_to_midnight'],
                "date_announced": latest_entry['date_announced'].isoformat() if latest_entry['date_announced'] else None,
                "reason": latest_entry['reason_summary']
            },
            "prediction": prediction_data,
            "metadata": {
                "api_timestamp": datetime.utcnow().isoformat(),
                "prediction_available": prediction_data is not None
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get current status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get current status: {str(e)}")


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "error": "Not Found",
            "message": str(exc.detail),
            "timestamp": datetime.utcnow().isoformat()
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": "An unexpected error occurred",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    host = api_config.get('host', '0.0.0.0')
    port = api_config.get('port', 8000)
    debug = api_config.get('debug', False)
    
    logger.info(f"Starting API server on {host}:{port}")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info" if not debug else "debug"
    )