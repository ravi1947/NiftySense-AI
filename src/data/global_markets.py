"""Global markets data fetcher for correlated analysis."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd
import yfinance as yf

from ..config import settings, DATA_DIR


class GlobalMarketsFetcher:
    """Fetches global market data for correlation analysis."""
    
    def __init__(self):
        self.symbols = settings.data.global_symbols
        self.cache_file = DATA_DIR / "global_markets_cache.json"
        self.cache_hours = settings.data.cache_hours
    
    def _is_cache_valid(self) -> bool:
        """Check if cached data is still valid."""
        if not self.cache_file.exists():
            return False
        
        with open(self.cache_file, 'r') as f:
            cache = json.load(f)
        
        cache_time = datetime.fromisoformat(cache.get('timestamp', '2000-01-01'))
        return datetime.now() - cache_time < timedelta(hours=self.cache_hours)
    
    def _save_to_cache(self, data: dict) -> None:
        """Save data to cache."""
        cache_data = {
            'timestamp': datetime.now().isoformat(),
            'data': {
                name: df.reset_index().to_dict(orient='records')
                for name, df in data.items()
            }
        }
        with open(self.cache_file, 'w') as f:
            json.dump(cache_data, f, default=str)
    
    def _load_from_cache(self) -> dict[str, pd.DataFrame]:
        """Load data from cache."""
        with open(self.cache_file, 'r') as f:
            cache = json.load(f)
        
        result = {}
        for name, records in cache['data'].items():
            df = pd.DataFrame(records)
            if 'Date' in df.columns:
                df['Date'] = pd.to_datetime(df['Date'])
                df.set_index('Date', inplace=True)
            result[name] = df
        
        return result
    
    def fetch_all(
        self,
        days: Optional[int] = None,
        force_refresh: bool = False
    ) -> dict[str, pd.DataFrame]:
        """
        Fetch all global market data.
        
        Args:
            days: Number of days of historical data
            force_refresh: Force fetch from API
            
        Returns:
            Dictionary of DataFrames keyed by market name
        """
        if not force_refresh and self._is_cache_valid():
            return self._load_from_cache()
        
        days = days or settings.data.lookback_days
        end = datetime.now()
        start = end - timedelta(days=days)
        
        result = {}
        for name, symbol in self.symbols.items():
            try:
                ticker = yf.Ticker(symbol)
                df = ticker.history(
                    start=start.strftime('%Y-%m-%d'),
                    end=end.strftime('%Y-%m-%d')
                )
                
                if not df.empty:
                    df.index = pd.to_datetime(df.index).tz_localize(None)
                    df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
                    result[name] = df
            except Exception as e:
                print(f"Warning: Could not fetch {name} ({symbol}): {e}")
                continue
        
        if result:
            self._save_to_cache(result)
        
        return result
    
    def get_current_prices(self) -> dict:
        """Get current prices for all global markets."""
        prices = {}
        
        for name, symbol in self.symbols.items():
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period='5d')
                
                if not hist.empty:
                    current = hist.iloc[-1]
                    previous = hist.iloc[-2] if len(hist) > 1 else current
                    
                    change = current['Close'] - previous['Close']
                    change_pct = (change / previous['Close']) * 100
                    
                    prices[name] = {
                        'symbol': symbol,
                        'price': round(current['Close'], 2),
                        'change': round(change, 2),
                        'change_percent': round(change_pct, 2)
                    }
            except Exception as e:
                print(f"Warning: Could not fetch {name}: {e}")
                continue
        
        return prices
    
    def get_correlations(self, nifty_df: pd.DataFrame, days: int = 30) -> dict:
        """
        Calculate correlation of global markets with NIFTY.
        
        Args:
            nifty_df: NIFTY DataFrame with Close prices
            days: Number of days for correlation calculation
            
        Returns:
            Dictionary of correlation values
        """
        global_data = self.fetch_all(days=days + 10)  # Extra days for alignment
        
        # Calculate daily returns for NIFTY
        nifty_returns = nifty_df['Close'].tail(days).pct_change().dropna()
        
        correlations = {}
        for name, df in global_data.items():
            if len(df) < days:
                continue
            
            # Align dates and calculate correlation
            market_returns = df['Close'].tail(days).pct_change().dropna()
            
            # Find common dates
            common_dates = nifty_returns.index.intersection(market_returns.index)
            
            if len(common_dates) >= 10:
                corr = nifty_returns.loc[common_dates].corr(market_returns.loc[common_dates])
                correlations[name] = round(corr, 3)
        
        return correlations
    
    def get_summary(self) -> dict:
        """Get summary of global markets status."""
        prices = self.get_current_prices()
        
        bullish = sum(1 for p in prices.values() if p['change_percent'] > 0.5)
        bearish = sum(1 for p in prices.values() if p['change_percent'] < -0.5)
        neutral = len(prices) - bullish - bearish
        
        return {
            'prices': prices,
            'sentiment': {
                'bullish_count': bullish,
                'bearish_count': bearish,
                'neutral_count': neutral,
                'overall': 'bullish' if bullish > bearish else ('bearish' if bearish > bullish else 'mixed')
            },
            'timestamp': datetime.now().isoformat()
        }
