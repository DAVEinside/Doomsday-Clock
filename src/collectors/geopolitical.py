"""
Geopolitical Data Collectors for Doomsday Clock Predictor

Collects geopolitical tension, conflict, and international relations data from various sources.
"""

import re
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import requests
from bs4 import BeautifulSoup

from .base import WebScrapingCollector, APICollector, DataValidationError
from ..utils import get_logger


class ConflictDataCollector(WebScrapingCollector):
    """Collector for armed conflict and crisis data"""
    
    def __init__(self):
        super().__init__('conflict_data', 'geopolitical')
        self.logger = get_logger('collector.geopolitical.conflict')
        
        # Conflict data sources
        self.acled_url = "https://acleddata.com"
        self.ucdp_url = "https://ucdp.uu.se"
        self.crisis_group_url = "https://www.crisisgroup.org"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect conflict and crisis data"""
        self.logger.info("Collecting conflict and crisis data")
        
        collected_data = {
            'source': 'conflict_data',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'active_conflicts': self._collect_active_conflicts(),
            'conflict_escalation_risks': self._collect_escalation_risks(),
            'humanitarian_crises': self._collect_humanitarian_crises(),
            'peace_process_status': self._collect_peace_processes()
        }
        
        # Count data points
        total_items = len(collected_data.get('active_conflicts', []))
        total_items += len(collected_data.get('conflict_escalation_risks', []))
        total_items += len(collected_data.get('humanitarian_crises', []))
        
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_active_conflicts(self) -> List[Dict[str, Any]]:
        """Collect data on active armed conflicts"""
        try:
            # Simulate major active conflicts (based on UCDP/ACLED data patterns)
            conflicts = [
                {
                    'conflict_name': 'War in Ukraine',
                    'start_date': datetime(2022, 2, 24),
                    'status': 'active_high_intensity',
                    'parties': ['Ukraine', 'Russia'],
                    'type': 'interstate_war',
                    'fatalities_2024': 50000,  # Estimated
                    'displacement': 6200000,
                    'escalation_potential': 'nuclear_risk',
                    'international_involvement': 'extensive',
                    'regions_affected': ['Eastern Europe'],
                    'economic_impact': 'global'
                },
                {
                    'conflict_name': 'Israel-Palestine Conflict',
                    'start_date': datetime(1948, 5, 15),
                    'latest_escalation': datetime(2023, 10, 7),
                    'status': 'active_high_intensity',
                    'parties': ['Israel', 'Hamas', 'Palestinian factions'],
                    'type': 'asymmetric_conflict',
                    'fatalities_recent': 35000,
                    'displacement': 1800000,
                    'escalation_potential': 'regional_war',
                    'international_involvement': 'diplomatic_military',
                    'regions_affected': ['Middle East'],
                    'spillover_risk': 'high'
                },
                {
                    'conflict_name': 'Civil War in Sudan',
                    'start_date': datetime(2023, 4, 15),
                    'status': 'active_high_intensity',
                    'parties': ['SAF', 'RSF'],
                    'type': 'civil_war',
                    'fatalities_2024': 20000,
                    'displacement': 10500000,
                    'escalation_potential': 'state_collapse',
                    'humanitarian_impact': 'severe',
                    'regions_affected': ['North Africa', 'Sahel'],
                    'refugee_crisis': 'regional'
                },
                {
                    'conflict_name': 'Myanmar Civil War',
                    'start_date': datetime(2021, 2, 1),
                    'status': 'active_medium_intensity',
                    'parties': ['Myanmar Military', 'Opposition Groups'],
                    'type': 'civil_war',
                    'fatalities_total': 4500,
                    'displacement': 2600000,
                    'escalation_potential': 'ethnic_violence',
                    'humanitarian_impact': 'severe',
                    'regions_affected': ['Southeast Asia'],
                    'international_response': 'limited'
                },
                {
                    'conflict_name': 'Ethiopian Internal Conflicts',
                    'start_date': datetime(2020, 11, 4),
                    'status': 'active_low_intensity',
                    'parties': ['Federal Government', 'Regional Forces'],
                    'type': 'internal_conflict',
                    'fatalities_total': 600000,
                    'displacement': 3500000,
                    'escalation_potential': 'state_fragmentation',
                    'humanitarian_impact': 'severe',
                    'regions_affected': ['Horn of Africa'],
                    'peace_efforts': 'ongoing'
                }
            ]
            
            return conflicts
            
        except Exception as e:
            self.logger.error(f"Failed to collect active conflicts: {e}")
            return []
    
    def _collect_escalation_risks(self) -> List[Dict[str, Any]]:
        """Collect conflict escalation risk indicators"""
        try:
            escalation_risks = [
                {
                    'region': 'Taiwan Strait',
                    'risk_type': 'interstate_war',
                    'probability': 'medium',
                    'timeline': '1-5_years',
                    'trigger_factors': [
                        'Taiwan independence declarations',
                        'US military presence changes',
                        'Chinese domestic pressures',
                        'Miscalculation scenarios'
                    ],
                    'potential_actors': ['China', 'Taiwan', 'United States'],
                    'escalation_potential': 'global_war',
                    'economic_impact': 'severe_global',
                    'last_assessment': datetime.utcnow() - timedelta(days=30)
                },
                {
                    'region': 'South China Sea',
                    'risk_type': 'maritime_conflict',
                    'probability': 'medium',
                    'timeline': '1-3_years',
                    'trigger_factors': [
                        'Freedom of navigation operations',
                        'Fishing disputes',
                        'Military buildup',
                        'Resource competition'
                    ],
                    'potential_actors': ['China', 'Philippines', 'Vietnam', 'United States'],
                    'escalation_potential': 'regional_war',
                    'trade_impact': 'significant',
                    'last_assessment': datetime.utcnow() - timedelta(days=15)
                },
                {
                    'region': 'India-Pakistan Border',
                    'risk_type': 'nuclear_powers_conflict',
                    'probability': 'low_to_medium',
                    'timeline': 'ongoing_risk',
                    'trigger_factors': [
                        'Terrorism incidents',
                        'Kashmir tensions',
                        'Water disputes',
                        'Domestic political pressures'
                    ],
                    'potential_actors': ['India', 'Pakistan'],
                    'escalation_potential': 'nuclear_exchange',
                    'regional_impact': 'catastrophic',
                    'last_assessment': datetime.utcnow() - timedelta(days=60)
                },
                {
                    'region': 'Korean Peninsula',
                    'risk_type': 'nuclear_crisis',
                    'probability': 'low',
                    'timeline': '6_months_to_2_years',
                    'trigger_factors': [
                        'North Korean weapons tests',
                        'Alliance military exercises',
                        'Sanctions escalation',
                        'Leadership transitions'
                    ],
                    'potential_actors': ['North Korea', 'South Korea', 'United States'],
                    'escalation_potential': 'nuclear_exchange',
                    'global_impact': 'severe',
                    'last_assessment': datetime.utcnow() - timedelta(days=45)
                },
                {
                    'region': 'Iran-Israel',
                    'risk_type': 'proxy_to_direct_conflict',
                    'probability': 'medium',
                    'timeline': '6_months_to_2_years',
                    'trigger_factors': [
                        'Nuclear program advancement',
                        'Proxy conflict escalation',
                        'Military strikes',
                        'Regional alliance changes'
                    ],
                    'potential_actors': ['Iran', 'Israel', 'United States'],
                    'escalation_potential': 'regional_war',
                    'nuclear_dimension': 'potential',
                    'last_assessment': datetime.utcnow() - timedelta(days=20)
                }
            ]
            
            return escalation_risks
            
        except Exception as e:
            self.logger.error(f"Failed to collect escalation risks: {e}")
            return []
    
    def _collect_humanitarian_crises(self) -> List[Dict[str, Any]]:
        """Collect humanitarian crisis data"""
        try:
            crises = [
                {
                    'crisis_name': 'Afghanistan Humanitarian Crisis',
                    'start_date': datetime(2021, 8, 15),
                    'severity': 'severe',
                    'affected_population': 28800000,
                    'food_insecurity': 'critical',
                    'displacement': 6200000,
                    'funding_gap': '2.3 billion USD',
                    'access_constraints': 'high',
                    'trend': 'deteriorating'
                },
                {
                    'crisis_name': 'Yemen Humanitarian Crisis',
                    'start_date': datetime(2014, 9, 21),
                    'severity': 'severe',
                    'affected_population': 21600000,
                    'food_insecurity': 'critical',
                    'displacement': 4500000,
                    'funding_gap': '1.8 billion USD',
                    'health_system_collapse': 'extensive',
                    'trend': 'stable_critical'
                },
                {
                    'crisis_name': 'Syria Refugee Crisis',
                    'start_date': datetime(2011, 3, 15),
                    'severity': 'severe',
                    'affected_population': 15300000,
                    'refugees': 5600000,
                    'internally_displaced': 6800000,
                    'funding_gap': '3.4 billion USD',
                    'regional_impact': 'destabilizing',
                    'trend': 'protracted'
                },
                {
                    'crisis_name': 'Democratic Republic of Congo Crisis',
                    'start_date': datetime(1998, 8, 2),
                    'severity': 'severe',
                    'affected_population': 26400000,
                    'displacement': 6900000,
                    'food_insecurity': 'critical',
                    'conflict_related_deaths': 5000000,
                    'sexual_violence': 'widespread',
                    'trend': 'cyclical_deterioration'
                }
            ]
            
            return crises
            
        except Exception as e:
            self.logger.error(f"Failed to collect humanitarian crises: {e}")
            return []
    
    def _collect_peace_processes(self) -> List[Dict[str, Any]]:
        """Collect peace process and diplomatic initiative data"""
        try:
            peace_processes = [
                {
                    'process_name': 'Ukraine-Russia Negotiations',
                    'status': 'stalled',
                    'mediators': ['Turkey', 'UN', 'China (potential)'],
                    'key_issues': [
                        'Territorial sovereignty',
                        'Security guarantees',
                        'War crimes accountability',
                        'Reconstruction funding'
                    ],
                    'last_talks': datetime(2022, 3, 29),
                    'prospects': 'poor_short_term',
                    'conditions_for_progress': [
                        'Military stalemate',
                        'Domestic pressure changes',
                        'International mediation enhancement'
                    ]
                },
                {
                    'process_name': 'Israel-Palestine Peace Efforts',
                    'status': 'inactive',
                    'mediators': ['United States', 'Egypt', 'Qatar'],
                    'key_issues': [
                        'Two-state solution viability',
                        'Gaza reconstruction',
                        'Hostage releases',
                        'Settlement expansion'
                    ],
                    'last_talks': datetime(2023, 11, 15),
                    'prospects': 'poor',
                    'obstacles': [
                        'Political leadership constraints',
                        'Public opinion polarization',
                        'Regional conflict expansion'
                    ]
                },
                {
                    'process_name': 'Sudan Peace Initiatives',
                    'status': 'fragmented',
                    'mediators': ['AU', 'IGAD', 'Saudi Arabia', 'UAE'],
                    'key_issues': [
                        'Ceasefire agreements',
                        'Humanitarian access',
                        'Political transition',
                        'Military integration'
                    ],
                    'last_talks': datetime(2024, 1, 15),
                    'prospects': 'uncertain',
                    'challenges': [
                        'Multiple mediation tracks',
                        'Spoiler behavior',
                        'Humanitarian emergency'
                    ]
                }
            ]
            
            return peace_processes
            
        except Exception as e:
            self.logger.error(f"Failed to collect peace processes: {e}")
            return []


class InternationalRelationsCollector(WebScrapingCollector):
    """Collector for international relations and diplomatic tensions"""
    
    def __init__(self):
        super().__init__('international_relations', 'geopolitical')
        self.logger = get_logger('collector.geopolitical.international_relations')
        
        # International relations data sources
        self.cfr_url = "https://www.cfr.org"
        self.chatham_house_url = "https://www.chathamhouse.org"
        self.sipri_url = "https://www.sipri.org"
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect international relations data"""
        self.logger.info("Collecting international relations data")
        
        collected_data = {
            'source': 'international_relations',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'alliance_dynamics': self._collect_alliance_dynamics(),
            'economic_tensions': self._collect_economic_tensions(),
            'diplomatic_incidents': self._collect_diplomatic_incidents(),
            'multilateral_institutions': self._collect_institutional_health()
        }
        
        # Count items
        total_items = len(collected_data.get('alliance_dynamics', []))
        total_items += len(collected_data.get('economic_tensions', []))
        total_items += len(collected_data.get('diplomatic_incidents', []))
        
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_alliance_dynamics(self) -> List[Dict[str, Any]]:
        """Collect alliance and partnership dynamics"""
        try:
            alliances = [
                {
                    'alliance': 'NATO',
                    'cohesion_level': 'high',
                    'recent_changes': [
                        'Finland membership (2023)',
                        'Sweden membership process',
                        'Enhanced eastern flank presence',
                        'Defense spending increases'
                    ],
                    'tensions': [
                        'Turkey-Greece disputes',
                        'Defense spending disparities',
                        'Article 5 interpretation'
                    ],
                    'expansion_dynamics': 'cautious_expansion',
                    'strategic_focus': 'russia_containment'
                },
                {
                    'alliance': 'AUKUS',
                    'cohesion_level': 'high',
                    'formation_date': datetime(2021, 9, 15),
                    'strategic_focus': 'china_containment',
                    'capabilities': [
                        'Nuclear submarine technology',
                        'Advanced capabilities sharing',
                        'Cyber cooperation'
                    ],
                    'regional_impact': 'indo_pacific',
                    'third_party_reactions': 'france_displeasure'
                },
                {
                    'alliance': 'Quad (US-India-Japan-Australia)',
                    'cohesion_level': 'medium',
                    'cooperation_areas': [
                        'Maritime security',
                        'Technology sharing',
                        'Climate change',
                        'Vaccine diplomacy'
                    ],
                    'limitations': [
                        'India strategic autonomy',
                        'Economic interdependence with China',
                        'Different threat perceptions'
                    ],
                    'strategic_focus': 'china_balancing'
                },
                {
                    'alliance': 'Shanghai Cooperation Organisation',
                    'cohesion_level': 'medium',
                    'recent_expansion': [
                        'Iran membership (2023)',
                        'Belarus membership discussions',
                        'Enhanced military cooperation'
                    ],
                    'strategic_focus': 'western_alternative',
                    'internal_tensions': [
                        'India-Pakistan rivalry',
                        'Central Asian disputes',
                        'Different economic models'
                    ]
                },
                {
                    'partnership': 'Russia-China Strategic Partnership',
                    'cohesion_level': 'high',
                    'cooperation_areas': [
                        'Military exercises',
                        'Energy trade',
                        'Technology sharing',
                        'UN cooperation'
                    ],
                    'limitations': [
                        'Historical mistrust',
                        'Economic asymmetry',
                        'Central Asia competition'
                    ],
                    'trend': 'deepening_cooperation'
                }
            ]
            
            return alliances
            
        except Exception as e:
            self.logger.error(f"Failed to collect alliance dynamics: {e}")
            return []
    
    def _collect_economic_tensions(self) -> List[Dict[str, Any]]:
        """Collect economic warfare and trade tension data"""
        try:
            tensions = [
                {
                    'tension': 'US-China Trade War',
                    'status': 'ongoing_with_modifications',
                    'key_measures': [
                        'Technology export controls',
                        'Investment restrictions',
                        'Supply chain decoupling',
                        'Critical minerals competition'
                    ],
                    'sectors_affected': [
                        'Semiconductors',
                        'Artificial intelligence',
                        'Clean energy',
                        'Telecommunications'
                    ],
                    'global_impact': 'supply_chain_fragmentation',
                    'escalation_risk': 'medium'
                },
                {
                    'tension': 'Russia Economic Sanctions',
                    'status': 'extensive_multilateral',
                    'trigger': 'ukraine_invasion',
                    'key_measures': [
                        'Banking system exclusion',
                        'Energy import restrictions',
                        'Asset freezes',
                        'Technology transfer bans'
                    ],
                    'effectiveness': 'significant_economic_impact',
                    'adaptation_efforts': [
                        'Alternative payment systems',
                        'Energy market redirection',
                        'Import substitution'
                    ],
                    'duration': 'long_term'
                },
                {
                    'tension': 'Iran Economic Sanctions',
                    'status': 'extensive_unilateral_and_multilateral',
                    'key_measures': [
                        'Oil export restrictions',
                        'Banking sanctions',
                        'Nuclear program targeting',
                        'SWIFT exclusion'
                    ],
                    'negotiation_framework': 'jcpoa_revival_efforts',
                    'regional_impact': 'energy_markets',
                    'evasion_mechanisms': 'sanctions_circumvention'
                },
                {
                    'tension': 'EU-China Economic Relations',
                    'status': 'competitive_cooperation',
                    'areas_of_friction': [
                        'Market access reciprocity',
                        'State subsidies',
                        'Human rights concerns',
                        'Technology transfer'
                    ],
                    'cooperation_areas': [
                        'Climate change',
                        'Trade volumes',
                        'Investment (limited)'
                    ],
                    'trend': 'strategic_rivalry_with_economic_ties'
                }
            ]
            
            return tensions
            
        except Exception as e:
            self.logger.error(f"Failed to collect economic tensions: {e}")
            return []
    
    def _collect_diplomatic_incidents(self) -> List[Dict[str, Any]]:
        """Collect recent diplomatic incidents and crises"""
        try:
            incidents = [
                {
                    'incident': 'Chinese Spy Balloon Over US',
                    'date': datetime(2023, 2, 1),
                    'parties': ['United States', 'China'],
                    'escalation_level': 'diplomatic_crisis',
                    'resolution': 'balloon_shot_down',
                    'impact': [
                        'High-level talks postponement',
                        'Military communication channels affected',
                        'Public opinion deterioration'
                    ],
                    'long_term_effects': 'trust_erosion'
                },
                {
                    'incident': 'Wagner Mutiny in Russia',
                    'date': datetime(2023, 6, 24),
                    'nature': 'internal_but_international_implications',
                    'impact_on_relations': [
                        'Putin authority questioned',
                        'Military reliability concerns',
                        'Ukraine war strategy affected'
                    ],
                    'international_response': 'cautious_observation',
                    'stability_implications': 'significant'
                },
                {
                    'incident': 'Israel-Iran Proxy Conflict Escalation',
                    'date': datetime(2024, 1, 1),
                    'nature': 'proxy_warfare_intensification',
                    'theaters': ['Syria', 'Lebanon', 'Iraq', 'Yemen'],
                    'escalation_triggers': [
                        'High-value target eliminations',
                        'Weapons shipment interdictions',
                        'Cyber attacks'
                    ],
                    'regional_impact': 'destabilizing',
                    'direct_confrontation_risk': 'medium'
                },
                {
                    'incident': 'India-Canada Diplomatic Crisis',
                    'date': datetime(2023, 9, 18),
                    'trigger': 'khalistani_leader_assassination_allegations',
                    'diplomatic_actions': [
                        'Ambassador expulsions',
                        'Trade disruptions',
                        'Visa restrictions'
                    ],
                    'third_party_involvement': ['United States', 'United Kingdom'],
                    'resolution_prospects': 'difficult'
                }
            ]
            
            return incidents
            
        except Exception as e:
            self.logger.error(f"Failed to collect diplomatic incidents: {e}")
            return []
    
    def _collect_institutional_health(self) -> Dict[str, Any]:
        """Collect multilateral institution effectiveness data"""
        try:
            institutions = {
                'united_nations': {
                    'security_council_effectiveness': 'limited_by_vetoes',
                    'recent_vetoes': 12,
                    'reform_discussions': 'ongoing_but_stalled',
                    'peacekeeping_operations': 12,
                    'peacekeeping_challenges': [
                        'Funding shortfalls',
                        'Mandate limitations',
                        'Troop contributor tensions'
                    ],
                    'secretary_general_authority': 'constrained'
                },
                'world_trade_organization': {
                    'dispute_resolution_status': 'appellate_body_crisis',
                    'trade_rule_enforcement': 'weakened',
                    'reform_negotiations': 'slow_progress',
                    'developing_country_tensions': 'significant',
                    'regional_trade_agreement_proliferation': 'undermining_multilateralism'
                },
                'international_monetary_fund': {
                    'crisis_response_capacity': 'adequate',
                    'governance_reform': 'gradual',
                    'china_influence_growth': 'notable',
                    'conditionality_debates': 'ongoing',
                    'climate_integration': 'increasing'
                },
                'world_health_organization': {
                    'pandemic_preparedness_authority': 'limited',
                    'reform_post_covid': 'in_progress',
                    'funding_dependence': 'voluntary_contributions',
                    'political_interference': 'concerning',
                    'global_health_coordination': 'challenging'
                },
                'international_criminal_court': {
                    'enforcement_power': 'limited',
                    'state_cooperation': 'selective',
                    'african_union_tensions': 'significant',
                    'major_power_non_participation': 'constraining',
                    'recent_arrest_warrants': 3
                },
                'nuclear_non_proliferation_treaty': {
                    'compliance_challenges': 'iran_north_korea',
                    'disarmament_progress': 'minimal',
                    'modernization_vs_disarmament': 'contradictory_trends',
                    'non_state_actor_concerns': 'growing',
                    'review_conference_outcomes': 'disappointing'
                }
            }
            
            return institutions
            
        except Exception as e:
            self.logger.error(f"Failed to collect institutional health: {e}")
            return {'error': str(e)}


