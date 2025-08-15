"""
Enhanced API Endpoints for Doomsday Clock Predictor

Provides comprehensive REST API with real-time data integration and predictions.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timedelta
import asyncio
from contextlib import asynccontextmanager

from ..prediction.real_time_system import create_prediction_system
from ..collectors.real_data_integration import create_real_data_integrator
from ..database.connection import DatabaseManager
from ..utils import get_logger


# Pydantic models for request/response schemas
class PredictionRequest(BaseModel):
    steps_ahead: int = Field(default=1, ge=1, le=10, description="Number of years ahead to predict")
    model_name: Optional[str] = Field(default=None, description="Specific model to use (optional)")
    force_refresh: bool = Field(default=False, description="Force refresh of cached data")


class PredictionResponse(BaseModel):
    prediction: Dict[str, Any]
    model_info: Dict[str, Any]
    current_context: Dict[str, Any]
    data_sources: Dict[str, Any]
    interpretation: Dict[str, Any]
    generated_at: str


class RealTimeDataResponse(BaseModel):
    nuclear: Dict[str, Any]
    climate: Dict[str, Any]
    biosecurity: Dict[str, Any]
    technology: Dict[str, Any]
    geopolitical: Dict[str, Any]
    collection_timestamp: str
    processed_risks: Dict[str, float]


class SystemStatusResponse(BaseModel):
    system_info: Dict[str, Any]
    models: Dict[str, Any]
    data: Dict[str, Any]
    uptime: str
    version: str = "2.0.0"


# Global variables
prediction_system = None
data_integrator = None
db_manager = None
logger = None
app_start_time = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown tasks"""
    global prediction_system, data_integrator, db_manager, logger, app_start_time
    
    # Startup
    logger = get_logger('enhanced_api')
    app_start_time = datetime.utcnow()
    
    logger.info("Starting Enhanced Doomsday Clock Predictor API")
    
    try:
        # Initialize database
        db_manager = DatabaseManager()
        
        # Initialize prediction system
        prediction_system = create_prediction_system(db_manager)
        await prediction_system.initialize()
        
        # Initialize data integrator
        data_integrator = create_real_data_integrator()
        
        logger.info("Enhanced API initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize enhanced API: {e}")
        raise e
    
    yield
    
    # Shutdown
    logger.info("Shutting down Enhanced API")


# Create FastAPI app with lifespan
app = FastAPI(
    title="Enhanced Doomsday Clock Predictor API",
    description="Advanced API for real-time existential risk assessment and predictions",
    version="2.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency to check system initialization
async def require_initialized_system():
    """Dependency to ensure prediction system is initialized"""
    if not prediction_system or not prediction_system.is_initialized:
        raise HTTPException(
            status_code=503, 
            detail="Prediction system is not initialized. Please wait and try again."
        )
    return prediction_system


# Root endpoint
@app.get("/", tags=["System"])
async def root():
    """API root with enhanced information"""
    return {
        "name": "Enhanced Doomsday Clock Predictor API",
        "version": "2.0.0",
        "description": "Advanced machine learning predictions for Doomsday Clock movements with real-time data integration",
        "features": [
            "Real-time data collection from multiple sources",
            "Advanced ML models (Neural Networks, XGBoost, Prophet, Ensembles)",
            "Interactive web dashboard",
            "Comprehensive risk analysis",
            "Historical data analysis",
            "Model performance tracking"
        ],
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health",
            "status": "/api/v2/status",
            "prediction": "/api/v2/predict",
            "real_time_data": "/api/v2/real-time-data",
            "history": "/api/v2/history",
            "models": "/api/v2/models",
            "risk_analysis": "/api/v2/risk-analysis",
            "dashboard": "/api/v2/dashboard-data"
        },
        "powered_by": "Advanced ML Pipeline with Real-Time Data Integration"
    }


