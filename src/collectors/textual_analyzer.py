"""
Advanced Textual News Analysis for Doomsday Clock Predictor

Uses transformer models to analyze news content for risk assessment.
"""

import asyncio
import aiohttp
import feedparser
import numpy as np
import pandas as pd
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, asdict
import re
import time
from newspaper import Article
from textblob import TextBlob

try:
    from transformers import (
        AutoTokenizer, AutoModelForSequenceClassification,
        pipeline, AutoModel
    )
    from sentence_transformers import SentenceTransformer
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

from ..utils.logging import get_logger
from ..config.settings import get_settings

@dataclass
class NewsArticle:
    """Structured news article data"""
    title: str
    content: str
    url: str
    published: datetime
    source: str
    category: str
    sentiment: float = 0.0
    risk_scores: Dict[str, float] = None
    embeddings: List[float] = None
    keywords: List[str] = None
    
    def __post_init__(self):
        if self.risk_scores is None:
            self.risk_scores = {}
        if self.keywords is None:
            self.keywords = []

class TextualNewsAnalyzer:
    """Advanced textual analysis for news content using transformer models"""
    
    def __init__(self):
        self.logger = get_logger('textual_analyzer')
        self.settings = get_settings()
        
        # Initialize models
        self.sentiment_analyzer = None
        self.risk_classifier = None
        self.embedding_model = None
        self.initialized = False
        
        # Risk keywords for different domains
        self.risk_keywords = {
            'nuclear': [
                'nuclear weapon', 'atomic bomb', 'nuclear war', 'nuclear proliferation',
                'uranium enrichment', 'plutonium', 'nuclear facility', 'reactor accident',
                'nuclear terrorism', 'missile test', 'ballistic missile', 'nuclear treaty',
                'nuclear sanctions', 'nuclear program', 'weapons grade', 'nuclear crisis'
            ],
            'climate': [
                'climate change', 'global warming', 'greenhouse gas', 'carbon emissions',
                'extreme weather', 'sea level rise', 'temperature rise', 'climate crisis',
                'heat wave', 'drought', 'flood', 'wildfire', 'hurricane', 'typhoon',
                'climate emergency', 'carbon footprint', 'deforestation', 'ice melting'
            ],
            'biosecurity': [
                'pandemic', 'epidemic', 'virus outbreak', 'biological weapon', 'bioterrorism',
                'infectious disease', 'pathogen', 'disease outbreak', 'public health emergency',
                'virus mutation', 'vaccine', 'laboratory leak', 'biosafety', 'quarantine',
                'health crisis', 'contagion', 'zoonotic disease', 'bird flu', 'swine flu'
            ],
            'technology': [
                'artificial intelligence', 'AI safety', 'autonomous weapons', 'cyber attack',
                'cyber warfare', 'data breach', 'privacy violation', 'surveillance',
                'deepfake', 'misinformation', 'algorithmic bias', 'tech regulation',
                'quantum computing', 'robotics', 'automation', 'digital divide',
                'social media manipulation', 'election interference'
            ],
            'geopolitical': [
                'military conflict', 'war', 'terrorism', 'civil unrest', 'political crisis',
                'diplomatic tension', 'trade war', 'sanctions', 'coup', 'revolution',
                'border dispute', 'territorial conflict', 'alliance breakdown', 'democracy crisis',
                'authoritarian', 'human rights', 'refugee crisis', 'political violence',
                'international law', 'peace treaty'
            ]
        }
        
        # News sources by category
        self.news_sources = {
            'nuclear': [
                'https://www.armscontrol.org/news',
                'https://thebulletin.org/feed/',
                'https://www.nti.org/news/',
                'https://world-nuclear-news.org/rss.xml'
            ],
            'climate': [
                'https://feeds.reuters.com/reuters/environment',
                'https://www.climatecentral.org/news.xml',
                'https://grist.org/feed/',
                'https://www.carbonbrief.org/feed'
            ],
            'biosecurity': [
                'https://www.who.int/rss-feeds/news-english.xml',
                'https://www.cdc.gov/media/rss/other.xml',
                'https://www.cidrap.umn.edu/news.xml',
                'https://outbreak.news/feed/'
            ],
            'technology': [
                'https://feeds.reuters.com/reuters/technologyNews',
                'https://www.wired.com/feed',
                'https://techcrunch.com/feed/',
                'https://arstechnica.com/feed/'
            ],
            'geopolitical': [
                'https://feeds.reuters.com/Reuters/worldNews',
                'https://www.cfr.org/feeds/blogs',
                'https://www.crisisgroup.org/rss.xml',
                'https://foreignpolicy.com/feed'
            ]
        }
        
    async def initialize(self):
        """Initialize transformer models"""
        try:
            if not TRANSFORMERS_AVAILABLE:
                self.logger.warning("Transformers not available - using fallback text analysis")
                self.initialized = True
                return
            
            self.logger.info("Initializing transformer models...")
            
            # Sentiment analysis
            self.sentiment_analyzer = pipeline(
                "sentiment-analysis",
                model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                return_all_scores=True
            )
            
            # Risk classification (using general classification model)
            self.risk_classifier = pipeline(
                "zero-shot-classification",
                model="facebook/bart-large-mnli"
            )
            
            # Embedding model for similarity analysis
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            
            self.logger.info("Transformer models initialized successfully")
            self.initialized = True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize transformer models: {e}")
            self.logger.info("Using fallback text analysis")
            self.initialized = True
    
    async def collect_and_analyze_news(self, 
                                     categories: List[str] = None,
                                     hours_back: int = 24,
                                     max_articles: int = 50) -> Dict[str, List[NewsArticle]]:
        """Collect and analyze news articles"""
        if not self.initialized:
            await self.initialize()
            
        categories = categories or list(self.news_sources.keys())
        all_articles = {}
        
        for category in categories:
            self.logger.info(f"Collecting {category} news...")
            try:
                articles = await self._collect_category_news(
                    category, hours_back, max_articles // len(categories)
                )
                
                # Analyze each article
                analyzed_articles = []
                for article in articles:
                    analyzed = await self._analyze_article(article, category)
                    analyzed_articles.append(analyzed)
                
                all_articles[category] = analyzed_articles
                self.logger.info(f"Collected and analyzed {len(analyzed_articles)} {category} articles")
                
            except Exception as e:
                self.logger.error(f"Failed to collect {category} news: {e}")
                all_articles[category] = []
        
        return all_articles
    
    async def _collect_category_news(self, 
                                   category: str, 
                                   hours_back: int, 
                                   max_articles: int) -> List[NewsArticle]:
        """Collect news for a specific category"""
        articles = []
        cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
        
        async with aiohttp.ClientSession() as session:
            for feed_url in self.news_sources.get(category, []):
                try:
                    # Get RSS feed
                    async with session.get(feed_url, timeout=10) as response:
                        if response.status == 200:
                            feed_content = await response.text()
                            feed = feedparser.parse(feed_content)
                            
                            for entry in feed.entries[:max_articles]:
                                try:
                                    # Parse publication date
                                    pub_date = self._parse_date(entry.get('published'))
                                    if pub_date and pub_date >= cutoff_time:
                                        
                                        # Extract article content
                                        article_url = entry.get('link', '')
                                        title = entry.get('title', '')
                                        summary = entry.get('summary', '')
                                        
                                        # Try to get full article content
                                        full_content = await self._extract_article_content(
                                            session, article_url
                                        )
                                        
                                        content = full_content or summary
                                        
                                        if content and len(content) > 50:  # Minimum content length
                                            article = NewsArticle(
                                                title=title,
                                                content=content,
                                                url=article_url,
                                                published=pub_date,
                                                source=feed.feed.get('title', 'Unknown'),
                                                category=category
                                            )
                                            articles.append(article)
                                            
                                except Exception as e:
                                    self.logger.debug(f"Failed to process article: {e}")
                                    continue
                                    
                except Exception as e:
                    self.logger.warning(f"Failed to fetch feed {feed_url}: {e}")
                    continue
        
        return articles[:max_articles]
    
    async def _extract_article_content(self, session: aiohttp.ClientSession, url: str) -> Optional[str]:
        """Extract full article content using newspaper3k"""
        try:
            async with session.get(url, timeout=10) as response:
                if response.status == 200:
                    html = await response.text()
                    article = Article(url)
                    article.set_html(html)
                    article.parse()
                    return article.text
        except Exception as e:
            self.logger.debug(f"Failed to extract content from {url}: {e}")
        return None
    
    async def _analyze_article(self, article: NewsArticle, category: str) -> NewsArticle:
        """Analyze a single article with transformer models"""
        try:
            full_text = f"{article.title} {article.content}"
            
            # Sentiment analysis
            article.sentiment = await self._analyze_sentiment(full_text)
            
            # Risk scoring
            article.risk_scores = await self._calculate_risk_scores(full_text)
            
            # Extract keywords
            article.keywords = await self._extract_keywords(full_text, category)
            
            # Generate embeddings
            if self.embedding_model and TRANSFORMERS_AVAILABLE:
                try:
                    embeddings = self.embedding_model.encode(full_text[:512])  # Limit text length
                    article.embeddings = embeddings.tolist()
                except Exception as e:
                    self.logger.debug(f"Failed to generate embeddings: {e}")
            
            return article
            
        except Exception as e:
            self.logger.error(f"Failed to analyze article: {e}")
            return article
    
    async def _analyze_sentiment(self, text: str) -> float:
        """Analyze sentiment using transformer model"""
        try:
            if self.sentiment_analyzer and TRANSFORMERS_AVAILABLE:
                # Limit text length for transformer
                text_sample = text[:512]
                result = self.sentiment_analyzer(text_sample)
                
                # Convert to numerical score (-1 to 1)
                for score_dict in result[0]:
                    if score_dict['label'] == 'POSITIVE':
                        return score_dict['score']
                    elif score_dict['label'] == 'NEGATIVE':
                        return -score_dict['score']
                return 0.0
            else:
                # Fallback using TextBlob
                blob = TextBlob(text)
                return blob.sentiment.polarity
                
        except Exception as e:
            self.logger.debug(f"Sentiment analysis failed: {e}")
            return 0.0
    
    async def _calculate_risk_scores(self, text: str) -> Dict[str, float]:
        """Calculate risk scores for different categories"""
        risk_scores = {}
        
        try:
            if self.risk_classifier and TRANSFORMERS_AVAILABLE:
                # Use zero-shot classification for risk assessment
                candidate_labels = list(self.risk_keywords.keys())
                text_sample = text[:512]  # Limit text length
                
                result = self.risk_classifier(text_sample, candidate_labels)
                
                for label, score in zip(result['labels'], result['scores']):
                    risk_scores[f"{label}_risk"] = float(score)
            else:
                # Fallback keyword-based scoring
                for risk_category, keywords in self.risk_keywords.items():
                    score = self._keyword_based_risk_score(text, keywords)
                    risk_scores[f"{risk_category}_risk"] = score
                    
        except Exception as e:
            self.logger.debug(f"Risk scoring failed: {e}")
            # Fallback to keyword-based scoring
            for risk_category, keywords in self.risk_keywords.items():
                score = self._keyword_based_risk_score(text, keywords)
                risk_scores[f"{risk_category}_risk"] = score
        
        return risk_scores
    
    def _keyword_based_risk_score(self, text: str, keywords: List[str]) -> float:
        """Calculate risk score based on keyword presence"""
        text_lower = text.lower()
        matches = 0
        total_weight = 0
        
        for keyword in keywords:
            count = text_lower.count(keyword.lower())
            if count > 0:
                matches += count
                total_weight += len(keyword.split()) * count  # Weight by keyword complexity
        
        if total_weight == 0:
            return 0.0
        
        # Normalize by text length and keyword importance
        text_length = len(text.split())
        score = min(1.0, (total_weight / text_length) * 10)  # Scale factor
        
        return score
    
    async def _extract_keywords(self, text: str, category: str) -> List[str]:
        """Extract relevant keywords from text"""
        try:
            # Use existing keywords for the category
            category_keywords = self.risk_keywords.get(category, [])
            found_keywords = []
            
            text_lower = text.lower()
            for keyword in category_keywords:
                if keyword.lower() in text_lower:
                    found_keywords.append(keyword)
            
            # Add additional keyword extraction using TextBlob
            try:
                blob = TextBlob(text)
                noun_phrases = [str(phrase) for phrase in blob.noun_phrases 
                               if len(phrase) > 3 and len(phrase.split()) <= 3]
                found_keywords.extend(noun_phrases[:10])  # Limit to top 10
            except:
                pass
            
            return list(set(found_keywords))  # Remove duplicates
            
        except Exception as e:
            self.logger.debug(f"Keyword extraction failed: {e}")
            return []
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse various date formats"""
        if not date_str:
            return None
            
        try:
            # Common RSS date formats
            from email.utils import parsedate_to_datetime
            return parsedate_to_datetime(date_str)
        except:
            try:
                # ISO format
                return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            except:
                try:
                    # Other common formats
                    return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                except:
                    self.logger.debug(f"Failed to parse date: {date_str}")
                    return datetime.utcnow()  # Default to now
    
    async def generate_textual_risk_summary(self, 
                                          articles: Dict[str, List[NewsArticle]]) -> Dict[str, Any]:
        """Generate comprehensive risk summary from analyzed articles"""
        summary = {
            'total_articles': 0,
            'avg_sentiment': 0.0,
            'risk_scores': {},
            'top_keywords': {},
            'recent_concerns': [],
            'trend_analysis': {},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        all_articles = []
        for category_articles in articles.values():
            all_articles.extend(category_articles)
        
        summary['total_articles'] = len(all_articles)
        
        if not all_articles:
            return summary
        
        # Calculate aggregate metrics
        sentiments = [a.sentiment for a in all_articles if a.sentiment is not None]
        if sentiments:
            summary['avg_sentiment'] = np.mean(sentiments)
        
        # Aggregate risk scores
        risk_categories = ['nuclear_risk', 'climate_risk', 'biosecurity_risk', 
                          'technology_risk', 'geopolitical_risk']
        
        for risk_cat in risk_categories:
            scores = []
            for article in all_articles:
                if article.risk_scores and risk_cat in article.risk_scores:
                    scores.append(article.risk_scores[risk_cat])
            
            if scores:
                summary['risk_scores'][risk_cat] = {
                    'avg': np.mean(scores),
                    'max': np.max(scores),
                    'articles_count': len(scores)
                }
        
        # Top keywords by category
        for category, category_articles in articles.items():
            all_keywords = []
            for article in category_articles:
                all_keywords.extend(article.keywords)
            
            keyword_freq = {}
            for kw in all_keywords:
                keyword_freq[kw] = keyword_freq.get(kw, 0) + 1
            
            top_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)[:10]
            summary['top_keywords'][category] = top_keywords
        
        # Recent high-risk articles
        recent_concerns = []
        for article in sorted(all_articles, key=lambda x: x.published, reverse=True)[:20]:
            if article.risk_scores:
                max_risk = max(article.risk_scores.values()) if article.risk_scores else 0
                if max_risk > 0.7:  # High risk threshold
                    recent_concerns.append({
                        'title': article.title,
                        'url': article.url,
                        'published': article.published.isoformat(),
                        'max_risk_score': max_risk,
                        'sentiment': article.sentiment
                    })
        
        summary['recent_concerns'] = recent_concerns[:10]
        
        return summary

def create_textual_analyzer() -> TextualNewsAnalyzer:
    """Factory function to create textual analyzer"""
    return TextualNewsAnalyzer()


# Test function
async def main():
    """Test function"""
    analyzer = create_textual_analyzer()
    await analyzer.initialize()
    
    # Test news collection and analysis
    articles = await analyzer.collect_and_analyze_news(
        categories=['nuclear', 'climate'], 
        hours_back=24, 
        max_articles=10
    )
    
    for category, category_articles in articles.items():
        print(f"\n{category.upper()} NEWS ({len(category_articles)} articles):")
        for article in category_articles[:3]:  # Show first 3
            print(f"- {article.title}")
            print(f"  Sentiment: {article.sentiment:.2f}")
            print(f"  Risk Scores: {article.risk_scores}")
            print(f"  Keywords: {article.keywords[:5]}")
    
    # Generate summary
    summary = await analyzer.generate_textual_risk_summary(articles)
    print(f"\nRISK SUMMARY:")
    print(f"Total Articles: {summary['total_articles']}")
    print(f"Average Sentiment: {summary['avg_sentiment']:.2f}")
    print(f"Risk Scores: {summary['risk_scores']}")

if __name__ == "__main__":
    asyncio.run(main())