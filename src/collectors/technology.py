"""
Technology Data Collectors for Doomsday Clock Predictor

Collects AI safety, cybersecurity, and emerging technology risk data from various sources.
"""

import re
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import requests
from bs4 import BeautifulSoup

from .base import WebScrapingCollector, APICollector, DataValidationError
from ..utils import get_logger


class AIRiskDataCollector(WebScrapingCollector):
    """Collector for AI safety and risk data from research institutions"""
    
    def __init__(self):
        super().__init__('ai_risk', 'technology')
        self.logger = get_logger('collector.technology.ai_risk')
        
        # AI safety data sources
        self.ai_index_url = "https://aiindex.stanford.edu"
        self.future_of_humanity_url = "https://www.fhi.ox.ac.uk"
        self.center_ai_safety_url = "https://www.safe.ai"
        self.anthropic_safety_url = "https://www.anthropic.com/safety"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect AI safety and risk data"""
        self.logger.info("Collecting AI safety and risk data")
        
        collected_data = {
            'source': 'ai_risk',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'capability_developments': self._collect_capability_developments(),
            'safety_research': self._collect_safety_research(),
            'governance_initiatives': self._collect_governance_initiatives(),
            'expert_assessments': self._collect_expert_assessments()
        }
        
        # Count data points
        total_items = len(collected_data.get('capability_developments', []))
        total_items += len(collected_data.get('safety_research', []))
        total_items += len(collected_data.get('governance_initiatives', []))
        
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_capability_developments(self) -> List[Dict[str, Any]]:
        """Collect recent AI capability developments"""
        try:
            # Simulate recent AI capability milestones and developments
            capabilities = [
                {
                    'capability': 'Large Language Models',
                    'milestone': 'GPT-4 and competing models reach human-level performance on many tasks',
                    'date': datetime(2023, 3, 14),
                    'organization': 'OpenAI, Anthropic, Google',
                    'risk_implications': [
                        'Potential for misuse in disinformation',
                        'Economic displacement concerns',
                        'Dual-use research implications'
                    ],
                    'capability_level': 'human_level_narrow',
                    'deployment_status': 'widely_deployed'
                },
                {
                    'capability': 'Multimodal AI Systems',
                    'milestone': 'Vision-language models achieve breakthrough performance',
                    'date': datetime(2023, 9, 1),
                    'organization': 'Multiple research groups',
                    'risk_implications': [
                        'Enhanced surveillance capabilities',
                        'Deepfake generation improvements',
                        'Autonomous system integration'
                    ],
                    'capability_level': 'superhuman_narrow',
                    'deployment_status': 'limited_deployment'
                },
                {
                    'capability': 'Code Generation',
                    'milestone': 'AI systems capable of generating complex software',
                    'date': datetime(2023, 6, 1),
                    'organization': 'GitHub, OpenAI',
                    'risk_implications': [
                        'Potential for automated malware generation',
                        'Security vulnerability introduction',
                        'Rapid capability bootstrapping'
                    ],
                    'capability_level': 'human_level_narrow',
                    'deployment_status': 'widely_deployed'
                },
                {
                    'capability': 'Scientific Research Acceleration',
                    'milestone': 'AI systems contribute to novel scientific discoveries',
                    'date': datetime(2023, 11, 1),
                    'organization': 'DeepMind, Meta',
                    'risk_implications': [
                        'Accelerated dual-use research',
                        'Potential for dangerous discoveries',
                        'Research verification challenges'
                    ],
                    'capability_level': 'superhuman_narrow',
                    'deployment_status': 'research_phase'
                }
            ]
            
            return capabilities
            
        except Exception as e:
            self.logger.error(f"Failed to collect capability developments: {e}")
            return []
    
    def _collect_safety_research(self) -> List[Dict[str, Any]]:
        """Collect AI safety research developments"""
        try:
            # Simulate AI safety research progress
            safety_research = [
                {
                    'research_area': 'Constitutional AI',
                    'progress': 'Methods for training helpful, harmless, and honest AI systems',
                    'date': datetime(2023, 8, 1),
                    'organization': 'Anthropic',
                    'maturity_level': 'early_deployment',
                    'effectiveness': 'promising',
                    'limitations': [
                        'Scalability to more capable systems unclear',
                        'Gaming of constitutional principles possible',
                        'Cultural bias in constitutional frameworks'
                    ]
                },
                {
                    'research_area': 'Mechanistic Interpretability',
                    'progress': 'Understanding internal representations and computations',
                    'date': datetime(2023, 10, 1),
                    'organization': 'Anthropic, OpenAI, academic researchers',
                    'maturity_level': 'research_phase',
                    'effectiveness': 'limited_but_growing',
                    'scope': 'Understanding neural network internals'
                },
                {
                    'research_area': 'AI Alignment Evaluation',
                    'progress': 'Benchmarks for measuring alignment and safety',
                    'date': datetime(2023, 7, 1),
                    'organization': 'Multiple research groups',
                    'maturity_level': 'development_phase',
                    'effectiveness': 'mixed_results',
                    'challenges': [
                        'Goodhart\'s law concerns',
                        'Evaluation vs. real-world performance gaps',
                        'Gaming of evaluation metrics'
                    ]
                },
                {
                    'research_area': 'Robustness and Adversarial Training',
                    'progress': 'Methods to make AI systems more robust to attacks',
                    'date': datetime(2023, 12, 1),
                    'organization': 'Academic and industry researchers',
                    'maturity_level': 'ongoing_research',
                    'effectiveness': 'partial_success',
                    'application_areas': ['Computer vision', 'NLP', 'Reinforcement learning']
                }
            ]
            
            return safety_research
            
        except Exception as e:
            self.logger.error(f"Failed to collect safety research: {e}")
            return []
    
    def _collect_governance_initiatives(self) -> List[Dict[str, Any]]:
        """Collect AI governance and policy initiatives"""
        try:
            # Simulate AI governance developments
            governance = [
                {
                    'initiative': 'EU AI Act',
                    'status': 'adopted',
                    'date': datetime(2023, 12, 8),
                    'scope': 'European Union',
                    'key_provisions': [
                        'Risk-based regulatory framework',
                        'Prohibited AI applications',
                        'High-risk system requirements',
                        'Foundation model obligations'
                    ],
                    'enforcement_date': datetime(2025, 8, 1),
                    'global_influence': 'high'
                },
                {
                    'initiative': 'US Executive Order on AI',
                    'status': 'signed',
                    'date': datetime(2023, 10, 30),
                    'scope': 'United States',
                    'key_provisions': [
                        'AI safety and security standards',
                        'Protecting privacy and civil liberties',
                        'Promoting innovation and competition',
                        'International cooperation'
                    ],
                    'implementation_timeline': '180-365 days',
                    'agency_involvement': ['NIST', 'NSF', 'DOE', 'DHS']
                },
                {
                    'initiative': 'UK AI Safety Institute',
                    'status': 'established',
                    'date': datetime(2023, 11, 2),
                    'scope': 'United Kingdom',
                    'mandate': [
                        'Evaluate AI safety risks',
                        'Develop safety guidelines',
                        'International collaboration',
                        'Frontier AI model testing'
                    ],
                    'funding': '100 million GBP over 3 years'
                },
                {
                    'initiative': 'Partnership on AI Industry Standards',
                    'status': 'ongoing',
                    'date': datetime(2023, 5, 1),
                    'scope': 'Industry consortium',
                    'participants': ['Google', 'Microsoft', 'OpenAI', 'Anthropic'],
                    'focus_areas': [
                        'Safety evaluations',
                        'Responsible deployment',
                        'Information sharing',
                        'Best practices development'
                    ]
                }
            ]
            
            return governance
            
        except Exception as e:
            self.logger.error(f"Failed to collect governance initiatives: {e}")
            return []
    
    def _collect_expert_assessments(self) -> Dict[str, Any]:
        """Collect expert assessments of AI risks"""
        try:
            # Simulate expert survey and assessment data
            assessments = {
                'expert_surveys': {
                    'ai_impacts_2023_survey': {
                        'respondents': 2778,
                        'date': datetime(2023, 8, 1),
                        'key_findings': {
                            'median_agi_timeline': '2047',
                            'probability_extremely_bad_outcome': 0.05,
                            'probability_extinction_from_ai': 0.05,
                            'high_level_machine_intelligence_by_2100': 0.69
                        }
                    },
                    'future_of_humanity_institute_survey': {
                        'respondents': 350,
                        'focus': 'AI safety researchers',
                        'date': datetime(2023, 6, 1),
                        'key_concerns': [
                            'Alignment problem',
                            'Capability control',
                            'Value learning',
                            'Robustness and monitoring'
                        ]
                    }
                },
                'institutional_assessments': {
                    'center_for_ai_safety_statement': {
                        'date': datetime(2023, 5, 30),
                        'signatories': 350,
                        'statement': 'Mitigating the risk of extinction from AI should be a global priority',
                        'notable_signatories': [
                            'Geoffrey Hinton',
                            'Yoshua Bengio',
                            'Stuart Russell',
                            'Sam Altman'
                        ]
                    },
                    'uk_ai_safety_summit_outcomes': {
                        'date': datetime(2023, 11, 1),
                        'participants': '28 countries',
                        'bletchley_declaration': 'International cooperation on AI safety',
                        'key_commitments': [
                            'Frontier AI safety research',
                            'Risk assessment frameworks',
                            'International collaboration',
                            'Inclusive development'
                        ]
                    }
                },
                'risk_assessments': {
                    'catastrophic_risk_probability': 0.10,
                    'timeline_concern': 'next_10_years',
                    'primary_risk_vectors': [
                        'Misaligned superintelligence',
                        'Rapid capability advancement',
                        'Lack of robust safety measures',
                        'Competitive deployment pressures'
                    ]
                }
            }
            
            return assessments
            
        except Exception as e:
            self.logger.error(f"Failed to collect expert assessments: {e}")
            return {'error': str(e)}
    
    def calculate_ai_risk_score(self) -> float:
        """Calculate an AI risk score based on collected data"""
        try:
            data = self.collect_data()
            risk_factors = []
            
            # Capability development risk
            capabilities = data.get('capability_developments', [])
            human_level_capabilities = len([c for c in capabilities 
                                         if c.get('capability_level') in ['human_level_narrow', 'superhuman_narrow']])
            widely_deployed = len([c for c in capabilities if c.get('deployment_status') == 'widely_deployed'])
            
            capability_risk = min(10, (human_level_capabilities * 2 + widely_deployed) / 2)
            risk_factors.append(capability_risk)
            
            # Safety research adequacy (inverse risk)
            safety_research = data.get('safety_research', [])
            mature_safety_research = len([s for s in safety_research 
                                        if s.get('maturity_level') in ['early_deployment', 'deployed']])
            
            # Lower mature safety research = higher risk
            safety_gap_risk = max(0, 8 - mature_safety_research * 2)
            risk_factors.append(safety_gap_risk)
            
            # Governance adequacy (inverse risk)
            governance = data.get('governance_initiatives', [])
            adopted_policies = len([g for g in governance if g.get('status') == 'adopted'])
            
            # Lower adopted policies = higher risk
            governance_gap_risk = max(0, 6 - adopted_policies * 1.5)
            risk_factors.append(governance_gap_risk)
            
            # Expert assessment risk
            expert_data = data.get('expert_assessments', {})
            risk_assessments = expert_data.get('risk_assessments', {})
            catastrophic_prob = risk_assessments.get('catastrophic_risk_probability', 0.05)
            
            expert_risk = catastrophic_prob * 100  # Convert to 0-10 scale
            risk_factors.append(expert_risk)
            
            # Calculate composite risk
            if risk_factors:
                return sum(risk_factors) / len(risk_factors)
            else:
                return 5.0  # Default moderate risk
                
        except Exception as e:
            self.logger.error(f"Failed to calculate AI risk score: {e}")
            return 5.0


class CyberSecurityDataCollector(WebScrapingCollector):
    """Collector for cybersecurity threats and incidents"""
    
    def __init__(self):
        super().__init__('cyber_security', 'technology')
        self.logger = get_logger('collector.technology.cyber')
        
        # Cybersecurity data sources
        self.cisa_url = "https://www.cisa.gov"
        self.nist_cybersecurity_url = "https://www.nist.gov/cybersecurity"
        self.mitre_attack_url = "https://attack.mitre.org"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect cybersecurity threat data"""
        self.logger.info("Collecting cybersecurity threat data")
        
        collected_data = {
            'source': 'cyber_security',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'threat_landscape': self._collect_threat_landscape(),
            'critical_vulnerabilities': self._collect_critical_vulnerabilities(),
            'nation_state_activities': self._collect_nation_state_activities(),
            'infrastructure_threats': self._collect_infrastructure_threats()
        }
        
        # Count items
        total_items = len(collected_data.get('threat_landscape', []))
        total_items += len(collected_data.get('critical_vulnerabilities', []))
        total_items += len(collected_data.get('nation_state_activities', []))
        
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_threat_landscape(self) -> List[Dict[str, Any]]:
        """Collect current cybersecurity threat landscape"""
        try:
            threats = [
                {
                    'threat_type': 'Ransomware',
                    'trend': 'increasing',
                    'severity': 'critical',
                    'target_sectors': ['healthcare', 'education', 'critical_infrastructure'],
                    'recent_incidents': 1200,
                    'period': 'last_quarter',
                    'economic_impact': '1.5 billion USD',
                    'attribution': 'criminal_groups',
                    'notable_groups': ['LockBit', 'ALPHV/BlackCat', 'Cl0p']
                },
                {
                    'threat_type': 'Supply Chain Attacks',
                    'trend': 'increasing',
                    'severity': 'high',
                    'target_sectors': ['software', 'technology', 'government'],
                    'recent_incidents': 45,
                    'period': 'last_year',
                    'impact_scope': 'global',
                    'attribution': 'nation_state_and_criminal',
                    'examples': ['SolarWinds-type attacks', '3CX compromise']
                },
                {
                    'threat_type': 'AI-Enhanced Attacks',
                    'trend': 'emerging',
                    'severity': 'medium_to_high',
                    'applications': [
                        'Deepfake-enhanced social engineering',
                        'AI-generated phishing content',
                        'Automated vulnerability discovery'
                    ],
                    'maturity': 'early_stage',
                    'projected_growth': 'rapid'
                },
                {
                    'threat_type': 'Cloud Infrastructure Attacks',
                    'trend': 'increasing',
                    'severity': 'high',
                    'target_platforms': ['AWS', 'Azure', 'GCP'],
                    'attack_vectors': [
                        'Misconfigurations',
                        'Identity and access management flaws',
                        'Container escapes'
                    ],
                    'recent_incidents': 300,
                    'period': 'last_quarter'
                }
            ]
            
            return threats
            
        except Exception as e:
            self.logger.error(f"Failed to collect threat landscape: {e}")
            return []
    
    def _collect_critical_vulnerabilities(self) -> List[Dict[str, Any]]:
        """Collect critical vulnerability information"""
        try:
            # Simulate critical vulnerability data (would normally query CVE databases)
            vulnerabilities = [
                {
                    'cve_id': 'CVE-2023-44487',
                    'vulnerability': 'HTTP/2 Rapid Reset Attack',
                    'cvss_score': 7.5,
                    'severity': 'high',
                    'date_published': datetime(2023, 10, 10),
                    'affected_products': ['HTTP/2 implementations'],
                    'exploitation_status': 'actively_exploited',
                    'patch_availability': 'available',
                    'attack_complexity': 'low'
                },
                {
                    'cve_id': 'CVE-2023-4966',
                    'vulnerability': 'Citrix NetScaler Information Disclosure',
                    'cvss_score': 9.4,
                    'severity': 'critical',
                    'date_published': datetime(2023, 10, 25),
                    'affected_products': ['Citrix NetScaler ADC', 'Gateway'],
                    'exploitation_status': 'actively_exploited',
                    'patch_availability': 'available',
                    'impact': 'session_token_disclosure'
                },
                {
                    'cve_id': 'CVE-2023-36884',
                    'vulnerability': 'Windows Search Remote Code Execution',
                    'cvss_score': 8.3,
                    'severity': 'high',
                    'date_published': datetime(2023, 7, 11),
                    'affected_products': ['Windows Search', 'Office'],
                    'exploitation_status': 'proof_of_concept',
                    'patch_availability': 'available',
                    'attack_vector': 'specially_crafted_documents'
                }
            ]
            
            return vulnerabilities
            
        except Exception as e:
            self.logger.error(f"Failed to collect critical vulnerabilities: {e}")
            return []
    
    def _collect_nation_state_activities(self) -> List[Dict[str, Any]]:
        """Collect nation-state cyber activities"""
        try:
            # Simulate nation-state activity tracking
            activities = [
                {
                    'actor': 'APT29 (Cozy Bear)',
                    'attribution': 'Russia',
                    'activity_period': 'ongoing',
                    'targets': ['government', 'diplomatic', 'think_tanks'],
                    'techniques': [
                        'Spear phishing',
                        'Cloud exploitation',
                        'Supply chain compromise'
                    ],
                    'recent_campaigns': [
                        'Embassy targeting campaign',
                        'Cloud service provider compromise'
                    ],
                    'sophistication': 'advanced',
                    'last_observed': datetime.utcnow() - timedelta(days=30)
                },
                {
                    'actor': 'Volt Typhoon',
                    'attribution': 'China',
                    'activity_period': 'ongoing',
                    'targets': ['critical_infrastructure', 'communications'],
                    'geographic_focus': 'US and territories',
                    'techniques': [
                        'Living off the land',
                        'Valid account abuse',
                        'Network device compromise'
                    ],
                    'objective': 'pre_positioning_for_disruption',
                    'sophistication': 'advanced',
                    'last_observed': datetime.utcnow() - timedelta(days=15)
                },
                {
                    'actor': 'Lazarus Group',
                    'attribution': 'North Korea',
                    'activity_period': 'ongoing',
                    'targets': ['financial', 'cryptocurrency', 'defense'],
                    'motivation': 'financial_and_intelligence',
                    'techniques': [
                        'Custom malware',
                        'Social engineering',
                        'Cryptocurrency theft'
                    ],
                    'estimated_theft': '1.7 billion USD (2023)',
                    'sophistication': 'advanced',
                    'last_observed': datetime.utcnow() - timedelta(days=20)
                }
            ]
            
            return activities
            
        except Exception as e:
            self.logger.error(f"Failed to collect nation-state activities: {e}")
            return []
    
    def _collect_infrastructure_threats(self) -> Dict[str, Any]:
        """Collect critical infrastructure threat data"""
        try:
            infrastructure_threats = {
                'sectors_at_risk': [
                    {
                        'sector': 'Energy',
                        'threat_level': 'high',
                        'recent_incidents': 15,
                        'primary_threats': ['Nation-state actors', 'Ransomware', 'Insider threats'],
                        'vulnerabilities': ['Legacy systems', 'Remote access', 'Supply chain']
                    },
                    {
                        'sector': 'Water and Wastewater',
                        'threat_level': 'medium',
                        'recent_incidents': 8,
                        'primary_threats': ['Ransomware', 'Physical attacks', 'Misconfigurations'],
                        'vulnerabilities': ['Unpatched systems', 'Default credentials', 'Network exposure']
                    },
                    {
                        'sector': 'Transportation',
                        'threat_level': 'high',
                        'recent_incidents': 12,
                        'primary_threats': ['Ransomware', 'Data breaches', 'System disruption'],
                        'vulnerabilities': ['Connected vehicles', 'Traffic management systems', 'Port systems']
                    },
                    {
                        'sector': 'Healthcare',
                        'threat_level': 'critical',
                        'recent_incidents': 25,
                        'primary_threats': ['Ransomware', 'Data theft', 'Medical device attacks'],
                        'vulnerabilities': ['Connected medical devices', 'Legacy systems', 'Data repositories']
                    }
                ],
                'systemic_risks': {
                    'cascade_potential': 'high',
                    'interdependency_risk': 'critical',
                    'recovery_complexity': 'high',
                    'economic_impact_potential': 'severe'
                },
                'threat_intelligence': {
                    'targeting_trends': 'increasing',
                    'attack_sophistication': 'advancing',
                    'attribution_difficulty': 'increasing',
                    'international_cooperation': 'inadequate'
                }
            }
            
            return infrastructure_threats
            
        except Exception as e:
            self.logger.error(f"Failed to collect infrastructure threats: {e}")
            return {'error': str(e)}


