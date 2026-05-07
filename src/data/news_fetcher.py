"""News and events fetcher for sentiment analysis."""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, asdict

import requests

from ..config import settings, DATA_DIR


@dataclass
class NewsItem:
    """Represents a news article."""
    title: str
    description: str
    source: str
    url: str
    published_at: str
    sentiment: Optional[str] = None
    relevance_score: float = 0.0


class NewsFetcher:
    """Fetches financial news for sentiment analysis."""
    
    # RSS feeds for financial news (free sources)
    RSS_FEEDS = {
        'economic_times': 'https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms',
        'moneycontrol': 'https://www.moneycontrol.com/rss/marketreports.xml',
        'business_standard': 'https://www.business-standard.com/rss/markets-106.rss',
    }
    
    # Keywords for filtering relevant news
    KEYWORDS = [
        'nifty', 'sensex', 'stock market', 'bse', 'nse',
        'rbi', 'interest rate', 'inflation', 'gdp',
        'fii', 'dii', 'foreign investment',
        'earnings', 'quarterly results',
        'crude oil', 'rupee', 'dollar'
    ]
    
    def __init__(self):
        self.cache_file = DATA_DIR / "news_cache.json"
        self.cache_hours = 2  # News cache expires faster
    
    def _is_cache_valid(self) -> bool:
        """Check if cached data is still valid."""
        if not self.cache_file.exists():
            return False
        
        with open(self.cache_file, 'r') as f:
            cache = json.load(f)
        
        cache_time = datetime.fromisoformat(cache.get('timestamp', '2000-01-01'))
        return datetime.now() - cache_time < timedelta(hours=self.cache_hours)
    
    def _save_to_cache(self, news: list[NewsItem]) -> None:
        """Save news to cache."""
        cache_data = {
            'timestamp': datetime.now().isoformat(),
            'data': [asdict(item) for item in news]
        }
        with open(self.cache_file, 'w') as f:
            json.dump(cache_data, f, indent=2)
    
    def _load_from_cache(self) -> list[NewsItem]:
        """Load news from cache."""
        with open(self.cache_file, 'r') as f:
            cache = json.load(f)
        
        return [NewsItem(**item) for item in cache['data']]
    
    def _parse_rss(self, url: str, source: str) -> list[NewsItem]:
        """Parse RSS feed and extract news items."""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            content = response.text
            
            # Simple XML parsing (avoiding heavy dependencies)
            items = []
            
            # Extract items between <item> tags
            item_pattern = r'<item>(.*?)</item>'
            item_matches = re.findall(item_pattern, content, re.DOTALL)
            
            for item_content in item_matches[:10]:  # Limit to 10 items per source
                title_match = re.search(r'<title>(.*?)</title>', item_content, re.DOTALL)
                desc_match = re.search(r'<description>(.*?)</description>', item_content, re.DOTALL)
                link_match = re.search(r'<link>(.*?)</link>', item_content, re.DOTALL)
                date_match = re.search(r'<pubDate>(.*?)</pubDate>', item_content, re.DOTALL)
                
                if title_match:
                    # Clean CDATA tags
                    title = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', title_match.group(1)).strip()
                    description = ''
                    if desc_match:
                        description = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', desc_match.group(1)).strip()
                        description = re.sub(r'<[^>]+>', '', description)  # Remove HTML tags
                    
                    url = link_match.group(1).strip() if link_match else ''
                    pub_date = date_match.group(1).strip() if date_match else datetime.now().isoformat()
                    
                    items.append(NewsItem(
                        title=title,
                        description=description[:500] if description else '',
                        source=source,
                        url=url,
                        published_at=pub_date
                    ))
            
            return items
            
        except Exception as e:
            print(f"Warning: Could not fetch news from {source}: {e}")
            return []
    
    def _is_relevant(self, news: NewsItem) -> bool:
        """Check if news item is relevant to market analysis."""
        text = f"{news.title} {news.description}".lower()
        return any(keyword in text for keyword in self.KEYWORDS)
    
    def _calculate_relevance_score(self, news: NewsItem) -> float:
        """Calculate relevance score based on keyword matches."""
        text = f"{news.title} {news.description}".lower()
        matches = sum(1 for keyword in self.KEYWORDS if keyword in text)
        return min(matches / 3, 1.0)  # Normalize to 0-1
    
    def fetch(self, force_refresh: bool = False) -> list[NewsItem]:
        """
        Fetch latest financial news.
        
        Args:
            force_refresh: Force fetch from sources
            
        Returns:
            List of relevant news items
        """
        if not force_refresh and self._is_cache_valid():
            return self._load_from_cache()
        
        all_news = []
        
        for source, url in self.RSS_FEEDS.items():
            news_items = self._parse_rss(url, source)
            all_news.extend(news_items)
        
        # Filter relevant news and calculate relevance
        relevant_news = []
        for news in all_news:
            if self._is_relevant(news):
                news.relevance_score = self._calculate_relevance_score(news)
                relevant_news.append(news)
        
        # Sort by relevance
        relevant_news.sort(key=lambda x: x.relevance_score, reverse=True)
        
        # Cache results
        self._save_to_cache(relevant_news)
        
        return relevant_news
    
    def get_headlines(self, limit: int = 10) -> list[dict]:
        """Get top headlines for display."""
        news = self.fetch()
        return [
            {
                'title': item.title,
                'source': item.source,
                'relevance': item.relevance_score
            }
            for item in news[:limit]
        ]
    
    def get_market_events(self) -> list[dict]:
        """
        Get upcoming market events (simplified version).
        This could be enhanced with an actual events API.
        """
        # Placeholder for major recurring events
        events = [
            {
                'event': 'RBI Monetary Policy',
                'frequency': 'Bi-monthly',
                'impact': 'high'
            },
            {
                'event': 'US Federal Reserve Meeting',
                'frequency': 'Monthly',
                'impact': 'high'
            },
            {
                'event': 'Quarterly Earnings Season',
                'frequency': 'Quarterly',
                'impact': 'high'
            },
            {
                'event': 'Monthly Inflation Data',
                'frequency': 'Monthly',
                'impact': 'medium'
            },
            {
                'event': 'GDP Data Release',
                'frequency': 'Quarterly',
                'impact': 'medium'
            }
        ]
        return events
    
    def get_summary(self) -> dict:
        """Get news summary for analysis."""
        news = self.fetch()
        
        return {
            'total_articles': len(news),
            'top_headlines': self.get_headlines(5),
            'sources': list(set(item.source for item in news)),
            'avg_relevance': round(sum(item.relevance_score for item in news) / len(news), 2) if news else 0,
            'timestamp': datetime.now().isoformat()
        }
