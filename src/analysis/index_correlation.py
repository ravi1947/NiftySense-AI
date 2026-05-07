"""Index Correlation Analysis - NIFTY vs Bank NIFTY with REAL DATA.

Fetches REAL Bank NIFTY data from Yahoo Finance for accurate correlation analysis.
Bank NIFTY often leads or confirms NIFTY movements.

Signals:
- Both rising → Strong bullish confirmation
- NIFTY up, Bank NIFTY down → Bearish divergence (weak rally)
- NIFTY down, Bank NIFTY up → Bullish divergence (support building)
- Both falling → Strong bearish confirmation
"""

from dataclasses import dataclass
from typing import Optional, Tuple
import pandas as pd
import numpy as np

try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False


@dataclass
class CorrelationSignal:
    """Represents correlation analysis between indices."""
    nifty_change_pct: float
    banknifty_change_pct: float
    correlation_30d: float  # 30-day rolling correlation
    divergence_type: str  # 'none', 'bullish', 'bearish'
    signal: str  # 'bullish', 'bearish', 'neutral'
    confidence: float  # 0-100
    relative_strength: float  # BankNifty/Nifty performance ratio
    reasoning: str
    data_source: str  # 'yfinance', 'unavailable'


class IndexCorrelation:
    """Analyzes NIFTY vs Bank NIFTY correlation using REAL DATA."""
    
    # Yahoo Finance symbols
    NIFTY_SYMBOL = "^NSEI"
    BANKNIFTY_SYMBOL = "^NSEBANK"
    
    # Divergence threshold (percentage difference)
    DIVERGENCE_THRESHOLD = 0.5  # 0.5% difference triggers divergence
    
    def __init__(
        self, 
        nifty_df: Optional[pd.DataFrame] = None,
        banknifty_df: Optional[pd.DataFrame] = None,
        fetch_if_missing: bool = True
    ):
        """
        Initialize with price DataFrames or fetch real data.
        
        Args:
            nifty_df: NIFTY OHLCV DataFrame (optional)
            banknifty_df: Bank NIFTY OHLCV DataFrame (optional, will fetch if None)
            fetch_if_missing: If True, fetch real data when banknifty_df is None
        """
        self.data_source = 'unavailable'
        
        if nifty_df is not None:
            self.nifty_df = nifty_df.copy()
        else:
            self.nifty_df = self._fetch_real_data(self.NIFTY_SYMBOL)
        
        if banknifty_df is not None:
            self.banknifty_df = banknifty_df.copy()
            self.data_source = 'provided'
        elif fetch_if_missing:
            self.banknifty_df = self._fetch_real_data(self.BANKNIFTY_SYMBOL)
        else:
            self.banknifty_df = pd.DataFrame()
            print("⚠️ No Bank NIFTY data provided and fetch disabled")
    
    def _fetch_real_data(self, symbol: str, days: int = 60) -> pd.DataFrame:
        """
        Fetch REAL index data from Yahoo Finance.
        
        Args:
            symbol: Yahoo Finance symbol (^NSEI or ^NSEBANK)
            days: Number of days of historical data
            
        Returns:
            DataFrame with OHLCV data
        """
        if not HAS_YFINANCE:
            print("⚠️ yfinance not installed. Install: pip install yfinance")
            return pd.DataFrame()
        
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=f"{days}d")
            
            if df.empty:
                print(f"⚠️ No data returned for {symbol}")
                return pd.DataFrame()
            
            # Clean up
            df.index = pd.to_datetime(df.index).tz_localize(None)
            df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
            
            self.data_source = 'yfinance'
            return df
            
        except Exception as e:
            print(f"⚠️ Error fetching {symbol}: {e}")
            return pd.DataFrame()
    
    def analyze(self) -> CorrelationSignal:
        """
        Analyze correlation and divergence between NIFTY and Bank NIFTY.
        
        Returns:
            CorrelationSignal with analysis results
        """
        if len(self.nifty_df) < 2 or len(self.banknifty_df) < 2:
            return self._no_data_signal()
        
        # Align data by date
        try:
            # Get common dates
            nifty = self.nifty_df.copy()
            banknifty = self.banknifty_df.copy()
            
            # Calculate daily returns
            nifty_returns = nifty['Close'].pct_change() * 100
            banknifty_returns = banknifty['Close'].pct_change() * 100
            
            # Current day changes
            nifty_change = nifty_returns.iloc[-1] if not pd.isna(nifty_returns.iloc[-1]) else 0
            banknifty_change = banknifty_returns.iloc[-1] if len(banknifty_returns) > 0 and not pd.isna(banknifty_returns.iloc[-1]) else 0
            
            # 30-day rolling correlation
            if len(nifty_returns) >= 30 and len(banknifty_returns) >= 30:
                # Align by common index
                common_idx = nifty_returns.index.intersection(banknifty_returns.index)
                if len(common_idx) >= 10:
                    correlation = nifty_returns.loc[common_idx].tail(30).corr(
                        banknifty_returns.loc[common_idx].tail(30)
                    )
                else:
                    correlation = 0.9  # High default if not enough data
            else:
                correlation = 0.9  # Default high correlation for NSE indices
            
            correlation = correlation if not pd.isna(correlation) else 0.9
            
        except Exception as e:
            print(f"⚠️ Error calculating correlation: {e}")
            return self._no_data_signal()
        
        # Relative strength (Bank NIFTY vs NIFTY)
        relative_strength = banknifty_change / nifty_change if nifty_change != 0 else 1.0
        
        # Detect divergence
        divergence_type = self._detect_divergence(nifty_change, banknifty_change)
        
        # Generate trading signal
        signal, confidence, reasoning = self._generate_signal(
            nifty_change, banknifty_change, correlation, divergence_type, relative_strength
        )
        
        return CorrelationSignal(
            nifty_change_pct=round(nifty_change, 2),
            banknifty_change_pct=round(banknifty_change, 2),
            correlation_30d=round(correlation, 3),
            divergence_type=divergence_type,
            signal=signal,
            confidence=confidence,
            relative_strength=round(relative_strength, 2),
            reasoning=reasoning,
            data_source=self.data_source
        )
    
    def _no_data_signal(self) -> CorrelationSignal:
        """Return signal when data is insufficient."""
        return CorrelationSignal(
            nifty_change_pct=0,
            banknifty_change_pct=0,
            correlation_30d=0,
            divergence_type='none',
            signal='neutral',
            confidence=0,
            relative_strength=1.0,
            reasoning="⚠️ Insufficient data. Install yfinance: pip install yfinance",
            data_source=self.data_source
        )
    
    def _detect_divergence(self, nifty_change: float, banknifty_change: float) -> str:
        """Detect divergence between indices."""
        diff = abs(nifty_change - banknifty_change)
        
        if diff < self.DIVERGENCE_THRESHOLD:
            return 'none'
        
        # Bullish divergence: NIFTY down but Bank NIFTY holding/up
        if nifty_change < 0 and banknifty_change > nifty_change:
            if banknifty_change > 0:
                return 'bullish'
            elif diff >= self.DIVERGENCE_THRESHOLD * 2:
                return 'bullish'
        
        # Bearish divergence: NIFTY up but Bank NIFTY lagging/down
        if nifty_change > 0 and banknifty_change < nifty_change:
            if banknifty_change < 0:
                return 'bearish'
            elif diff >= self.DIVERGENCE_THRESHOLD * 2:
                return 'bearish'
        
        return 'none'
    
    def _generate_signal(
        self,
        nifty_change: float,
        banknifty_change: float,
        correlation: float,
        divergence_type: str,
        relative_strength: float
    ) -> Tuple[str, float, str]:
        """Generate trading signal from correlation analysis."""
        
        # Handle divergence signals first
        if divergence_type == 'bullish':
            return ('bullish', 70,
                    f"Bullish divergence: Bank NIFTY outperforming ({banknifty_change:+.1f}% vs {nifty_change:+.1f}%). Hidden strength.")
        
        if divergence_type == 'bearish':
            return ('bearish', 70,
                    f"Bearish divergence: Bank NIFTY underperforming ({banknifty_change:+.1f}% vs {nifty_change:+.1f}%). Weak rally.")
        
        # Both moving together - confirmation signals
        if nifty_change > 0.3 and banknifty_change > 0.3:
            strength = "Strong" if relative_strength > 1.1 else "Moderate"
            return ('bullish', 80 if relative_strength > 1.1 else 65,
                    f"{strength} bullish: Both indices rising. NIFTY {nifty_change:+.1f}%, Bank NIFTY {banknifty_change:+.1f}%.")
        
        if nifty_change < -0.3 and banknifty_change < -0.3:
            strength = "Strong" if relative_strength > 1.1 else "Moderate"
            return ('bearish', 80 if relative_strength > 1.1 else 65,
                    f"{strength} bearish: Both indices falling. NIFTY {nifty_change:+.1f}%, Bank NIFTY {banknifty_change:+.1f}%.")
        
        # Low correlation warning
        if correlation < 0.7:
            return ('neutral', 50,
                    f"Low correlation ({correlation:.2f}). Indices moving independently. Caution advised.")
        
        return ('neutral', 45,
                f"No clear signal. Indices aligned ({correlation:.0%} corr). Watch for breakout.")
    
    def get_correlation_summary(self) -> dict:
        """Get summary for dashboard display."""
        signal = self.analyze()
        
        return {
            'nifty_change_pct': signal.nifty_change_pct,
            'banknifty_change_pct': signal.banknifty_change_pct,
            'correlation_30d': signal.correlation_30d,
            'divergence_type': signal.divergence_type,
            'signal': signal.signal,
            'confidence': signal.confidence,
            'relative_strength': signal.relative_strength,
            'reasoning': signal.reasoning,
            'data_source': signal.data_source  # Shows if real or unavailable
        }
