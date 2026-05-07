"""Market Regime Detection for Swing Trading.

Detects whether the market is trending, ranging, or volatile
to help traders select appropriate strategies.

Key indicators:
- ADX > 25: Trending market (follow momentum)
- ADX < 20: Ranging market (expect false breakouts)
- BB Width expanding + high ATR: Volatile (reduce size or stay flat)
"""

from dataclasses import dataclass
from typing import Optional
import pandas as pd
import numpy as np


@dataclass
class MarketRegime:
    """Current market regime classification."""
    
    # Primary classification
    regime: str  # 'trending', 'ranging', 'volatile', 'transitioning'
    regime_strength: str  # 'strong', 'moderate', 'weak'
    
    # ADX metrics
    adx: float
    adx_trend: str  # 'rising', 'falling', 'flat'
    plus_di: float
    minus_di: float
    
    # Volatility metrics
    atr: float
    atr_percentile: float  # Where current ATR ranks vs history
    bb_width: float  # Bollinger Band width
    bb_width_percentile: float
    
    # Trend direction (only valid in trending regime)
    trend_direction: Optional[str]  # 'bullish', 'bearish', None
    
    # Trading recommendations
    recommended_strategy: str  # 'momentum', 'mean_reversion', 'reduce_size', 'stay_flat'
    position_size_multiplier: float  # 1.0 = full, 0.5 = half, 0 = no trade
    
    # Reasoning
    description: str
    warnings: list
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            'regime': self.regime,
            'regime_strength': self.regime_strength,
            'adx': round(float(self.adx), 2),
            'adx_trend': self.adx_trend,
            'plus_di': round(float(self.plus_di), 2),
            'minus_di': round(float(self.minus_di), 2),
            'atr': round(float(self.atr), 2),
            'atr_percentile': round(float(self.atr_percentile), 1),
            'bb_width': round(float(self.bb_width), 4),
            'bb_width_percentile': round(float(self.bb_width_percentile), 1),
            'trend_direction': self.trend_direction,
            'recommended_strategy': self.recommended_strategy,
            'position_size_multiplier': round(float(self.position_size_multiplier), 2),
            'description': self.description,
            'warnings': self.warnings
        }