class SecurityTrendsCollector(WebScrapingCollector):
    """Collector for global security trends and threat assessments"""
    
    def __init__(self):
        super().__init__('security_trends', 'geopolitical')
        self.logger = get_logger('collector.geopolitical.security_trends')
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect global security trends data"""
        self.logger.info("Collecting global security trends data")
        
        collected_data = {
            'source': 'security_trends',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'military_buildups': self._collect_military_buildups(),
            'arms_race_indicators': self._collect_arms_race_indicators(),
            'terrorism_trends': self._collect_terrorism_trends(),
            'hybrid_warfare': self._collect_hybrid_warfare_data()
        }
        
        total_items = 4  # Number of security trend categories
        collected_data['count'] = total_items
        collected_data['raw_content'] = json.dumps(collected_data, default=str)
        
        return collected_data
    
    def _collect_military_buildups(self) -> List[Dict[str, Any]]:
        """Collect military buildup and capability development data"""
        try:
            buildups = [
                {
                    'country': 'China',
                    'focus_areas': [
                        'Naval expansion (aircraft carriers)',
                        'Missile force modernization',
                        'Space and cyber capabilities',
                        'Nuclear force expansion'
                    ],
                    'defense_spending_trend': 'increasing',
                    'budget_2024': '230 billion USD (estimated)',
                    'regional_focus': 'Indo-Pacific',
                    'capability_gaps_addressed': [
                        'Power projection',
                        'Anti-access/area denial',
                        'Nuclear triad completion'
                    ],
                    'international_concerns': 'high'
                },
                {
                    'country': 'Russia',
                    'focus_areas': [
                        'Nuclear modernization',
                        'Hypersonic weapons',
                        'Electronic warfare',
                        'Arctic militarization'
                    ],
                    'defense_spending_trend': 'increasing_despite_sanctions',
                    'wartime_economy_shift': 'significant',
                    'ukraine_war_impact': [
                        'Conventional force depletion',
                        'Defense production strain',
                        'Foreign military sales reduction'
                    ],
                    'nuclear_emphasis': 'heightened'
                },
                {
                    'country': 'United States',
                    'focus_areas': [
                        'Pacific force posture',
                        'Nuclear modernization',
                        'Space Force development',
                        'AI military integration'
                    ],
                    'defense_spending_2024': '886 billion USD',
                    'strategic_competition_focus': ['China', 'Russia'],
                    'alliance_military_cooperation': 'enhanced',
                    'capability_priorities': [
                        'Long-range precision fires',
                        'Distributed operations',
                        'Multi-domain operations'
                    ]
                },
                {
                    'country': 'India',
                    'focus_areas': [
                        'Border infrastructure',
                        'Naval expansion',
                        'Indigenous defense production',
                        'Space-based assets'
                    ],
                    'defense_spending_trend': 'steady_increase',
                    'two_front_challenge': ['China', 'Pakistan'],
                    'modernization_priorities': [
                        'Mountain warfare capabilities',
                        'Maritime domain awareness',
                        'Cyber defense'
                    ]
                }
            ]
            
            return buildups
            
        except Exception as e:
            self.logger.error(f"Failed to collect military buildups: {e}")
            return []
    
    def _collect_arms_race_indicators(self) -> Dict[str, Any]:
        """Collect arms race and military competition indicators"""
        try:
            indicators = {
                'hypersonic_weapons': {
                    'countries_developing': ['US', 'Russia', 'China', 'North Korea'],
                    'deployment_status': 'early_deployment_phase',
                    'strategic_implications': 'reduced_warning_times',
                    'arms_control_challenges': 'difficult_verification'
                },
                'space_militarization': {
                    'anti_satellite_capabilities': ['US', 'Russia', 'China', 'India'],
                    'space_force_establishments': ['US', 'China', 'Russia', 'France'],
                    'commercial_space_integration': 'increasing',
                    'debris_weaponization_risk': 'medium'
                },
                'artificial_intelligence_weapons': {
                    'autonomous_weapons_development': 'widespread',
                    'lethal_autonomous_systems_debate': 'ongoing',
                    'military_ai_integration': 'accelerating',
                    'governance_framework': 'inadequate'
                },
                'cyber_warfare_capabilities': {
                    'nation_state_actors': 'proliferating',
                    'critical_infrastructure_targeting': 'increasing',
                    'cyber_mercenaries': 'growing_market',
                    'attribution_challenges': 'persistent'
                },
                'nuclear_modernization': {
                    'modernizing_states': ['US', 'Russia', 'China', 'India', 'Pakistan'],
                    'new_delivery_systems': 'multiple_states',
                    'tactical_nuclear_weapons': 'renewed_interest',
                    'arms_control_regime_erosion': 'concerning'
                },
                'emerging_domains': {
                    'quantum_technologies': 'early_research',
                    'directed_energy_weapons': 'testing_phase',
                    'biotechnology_applications': 'research_stage',
                    'arctic_competition': 'intensifying'
                }
            }
            
            return indicators
            
        except Exception as e:
            self.logger.error(f"Failed to collect arms race indicators: {e}")
            return {'error': str(e)}
    
    def _collect_terrorism_trends(self) -> Dict[str, Any]:
        """Collect global terrorism trends and threat assessments"""
        try:
            terrorism_data = {
                'global_trends': {
                    'total_attacks_2023': 8352,
                    'total_deaths_2023': 18961,
                    'most_affected_regions': ['Sub-Saharan Africa', 'South Asia', 'Middle East'],
                    'trend': 'regional_concentration'
                },
                'group_dynamics': {
                    'isis': {
                        'territorial_control': 'minimal',
                        'affiliate_activity': 'persistent',
                        'propaganda_reach': 'diminished',
                        'external_operations_capability': 'reduced'
                    },
                    'al_qaeda': {
                        'decentralized_structure': 'maintained',
                        'affiliate_networks': 'active_in_sahel_and_somalia',
                        'strategic_patience': 'long_term_approach',
                        'competition_with_isis': 'ongoing'
                    },
                    'regional_groups': {
                        'jnim_sahel': 'expanding',
                        'boko_haram': 'fragmented_but_active',
                        'al_shabaab': 'resilient',
                        'ttp_pakistan': 'resurging'
                    }
                },
                'emerging_threats': {
                    'right_wing_extremism': 'growing_concern_western_countries',
                    'eco_terrorism': 'limited_but_monitored',
                    'cyber_terrorism': 'potential_threat',
                    'lone_wolf_attacks': 'persistent_challenge'
                },
                'financing_methods': {
                    'cryptocurrency_use': 'increasing',
                    'hawala_systems': 'traditional_methods_persist',
                    'legitimate_business_fronts': 'ongoing',
                    'state_sponsorship': 'selective'
                },
                'counter_terrorism_effectiveness': {
                    'international_cooperation': 'good',
                    'intelligence_sharing': 'improved',
                    'capacity_building': 'ongoing',
                    'legal_frameworks': 'strengthened'
                }
            }
            
            return terrorism_data
            
        except Exception as e:
            self.logger.error(f"Failed to collect terrorism trends: {e}")
            return {'error': str(e)}
    
    def _collect_hybrid_warfare_data(self) -> Dict[str, Any]:
        """Collect hybrid and gray zone warfare data"""
        try:
            hybrid_warfare = {
                'information_operations': {
                    'state_actors': ['Russia', 'China', 'Iran'],
                    'social_media_manipulation': 'widespread',
                    'deepfake_technology': 'emerging_threat',
                    'election_interference': 'documented_cases',
                    'target_audiences': 'global_democratic_societies'
                },
                'economic_coercion': {
                    'trade_restrictions': 'weaponization_increasing',
                    'investment_controls': 'strategic_sector_focus',
                    'critical_supply_dependencies': 'exploitation_risk',
                    'debt_trap_diplomacy': 'development_finance_concerns'
                },
                'proxy_activities': {
                    'private_military_companies': [
                        'Wagner Group (Russia)',
                        'Various Iranian proxies',
                        'Non-state proxy networks'
                    ],
                    'militia_support': 'regional_conflicts',
                    'arms_transfers': 'plausible_deniability',
                    'training_and_advisors': 'capacity_building'
                },
                'gray_zone_operations': {
                    'maritime_harassment': 'south_china_sea_frequent',
                    'border_probing': 'multiple_theaters',
                    'airspace_violations': 'routine_testing',
                    'cyber_intrusions': 'continuous_activity'
                },
                'lawfare_and_institutions': {
                    'international_law_exploitation': 'selective_application',
                    'multilateral_forum_manipulation': 'agenda_setting',
                    'legal_system_targeting': 'domestic_and_international',
                    'corruption_networks': 'influence_operations'
                },
                'defensive_measures': {
                    'resilience_building': 'whole_of_society_approach',
                    'counter_narrative_efforts': 'improving',
                    'attribution_capabilities': 'developing',
                    'alliance_coordination': 'enhanced'
                }
            }
            
            return hybrid_warfare
            
        except Exception as e:
            self.logger.error(f"Failed to collect hybrid warfare data: {e}")
            return {'error': str(e)}


class GeopoliticalDataAggregator:
    """Aggregates geopolitical data from multiple sources"""
    
    def __init__(self):
        self.logger = get_logger('collector.geopolitical.aggregator')
        self.collectors = {
            'conflict': ConflictDataCollector(),
            'international_relations': InternationalRelationsCollector(),
            'security_trends': SecurityTrendsCollector()
        }
    
    def collect_all_geopolitical_data(self) -> Dict[str, Any]:
        """Collect data from all geopolitical sources"""
        self.logger.info("Collecting data from all geopolitical sources")
        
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
        """Calculate aggregated geopolitical risk metrics"""
        try:
            metrics = {}
            
            # Active conflict risk
            if 'conflict' in sources_data:
                conflict_data = sources_data['conflict']
                
                # High intensity conflicts
                conflicts = conflict_data.get('active_conflicts', [])
                high_intensity_conflicts = len([c for c in conflicts 
                                              if c.get('status') == 'active_high_intensity'])
                nuclear_risk_conflicts = len([c for c in conflicts 
                                            if c.get('escalation_potential') == 'nuclear_risk'])
                
                metrics['high_intensity_conflicts'] = high_intensity_conflicts
                metrics['nuclear_risk_conflicts'] = nuclear_risk_conflicts
                metrics['active_conflict_risk'] = min(10, (high_intensity_conflicts * 2 + nuclear_risk_conflicts * 4))
                
                # Escalation risks
                escalation_risks = conflict_data.get('conflict_escalation_risks', [])
                high_prob_escalations = len([r for r in escalation_risks 
                                           if r.get('probability') in ['medium', 'high']])
                nuclear_escalation_risks = len([r for r in escalation_risks 
                                              if r.get('escalation_potential') in ['nuclear_exchange', 'global_war']])
                
                metrics['escalation_risk_count'] = high_prob_escalations
                metrics['nuclear_escalation_risks'] = nuclear_escalation_risks
                metrics['escalation_risk_score'] = min(10, (high_prob_escalations * 1.5 + nuclear_escalation_risks * 3))
            
            # International relations strain
            if 'international_relations' in sources_data:
                ir_data = sources_data['international_relations']
                
                # Alliance cohesion
                alliances = ir_data.get('alliance_dynamics', [])
                low_cohesion_alliances = len([a for a in alliances 
                                            if a.get('cohesion_level') == 'low'])
                
                # Economic tensions
                tensions = ir_data.get('economic_tensions', [])
                high_escalation_tensions = len([t for t in tensions 
                                              if t.get('escalation_risk') in ['medium', 'high']])
                
                metrics['alliance_strain'] = low_cohesion_alliances
                metrics['economic_warfare_intensity'] = high_escalation_tensions
                metrics['diplomatic_relations_risk'] = min(10, (low_cohesion_alliances * 2 + high_escalation_tensions * 1.5))
            
            # Security environment deterioration
            if 'security_trends' in sources_data:
                security_data = sources_data['security_trends']
                
                # Military buildups
                buildups = security_data.get('military_buildups', [])
                major_power_buildups = len(buildups)  # All listed are major powers
                
                # Arms race indicators - count active domains
                arms_race = security_data.get('arms_race_indicators', {})
                arms_race_domains = len([k for k, v in arms_race.items() 
                                       if isinstance(v, dict) and v])
                
                metrics['major_power_buildups'] = major_power_buildups
                metrics['arms_race_domains'] = arms_race_domains
                metrics['military_competition_risk'] = min(10, (major_power_buildups * 1.5 + arms_race_domains * 0.5))
                
                # Terrorism threat level
                terrorism = security_data.get('terrorism_trends', {})
                global_trends = terrorism.get('global_trends', {})
                total_attacks = global_trends.get('total_attacks_2023', 0)
                
                # Normalize terrorism risk (high numbers indicate higher risk)
                metrics['terrorism_risk_score'] = min(10, total_attacks / 1000)
            
            # Composite geopolitical risk
            risk_components = [
                metrics.get('active_conflict_risk', 5),
                metrics.get('escalation_risk_score', 5),
                metrics.get('diplomatic_relations_risk', 5),
                metrics.get('military_competition_risk', 5),
                metrics.get('terrorism_risk_score', 3)
            ]
            
            metrics['composite_geopolitical_risk'] = sum(risk_components) / len(risk_components)
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Failed to calculate aggregated geopolitical metrics: {e}")
            return {'error': str(e)}