# Health check
@app.get("/health", tags=["System"])
async def health_check():
    """Enhanced health check with system metrics"""
    try:
        uptime = (datetime.utcnow() - app_start_time).total_seconds() if app_start_time else 0
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": uptime,
            "version": "2.0.0",
            "components": {
                "database": "healthy" if db_manager else "not_initialized",
                "prediction_system": "healthy" if prediction_system and prediction_system.is_initialized else "initializing",
                "data_integrator": "healthy" if data_integrator else "not_initialized"
            }
        }
        
        # Check database connection
        if db_manager:
            try:
                with db_manager.get_session() as session:
                    session.execute("SELECT 1")
                health_status["components"]["database"] = "healthy"
            except Exception as e:
                health_status["components"]["database"] = f"error: {str(e)}"
                health_status["status"] = "degraded"
        
        return health_status
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}


# Enhanced system status
@app.get("/api/v2/status", response_model=SystemStatusResponse, tags=["System"])
async def get_system_status():
    """Get comprehensive system status"""
    try:
        uptime = str(timedelta(seconds=(datetime.utcnow() - app_start_time).total_seconds())) if app_start_time else "unknown"
        
        if prediction_system:
            status = await prediction_system.get_system_status()
            status["uptime"] = uptime
            status["version"] = "2.0.0"
            return SystemStatusResponse(**status)
        else:
            return SystemStatusResponse(
                system_info={"is_initialized": False},
                models={"total_models": 0, "trained_models": 0},
                data={"historical_records": 0},
                uptime=uptime
            )
            
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")


# Real-time prediction endpoint
@app.post("/api/v2/predict", response_model=PredictionResponse, tags=["Predictions"])
async def generate_real_time_prediction(
    request: PredictionRequest,
    system = Depends(require_initialized_system)
):
    """Generate real-time prediction with advanced models"""
    try:
        logger.info(f"Generating prediction: {request.steps_ahead} steps ahead, model: {request.model_name}")
        
        # Generate prediction
        prediction_result = await system.generate_prediction(
            steps_ahead=request.steps_ahead,
            model_name=request.model_name,
            force_refresh=request.force_refresh
        )
        
        prediction_result["generated_at"] = datetime.utcnow().isoformat()
        
        return PredictionResponse(**prediction_result)
        
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


# Real-time data endpoint
@app.get("/api/v2/real-time-data", response_model=RealTimeDataResponse, tags=["Data"])
async def get_real_time_data():
    """Get current real-time data from all sources"""
    try:
        if not data_integrator:
            raise HTTPException(status_code=503, detail="Data integrator not initialized")
        
        logger.info("Collecting real-time data from all sources")
        
        # Collect real data
        real_data = data_integrator.collect_all_real_data()
        
        # Process into risk scores
        from ..collectors.real_data_integration import create_data_processor
        processor = create_data_processor()
        processed_risks = processor.process_real_data(real_data)
        
        response_data = {
            "nuclear": real_data.get("nuclear", {}),
            "climate": real_data.get("climate", {}),
            "biosecurity": real_data.get("biosecurity", {}),
            "technology": real_data.get("technology", {}),
            "geopolitical": real_data.get("geopolitical", {}),
            "collection_timestamp": real_data["collection_timestamp"].isoformat(),
            "processed_risks": processed_risks
        }
        
        return RealTimeDataResponse(**response_data)
        
    except Exception as e:
        logger.error(f"Real-time data collection failed: {e}")
        raise HTTPException(status_code=500, detail=f"Data collection failed: {str(e)}")