class MarketRegimeDetector:
    """
    Detects market regime to help traders select appropriate strategies.
    
    Market Regimes:
    - TRENDING: ADX > 25, clear directional movement
      → Strategy: Follow momentum, use wide stops
      
    - RANGING: ADX < 20, price oscillating between S/R
      → Strategy: Mean reversion, buy support, sell resistance
      
    - VOLATILE: High ATR, expanding BB width
      → Strategy: Reduce position size or stay flat
      
    - TRANSITIONING: ADX between 20-25
      → Strategy: Wait for clarity or use smaller size
    """
    
    # ADX thresholds
    ADX_TRENDING = 25
    ADX_RANGING = 20
    ADX_STRONG_TREND = 40
    
    # Volatility thresholds (percentile-based)
    VOLATILITY_HIGH_PERCENTILE = 80
    VOLATILITY_LOW_PERCENTILE = 20
    
    def __init__(self, df: pd.DataFrame, period: int = 14):
        """
        Initialize with OHLCV DataFrame.
        
        Args:
            df: DataFrame with Open, High, Low, Close, Volume
            period: Period for ADX/ATR calculation (default 14)
        """
        self.df = df.copy()
        self.period = period
        self._calculate_indicators()
    
    def _calculate_indicators(self) -> None:
        """Calculate all required indicators."""
        self._calculate_adx()
        self._calculate_atr()
        self._calculate_bollinger_bands()
    
    def _calculate_adx(self) -> None:
        """Calculate ADX (Average Directional Index) and DI+/DI-."""
        high = self.df['High']
        low = self.df['Low']
        close = self.df['Close']
        
        # Calculate +DM and -DM
        plus_dm = high.diff()
        minus_dm = low.diff().abs() * -1
        
        # Only keep positive values
        plus_dm = plus_dm.where((plus_dm > 0) & (plus_dm > minus_dm.abs()), 0)
        minus_dm = minus_dm.abs().where((minus_dm.abs() > 0) & (minus_dm.abs() > plus_dm), 0)
        
        # Calculate True Range
        tr1 = high - low
        tr2 = (high - close.shift()).abs()
        tr3 = (low - close.shift()).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Smoothed values
        atr = tr.rolling(window=self.period).mean()
        plus_dm_smooth = plus_dm.rolling(window=self.period).mean()
        minus_dm_smooth = minus_dm.rolling(window=self.period).mean()
        
        # Calculate +DI and -DI
        self.df['Plus_DI'] = 100 * (plus_dm_smooth / atr)
        self.df['Minus_DI'] = 100 * (minus_dm_smooth / atr)
        
        # Calculate DX and ADX
        dx = 100 * ((self.df['Plus_DI'] - self.df['Minus_DI']).abs() / 
                    (self.df['Plus_DI'] + self.df['Minus_DI']).replace(0, 1))
        self.df['ADX'] = dx.rolling(window=self.period).mean()
    
    def _calculate_atr(self) -> None:
        """Calculate ATR (Average True Range)."""
        high = self.df['High']
        low = self.df['Low']
        close = self.df['Close']
        
        tr1 = high - low
        tr2 = (high - close.shift()).abs()
        tr3 = (low - close.shift()).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        self.df['ATR'] = tr.rolling(window=self.period).mean()
    
    def _calculate_bollinger_bands(self, bb_period: int = 20) -> None:
        """Calculate Bollinger Bands and BB Width."""
        close = self.df['Close']
        
        sma = close.rolling(window=bb_period).mean()
        std = close.rolling(window=bb_period).std()
        
        self.df['BB_Upper'] = sma + (2 * std)
        self.df['BB_Lower'] = sma - (2 * std)
        self.df['BB_Width'] = (self.df['BB_Upper'] - self.df['BB_Lower']) / sma
    
    def detect_regime(self) -> MarketRegime:
        """
        Detect the current market regime.
        
        Returns:
            MarketRegime with classification and recommendations
        """
        latest = self.df.iloc[-1]
        
        # Get current values
        adx = float(latest['ADX']) if not pd.isna(latest['ADX']) else 0
        plus_di = float(latest['Plus_DI']) if not pd.isna(latest['Plus_DI']) else 0
        minus_di = float(latest['Minus_DI']) if not pd.isna(latest['Minus_DI']) else 0
        atr = float(latest['ATR']) if not pd.isna(latest['ATR']) else 0
        bb_width = float(latest['BB_Width']) if not pd.isna(latest['BB_Width']) else 0
        
        # Calculate ADX trend (rising or falling)
        adx_5_ago = float(self.df['ADX'].iloc[-5]) if len(self.df) > 5 and not pd.isna(self.df['ADX'].iloc[-5]) else adx
        if adx > adx_5_ago + 2:
            adx_trend = 'rising'
        elif adx < adx_5_ago - 2:
            adx_trend = 'falling'
        else:
            adx_trend = 'flat'
        
        # Calculate percentiles for volatility context
        atr_percentile = self._calculate_percentile(self.df['ATR'], atr)
        bb_width_percentile = self._calculate_percentile(self.df['BB_Width'], bb_width)
        
        # Determine trend direction
        trend_direction = None
        if plus_di > minus_di:
            trend_direction = 'bullish'
        elif minus_di > plus_di:
            trend_direction = 'bearish'
        
        # Classify regime
        regime, regime_strength, strategy, size_mult, description, warnings = self._classify_regime(
            adx, adx_trend, atr_percentile, bb_width_percentile, trend_direction
        )
        
        return MarketRegime(
            regime=regime,
            regime_strength=regime_strength,
            adx=adx,
            adx_trend=adx_trend,
            plus_di=plus_di,
            minus_di=minus_di,
            atr=atr,
            atr_percentile=atr_percentile,
            bb_width=bb_width,
            bb_width_percentile=bb_width_percentile,
            trend_direction=trend_direction,
            recommended_strategy=strategy,
            position_size_multiplier=size_mult,
            description=description,
            warnings=warnings
        )
    
    def _calculate_percentile(self, series: pd.Series, value: float) -> float:
        """Calculate where a value ranks in historical distribution."""
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return 50.0
        return float((clean_series < value).sum() / len(clean_series) * 100)
    
    def _classify_regime(
        self, 
        adx: float, 
        adx_trend: str,
        atr_percentile: float,
        bb_width_percentile: float,
        trend_direction: Optional[str]
    ) -> tuple:
        """
        Classify market regime based on indicators.
        
        Returns:
            (regime, strength, strategy, size_multiplier, description, warnings)
        """
        warnings = []
        
        # Check for high volatility first (overrides other regimes)
        is_volatile = (atr_percentile > self.VOLATILITY_HIGH_PERCENTILE or 
                       bb_width_percentile > self.VOLATILITY_HIGH_PERCENTILE)
        
        if is_volatile and adx < self.ADX_STRONG_TREND:
            regime = 'volatile'
            strength = 'strong' if atr_percentile > 90 else 'moderate'
            strategy = 'reduce_size'
            size_mult = 0.5 if strength == 'moderate' else 0.25
            description = f"High volatility detected (ATR at {atr_percentile:.0f}th percentile). Reduce position sizes."
            warnings.append("⚠️ Volatile market - reduce position size or stay flat")
            
        elif adx >= self.ADX_STRONG_TREND:
            # Strong trend
            regime = 'trending'
            strength = 'strong'
            strategy = 'momentum'
            size_mult = 1.0
            direction_str = trend_direction or 'unknown'
            description = f"Strong {direction_str} trend (ADX: {adx:.1f}). Follow momentum with wide stops."
            if adx_trend == 'falling':
                warnings.append("⚠️ Trend may be exhausting (ADX falling)")
                
        elif adx >= self.ADX_TRENDING:
            # Moderate trend
            regime = 'trending'
            strength = 'moderate'
            strategy = 'momentum'
            size_mult = 0.8
            direction_str = trend_direction or 'unknown'
            description = f"Moderate {direction_str} trend (ADX: {adx:.1f}). Trade with trend, use normal stops."
            
        elif adx <= self.ADX_RANGING:
            # Ranging market
            regime = 'ranging'
            strength = 'strong' if adx < 15 else 'moderate'
            strategy = 'mean_reversion'
            size_mult = 0.7
            description = f"Ranging market (ADX: {adx:.1f}). Expect false breakouts. Buy support, sell resistance."
            warnings.append("⚠️ Avoid breakout trades - high failure rate in ranging markets")
            
        else:
            # Transitioning (ADX between 20-25)
            regime = 'transitioning'
            strength = 'weak'
            strategy = 'reduce_size'
            size_mult = 0.5
            description = f"Market transitioning (ADX: {adx:.1f}). Wait for clarity or use smaller positions."
            if adx_trend == 'rising':
                warnings.append("📈 ADX rising - trend may be forming")
            elif adx_trend == 'falling':
                warnings.append("📉 ADX falling - trend may be ending")
        
        return regime, strength, strategy, size_mult, description, warnings
    
    def get_regime_emoji(self, regime: str) -> str:
        """Get emoji representation of regime."""
        emojis = {
            'trending': '📈',
            'ranging': '↔️',
            'volatile': '⚡',
            'transitioning': '🔄'
        }
        return emojis.get(regime, '❓')
