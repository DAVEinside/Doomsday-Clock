#!/usr/bin/env python3
"""
Doomsday Clock Predictor CLI Tool

A simple command-line interface for interacting with the system.
"""

import sys
import click
from pathlib import Path
import tabulate
import json

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import init_database, get_db_session, get_db_stats
from src.database.models import DoomsdayClockHistory, RiskFactorHistory
from src.collectors import DoomsdayClockHistoricalCollector
from src.processors import FeatureEngineeringPipeline
from src.models.pipeline import ModelPipeline
from src.utils import setup_logging, get_logger
from src.config import get_settings


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.pass_context
def cli(ctx, verbose):
    """Doomsday Clock Predictor CLI"""
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    
    # Setup logging
    setup_logging()
    if verbose:
        import logging
        logging.getLogger().setLevel(logging.DEBUG)


@cli.command()
@click.pass_context
def init(ctx):
    """Initialize the database"""
    try:
        init_database()
        click.echo("✅ Database initialized successfully!")
        
        # Show table stats
        stats = get_db_stats()
        table_data = [[table, count] for table, count in stats.items()]
        click.echo("\nDatabase tables:")
        click.echo(tabulate.tabulate(table_data, headers=['Table', 'Rows'], tablefmt='grid'))
        
    except Exception as e:
        click.echo(f"❌ Database initialization failed: {e}")
        sys.exit(1)


