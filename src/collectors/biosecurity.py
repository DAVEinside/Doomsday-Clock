"""
Biosecurity Data Collectors for Doomsday Clock Predictor

Collects biological threat and pandemic risk data from various sources.
"""

import re
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import requests
from bs4 import BeautifulSoup

from .base import WebScrapingCollector, APICollector, DataValidationError
from ..utils import get_logger


class WHODataCollector(WebScrapingCollector):
    """Collector for World Health Organization (WHO) health emergencies and outbreak data"""
    
    def __init__(self):
        super().__init__('who_biosecurity', 'biosecurity')
        self.logger = get_logger('collector.biosecurity.who')
        
        # WHO data URLs
        self.emergencies_url = "https://www.who.int/emergencies/"
        self.outbreak_news_url = "https://www.who.int/emergencies/disease-outbreak-news"
        self.health_security_url = "https://www.who.int/health-topics/health-security"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect biosecurity data from WHO"""
        self.logger.info("Collecting biosecurity data from WHO")
        
        collected_data = {
            'source': 'who_biosecurity',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'current_emergencies': self._collect_current_emergencies(),
            'outbreak_surveillance': self._collect_outbreak_surveillance(),
            'health_security_indicators': self._collect_health_security_indicators(),
            'pandemic_preparedness': self._collect_pandemic_preparedness_data()
        }
        
        # Count data points
        total_items = len(collected_data.get('current_emergencies', []))
        total_items += len(collected_data.get('outbreak_surveillance', []))
        total_items += len(collected_data.get('health_security_indicators', []))
        
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_current_emergencies(self) -> List[Dict[str, Any]]:
        """Collect current WHO health emergencies"""
        try:
            # Simulate current health emergencies (would normally scrape WHO emergency page)
            emergencies = [
                {
                    'name': 'COVID-19 Pandemic',
                    'status': 'ongoing_monitoring',
                    'declaration_date': datetime(2020, 3, 11),
                    'last_updated': datetime.utcnow() - timedelta(days=7),
                    'risk_level': 'high',
                    'affected_regions': ['global'],
                    'key_concerns': [
                        'Variant emergence',
                        'Healthcare system capacity',
                        'Vaccine equity'
                    ]
                },
                {
                    'name': 'Mpox (Monkeypox) Outbreak',
                    'status': 'ongoing_monitoring',
                    'declaration_date': datetime(2022, 7, 23),
                    'last_updated': datetime.utcnow() - timedelta(days=14),
                    'risk_level': 'medium',
                    'affected_regions': ['global'],
                    'key_concerns': [
                        'Transmission patterns',
                        'Vaccine availability',
                        'Stigmatization issues'
                    ]
                },
                {
                    'name': 'Ebola Virus Disease - Ongoing Risk',
                    'status': 'endemic_surveillance',
                    'last_updated': datetime.utcnow() - timedelta(days=30),
                    'risk_level': 'medium',
                    'affected_regions': ['west_africa', 'central_africa'],
                    'key_concerns': [
                        'Cross-border transmission',
                        'Healthcare worker safety',
                        'Community resistance'
                    ]
                }
            ]
            
            return emergencies
            
        except Exception as e:
            self.logger.error(f"Failed to collect current emergencies: {e}")
            return []
    
    def _collect_outbreak_surveillance(self) -> List[Dict[str, Any]]:
        """Collect outbreak surveillance reports"""
        try:
            # Simulate Disease Outbreak News reports
            surveillance_reports = [
                {
                    'title': 'Avian Influenza A(H5N1) - Multiple Countries',
                    'date': datetime.utcnow() - timedelta(days=15),
                    'location': 'Multiple countries',
                    'pathogen': 'Influenza A(H5N1)',
                    'severity': 'medium',
                    'summary': 'Continued reports of highly pathogenic avian influenza in wild birds and poultry',
                    'human_cases': 0,
                    'zoonotic_potential': 'high',
                    'concerns': [
                        'Spillover to mammals',
                        'Potential human adaptation',
                        'Poultry industry impact'
                    ]
                },
                {
                    'title': 'Marburg Virus Disease - Equatorial Guinea',
                    'date': datetime.utcnow() - timedelta(days=30),
                    'location': 'Equatorial Guinea',
                    'pathogen': 'Marburg Virus',
                    'severity': 'high',
                    'summary': 'Ongoing outbreak of Marburg virus disease with cross-border concerns',
                    'human_cases': 23,
                    'case_fatality_rate': 0.65,
                    'concerns': [
                        'High mortality rate',
                        'Cross-border spread risk',
                        'Limited treatment options'
                    ]
                },
                {
                    'title': 'Cholera - Global Resurgence',
                    'date': datetime.utcnow() - timedelta(days=45),
                    'location': 'Multiple countries',
                    'pathogen': 'Vibrio cholerae',
                    'severity': 'medium',
                    'summary': 'Unusual increase in cholera outbreaks in multiple regions',
                    'human_cases': 5000,
                    'concerns': [
                        'Antibiotic resistance',
                        'Climate change impact',
                        'Vaccine shortage'
                    ]
                }
            ]
            
            return surveillance_reports
            
        except Exception as e:
            self.logger.error(f"Failed to collect outbreak surveillance: {e}")
            return []
    
    def _collect_health_security_indicators(self) -> List[Dict[str, Any]]:
        """Collect health security and preparedness indicators"""
        try:
            indicators = [
                {
                    'indicator': 'Global Health Security Index Average',
                    'current_value': 38.9,
                    'scale': '0-100',
                    'trend': 'declining',
                    'last_assessment': datetime(2021, 12, 1),
                    'context': 'Most countries inadequately prepared for epidemics'
                },
                {
                    'indicator': 'IHR Core Capacity Compliance',
                    'current_value': 67,
                    'scale': '0-100 percent',
                    'trend': 'slow_improvement',
                    'last_assessment': datetime.utcnow() - timedelta(days=180),
                    'context': 'International Health Regulations capacity building'
                },
                {
                    'indicator': 'Antimicrobial Resistance Threat Level',
                    'current_value': 'high',
                    'trend': 'increasing',
                    'last_assessment': datetime.utcnow() - timedelta(days=90),
                    'context': 'Rising resistance to critical antimicrobials'
                },
                {
                    'indicator': 'Laboratory Biosafety Incidents',
                    'current_value': 12,
                    'period': 'last_12_months',
                    'trend': 'stable',
                    'context': 'Reported incidents in high-containment laboratories'
                }
            ]
            
            return indicators
            
        except Exception as e:
            self.logger.error(f"Failed to collect health security indicators: {e}")
            return []
    
    def _collect_pandemic_preparedness_data(self) -> Dict[str, Any]:
        """Collect pandemic preparedness and response data"""
        try:
            preparedness_data = {
                'global_preparedness_monitoring_board': {
                    'latest_report': 'A World in Disorder: Global Preparedness Monitoring Board Annual Report 2023',
                    'key_findings': [
                        'Inadequate financing for pandemic preparedness',
                        'Weak health systems in many countries',
                        'Limited global coordination mechanisms'
                    ],
                    'risk_assessment': 'high'
                },
                'pandemic_fund': {
                    'total_pledged': '1.6 billion USD',
                    'disbursed': '300 million USD',
                    'funding_gap': 'significant',
                    'priority_areas': ['surveillance', 'laboratories', 'workforce']
                },
                'who_hub_for_pandemic_intelligence': {
                    'status': 'operational',
                    'location': 'Berlin, Germany',
                    'focus': 'Early detection and assessment of pandemic threats',
                    'data_sources': 1200
                },
                'one_health_approach': {
                    'implementation_status': 'partial',
                    'participating_countries': 150,
                    'key_challenges': [
                        'Intersectoral coordination',
                        'Resource allocation',
                        'Capacity building'
                    ]
                }
            }
            
            return preparedness_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect pandemic preparedness data: {e}")
            return {'error': str(e)}
    
    def calculate_biosecurity_risk_score(self) -> float:
        """Calculate a biosecurity risk score based on collected data"""
        try:
            data = self.collect_data()
            risk_factors = []
            
            # Emergency status risk
            emergencies = data.get('current_emergencies', [])
            high_risk_emergencies = len([e for e in emergencies if e.get('risk_level') == 'high'])
            emergency_risk = min(10, high_risk_emergencies * 3)
            risk_factors.append(emergency_risk)
            
            # Outbreak surveillance risk
            surveillance = data.get('outbreak_surveillance', [])
            high_severity_outbreaks = len([s for s in surveillance if s.get('severity') == 'high'])
            recent_outbreaks = len([s for s in surveillance 
                                 if (datetime.utcnow() - s.get('date', datetime.min)).days <= 60])
            
            outbreak_risk = min(10, (high_severity_outbreaks * 2 + recent_outbreaks) / 2)
            risk_factors.append(outbreak_risk)
            
            # Health security indicators risk
            indicators = data.get('health_security_indicators', [])
            declining_indicators = len([i for i in indicators if i.get('trend') == 'declining'])
            increasing_threats = len([i for i in indicators if i.get('trend') == 'increasing'])
            
            indicator_risk = min(10, (declining_indicators + increasing_threats * 1.5) * 2)
            risk_factors.append(indicator_risk)
            
            # Calculate composite risk
            if risk_factors:
                return sum(risk_factors) / len(risk_factors)
            else:
                return 5.0  # Default moderate risk
                
        except Exception as e:
            self.logger.error(f"Failed to calculate biosecurity risk score: {e}")
            return 5.0


class CDCDataCollector(WebScrapingCollector):
    """Collector for CDC biosecurity and emerging threat data"""
    
    def __init__(self):
        super().__init__('cdc_biosecurity', 'biosecurity')
        self.logger = get_logger('collector.biosecurity.cdc')
        
        self.emerging_threats_url = "https://www.cdc.gov/emerging-infectious-diseases/"
        self.bioterrorism_url = "https://www.cdc.gov/bioterrorism/"
        self.laboratory_security_url = "https://www.cdc.gov/labbiosafety/"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect biosecurity data from CDC"""
        self.logger.info("Collecting biosecurity data from CDC")
        
        collected_data = {
            'source': 'cdc_biosecurity',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'emerging_infectious_diseases': self._collect_emerging_diseases(),
            'bioterrorism_agents': self._collect_bioterrorism_agents(),
            'laboratory_incidents': self._collect_lab_incidents(),
            'antimicrobial_resistance': self._collect_amr_data()
        }
        
        # Count items
        total_items = len(collected_data.get('emerging_infectious_diseases', []))
        total_items += len(collected_data.get('bioterrorism_agents', []))
        total_items += len(collected_data.get('laboratory_incidents', []))
        
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_emerging_diseases(self) -> List[Dict[str, Any]]:
        """Collect emerging infectious disease data"""
        try:
            # Simulate CDC emerging infectious disease monitoring
            diseases = [
                {
                    'disease': 'Candida auris',
                    'category': 'fungal',
                    'threat_level': 'urgent',
                    'emergence_trend': 'increasing',
                    'geographic_spread': 'global',
                    'drug_resistance': 'multidrug_resistant',
                    'mortality_rate': 0.30,
                    'last_updated': datetime.utcnow() - timedelta(days=30),
                    'key_concerns': [
                        'Difficult to identify',
                        'Spreads in healthcare settings',
                        'Often multidrug-resistant'
                    ]
                },
                {
                    'disease': 'Nipah Virus',
                    'category': 'viral',
                    'threat_level': 'high',
                    'emergence_trend': 'periodic_outbreaks',
                    'geographic_spread': 'south_asia',
                    'mortality_rate': 0.75,
                    'last_updated': datetime.utcnow() - timedelta(days=45),
                    'key_concerns': [
                        'High mortality rate',
                        'Person-to-person transmission',
                        'No approved treatment'
                    ]
                },
                {
                    'disease': 'Crimean-Congo Hemorrhagic Fever',
                    'category': 'viral',
                    'threat_level': 'medium',
                    'emergence_trend': 'expanding_range',
                    'geographic_spread': 'eurasia_africa',
                    'mortality_rate': 0.30,
                    'vector': 'ticks',
                    'last_updated': datetime.utcnow() - timedelta(days=60),
                    'key_concerns': [
                        'Expanding geographic range',
                        'Climate change impact',
                        'Limited treatment options'
                    ]
                }
            ]
            
            return diseases
            
        except Exception as e:
            self.logger.error(f"Failed to collect emerging diseases: {e}")
            return []
    
    def _collect_bioterrorism_agents(self) -> List[Dict[str, Any]]:
        """Collect bioterrorism agent monitoring data"""
        try:
            # CDC Category A, B, C bioterrorism agents (simplified)
            agents = [
                {
                    'agent': 'Bacillus anthracis (Anthrax)',
                    'category': 'A',
                    'threat_type': 'bacterial',
                    'transmission': 'inhalation_cutaneous_gastrointestinal',
                    'weaponization_potential': 'high',
                    'mortality_rate': 0.90,  # Inhalational anthrax if untreated
                    'surveillance_status': 'active',
                    'countermeasures': ['antibiotics', 'vaccine'],
                    'last_assessment': datetime.utcnow() - timedelta(days=180)
                },
                {
                    'agent': 'Variola major (Smallpox)',
                    'category': 'A',
                    'threat_type': 'viral',
                    'transmission': 'respiratory_droplets',
                    'weaponization_potential': 'high',
                    'mortality_rate': 0.30,
                    'surveillance_status': 'eradicated_monitored',
                    'countermeasures': ['vaccine'],
                    'last_assessment': datetime.utcnow() - timedelta(days=90)
                },
                {
                    'agent': 'Francisella tularensis (Tularemia)',
                    'category': 'A',
                    'threat_type': 'bacterial',
                    'transmission': 'aerosol_arthropod_contact',
                    'weaponization_potential': 'medium',
                    'mortality_rate': 0.05,
                    'surveillance_status': 'routine',
                    'countermeasures': ['antibiotics'],
                    'last_assessment': datetime.utcnow() - timedelta(days=120)
                }
            ]
            
            return agents
            
        except Exception as e:
            self.logger.error(f"Failed to collect bioterrorism agents: {e}")
            return []
    
    def _collect_lab_incidents(self) -> List[Dict[str, Any]]:
        """Collect laboratory biosafety incident data"""
        try:
            # Simulate laboratory incident reports (would be anonymized in reality)
            incidents = [
                {
                    'incident_type': 'exposure',
                    'biosafety_level': 'BSL-3',
                    'pathogen_category': 'bacterial',
                    'date': datetime.utcnow() - timedelta(days=45),
                    'severity': 'medium',
                    'cause': 'procedural_violation',
                    'personnel_affected': 1,
                    'containment_breach': False,
                    'lessons_learned': 'Improved training protocols implemented'
                },
                {
                    'incident_type': 'equipment_failure',
                    'biosafety_level': 'BSL-4',
                    'date': datetime.utcnow() - timedelta(days=90),
                    'severity': 'high',
                    'cause': 'ventilation_system_malfunction',
                    'personnel_affected': 0,
                    'containment_breach': False,
                    'response': 'Emergency protocols activated, facility sealed'
                },
                {
                    'incident_type': 'sample_mishandling',
                    'biosafety_level': 'BSL-2',
                    'pathogen_category': 'viral',
                    'date': datetime.utcnow() - timedelta(days=120),
                    'severity': 'low',
                    'cause': 'documentation_error',
                    'personnel_affected': 0,
                    'corrective_action': 'Enhanced labeling and tracking systems'
                }
            ]
            
            return incidents
            
        except Exception as e:
            self.logger.error(f"Failed to collect lab incidents: {e}")
            return []
    
    def _collect_amr_data(self) -> Dict[str, Any]:
        """Collect antimicrobial resistance data"""
        try:
            amr_data = {
                'threat_report_year': 2023,
                'estimated_deaths_annually': 35000,
                'estimated_infections_annually': 2800000,
                'urgent_threats': [
                    'Carbapenem-resistant Enterobacteriaceae (CRE)',
                    'Drug-resistant Neisseria gonorrhoeae',
                    'Candida auris'
                ],
                'serious_threats': [
                    'Multidrug-resistant Acinetobacter',
                    'Drug-resistant Campylobacter',
                    'Fluconazole-resistant Candida'
                ],
                'concerning_threats': [
                    'Erythromycin-resistant Group A Strep',
                    'Clindamycin-resistant Group B Strep'
                ],
                'watch_list': [
                    'Azole-resistant Aspergillus fumigatus',
                    'Drug-resistant Mycoplasma genitalium'
                ],
                'economic_burden': {
                    'healthcare_costs': '4.6 billion USD annually',
                    'productivity_losses': 'significant',
                    'context': 'US estimates'
                }
            }
            
            return amr_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect AMR data: {e}")
            return {'error': str(e)}


