# Doomsday Clock Predictor

A comprehensive system to predict Doomsday Clock movements using multiple global risk data sources, machine learning models, and real-time monitoring.

## Overview

The Doomsday Clock, maintained by the Bulletin of the Atomic Scientists, serves as a symbol of global catastrophic risk. This project aims to create a predictive system that can forecast potential changes to the Clock's position by analyzing various risk factors including nuclear threats, climate change, biosecurity risks, emerging technologies, and geopolitical tensions.

## Features

- **Multi-domain Risk Analysis**: Tracks nuclear, climate, biosecurity, AI/technology, and geopolitical risks
- **Historical Data Integration**: Comprehensive analysis of all 26 Clock movements since 1947
- **Real-time Monitoring**: Continuous data collection from multiple authoritative sources
- **Machine Learning Predictions**: Advanced models for forecasting Clock movements
- **Interactive Dashboard**: Web-based visualization and analysis tools
- **API Access**: RESTful API for programmatic access to predictions and data

## Project Structure

```
doomsday_clock/
├── src/
│   ├── collectors/          # Data collection modules
│   ├── processors/          # Data processing and feature engineering
│   ├── models/             # Machine learning models
│   ├── api/                # API endpoints
│   ├── database/           # Database operations
│   ├── utils/              # Utility functions
│   └── config/             # Configuration management
├── tests/                  # Test suites
├── data/                   # Data storage
├── docs/                   # Documentation
├── notebooks/              # Jupyter notebooks for analysis
└── scripts/                # Utility scripts
```

## Getting Started

### Prerequisites

- Python 3.8+
- Virtual environment (recommended)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd doomsday_clock
```

2. Create and activate virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up configuration:
```bash
cp config/config.example.yaml config/config.yaml
# Edit config.yaml with your settings
```

### Quick Start

1. Initialize the database:
```bash
python scripts/init_db.py
```

2. Collect historical data:
```bash
python scripts/collect_historical_data.py
```

3. Run the API server:
```bash
python -m src.api.main
```

## Data Sources

### Nuclear Domain
- SIPRI Nuclear Forces Database
- Federation of American Scientists (FAS) Nuclear Notebook
- Nuclear Threat Initiative (NTI) Nuclear Security Index
- Arms Control Association reports

### Climate Domain
- NOAA Global Monitoring Laboratory
- NASA Climate Change Data
- IPCC Assessment Reports
- EM-DAT Disaster Database

### Biosecurity Domain
- WHO Disease Outbreak News
- Global Health Security Index
- ProMED-mail alerts
- CDC surveillance data

### Technology Domain
- AI capability benchmarks
- Cybersecurity incident reports
- Autonomous weapons development tracking
- Quantum computing milestones

### Geopolitical Domain
- Uppsala Conflict Data Program (UCDP)
- Armed Conflict Location & Event Data (ACLED)
- UN Security Council voting records
- Diplomatic relations tracking

## Model Architecture

The prediction system employs multiple approaches:

1. **Time Series Forecasting**: ARIMA, Prophet, LSTM for temporal patterns
2. **Classification Models**: Random Forest, XGBoost for risk level classification
3. **Anomaly Detection**: Isolation Forest, autoencoders for unusual events
4. **Ensemble Methods**: Combining multiple models for robust predictions

## API Documentation

### Core Endpoints

- `GET /api/v1/prediction/current` - Current risk assessment and Clock prediction
- `GET /api/v1/data/historical` - Historical Clock movements and context
- `GET /api/v1/risks/breakdown` - Detailed risk factor analysis
- `GET /api/v1/features/importance` - Model feature importance scores

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Disclaimer

This project is for research and educational purposes. Predictions should not be considered as official assessments or recommendations for policy decisions. The Doomsday Clock remains the exclusive domain of the Bulletin of the Atomic Scientists.

## Acknowledgments

- Bulletin of the Atomic Scientists for maintaining the Doomsday Clock
- All data providers and research institutions
- Open source community for tools and libraries

## Contact

For questions, suggestions, or collaborations, please open an issue or contact the maintainers.