@cli.command()
@click.pass_context  
def status(ctx):
    """Show system status"""
    try:
        # Test database connection
        stats = get_db_stats()
        click.echo("🔍 System Status")
        click.echo("=" * 50)
        
        # Database status
        click.echo("\n📊 Database Status:")
        if 'error' in stats:
            click.echo(f"❌ Database Error: {stats['error']}")
        else:
            total_rows = sum(count for count in stats.values() if isinstance(count, int))
            click.echo(f"✅ Database Connected")
            click.echo(f"   Total rows across all tables: {total_rows}")
            
            # Show table breakdown
            table_data = [[table, count] for table, count in stats.items()]
            click.echo(tabulate.tabulate(table_data, headers=['Table', 'Rows'], tablefmt='simple'))
        
        # Configuration status  
        settings = get_settings()
        click.echo(f"\n⚙️  Configuration:")
        click.echo(f"   Database URL: {settings.get_database_url()}")
        click.echo(f"   Log Level: {settings.get_log_level()}")
        click.echo(f"   Debug Mode: {settings.is_debug_mode()}")
        
        # Data sources status
        enabled_sources = settings.get_enabled_data_sources()
        click.echo(f"\n📡 Data Sources:")
        if not enabled_sources:
            click.echo("   No enabled data sources")
        else:
            for category, sources in enabled_sources.items():
                click.echo(f"   {category.title()}: {len(sources)} sources")
                for source_name in sources.keys():
                    click.echo(f"     - {source_name}")
        
    except Exception as e:
        click.echo(f"❌ Status check failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--force', is_flag=True, help='Force re-collection')
@click.pass_context
def collect_historical(ctx, force):
    """Collect historical Doomsday Clock data"""
    try:
        collector = DoomsdayClockHistoricalCollector()
        
        if force:
            click.echo("🔄 Force collecting historical data...")
        else:
            click.echo("📚 Collecting historical data...")
        
        count = collector.save_to_database()
        
        if count > 0:
            click.echo(f"✅ Successfully collected {count} new historical entries")
        else:
            click.echo("ℹ️  No new historical data (already exists)")
        
        # Show latest entry
        latest = collector.get_latest_entry()
        if latest:
            click.echo(f"\n🕐 Latest Clock Position:")
            click.echo(f"   Year: {latest['year']}")
            click.echo(f"   Minutes to Midnight: {latest['minutes_to_midnight']}")
            click.echo(f"   Reason: {latest['reason_summary']}")
        
    except Exception as e:
        click.echo(f"❌ Historical data collection failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--limit', '-l', default=10, help='Number of entries to show')
@click.option('--format', 'output_format', default='table', 
              type=click.Choice(['table', 'json', 'csv']), help='Output format')
@click.pass_context
def history(ctx, limit, output_format):
    """Show Doomsday Clock history"""
    try:
        with get_db_session() as session:
            entries = session.query(DoomsdayClockHistory).order_by(
                DoomsdayClockHistory.year.desc()
            ).limit(limit).all()
            
            if not entries:
                click.echo("No historical data found. Run 'collect-historical' first.")
                return
            
            if output_format == 'json':
                data = []
                for entry in entries:
                    data.append({
                        'year': entry.year,
                        'minutes_to_midnight': entry.minutes_to_midnight,
                        'change_from_previous': entry.change_from_previous,
                        'reason_summary': entry.reason_summary
                    })
                click.echo(json.dumps(data, indent=2))
                
            elif output_format == 'csv':
                click.echo("Year,Minutes,Change,Reason")
                for entry in entries:
                    change = entry.change_from_previous or 0
                    reason = (entry.reason_summary or '').replace(',', ';')
                    click.echo(f"{entry.year},{entry.minutes_to_midnight},{change},{reason}")
                    
            else:  # table format
                table_data = []
                for entry in entries:
                    change_str = f"{entry.change_from_previous:+.1f}" if entry.change_from_previous else "—"
                    reason = (entry.reason_summary[:50] + "...") if len(entry.reason_summary or '') > 50 else (entry.reason_summary or '')
                    table_data.append([
                        entry.year,
                        f"{entry.minutes_to_midnight:.1f}",
                        change_str,
                        reason
                    ])
                
                click.echo(f"\n🕐 Doomsday Clock History (Last {len(entries)} entries)")
                click.echo(tabulate.tabulate(table_data, 
                                  headers=['Year', 'Minutes', 'Change', 'Reason'], 
                                  tablefmt='grid'))
        
    except Exception as e:
        click.echo(f"❌ Failed to retrieve history: {e}")
        sys.exit(1)


@cli.command()
@click.argument('year', type=int)
@click.pass_context
def details(ctx, year):
    """Show detailed information for a specific year"""
    try:
        with get_db_session() as session:
            entry = session.query(DoomsdayClockHistory).filter_by(year=year).first()
            
            if not entry:
                click.echo(f"No data found for year {year}")
                return
            
            click.echo(f"\n🕐 Doomsday Clock Details for {year}")
            click.echo("=" * 50)
            click.echo(f"Minutes to Midnight: {entry.minutes_to_midnight}")
            
            if entry.change_from_previous:
                direction = "closer" if entry.change_from_previous < 0 else "farther"
                click.echo(f"Change: {entry.change_from_previous:+.1f} minutes ({direction})")
            
            click.echo(f"Date Announced: {entry.date_announced.strftime('%Y-%m-%d')}")
            
            if entry.reason_summary:
                click.echo(f"\nReason: {entry.reason_summary}")
            
            if entry.detailed_statement:
                click.echo(f"\nDetailed Statement:")
                click.echo(entry.detailed_statement)
            
            # Show risk factors if available
            risk_factors = session.query(RiskFactorHistory).filter_by(
                clock_event_id=entry.id
            ).first()
            
            if risk_factors:
                click.echo(f"\n📊 Risk Factors:")
                
                events = [
                    ('Nuclear', risk_factors.nuclear_events),
                    ('Climate', risk_factors.climate_events),
                    ('Biosecurity', risk_factors.biosecurity_events),
                    ('Technology', risk_factors.technology_events),
                    ('Geopolitical', risk_factors.geopolitical_events)
                ]
                
                for category, events_json in events:
                    if events_json:
                        try:
                            event_list = json.loads(events_json)
                            if event_list:
                                click.echo(f"\n{category} Events:")
                                for event in event_list:
                                    click.echo(f"  • {event}")
                        except json.JSONDecodeError:
                            pass
        
    except Exception as e:
        click.echo(f"❌ Failed to retrieve details: {e}")
        sys.exit(1)


@cli.command()
@click.pass_context
def config(ctx):
    """Show current configuration"""
    try:
        settings = get_settings()
        config_dict = settings.to_dict()
        
        click.echo("⚙️  Current Configuration")
        click.echo("=" * 50)
        click.echo(json.dumps(config_dict, indent=2, default=str))
        
    except Exception as e:
        click.echo(f"❌ Failed to show configuration: {e}")
        sys.exit(1)


@cli.command()
@click.option('--save-to-db', is_flag=True, help='Save features to database')
@click.pass_context
def generate_features(ctx, save_to_db):
    """Generate features for machine learning"""
    try:
        click.echo("🔧 Generating features from historical data...")
        
        pipeline = FeatureEngineeringPipeline()
        features_df = pipeline.create_features(save_to_db=save_to_db)
        
        click.echo(f"✅ Generated {len(features_df.columns)} features from {len(features_df)} samples")
        
        # Show feature summary
        if ctx.obj.get('verbose'):
            click.echo("\n📊 Feature Summary:")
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
            
            for category, count in feature_categories.items():
                click.echo(f"  {category}: {count} features")
        
        if save_to_db:
            click.echo("💾 Features saved to database")
        
    except Exception as e:
        click.echo(f"❌ Feature generation failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--models', multiple=True, help='Specific models to train')
@click.option('--no-save', is_flag=True, help='Do not save models to disk')
@click.option('--evaluate', is_flag=True, help='Evaluate models after training')
@click.pass_context
def train_models(ctx, models, no_save, evaluate):
    """Train machine learning models"""
    try:
        click.echo("🤖 Training machine learning models...")
        
        pipeline = ModelPipeline()
        
        # Train models
        models_to_train = list(models) if models else None
        save_models = not no_save
        
        if models_to_train:
            click.echo(f"Training specific models: {', '.join(models_to_train)}")
        else:
            click.echo("Training all available models...")
        
        training_results = pipeline.train_all_models(
            models_to_train=models_to_train,
            save_models=save_models
        )
        
        # Display results
        successful_models = []
        failed_models = []
        
        click.echo("\n📊 Training Results:")
        for model_name, metrics in training_results.items():
            if 'error' in metrics:
                click.echo(f"❌ {model_name}: FAILED - {metrics['error']}")
                failed_models.append(model_name)
            else:
                click.echo(f"✅ {model_name}: SUCCESS")
                successful_models.append(model_name)
                
                if ctx.obj.get('verbose'):
                    for metric_name, value in metrics.items():
                        if isinstance(value, (int, float)):
                            click.echo(f"   {metric_name}: {value:.4f}")
        
        click.echo(f"\n🎯 Summary: {len(successful_models)} successful, {len(failed_models)} failed")
        
        # Show best model
        if successful_models:
            best_model, best_metrics = pipeline.get_best_model()
            if best_model:
                click.echo(f"🏆 Best model: {best_model}")
        
        # Evaluate if requested
        if evaluate and successful_models:
            click.echo("\n📈 Evaluating models...")
            evaluation_results = pipeline.evaluate_models()
            
            for model_name, eval_metrics in evaluation_results.items():
                if 'error' not in eval_metrics:
                    r2 = eval_metrics.get('r2', 'N/A')
                    rmse = eval_metrics.get('rmse', 'N/A')
                    click.echo(f"  {model_name}: R² = {r2:.3f}, RMSE = {rmse:.3f}")
        
    except Exception as e:
        click.echo(f"❌ Model training failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--model', default='best', help='Model to use for prediction')
@click.option('--steps', default=1, help='Number of steps ahead to predict')
@click.option('--ensemble', is_flag=True, help='Use ensemble prediction')
@click.pass_context
def predict(ctx, model, steps, ensemble):
    """Make predictions with trained models"""
    try:
        pipeline = ModelPipeline()
        
        # Load latest models
        click.echo("📥 Loading trained models...")
        loaded_models = pipeline.load_latest_models()
        
        if not any(loaded_models.values()):
            click.echo("❌ No trained models found. Run 'train-models' first.")
            sys.exit(1)
        
        loaded_count = sum(loaded_models.values())
        click.echo(f"✅ Loaded {loaded_count} trained models")
        
        if ensemble:
            click.echo("🔮 Making ensemble prediction...")
            try:
                result = pipeline.create_ensemble_prediction(steps_ahead=steps)
                
                pred_value = result['predictions'][0] if result['predictions'] else 'N/A'
                confidence = result.get('confidence', 'N/A')
                
                click.echo(f"\n🎯 Ensemble Prediction:")
                click.echo(f"   Predicted minutes to midnight: {pred_value:.2f}")
                click.echo(f"   Confidence: {confidence:.3f}")
                click.echo(f"   Component models: {', '.join(result['component_models'])}")
                
            except Exception as e:
                click.echo(f"❌ Ensemble prediction failed: {e}")
                sys.exit(1)
        
        else:
            # Single model prediction
            if model == 'best':
                best_model, _ = pipeline.get_best_model()
                if not best_model:
                    click.echo("❌ No best model found")
                    sys.exit(1)
                model_name = best_model
            else:
                model_name = model
            
            click.echo(f"🔮 Making prediction with {model_name}...")
            
            try:
                result = pipeline.predict(model_name, steps_ahead=steps)
                
                pred_value = result['predictions'][0] if result['predictions'] else 'N/A'
                confidence = result.get('confidence', 'N/A')
                
                click.echo(f"\n🎯 Prediction from {model_name}:")
                click.echo(f"   Predicted minutes to midnight: {pred_value:.2f}")
                click.echo(f"   Confidence: {confidence:.3f}")
                click.echo(f"   Steps ahead: {steps}")
                
            except Exception as e:
                click.echo(f"❌ Prediction failed: {e}")
                sys.exit(1)
        
    except Exception as e:
        click.echo(f"❌ Prediction system failed: {e}")
        sys.exit(1)


@cli.command()
@click.pass_context
def model_summary(ctx):
    """Show summary of all models"""
    try:
        pipeline = ModelPipeline()
        
        # Load models
        loaded_models = pipeline.load_latest_models()
        summary = pipeline.get_model_summary()
        
        click.echo("🤖 Model Summary")
        click.echo("=" * 50)
        click.echo(f"Total models: {summary['total_models']}")
        click.echo(f"Trained models: {summary['trained_models']}")
        
        click.echo("\n📊 Model Details:")
        
        for name, details in summary['model_details'].items():
            status = "✅ TRAINED" if details['is_trained'] else "❌ NOT TRAINED"
            click.echo(f"\n{name}: {status}")
            click.echo(f"  Type: {details['model_type']}")
            click.echo(f"  Features: {details['num_features']}")
            
            performance = details.get('performance', {})
            if performance and isinstance(performance, dict):
                for metric, value in performance.items():
                    if isinstance(value, (int, float)) and not metric.startswith('cv_'):
                        click.echo(f"  {metric}: {value:.4f}")
        
    except Exception as e:
        click.echo(f"❌ Failed to get model summary: {e}")
        sys.exit(1)


if __name__ == '__main__':
    # Install tabulate if not available
    try:
        import tabulate
    except ImportError:
        click.echo("Installing required package: tabulate")
        import subprocess
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'tabulate'])
        import tabulate
    
    cli()