class GISAIDDataCollector(APICollector):
    """Collector for GISAID (Global Initiative on Sharing Avian Influenza Data) genomic surveillance"""
    
    def __init__(self):
        super().__init__('gisaid', 'biosecurity')
        self.logger = get_logger('collector.biosecurity.gisaid')
        
        # Note: GISAID requires authentication and has specific terms of use
        # This is a simplified simulation for demonstration
        self.base_url = "https://www.gisaid.org"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect genomic surveillance data from GISAID"""
        self.logger.info("Collecting genomic surveillance data from GISAID")
        
        collected_data = {
            'source': 'gisaid',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'variant_tracking': self._collect_variant_data(),
            'submission_statistics': self._collect_submission_stats(),
            'geographic_distribution': self._collect_geographic_data()
        }
        
        # Count sequences (simulated)
        total_items = collected_data.get('submission_statistics', {}).get('total_sequences', 0)
        
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_variant_data(self) -> Dict[str, Any]:
        """Collect pathogen variant tracking data"""
        try:
            # Simulate variant surveillance data (primarily for influenza and SARS-CoV-2)
            variant_data = {
                'sars_cov_2': {
                    'circulating_variants': [
                        {
                            'variant': 'BA.2.86 (Pirola)',
                            'who_label': 'Variant Under Monitoring',
                            'first_detected': datetime(2023, 7, 1),
                            'geographic_spread': 'multiple_countries',
                            'mutations_of_concern': 30,
                            'immune_escape_potential': 'moderate'
                        },
                        {
                            'variant': 'XBB.1.5 (Kraken)',
                            'who_label': 'Variant of Interest',
                            'first_detected': datetime(2022, 10, 1),
                            'geographic_spread': 'global',
                            'transmissibility': 'increased',
                            'immune_escape_potential': 'moderate'
                        }
                    ],
                    'total_sequences': 15000000,
                    'weekly_submissions': 50000
                },
                'influenza_a_h5n1': {
                    'clades_circulating': ['2.3.4.4b', '2.3.2.1c'],
                    'mammalian_adaptations': [
                        'PB2 E627K mutation detected',
                        'HA receptor binding changes'
                    ],
                    'geographic_spread': 'global',
                    'spillover_events': 145,
                    'human_cases': 0
                },
                'influenza_seasonal': {
                    'h3n2_drift': 'moderate',
                    'h1n1_stability': 'stable',
                    'vaccine_match_prediction': 'good'
                }
            }
            
            return variant_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect variant data: {e}")
            return {'error': str(e)}
    
    def _collect_submission_stats(self) -> Dict[str, Any]:
        """Collect GISAID submission statistics"""
        try:
            stats = {
                'total_sequences': 16500000,
                'total_contributors': 3500,
                'countries_represented': 195,
                'recent_submissions': {
                    'last_30_days': 1200000,
                    'last_7_days': 350000,
                    'yesterday': 50000
                },
                'data_quality_metrics': {
                    'complete_sequences': 0.92,
                    'high_coverage': 0.87,
                    'metadata_completeness': 0.84
                },
                'pathogen_distribution': {
                    'sars_cov_2': 0.85,
                    'influenza_a': 0.10,
                    'influenza_b': 0.03,
                    'other': 0.02
                }
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to collect submission stats: {e}")
            return {'error': str(e)}
    
    def _collect_geographic_data(self) -> List[Dict[str, Any]]:
        """Collect geographic distribution of surveillance data"""
        try:
            geographic_data = [
                {
                    'region': 'North America',
                    'sequences_contributed': 4500000,
                    'surveillance_intensity': 'high',
                    'recent_activity': 'very_high'
                },
                {
                    'region': 'Europe',
                    'sequences_contributed': 5200000,
                    'surveillance_intensity': 'very_high',
                    'recent_activity': 'high'
                },
                {
                    'region': 'Asia',
                    'sequences_contributed': 3800000,
                    'surveillance_intensity': 'high',
                    'recent_activity': 'high'
                },
                {
                    'region': 'Africa',
                    'sequences_contributed': 850000,
                    'surveillance_intensity': 'medium',
                    'recent_activity': 'medium'
                },
                {
                    'region': 'South America',
                    'sequences_contributed': 1200000,
                    'surveillance_intensity': 'medium',
                    'recent_activity': 'medium'
                },
                {
                    'region': 'Oceania',
                    'sequences_contributed': 950000,
                    'surveillance_intensity': 'high',
                    'recent_activity': 'medium'
                }
            ]
            
            return geographic_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect geographic data: {e}")
            return []


class BiosecurityDataAggregator:
    """Aggregates biosecurity data from multiple sources"""
    
    def __init__(self):
        self.logger = get_logger('collector.biosecurity.aggregator')
        self.collectors = {
            'who': WHODataCollector(),
            'cdc': CDCDataCollector(),
            'gisaid': GISAIDDataCollector()
        }
    
    def collect_all_biosecurity_data(self) -> Dict[str, Any]:
        """Collect data from all biosecurity sources"""
        self.logger.info("Collecting data from all biosecurity sources")
        
        aggregated_data = {
            'collection_timestamp': datetime.utcnow(),
            'sources': {},
            'aggregated_metrics': {}
        }
        
        # Collect from all sources
        for source_name, collector in self.collectors.items():
            try:
                self.logger.info(f"Collecting from {source_name}")
                data = collector.collect_data()
                aggregated_data['sources'][source_name] = data
                
            except Exception as e:
                self.logger.error(f"Failed to collect from {source_name}: {e}")
                aggregated_data['sources'][source_name] = {'error': str(e)}
        
        # Calculate aggregated metrics
        aggregated_data['aggregated_metrics'] = self._calculate_aggregated_metrics(aggregated_data['sources'])
        
        return aggregated_data
    
    def _calculate_aggregated_metrics(self, sources_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate aggregated biosecurity risk metrics"""
        try:
            metrics = {}
            
            # Current emergencies risk
            emergency_count = 0
            high_risk_emergencies = 0
            
            if 'who' in sources_data and 'current_emergencies' in sources_data['who']:
                emergencies = sources_data['who']['current_emergencies']
                emergency_count = len(emergencies)
                high_risk_emergencies = len([e for e in emergencies if e.get('risk_level') == 'high'])
            
            metrics['active_emergencies'] = emergency_count
            metrics['emergency_risk_score'] = min(10, (high_risk_emergencies * 3 + emergency_count) / 2)
            
            # Emerging disease threats
            threat_count = 0
            urgent_threats = 0
            
            if 'cdc' in sources_data:
                cdc_data = sources_data['cdc']
                if 'emerging_infectious_diseases' in cdc_data:
                    diseases = cdc_data['emerging_infectious_diseases']
                    threat_count = len(diseases)
                    urgent_threats = len([d for d in diseases if d.get('threat_level') == 'urgent'])
                
                if 'bioterrorism_agents' in cdc_data:
                    agents = cdc_data['bioterrorism_agents']
                    category_a_agents = len([a for a in agents if a.get('category') == 'A'])
                    metrics['bioterrorism_risk_score'] = min(10, category_a_agents * 1.5)
            
            metrics['emerging_threats_count'] = threat_count
            metrics['threat_risk_score'] = min(10, (urgent_threats * 4 + threat_count) / 2)
            
            # Surveillance capacity (based on GISAID data)
            if 'gisaid' in sources_data and 'submission_statistics' in sources_data['gisaid']:
                stats = sources_data['gisaid']['submission_statistics']
                recent_submissions = stats.get('recent_submissions', {}).get('last_7_days', 0)
                
                # Higher submission rate indicates better surveillance
                surveillance_score = min(10, recent_submissions / 50000 * 8)  # Normalize to 0-10
                metrics['surveillance_capacity_score'] = surveillance_score
                metrics['surveillance_risk_score'] = max(0, 10 - surveillance_score)  # Invert
            
            # Composite biosecurity risk
            risk_components = [
                metrics.get('emergency_risk_score', 5),
                metrics.get('threat_risk_score', 5),
                metrics.get('bioterrorism_risk_score', 3),
                metrics.get('surveillance_risk_score', 5)
            ]
            
            metrics['composite_biosecurity_risk'] = sum(risk_components) / len(risk_components)
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Failed to calculate aggregated biosecurity metrics: {e}")
            return {'error': str(e)}