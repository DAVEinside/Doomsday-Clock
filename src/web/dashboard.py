"""
Interactive Web Dashboard for Doomsday Clock Predictor

Built with Plotly Dash for real-time visualizations and predictions.
"""

import dash
from dash import dcc, html, Input, Output, State, dash_table, callback
import plotly.graph_objs as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import asyncio
import threading
import time
from typing import Dict, Any, List

from ..prediction.real_time_system import create_prediction_system
from ..database.connection import DatabaseManager
from ..utils import get_logger


class DoomsdayClockDashboard:
    """Main dashboard class for the Doomsday Clock Predictor"""
    
    def __init__(self):
        self.logger = get_logger('dashboard')
        self.db_manager = DatabaseManager()
        self.prediction_system = None
        
        # Dashboard configuration
        self.app = dash.Dash(__name__)
        self.app.title = "Doomsday Clock Predictor Dashboard"
        
        # Data cache
        self.cached_data = {}
        self.cache_timestamp = None
        self.cache_duration = timedelta(minutes=5)
        
        # Background task for system initialization
        self._initialize_system()
    
    def _initialize_system(self):
        """Initialize prediction system in background"""
        def init_worker():
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                self.prediction_system = create_prediction_system(self.db_manager)
                loop.run_until_complete(self.prediction_system.initialize())
                
                self.logger.info("Prediction system initialized for dashboard")
                
            except Exception as e:
                self.logger.error(f"Failed to initialize prediction system: {e}")
        
        init_thread = threading.Thread(target=init_worker, daemon=True)
        init_thread.start()
    
    def create_layout(self):
        """Create the dashboard layout"""
        
        self.app.layout = html.Div([
            # Header
            html.Div([
                html.H1("🕐 Doomsday Clock Predictor", 
                       className="dashboard-title"),
                html.P("Real-time existential risk assessment and predictions",
                      className="dashboard-subtitle"),
                html.Div(id="last-update", className="last-update")
            ], className="header"),
            
            # Status indicators
            html.Div([
                html.Div([
                    html.Div(id="current-time", className="status-card"),
                    html.Div(id="system-status", className="status-card"),
                    html.Div(id="data-sources", className="status-card"),
                    html.Div(id="model-status", className="status-card")
                ], className="status-row")
            ], className="status-section"),
            
            # Main prediction section
            html.Div([
                html.H2("Current Prediction"),
                html.Div([
                    # Clock visualization
                    html.Div([
                        dcc.Graph(id="clock-gauge")
                    ], className="clock-section"),
                    
                    # Prediction controls and results
                    html.Div([
                        html.H3("Generate New Prediction"),
                        html.Div([
                            html.Label("Steps Ahead:"),
                            dcc.Slider(
                                id="steps-slider",
                                min=1, max=10, value=1,
                                marks={i: str(i) for i in range(1, 11)},
                                tooltip={"placement": "bottom", "always_visible": True}
                            )
                        ], className="control-group"),
                        
                        html.Div([
                            html.Label("Model:"),
                            dcc.Dropdown(
                                id="model-dropdown",
                                options=[
                                    {"label": "Best Model (Auto)", "value": "best"},
                                    {"label": "Neural Network", "value": "neural_network"},
                                    {"label": "Advanced Ensemble", "value": "advanced_ensemble"},
                                    {"label": "XGBoost", "value": "xgboost_ts"},
                                    {"label": "Prophet", "value": "prophet_ts"}
                                ],
                                value="best"
                            )
                        ], className="control-group"),
                        
                        html.Button("Generate Prediction", 
                                   id="predict-button", 
                                   className="predict-button"),
                        
                        html.Div(id="prediction-results", className="prediction-results")
                    ], className="prediction-controls")
                ], className="prediction-section")
            ], className="main-section"),
            
            # Historical data and trends
            html.Div([
                html.H2("Historical Data & Trends"),
                html.Div([
                    dcc.Graph(id="historical-chart"),
                    dcc.Graph(id="risk-factors-chart")
                ], className="charts-row")
            ], className="history-section"),
            
            # Risk Analysis
            html.Div([
                html.H2("Risk Factor Analysis"),
                html.Div([
                    dcc.Graph(id="risk-breakdown"),
                    dcc.Graph(id="risk-trends")
                ], className="charts-row")
            ], className="risk-section"),
            
            # Model Performance
            html.Div([
                html.H2("Model Performance"),
                html.Div([
                    dash_table.DataTable(
                        id="model-performance-table",
                        columns=[
                            {"name": "Model", "id": "model"},
                            {"name": "RMSE", "id": "rmse"},
                            {"name": "R²", "id": "r2"},
                            {"name": "Status", "id": "status"}
                        ],
                        style_cell={'textAlign': 'left'},
                        style_data_conditional=[
                            {
                                'if': {'row_index': 'odd'},
                                'backgroundColor': 'rgb(248, 248, 248)'
                            }
                        ]
                    )
                ], className="table-section")
            ], className="performance-section"),
            
            # Real-time data sources
            html.Div([
                html.H2("Real-Time Data Sources"),
                html.Div(id="data-sources-detail")
            ], className="sources-section"),
            
            # Auto-refresh
            dcc.Interval(
                id="auto-refresh",
                interval=30*1000,  # 30 seconds
                n_intervals=0
            ),
            
            # Store for sharing data between callbacks
            dcc.Store(id="shared-data")
            
        ], className="dashboard-container")
        
        # Add custom CSS
        self._add_custom_css()
    
    def _add_custom_css(self):
        """Add custom CSS styling"""
        self.app.index_string = '''
        <!DOCTYPE html>
        <html>
            <head>
                {%metas%}
                <title>{%title%}</title>
                {%favicon%}
                {%css%}
                <style>
                    body {
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        margin: 0;
                        padding: 0;
                        background-color: #f5f5f5;
                    }
                    .dashboard-container {
                        max-width: 1400px;
                        margin: 0 auto;
                        padding: 20px;
                    }
                    .header {
                        background: linear-gradient(135deg, #1f1f1f, #3f3f3f);
                        color: white;
                        padding: 30px;
                        border-radius: 10px;
                        margin-bottom: 20px;
                        text-align: center;
                    }
                    .dashboard-title {
                        font-size: 2.5em;
                        margin: 0;
                        font-weight: bold;
                    }
                    .dashboard-subtitle {
                        font-size: 1.2em;
                        margin: 10px 0 0 0;
                        opacity: 0.8;
                    }
                    .last-update {
                        margin-top: 10px;
                        font-size: 0.9em;
                        opacity: 0.7;
                    }
                    .status-row {
                        display: grid;
                        grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                        gap: 15px;
                        margin-bottom: 30px;
                    }
                    .status-card {
                        background: white;
                        padding: 20px;
                        border-radius: 8px;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                        text-align: center;
                    }
                    .prediction-section {
                        display: grid;
                        grid-template-columns: 1fr 1fr;
                        gap: 30px;
                        margin-bottom: 40px;
                    }
                    .clock-section {
                        background: white;
                        padding: 20px;
                        border-radius: 8px;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    }
                    .prediction-controls {
                        background: white;
                        padding: 20px;
                        border-radius: 8px;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    }
                    .control-group {
                        margin-bottom: 20px;
                    }
                    .predict-button {
                        background: #e74c3c;
                        color: white;
                        border: none;
                        padding: 15px 30px;
                        font-size: 1.1em;
                        border-radius: 5px;
                        cursor: pointer;
                        width: 100%;
                    }
                    .predict-button:hover {
                        background: #c0392b;
                    }
                    .prediction-results {
                        margin-top: 20px;
                        padding: 15px;
                        background: #f8f9fa;
                        border-radius: 5px;
                    }
                    .charts-row {
                        display: grid;
                        grid-template-columns: 1fr 1fr;
                        gap: 20px;
                        margin-bottom: 30px;
                    }
                    .main-section, .history-section, .risk-section, .performance-section, .sources-section {
                        background: white;
                        padding: 30px;
                        border-radius: 8px;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                        margin-bottom: 20px;
                    }
                    h2 {
                        color: #2c3e50;
                        border-bottom: 2px solid #e74c3c;
                        padding-bottom: 10px;
                    }
                    .error-message {
                        color: #e74c3c;
                        background: #fdf2f2;
                        padding: 15px;
                        border-radius: 5px;
                        border-left: 4px solid #e74c3c;
                    }
                    .success-message {
                        color: #27ae60;
                        background: #f0f9f4;
                        padding: 15px;
                        border-radius: 5px;
                        border-left: 4px solid #27ae60;
                    }
                </style>
            </head>
            <body>
                {%app_entry%}
                <footer>
                    {%config%}
                    {%scripts%}
                    {%renderer%}
                </footer>
            </body>
        </html>
        '''
    
    def setup_callbacks(self):
        """Setup dashboard callbacks"""
        
        # Main status update callback
        @self.app.callback(
            [Output("current-time", "children"),
             Output("system-status", "children"),
             Output("data-sources", "children"),
             Output("model-status", "children"),
             Output("last-update", "children")],
            [Input("auto-refresh", "n_intervals")]
        )
        def update_status(n):
            current_time = html.Div([
                html.H4("🕐 Current Time"),
                html.P(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            ])
            
            if self.prediction_system and self.prediction_system.is_initialized:
                system_status = html.Div([
                    html.H4("⚡ System Status"),
                    html.P("Online", style={"color": "green", "fontWeight": "bold"})
                ])
                
                # Get model info
                num_models = len(self.prediction_system.models)
                trained_models = len([m for m in self.prediction_system.models.values() if m.is_trained])
                
                model_status = html.Div([
                    html.H4("🤖 Models"),
                    html.P(f"{trained_models}/{num_models} Trained")
                ])
                
                data_sources = html.Div([
                    html.H4("📊 Data Sources"),
                    html.P("Real-time feeds active")
                ])
                
            else:
                system_status = html.Div([
                    html.H4("⚡ System Status"),
                    html.P("Initializing...", style={"color": "orange", "fontWeight": "bold"})
                ])
                
                model_status = html.Div([
                    html.H4("🤖 Models"),
                    html.P("Loading...")
                ])
                
                data_sources = html.Div([
                    html.H4("📊 Data Sources"),
                    html.P("Connecting...")
                ])
            
            last_update = f"Last updated: {datetime.now().strftime('%H:%M:%S')}"
            
            return current_time, system_status, data_sources, model_status, last_update
        
        # Clock gauge callback
        @self.app.callback(
            Output("clock-gauge", "figure"),
            [Input("auto-refresh", "n_intervals")]
        )
        def update_clock_gauge(n):
            try:
                # Get current clock setting (latest historical value)
                if hasattr(self.prediction_system, 'historical_data'):
                    current_minutes = self.prediction_system.historical_data.iloc[-1]['minutes_to_midnight']
                else:
                    current_minutes = 1.5  # Default current value
                
                # Create gauge chart
                fig = go.Figure(go.Indicator(
                    mode = "gauge+number+delta",
                    value = current_minutes,
                    domain = {'x': [0, 1], 'y': [0, 1]},
                    title = {'text': "Minutes to Midnight"},
                    delta = {'reference': 7.0},  # Reference to original 1947 setting
                    gauge = {
                        'axis': {'range': [None, 17]},
                        'bar': {'color': "#e74c3c"},
                        'steps': [
                            {'range': [0, 2], 'color': "#c0392b"},
                            {'range': [2, 5], 'color': "#e74c3c"},
                            {'range': [5, 10], 'color': "#f39c12"},
                            {'range': [10, 17], 'color': "#27ae60"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 2.0
                        }
                    }
                ))
                
                fig.update_layout(
                    height=400,
                    font={'color': "#2c3e50", 'family': "Arial"},
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
                
                return fig
                
            except Exception as e:
                self.logger.error(f"Error updating clock gauge: {e}")
                # Return empty figure
                return go.Figure()
        
        # Prediction callback
        @self.app.callback(
            Output("prediction-results", "children"),
            [Input("predict-button", "n_clicks")],
            [State("steps-slider", "value"),
             State("model-dropdown", "value")]
        )
        def generate_prediction(n_clicks, steps, model_name):
            if not n_clicks:
                return html.Div("Click 'Generate Prediction' to see results")
            
            if not self.prediction_system or not self.prediction_system.is_initialized:
                return html.Div("System is initializing, please wait...", 
                              className="error-message")
            
            try:
                # Generate prediction (synchronous call for now)
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                model_to_use = None if model_name == "best" else model_name
                prediction_result = loop.run_until_complete(
                    self.prediction_system.generate_prediction(
                        steps_ahead=steps, 
                        model_name=model_to_use
                    )
                )
                
                # Format results
                pred = prediction_result['prediction']
                interpretation = prediction_result['interpretation']
                
                return html.Div([
                    html.H4(f"Prediction for {pred['target_year']}", 
                           style={"color": "#2c3e50"}),
                    
                    html.Div([
                        html.H3(f"{pred['minutes_to_midnight']:.2f} minutes to midnight",
                               style={"color": "#e74c3c", "textAlign": "center"}),
                        
                        html.P([
                            html.Strong("Change: "),
                            f"{pred['change_from_current']:+.2f} minutes ({pred['direction']})"
                        ]),
                        
                        html.P([
                            html.Strong("Risk Level: "),
                            html.Span(pred['risk_level'], 
                                     style={"color": self._get_risk_color(pred['risk_level'])})
                        ]),
                        
                        html.P([
                            html.Strong("Confidence: "),
                            f"{pred['confidence']:.1%}"
                        ]),
                        
                        html.P([
                            html.Strong("Model: "),
                            prediction_result['model_info']['model_name']
                        ])
                    ], style={"backgroundColor": "#f8f9fa", "padding": "15px", "borderRadius": "5px"}),
                    
                    html.H5("Interpretation:"),
                    html.P(interpretation['summary'], style={"fontStyle": "italic"}),
                    
                    html.H5("Primary Risk Drivers:"),
                    html.Ul([
                        html.Li(driver) for driver in interpretation['primary_risk_drivers'][:3]
                    ] if interpretation['primary_risk_drivers'] else [html.Li("No significant risk drivers identified")]),
                    
                    html.P([
                        html.Strong("Historical Context: "),
                        interpretation['historical_context']
                    ], style={"fontSize": "0.9em", "color": "#666"})
                    
                ], className="success-message")
                
            except Exception as e:
                self.logger.error(f"Prediction error: {e}")
                return html.Div(f"Error generating prediction: {str(e)}", 
                              className="error-message")
        
        # Historical chart callback
        @self.app.callback(
            Output("historical-chart", "figure"),
            [Input("auto-refresh", "n_intervals")]
        )
        def update_historical_chart(n):
            try:
                if not hasattr(self.prediction_system, 'historical_data'):
                    return go.Figure()
                
                df = self.prediction_system.historical_data
                
                fig = go.Figure()
                
                # Add historical line
                fig.add_trace(go.Scatter(
                    x=df['year'],
                    y=df['minutes_to_midnight'],
                    mode='lines+markers',
                    name='Historical Clock Settings',
                    line=dict(color='#e74c3c', width=3),
                    marker=dict(size=8)
                ))
                
                # Add risk zones
                fig.add_hline(y=2, line_dash="dash", line_color="red", 
                             annotation_text="Critical Risk Zone")
                fig.add_hline(y=5, line_dash="dash", line_color="orange",
                             annotation_text="High Risk Zone")
                fig.add_hline(y=10, line_dash="dash", line_color="gold",
                             annotation_text="Medium Risk Zone")
                
                fig.update_layout(
                    title="Doomsday Clock Historical Settings",
                    xaxis_title="Year",
                    yaxis_title="Minutes to Midnight",
                    height=400,
                    hovermode='x unified',
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
                
                return fig
                
            except Exception as e:
                self.logger.error(f"Error updating historical chart: {e}")
                return go.Figure()
        
        # Model performance table callback
        @self.app.callback(
            Output("model-performance-table", "data"),
            [Input("auto-refresh", "n_intervals")]
        )
        def update_model_table(n):
            try:
                if not self.prediction_system or not hasattr(self.prediction_system, 'model_performance'):
                    return []
                
                performance_data = []
                for model_name, metrics in self.prediction_system.model_performance.items():
                    performance_data.append({
                        'model': model_name,
                        'rmse': f"{metrics.get('train_rmse', 0):.3f}",
                        'r2': f"{metrics.get('train_r2', 0):.3f}",
                        'status': "✅ Trained" if self.prediction_system.models.get(model_name, {}).is_trained else "❌ Failed"
                    })
                
                return performance_data
                
            except Exception as e:
                self.logger.error(f"Error updating model table: {e}")
                return []
    
    def _get_risk_color(self, risk_level: str) -> str:
        """Get color for risk level"""
        colors = {
            'Critical': '#c0392b',
            'High': '#e74c3c',
            'Medium': '#f39c12',
            'Low': '#27ae60'
        }
        return colors.get(risk_level, '#2c3e50')
    
    def run_server(self, debug=False, port=8050):
        """Run the dashboard server"""
        self.create_layout()
        self.setup_callbacks()
        
        self.logger.info(f"Starting dashboard server on port {port}")
        self.app.run(debug=debug, port=port, host='0.0.0.0')


def create_dashboard() -> DoomsdayClockDashboard:
    """Create and configure dashboard"""
    return DoomsdayClockDashboard()