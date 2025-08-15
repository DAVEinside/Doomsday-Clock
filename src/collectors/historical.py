"""
Historical Doomsday Clock Data Collector

Collects and parses historical Doomsday Clock movements from the Bulletin of Atomic Scientists.
"""

import re
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup

from .base import WebScrapingCollector, DataValidationError
from ..utils import get_logger
from ..database import get_db_session, DoomsdayClockHistory, RiskFactorHistory


class DoomsdayClockHistoricalCollector(WebScrapingCollector):
    """Collector for historical Doomsday Clock data"""
    
    def __init__(self):
        super().__init__('bulletin_historical', 'nuclear')
        self.logger = get_logger('collector.historical.doomsday_clock')
        
        # Known historical data - manually curated for accuracy
        self.historical_data = self._get_historical_data()
    
    def _get_historical_data(self) -> List[Dict[str, Any]]:
        """Return manually curated historical Doomsday Clock data"""
        return [
            {
                'year': 1947,
                'date_announced': datetime(1947, 1, 1),
                'minutes_to_midnight': 7.0,
                'change_from_previous': None,
                'reason_summary': 'Initial setting after creation of atomic bomb',
                'detailed_statement': 'The Clock was initially set to 7 minutes to midnight, reflecting the nuclear danger posed by the atomic bomb.',
                'nuclear_events': ['Atomic bomb development', 'Nuclear weapons demonstrated'],
                'climate_events': [],
                'biosecurity_events': [],
                'technology_events': ['Nuclear technology'],
                'geopolitical_events': ['End of WWII', 'Beginning of nuclear age']
            },
            {
                'year': 1949,
                'date_announced': datetime(1949, 9, 23),
                'minutes_to_midnight': 4.0,
                'change_from_previous': -3.0,
                'reason_summary': 'Soviet Union tests atomic bomb',
                'detailed_statement': 'The Soviet Union successfully tests its first atomic bomb, accelerating the nuclear arms race.',
                'nuclear_events': ['Soviet first atomic bomb test', 'Nuclear arms race begins'],
                'climate_events': [],
                'biosecurity_events': [],
                'technology_events': ['Nuclear proliferation'],
                'geopolitical_events': ['US-Soviet nuclear competition', 'Cold War escalation']
            },
            {
                'year': 1953,
                'date_announced': datetime(1953, 11, 1),
                'minutes_to_midnight': 2.0,
                'change_from_previous': -2.0,
                'reason_summary': 'US and Soviet Union develop hydrogen bombs',
                'detailed_statement': 'Both superpowers develop thermonuclear weapons vastly more powerful than atomic bombs.',
                'nuclear_events': ['US hydrogen bomb test', 'Soviet hydrogen bomb test', 'Thermonuclear weapons'],
                'climate_events': [],
                'biosecurity_events': [],
                'technology_events': ['Hydrogen bomb technology'],
                'geopolitical_events': ['Nuclear arms race intensification']
            },
            {
                'year': 1960,
                'date_announced': datetime(1960, 1, 1),
                'minutes_to_midnight': 7.0,
                'change_from_previous': 5.0,
                'reason_summary': 'Scientific cooperation and public understanding of nuclear dangers',
                'detailed_statement': 'Increased scientific cooperation and public awareness of nuclear risks provide hope.',
                'nuclear_events': ['Nuclear test monitoring cooperation'],
                'climate_events': [],
                'biosecurity_events': [],
                'technology_events': ['Peaceful nuclear applications'],
                'geopolitical_events': ['Scientific diplomacy', 'International cooperation']
            },
            {
                'year': 1984,
                'date_announced': datetime(1984, 1, 1),
                'minutes_to_midnight': 3.0,
                'change_from_previous': -1.0,
                'reason_summary': 'US-Soviet tensions escalate, arms race intensifies',
                'detailed_statement': 'Heightened tensions between superpowers and continued nuclear arms buildup.',
                'nuclear_events': ['Nuclear arms buildup', 'Strategic Defense Initiative'],
                'climate_events': [],
                'biosecurity_events': [],
                'technology_events': ['Star Wars defense program'],
                'geopolitical_events': ['US-Soviet tensions', 'NATO exercises', 'Korean Air Lines incident']
            },
            {
                'year': 1990,
                'date_announced': datetime(1990, 12, 1),
                'minutes_to_midnight': 10.0,
                'change_from_previous': 7.0,
                'reason_summary': 'End of Cold War, US-Soviet cooperation',
                'detailed_statement': 'End of Cold War and signing of nuclear arms reduction treaties.',
                'nuclear_events': ['START Treaty', 'Nuclear arms reductions'],
                'climate_events': [],
                'biosecurity_events': [],
                'technology_events': ['Nuclear arms control technology'],
                'geopolitical_events': ['End of Cold War', 'German reunification', 'Soviet reforms']
            },
            {
                'year': 2002,
                'date_announced': datetime(2002, 2, 27),
                'minutes_to_midnight': 7.0,
                'change_from_previous': -2.0,
                'reason_summary': 'Post-9/11 security concerns, US nuclear posture',
                'detailed_statement': 'Terrorist attacks heighten nuclear security concerns and US reviews nuclear doctrine.',
                'nuclear_events': ['Nuclear terrorism concerns', 'US Nuclear Posture Review'],
                'climate_events': [],
                'biosecurity_events': ['Bioterrorism concerns'],
                'technology_events': ['Nuclear security technology'],
                'geopolitical_events': ['September 11 attacks', 'War on terrorism', 'US unilateralism']
            },
            {
                'year': 2007,
                'date_announced': datetime(2007, 1, 17),
                'minutes_to_midnight': 5.0,
                'change_from_previous': -2.0,
                'reason_summary': 'Climate change added as existential threat',
                'detailed_statement': 'The Bulletin adds climate change as a threat comparable to nuclear weapons.',
                'nuclear_events': ['Nuclear proliferation concerns', 'North Korea nuclear test'],
                'climate_events': ['Climate change recognition', 'Global warming acceleration'],
                'biosecurity_events': [],
                'technology_events': ['Climate monitoring technology'],
                'geopolitical_events': ['Iran nuclear program', 'North Korea nuclear test']
            },
            {
                'year': 2015,
                'date_announced': datetime(2015, 1, 22),
                'minutes_to_midnight': 3.0,
                'change_from_previous': -2.0,
                'reason_summary': 'Climate change, nuclear modernization, cyber threats',
                'detailed_statement': 'Unchecked climate change, nuclear weapon modernization, and cyber threats.',
                'nuclear_events': ['Nuclear modernization programs', 'Nuclear security concerns'],
                'climate_events': ['Inadequate climate action', 'Emissions continue rising'],
                'biosecurity_events': [],
                'technology_events': ['Cyber warfare threats'],
                'geopolitical_events': ['Russia-Ukraine tensions', 'Middle East instability']
            },
            {
                'year': 2018,
                'date_announced': datetime(2018, 1, 25),
                'minutes_to_midnight': 2.0,
                'change_from_previous': -1.0,
                'reason_summary': 'Nuclear risks, climate change, disinformation',
                'detailed_statement': 'Failure to address nuclear risks and climate change, plus information warfare.',
                'nuclear_events': ['US-Russia tensions', 'Nuclear modernization', 'Iran nuclear deal stress'],
                'climate_events': ['Paris Agreement withdrawal', 'Climate denial'],
                'biosecurity_events': [],
                'technology_events': ['Disinformation campaigns', 'Social media manipulation'],
                'geopolitical_events': ['US-North Korea tensions', 'Information warfare']
            },
            {
                'year': 2020,
                'date_announced': datetime(2020, 1, 23),
                'minutes_to_midnight': 1.666667,  # 100 seconds
                'change_from_previous': -0.333333,
                'reason_summary': 'Nuclear threats, climate crisis, disinformation',
                'detailed_statement': 'Humanity faces existential threats that national leaders fail to address.',
                'nuclear_events': ['US-Russia arms control breakdown', 'Iran nuclear tensions'],
                'climate_events': ['Climate emergency', 'Extreme weather events'],
                'biosecurity_events': [],
                'technology_events': ['Deepfakes', 'AI disinformation'],
                'geopolitical_events': ['US-Iran conflict', 'Global governance breakdown']
            },
            {
                'year': 2022,
                'date_announced': datetime(2022, 1, 20),
                'minutes_to_midnight': 1.666667,  # 100 seconds (unchanged)
                'change_from_previous': 0.0,
                'reason_summary': 'Nuclear war risk, climate change, pandemic lessons ignored',
                'detailed_statement': 'Threats remain at dangerous levels as leaders fail to reduce existential risks.',
                'nuclear_events': ['Russia nuclear threats', 'China nuclear buildup'],
                'climate_events': ['Climate commitments insufficient', 'Extreme weather'],
                'biosecurity_events': ['COVID-19 pandemic', 'Biosafety concerns'],
                'technology_events': ['AI risks', 'Cyber attacks'],
                'geopolitical_events': ['Russia-Ukraine tensions', 'Great power competition']
            },
            {
                'year': 2023,
                'date_announced': datetime(2023, 1, 24),
                'minutes_to_midnight': 1.5,  # 90 seconds
                'change_from_previous': -0.166667,
                'reason_summary': 'Russia-Ukraine war escalates nuclear risks',
                'detailed_statement': 'Russia\'s invasion of Ukraine has raised nuclear risks to unprecedented levels.',
                'nuclear_events': ['Russia nuclear threats', 'Nuclear facility attacks', 'Arms control collapse'],
                'climate_events': ['Climate tipping points', 'Fossil fuel expansion'],
                'biosecurity_events': ['Pandemic preparedness gaps', 'Lab safety concerns'],
                'technology_events': ['AI arms race', 'Autonomous weapons'],
                'geopolitical_events': ['Russia-Ukraine war', 'China-Taiwan tensions', 'Nuclear blackmail']
            },
            {
                'year': 2024,
                'date_announced': datetime(2024, 1, 23),
                'minutes_to_midnight': 1.5,  # 90 seconds (unchanged)
                'change_from_previous': 0.0,
                'reason_summary': 'Continuing nuclear and climate threats, AI risks emerge',
                'detailed_statement': 'Multiple existential threats continue unabated while AI emerges as new risk.',
                'nuclear_events': ['Ongoing nuclear threats', 'Modernization programs'],
                'climate_events': ['Record temperatures', 'Climate action insufficient'],
                'biosecurity_events': ['H5N1 concerns', 'Pandemic preparedness'],
                'technology_events': ['AI safety concerns', 'Autonomous systems'],
                'geopolitical_events': ['Multiple conflicts', 'Democratic backsliding']
            }
        ]
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect historical Doomsday Clock data"""
        self.logger.info("Starting collection of historical Doomsday Clock data")
        
        # For now, use our curated historical data
        # In a real implementation, we might scrape additional details from the Bulletin website
        collected_data = {
            'source': 'bulletin_of_atomic_scientists_historical',
            'collection_date': datetime.utcnow(),
            'data_date': datetime.utcnow(),
            'count': len(self.historical_data),
            'historical_entries': self.historical_data,
            'raw_content': json.dumps(self.historical_data, default=str)
        }
        
        return collected_data
    
    def _validate_data(self, data: Any) -> bool:
        """Validate the collected historical data"""
        if not isinstance(data, dict):
            return False
        
        if 'historical_entries' not in data:
            return False
        
        entries = data['historical_entries']
        if not isinstance(entries, list) or len(entries) == 0:
            return False
        
        # Validate each entry has required fields
        required_fields = ['year', 'date_announced', 'minutes_to_midnight']
        for entry in entries:
            for field in required_fields:
                if field not in entry:
                    self.logger.error(f"Missing required field '{field}' in historical entry")
                    return False
        
        return True
    
    def save_to_database(self) -> int:
        """Save historical data to database and return number of records created"""
        data = self.run_collection()
        count = 0
        
        with get_db_session() as session:
            for entry in data['historical_entries']:
                # Check if entry already exists
                existing = session.query(DoomsdayClockHistory).filter_by(
                    year=entry['year']
                ).first()
                
                if existing:
                    self.logger.debug(f"Historical entry for {entry['year']} already exists")
                    continue
                
                # Create new historical entry
                clock_entry = DoomsdayClockHistory(
                    year=entry['year'],
                    date_announced=entry['date_announced'],
                    minutes_to_midnight=entry['minutes_to_midnight'],
                    change_from_previous=entry.get('change_from_previous'),
                    reason_summary=entry.get('reason_summary', ''),
                    detailed_statement=entry.get('detailed_statement', ''),
                    board_members=json.dumps(entry.get('board_members', []))
                )
                
                session.add(clock_entry)
                session.flush()  # Get the ID
                
                # Create risk factor entry
                risk_factors = RiskFactorHistory(
                    clock_event_id=clock_entry.id,
                    nuclear_events=json.dumps(entry.get('nuclear_events', [])),
                    climate_events=json.dumps(entry.get('climate_events', [])),
                    biosecurity_events=json.dumps(entry.get('biosecurity_events', [])),
                    technology_events=json.dumps(entry.get('technology_events', [])),
                    geopolitical_events=json.dumps(entry.get('geopolitical_events', []))
                )
                
                session.add(risk_factors)
                count += 1
                
                self.logger.debug(f"Created historical entry for {entry['year']}")
            
            session.commit()
        
        self.logger.info(f"Saved {count} new historical entries to database")
        return count
    
    def get_latest_entry(self) -> Optional[Dict[str, Any]]:
        """Get the most recent Doomsday Clock entry"""
        with get_db_session() as session:
            latest = session.query(DoomsdayClockHistory).order_by(
                DoomsdayClockHistory.year.desc()
            ).first()
            
            if latest:
                return {
                    'year': latest.year,
                    'date_announced': latest.date_announced,
                    'minutes_to_midnight': latest.minutes_to_midnight,
                    'change_from_previous': latest.change_from_previous,
                    'reason_summary': latest.reason_summary
                }
        
        return None
    
    def get_clock_timeline(self) -> List[Dict[str, Any]]:
        """Get the complete timeline of Clock movements"""
        with get_db_session() as session:
            entries = session.query(DoomsdayClockHistory).order_by(
                DoomsdayClockHistory.year.asc()
            ).all()
            
            timeline = []
            for entry in entries:
                timeline.append({
                    'year': entry.year,
                    'minutes_to_midnight': entry.minutes_to_midnight,
                    'change_from_previous': entry.change_from_previous,
                    'reason_summary': entry.reason_summary
                })
            
            return timeline