class EmergingTechDataCollector(WebScrapingCollector):
    """Collector for emerging technology risks (quantum, biotech, etc.)"""
    
    def __init__(self):
        super().__init__('emerging_tech', 'technology')
        self.logger = get_logger('collector.technology.emerging')
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect emerging technology risk data"""
        self.logger.info("Collecting emerging technology risk data")
        
        collected_data = {
            'source': 'emerging_tech',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'quantum_computing': self._collect_quantum_developments(),
            'biotechnology': self._collect_biotech_risks(),
            'space_technology': self._collect_space_tech_risks(),
            'surveillance_tech': self._collect_surveillance_tech()
        }
        
        total_items = 4  # Number of technology categories
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_quantum_developments(self) -> Dict[str, Any]:
        """Collect quantum computing developments and cryptographic implications"""
        try:
            quantum_data = {
                'current_capabilities': {
                    'quantum_volume': 1024,
                    'logical_qubits': 0,
                    'error_rates': 0.001,
                    'coherence_time': '100 microseconds',
                    'leading_systems': ['IBM', 'Google', 'IonQ', 'Rigetti']
                },
                'cryptographic_threat_timeline': {
                    'rsa_2048_break': '2030-2040 (estimated)',
                    'ecc_256_break': '2030-2040 (estimated)',
                    'current_threat_level': 'moderate',
                    'nist_post_quantum_standards': 'published_2024'
                },
                'recent_milestones': [
                    {
                        'achievement': 'Quantum error correction breakthrough',
                        'organization': 'Google',
                        'date': datetime(2023, 12, 6),
                        'significance': 'Below threshold error correction demonstrated'
                    },
                    {
                        'achievement': '1000+ qubit quantum processor',
                        'organization': 'Atom Computing',
                        'date': datetime(2023, 10, 24),
                        'significance': 'Largest quantum computer demonstration'
                    }
                ],
                'dual_use_concerns': [
                    'Breaking current encryption',
                    'Optimization for weapons design',
                    'Enhanced surveillance capabilities'
                ],
                'preparedness_status': {
                    'post_quantum_crypto_adoption': 'early_stage',
                    'industry_awareness': 'growing',
                    'government_preparation': 'active'
                }
            }
            
            return quantum_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect quantum developments: {e}")
            return {'error': str(e)}
    
    def _collect_biotech_risks(self) -> Dict[str, Any]:
        """Collect biotechnology dual-use risks"""
        try:
            biotech_data = {
                'dna_synthesis_monitoring': {
                    'screening_adoption': 'voluntary',
                    'coverage': 'partial',
                    'gaps': ['Academic institutions', 'International suppliers', 'DIY biology'],
                    'concerning_orders': 12,
                    'period': 'last_year'
                },
                'gain_of_function_research': {
                    'active_projects': 'classified',
                    'oversight_framework': 'HHS P3CO',
                    'international_coordination': 'limited',
                    'recent_developments': [
                        'Enhanced pathogen research guidelines',
                        'Increased funding oversight',
                        'International cooperation discussions'
                    ]
                },
                'synthetic_biology': {
                    'accessibility': 'increasing',
                    'cost_trends': 'decreasing',
                    'democratization_level': 'medium',
                    'safety_frameworks': 'developing',
                    'dual_use_potential': 'high'
                },
                'diy_biology_movement': {
                    'community_size': 'small_but_growing',
                    'safety_culture': 'variable',
                    'oversight': 'minimal',
                    'risk_assessment': 'low_to_medium'
                },
                'emerging_concerns': [
                    'AI-accelerated drug discovery misuse',
                    'Automated laboratory systems',
                    'Gene drive technology',
                    'Synthetic biology standardization'
                ]
            }
            
            return biotech_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect biotech risks: {e}")
            return {'error': str(e)}
    
    def _collect_space_tech_risks(self) -> Dict[str, Any]:
        """Collect space technology and weaponization risks"""
        try:
            space_data = {
                'space_debris': {
                    'tracked_objects': 35000,
                    'total_estimated_objects': 130000000,
                    'collision_risk': 'increasing',
                    'kessler_syndrome_risk': 'moderate',
                    'recent_incidents': 3
                },
                'anti_satellite_capabilities': {
                    'countries_with_asat': ['US', 'Russia', 'China', 'India'],
                    'test_moratorium_status': 'partial',
                    'recent_tests': 1,
                    'debris_generation': 'concerning'
                },
                'dual_use_space_tech': {
                    'commercial_surveillance': 'expanding',
                    'small_satellite_proliferation': 'rapid',
                    'autonomous_systems': 'developing',
                    'space_manufacturing': 'emerging'
                },
                'governance_gaps': [
                    'No binding space weapons treaty',
                    'Limited debris mitigation enforcement',
                    'Commercial space regulation lag',
                    'Multi-use technology oversight'
                ],
                'threat_assessment': {
                    'weaponization_risk': 'medium',
                    'conflict_extension_risk': 'medium',
                    'civilian_impact_potential': 'high'
                }
            }
            
            return space_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect space tech risks: {e}")
            return {'error': str(e)}
    
    def _collect_surveillance_tech(self) -> Dict[str, Any]:
        """Collect surveillance technology proliferation data"""
        try:
            surveillance_data = {
                'facial_recognition': {
                    'deployment_scale': 'global',
                    'accuracy_trends': 'improving',
                    'regulation_status': 'fragmented',
                    'privacy_concerns': 'high',
                    'authoritarian_adoption': 'widespread'
                },
                'digital_tracking': {
                    'smartphone_tracking': 'ubiquitous',
                    'location_data_sales': 'commercial_market',
                    'cross_border_data_flows': 'unrestricted',
                    'data_broker_industry': 'unregulated'
                },
                'social_media_monitoring': {
                    'government_programs': 'extensive',
                    'private_sector_tools': 'advanced',
                    'ai_integration': 'increasing',
                    'sentiment_analysis': 'deployed'
                },
                'emerging_capabilities': [
                    'Emotion recognition systems',
                    'Behavioral prediction algorithms',
                    'Voice pattern identification',
                    'Gait recognition technology'
                ],
                'proliferation_concerns': {
                    'authoritarian_regimes': 'rapid_adoption',
                    'technology_transfer': 'active_market',
                    'democratic_backsliding': 'facilitated',
                    'human_rights_impact': 'significant'
                }
            }
            
            return surveillance_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect surveillance tech: {e}")
            return {'error': str(e)}


class TechnologyDataAggregator:
    """Aggregates technology risk data from multiple sources"""
    
    def __init__(self):
        self.logger = get_logger('collector.technology.aggregator')
        self.collectors = {
            'ai_risk': AIRiskDataCollector(),
            'cyber_security': CyberSecurityDataCollector(),
            'emerging_tech': EmergingTechDataCollector()
        }
    
    def collect_all_technology_data(self) -> Dict[str, Any]:
        """Collect data from all technology sources"""
        self.logger.info("Collecting data from all technology sources")
        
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
        """Calculate aggregated technology risk metrics"""
        try:
            metrics = {}
            
            # AI Risk Assessment
            if 'ai_risk' in sources_data:
                ai_data = sources_data['ai_risk']
                
                # Count advanced capabilities
                capabilities = ai_data.get('capability_developments', [])
                advanced_capabilities = len([c for c in capabilities 
                                           if c.get('capability_level') in ['human_level_narrow', 'superhuman_narrow']])
                
                metrics['advanced_ai_capabilities'] = advanced_capabilities
                metrics['ai_risk_score'] = min(10, advanced_capabilities * 1.5)
                
                # Safety research adequacy
                safety_research = ai_data.get('safety_research', [])
                mature_research = len([s for s in safety_research 
                                     if s.get('maturity_level') in ['early_deployment', 'deployed']])
                
                metrics['ai_safety_research_maturity'] = mature_research
                metrics['ai_safety_gap_risk'] = max(0, 8 - mature_research * 2)
            
            # Cybersecurity Risk Assessment
            if 'cyber_security' in sources_data:
                cyber_data = sources_data['cyber_security']
                
                # Critical threat count
                threats = cyber_data.get('threat_landscape', [])
                critical_threats = len([t for t in threats if t.get('severity') == 'critical'])
                
                metrics['critical_cyber_threats'] = critical_threats
                metrics['cyber_threat_risk_score'] = min(10, critical_threats * 2.5)
                
                # Nation-state activity
                nation_state_activities = cyber_data.get('nation_state_activities', [])
                active_actors = len(nation_state_activities)
                
                metrics['active_nation_state_actors'] = active_actors
                metrics['nation_state_risk_score'] = min(10, active_actors * 2)
                
                # Infrastructure vulnerability
                infrastructure = cyber_data.get('infrastructure_threats', {})
                critical_sectors = len([s for s in infrastructure.get('sectors_at_risk', []) 
                                      if s.get('threat_level') == 'critical'])
                
                metrics['critical_infrastructure_risk'] = min(10, critical_sectors * 2.5)
            
            # Emerging Technology Risk
            if 'emerging_tech' in sources_data:
                emerging_data = sources_data['emerging_tech']
                
                # Quantum computing threat level
                quantum_data = emerging_data.get('quantum_computing', {})
                crypto_threat = quantum_data.get('cryptographic_threat_timeline', {})
                threat_level = crypto_threat.get('current_threat_level', 'low')
                
                threat_scores = {'low': 2, 'moderate': 5, 'high': 8, 'critical': 10}
                metrics['quantum_cryptographic_risk'] = threat_scores.get(threat_level, 5)
                
                # Biotechnology dual-use risk
                biotech_data = emerging_data.get('biotechnology', {})
                dual_use_potential = biotech_data.get('synthetic_biology', {}).get('dual_use_potential', 'medium')
                
                dual_use_scores = {'low': 2, 'medium': 5, 'high': 8}
                metrics['biotech_dual_use_risk'] = dual_use_scores.get(dual_use_potential, 5)
            
            # Composite Technology Risk
            risk_components = [
                metrics.get('ai_risk_score', 5),
                metrics.get('ai_safety_gap_risk', 5),
                metrics.get('cyber_threat_risk_score', 5),
                metrics.get('nation_state_risk_score', 5),
                metrics.get('critical_infrastructure_risk', 5),
                metrics.get('quantum_cryptographic_risk', 3),
                metrics.get('biotech_dual_use_risk', 3)
            ]
            
            metrics['composite_technology_risk'] = sum(risk_components) / len(risk_components)
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Failed to calculate aggregated technology metrics: {e}")
            return {'error': str(e)}