# Risk analysis endpoint
@app.get("/api/v2/risk-analysis", tags=["Analysis"])
async def get_risk_analysis(
    include_breakdown: bool = Query(True, description="Include detailed risk breakdown"),
    include_trends: bool = Query(True, description="Include risk trends over time")
):
    """Get comprehensive risk factor analysis"""
    try:
        logger.info("Performing risk analysis")
        
        # Get real-time data
        if not data_integrator:
            raise HTTPException(status_code=503, detail="Data integrator not initialized")
        
        real_data = data_integrator.collect_all_real_data()
        
        from ..collectors.real_data_integration import create_data_processor
        processor = create_data_processor()
        current_risks = processor.process_real_data(real_data)
        
        analysis = {
            "current_risk_scores": current_risks,
            "risk_assessment": {
                "overall_level": _classify_overall_risk(current_risks),
                "primary_concerns": _identify_primary_concerns(current_risks),
                "risk_trajectory": _assess_risk_trajectory(current_risks)
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if include_breakdown:
            analysis["detailed_breakdown"] = _get_detailed_risk_breakdown(real_data, current_risks)
        
        if include_trends and prediction_system and hasattr(prediction_system, 'historical_data'):
            analysis["historical_trends"] = _get_historical_risk_trends(prediction_system.historical_data)
        
        return analysis
        
    except Exception as e:
        logger.error(f"Risk analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Risk analysis failed: {str(e)}")


# Enhanced models endpoint
@app.get("/api/v2/models", tags=["Models"])
async def get_enhanced_models(
    include_performance: bool = Query(True, description="Include performance metrics"),
    include_features: bool = Query(False, description="Include feature importance")
):
    """Get information about all available models"""
    try:
        if not prediction_system:
            raise HTTPException(status_code=503, detail="Prediction system not initialized")
        
        models_info = {
            "total_models": len(prediction_system.models),
            "trained_models": len([m for m in prediction_system.models.values() if m.is_trained]),
            "best_model": prediction_system.best_model,
            "models": {}
        }
        
        for name, model in prediction_system.models.items():
            model_info = {
                "model_name": model.model_name,
                "model_type": model.model_type,
                "version": model.version,
                "is_trained": model.is_trained,
                "num_features": model.num_features
            }
            
            if include_performance and hasattr(model, 'training_metrics'):
                model_info["performance_metrics"] = model.training_metrics
            
            if include_features and hasattr(model, 'feature_importance_') and model.feature_importance_:
                # Get top 10 most important features
                sorted_features = sorted(
                    model.feature_importance_.items(), 
                    key=lambda x: x[1], 
                    reverse=True
                )[:10]
                model_info["top_features"] = dict(sorted_features)
            
            models_info["models"][name] = model_info
        
        return models_info
        
    except Exception as e:
        logger.error(f"Models info failed: {e}")
        raise HTTPException(status_code=500, detail=f"Models info failed: {str(e)}")


# Dashboard data endpoint
@app.get("/api/v2/dashboard-data", tags=["Dashboard"])
async def get_dashboard_data():
    """Get all data needed for the dashboard"""
    try:
        dashboard_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "system_status": {},
            "current_prediction": None,
            "historical_data": [],
            "real_time_risks": {},
            "model_performance": {}
        }
        
        # System status
        if prediction_system:
            dashboard_data["system_status"] = await prediction_system.get_system_status()
        
        # Current prediction
        if prediction_system and prediction_system.is_initialized:
            try:
                prediction = await prediction_system.generate_prediction(steps_ahead=1)
                dashboard_data["current_prediction"] = prediction
            except Exception as e:
                logger.warning(f"Could not generate current prediction for dashboard: {e}")
        
        # Historical data
        if prediction_system and hasattr(prediction_system, 'historical_data'):
            historical_df = prediction_system.historical_data
            dashboard_data["historical_data"] = historical_df.to_dict('records')
        
        # Real-time risks
        if data_integrator:
            try:
                real_data = data_integrator.collect_all_real_data()
                from ..collectors.real_data_integration import create_data_processor
                processor = create_data_processor()
                dashboard_data["real_time_risks"] = processor.process_real_data(real_data)
            except Exception as e:
                logger.warning(f"Could not get real-time risks for dashboard: {e}")
        
        # Model performance
        if prediction_system and hasattr(prediction_system, 'model_performance'):
            dashboard_data["model_performance"] = prediction_system.model_performance
        
        return dashboard_data
        
    except Exception as e:
        logger.error(f"Dashboard data failed: {e}")
        raise HTTPException(status_code=500, detail=f"Dashboard data failed: {str(e)}")


# Background task to refresh models
@app.post("/api/v2/refresh-models", tags=["System"])
async def refresh_models(
    background_tasks: BackgroundTasks,
    system = Depends(require_initialized_system)
):
    """Refresh models with latest data (background task)"""
    try:
        background_tasks.add_task(system.refresh_models)
        
        return {
            "message": "Model refresh initiated",
            "status": "background_task_started",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Model refresh failed: {e}")
        raise HTTPException(status_code=500, detail=f"Model refresh failed: {str(e)}")


# Prediction history endpoint
@app.get("/api/v2/prediction-history", tags=["Predictions"])
async def get_prediction_history(
    limit: int = Query(20, ge=1, le=100, description="Number of predictions to return"),
    model_name: Optional[str] = Query(None, description="Filter by model name")
):
    """Get history of predictions made by the system"""
    try:
        if not db_manager:
            raise HTTPException(status_code=503, detail="Database not initialized")
        
        with db_manager.get_session() as session:
            from ..database.models import ModelPredictions
            
            query = session.query(ModelPredictions).order_by(ModelPredictions.prediction_date.desc())
            
            if model_name:
                query = query.filter(ModelPredictions.model_name == model_name)
            
            predictions = query.limit(limit).all()
            
            prediction_history = []
            for pred in predictions:
                prediction_history.append({
                    "id": pred.id,
                    "model_name": pred.model_name,
                    "prediction_date": pred.prediction_date.isoformat(),
                    "target_year": pred.target_year,
                    "predicted_minutes": pred.predicted_minutes,
                    "confidence_score": pred.confidence_score,
                    "risk_level": pred.risk_level
                })
            
            return {
                "predictions": prediction_history,
                "total_returned": len(prediction_history),
                "filtered_by_model": model_name
            }
        
    except Exception as e:
        logger.error(f"Prediction history failed: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction history failed: {str(e)}")


# Helper functions
def _classify_overall_risk(risk_scores: Dict[str, float]) -> str:
    """Classify overall risk level"""
    if not risk_scores:
        return "Unknown"
    
    avg_risk = sum(risk_scores.values()) / len(risk_scores)
    
    if avg_risk >= 8:
        return "Critical"
    elif avg_risk >= 6:
        return "High"
    elif avg_risk >= 4:
        return "Medium"
    else:
        return "Low"


def _identify_primary_concerns(risk_scores: Dict[str, float]) -> List[str]:
    """Identify primary risk concerns"""
    concerns = []
    
    for risk_name, score in risk_scores.items():
        if score >= 7:
            concerns.append(f"High {risk_name.replace('_', ' ')}")
        elif score >= 5:
            concerns.append(f"Moderate {risk_name.replace('_', ' ')}")
    
    return concerns[:5]  # Return top 5


def _assess_risk_trajectory(risk_scores: Dict[str, float]) -> str:
    """Assess overall risk trajectory"""
    # This would ideally compare with historical risk scores
    # For now, return based on current levels
    avg_risk = sum(risk_scores.values()) / len(risk_scores) if risk_scores else 5
    
    if avg_risk >= 7:
        return "Escalating"
    elif avg_risk >= 5:
        return "Elevated"
    elif avg_risk >= 3:
        return "Stable"
    else:
        return "Improving"


def _get_detailed_risk_breakdown(real_data: Dict[str, Any], 
                                risk_scores: Dict[str, float]) -> Dict[str, Any]:
    """Get detailed breakdown of risk factors"""
    breakdown = {}
    
    for domain in ['nuclear', 'climate', 'biosecurity', 'technology', 'geopolitical']:
        domain_data = real_data.get(domain, {})
        domain_risk = risk_scores.get(f"{domain}_risk", 0)
        
        breakdown[domain] = {
            "risk_score": domain_risk,
            "data_points": len(str(domain_data)),  # Simplified metric
            "last_updated": domain_data.get('collection_date', datetime.utcnow()).isoformat() if isinstance(domain_data.get('collection_date'), datetime) else datetime.utcnow().isoformat()
        }
    
    return breakdown


def _get_historical_risk_trends(historical_data) -> Dict[str, Any]:
    """Get historical risk trends"""
    # This would analyze trends in the historical data
    # For now, return basic statistics
    if hasattr(historical_data, 'minutes_to_midnight'):
        values = historical_data['minutes_to_midnight'].values
        return {
            "min_value": float(values.min()),
            "max_value": float(values.max()),
            "current_value": float(values[-1]),
            "trend_direction": "deteriorating" if values[-1] < values[-5:].mean() else "improving"
        }
    
    return {}