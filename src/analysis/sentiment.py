"""Sentiment analysis for news and market events."""

from dataclasses import dataclass
from typing import Optional
import re


@dataclass
class SentimentResult:
    """Result of sentiment analysis."""
    text: str
    sentiment: str  # 'positive', 'negative', 'neutral'
    score: float  # -1 to 1
    keywords: list[str]


class SentimentAnalyzer:
    """Analyzes sentiment of financial news and text."""
    
    # Keyword dictionaries for rule-based sentiment (LLM will enhance this)
    POSITIVE_KEYWORDS = [
        'surge', 'rally', 'gain', 'rise', 'jump', 'soar', 'bullish', 'breakout',
        'strong', 'positive', 'growth', 'profit', 'beat', 'exceed', 'outperform',
        'optimism', 'recovery', 'upgrade', 'buy', 'accumulate', 'upside',
        'record high', 'all-time high', 'boom', 'robust', 'momentum'
    ]
    
    NEGATIVE_KEYWORDS = [
        'fall', 'drop', 'decline', 'plunge', 'crash', 'bearish', 'breakdown',
        'weak', 'negative', 'loss', 'miss', 'underperform', 'disappoint',
        'pessimism', 'recession', 'downgrade', 'sell', 'avoid', 'downside',
        'record low', 'slump', 'crisis', 'volatile', 'risk', 'concern', 'fear',
        'inflation', 'rate hike', 'correction'
    ]
    
    NEUTRAL_KEYWORDS = [
        'hold', 'stable', 'unchanged', 'flat', 'consolidate', 'range-bound',
        'mixed', 'cautious', 'wait', 'observe'
    ]
    
    # Impact modifiers
    HIGH_IMPACT_KEYWORDS = [
        'rbi', 'fed', 'interest rate', 'policy', 'inflation', 'gdp',
        'earnings', 'quarterly', 'election', 'war', 'oil', 'crude'
    ]
    
    def __init__(self):
        pass
    
    def _preprocess_text(self, text: str) -> str:
        """Clean and preprocess text for analysis."""
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    def _find_keywords(self, text: str) -> dict[str, list[str]]:
        """Find sentiment keywords in text."""
        text = self._preprocess_text(text)
        
        found = {
            'positive': [],
            'negative': [],
            'neutral': [],
            'high_impact': []
        }
        
        for keyword in self.POSITIVE_KEYWORDS:
            if keyword in text:
                found['positive'].append(keyword)
        
        for keyword in self.NEGATIVE_KEYWORDS:
            if keyword in text:
                found['negative'].append(keyword)
        
        for keyword in self.NEUTRAL_KEYWORDS:
            if keyword in text:
                found['neutral'].append(keyword)
        
        for keyword in self.HIGH_IMPACT_KEYWORDS:
            if keyword in text:
                found['high_impact'].append(keyword)
        
        return found
    
    def analyze_text(self, text: str) -> SentimentResult:
        """
        Analyze sentiment of a single text.
        
        Args:
            text: Text to analyze
            
        Returns:
            SentimentResult with sentiment and score
        """
        keywords = self._find_keywords(text)
        
        positive_count = len(keywords['positive'])
        negative_count = len(keywords['negative'])
        
        # Calculate base score
        total = positive_count + negative_count + 1  # +1 to avoid division by zero
        score = (positive_count - negative_count) / total
        
        # Apply impact modifier
        if keywords['high_impact']:
            # High impact news gets stronger sentiment
            score *= 1.2
        
        # Clamp score to [-1, 1]
        score = max(-1, min(1, score))
        
        # Determine sentiment label
        if score > 0.1:
            sentiment = 'positive'
        elif score < -0.1:
            sentiment = 'negative'
        else:
            sentiment = 'neutral'
        
        all_keywords = keywords['positive'] + keywords['negative'] + keywords['high_impact']
        
        return SentimentResult(
            text=text[:200],  # Truncate for display
            sentiment=sentiment,
            score=round(score, 2),
            keywords=all_keywords[:10]  # Top 10 keywords
        )
    
    def analyze_news_items(self, news_items: list) -> dict:
        """
        Analyze sentiment of multiple news items.
        
        Args:
            news_items: List of news items with 'title' and 'description'
            
        Returns:
            Aggregated sentiment analysis
        """
        results = []
        
        for item in news_items:
            if hasattr(item, 'title'):
                text = f"{item.title} {item.description}"
            else:
                text = f"{item.get('title', '')} {item.get('description', '')}"
            
            result = self.analyze_text(text)
            results.append(result)
        
        if not results:
            return {
                'overall_sentiment': 'neutral',
                'average_score': 0,
                'positive_count': 0,
                'negative_count': 0,
                'neutral_count': 0,
                'results': []
            }
        
        # Aggregate results
        avg_score = sum(r.score for r in results) / len(results)
        positive_count = sum(1 for r in results if r.sentiment == 'positive')
        negative_count = sum(1 for r in results if r.sentiment == 'negative')
        neutral_count = sum(1 for r in results if r.sentiment == 'neutral')
        
        # Determine overall sentiment
        if avg_score > 0.1:
            overall = 'positive'
        elif avg_score < -0.1:
            overall = 'negative'
        else:
            overall = 'neutral'
        
        return {
            'overall_sentiment': overall,
            'average_score': round(avg_score, 2),
            'positive_count': positive_count,
            'negative_count': negative_count,
            'neutral_count': neutral_count,
            'results': [
                {
                    'text': r.text[:100],
                    'sentiment': r.sentiment,
                    'score': r.score,
                    'keywords': r.keywords
                }
                for r in results[:10]  # Top 10 results
            ]
        }
    
    def get_market_sentiment_prompt(self, news_summary: dict) -> str:
        """
        Generate a prompt for LLM to analyze market sentiment.
        
        Args:
            news_summary: Summary from NewsFetcher
            
        Returns:
            Prompt string for LLM
        """
        headlines = news_summary.get('top_headlines', [])
        headlines_text = "\n".join([f"- {h['title']}" for h in headlines])
        
        return f"""Analyze the following financial news headlines and determine the overall market sentiment for NIFTY 50 (Indian stock market index).

Headlines:
{headlines_text}

Please provide:
1. Overall sentiment (bullish/bearish/neutral)
2. Confidence in this assessment (0-100%)
3. Key factors driving this sentiment
4. Potential market impact in the next 1 month

Format your response as JSON."""
