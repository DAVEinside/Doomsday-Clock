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