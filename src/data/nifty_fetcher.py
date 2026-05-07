"""NIFTY 50 data fetcher using yfinance."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd
import yfinance as yf

from ..config import settings, DATA_DIR


class NiftyFetcher:
    """Fetches and caches NIFTY 50 index data."""
    
    def __init__(self):
        self.symbol = settings.data.nifty_symbol
        self.cache_file = DATA_DIR / "nifty_cache.json"
        self.cache_hours = settings.data.cache_hours
    
    def _is_cache_valid(self) -> bool:
        """Check if cached data is still valid."""
        if not self.cache_file.exists():
            return False
        
        with open(self.cache_file, 'r') as f:
            cache = json.load(f)
        
        cache_time = datetime.fromisoformat(cache.get('timestamp', '2000-01-01'))
        return datetime.now() - cache_time < timedelta(hours=self.cache_hours)
    
    def _save_to_cache(self, df: pd.DataFrame) -> None:
        """Save data to cache."""
        cache_data = {
            'timestamp': datetime.now().isoformat(),
            'data': df.reset_index().to_dict(orient='records')
        }
        with open(self.cache_file, 'w') as f:
            json.dump(cache_data, f, default=str)
    
    def _load_from_cache(self) -> pd.DataFrame:
        """Load data from cache."""
        with open(self.cache_file, 'r') as f:
            cache = json.load(f)
        
        df = pd.DataFrame(cache['data'])
        df['Date'] = pd.to_datetime(df['Date'])
        df.set_index('Date', inplace=True)
        return df
    
    def fetch(
        self,
        days: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        force_refresh: bool = False
    ) -> pd.DataFrame:
        """
        Fetch NIFTY 50 historical data.
        
        Args:
            days: Number of days of historical data (default from config)
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            force_refresh: Force fetch from API, ignore cache
            
        Returns:
            DataFrame with OHLCV data
        """
        # Check cache first
        if not force_refresh and self._is_cache_valid():
            return self._load_from_cache()
        
        # Calculate date range
        if start_date and end_date:
            start = start_date
            end = end_date
        else:
            days = days or settings.data.lookback_days
            end = datetime.now()
            start = end - timedelta(days=days)
            start = start.strftime('%Y-%m-%d')
            end = end.strftime('%Y-%m-%d')
        
        # Fetch data
        ticker = yf.Ticker(self.symbol)
        df = ticker.history(start=start, end=end)
        
        if df.empty:
            raise ValueError(f"No data returned for {self.symbol}")
        
        # Clean up columns
        df.index = pd.to_datetime(df.index).tz_localize(None)
        df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
        
        # Save to cache
        self._save_to_cache(df)
        
        return df
    
    def get_current_price(self) -> dict:
        """Get current/latest NIFTY price and basic stats."""
        ticker = yf.Ticker(self.symbol)
        info = ticker.info
        hist = ticker.history(period='5d')
        
        if hist.empty:
            raise ValueError("Could not fetch current price")
        
        current = hist.iloc[-1]
        previous = hist.iloc[-2] if len(hist) > 1 else current
        
        change = current['Close'] - previous['Close']
        change_pct = (change / previous['Close']) * 100
        
        return {
            'symbol': self.symbol,
            'current_price': round(current['Close'], 2),
            'open': round(current['Open'], 2),
            'high': round(current['High'], 2),
            'low': round(current['Low'], 2),
            'previous_close': round(previous['Close'], 2),
            'change': round(change, 2),
            'change_percent': round(change_pct, 2),
            'volume': int(current['Volume']),
            'timestamp': datetime.now().isoformat()
        }
    
    def get_summary(self, df: Optional[pd.DataFrame] = None) -> dict:
        """Get summary statistics for NIFTY data."""
        if df is None:
            df = self.fetch()
        
        current = df.iloc[-1]
        week_ago = df.iloc[-5] if len(df) >= 5 else df.iloc[0]
        month_ago = df.iloc[-22] if len(df) >= 22 else df.iloc[0]
        year_start = df[df.index >= f"{datetime.now().year}-01-01"].iloc[0] if len(df[df.index >= f"{datetime.now().year}-01-01"]) > 0 else df.iloc[0]
        
        return {
            'current_price': round(current['Close'], 2),
            'week_change': round(((current['Close'] - week_ago['Close']) / week_ago['Close']) * 100, 2),
            'month_change': round(((current['Close'] - month_ago['Close']) / month_ago['Close']) * 100, 2),
            'ytd_change': round(((current['Close'] - year_start['Close']) / year_start['Close']) * 100, 2),
            '52_week_high': round(df['High'].tail(252).max(), 2),
            '52_week_low': round(df['Low'].tail(252).min(), 2),
            'avg_volume': int(df['Volume'].tail(20).mean()),
            'volatility': round(df['Close'].tail(20).pct_change().std() * 100, 3)
        }
