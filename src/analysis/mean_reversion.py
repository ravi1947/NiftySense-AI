"""Mean Reversion Analysis for Ranging Markets.

Detects support/resistance levels and provides mean reversion signals
when market is in ranging regime (ADX < 20).
"""

from dataclasses import dataclass
from typing import Optional, Literal
import pandas as pd
import numpy as np


@dataclass
class MeanReversionSignal:
    """Mean reversion analysis result."""
    signal: Literal['buy_at_support', 'sell_at_resistance', 'wait', 'breakout_watch']
    support_level: float
    resistance_level: float
    current_price: float
    distance_to_support_pct: float    # Percentage distance
    distance_to_resistance_pct: float
    range_width_pct: float            # Support to resistance range
    confidence: float                  # 0-100
    reasoning: str


class MeanReversionAnalyzer:
    """
    Analyzes support/resistance levels for mean reversion trading.
    
    Used when market is in ranging regime (ADX < 20).
    Buy at support, sell at resistance.
    """
    
    # How close price needs to be to S/R level to trigger signal (percentage)
    PROXIMITY_THRESHOLD = 1.0  # 1% from level
    
    # Minimum range width to consider tradeable
    MIN_RANGE_WIDTH_PCT = 2.0  # 2% range minimum
    
    # Lookback periods for S/R detection
    SHORT_LOOKBACK = 10   # Recent pivots
    MEDIUM_LOOKBACK = 20  # Medium-term levels
    LONG_LOOKBACK = 50    # Strong historical levels
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with price data.
        
        Args:
            df: DataFrame with OHLC data
        """
        self.df = df.copy()
        self._calculate_levels()
    
    def _calculate_levels(self):
        """Calculate support and resistance levels."""
        if len(self.df) < self.LONG_LOOKBACK:
            # Not enough data
            self.support = self.df['Low'].min()
            self.resistance = self.df['High'].max()
            return
        
        # Get recent data
        recent = self.df.tail(self.LONG_LOOKBACK)
        
        # Method 1: Pivot points (swing highs/lows)
        highs = self._find_pivot_highs(recent, 5)
        lows = self._find_pivot_lows(recent, 5)
        
        # Method 2: Recent range (10 days)
        short_data = self.df.tail(self.SHORT_LOOKBACK)
        recent_high = short_data['High'].max()
        recent_low = short_data['Low'].min()
        
        # Method 3: Bollinger Band midpoints
        if 'BB_lower' in self.df.columns:
            bb_low = self.df['BB_lower'].iloc[-1]
            bb_high = self.df['BB_upper'].iloc[-1]
        else:
            bb_low = recent_low
            bb_high = recent_high
        
        # Combine methods - weighted average
        if len(lows) > 0:
            pivot_support = np.mean(lows)
        else:
            pivot_support = recent_low
            
        if len(highs) > 0:
            pivot_resistance = np.mean(highs)
        else:
            pivot_resistance = recent_high
        
        # Final levels (weighted combination)
        self.support = (pivot_support * 0.4 + recent_low * 0.4 + bb_low * 0.2)
        self.resistance = (pivot_resistance * 0.4 + recent_high * 0.4 + bb_high * 0.2)
        
        # Store secondary levels for confluence
        self.support_levels = sorted(set([pivot_support, recent_low, bb_low]))
        self.resistance_levels = sorted(set([pivot_resistance, recent_high, bb_high]), reverse=True)
    
    def _find_pivot_highs(self, df: pd.DataFrame, window: int = 5) -> list:
        """Find pivot high points (local maxima)."""
        highs = []
        for i in range(window, len(df) - window):
            if df['High'].iloc[i] == df['High'].iloc[i-window:i+window+1].max():
                highs.append(df['High'].iloc[i])
        return highs
    
    def _find_pivot_lows(self, df: pd.DataFrame, window: int = 5) -> list:
        """Find pivot low points (local minima)."""
        lows = []
        for i in range(window, len(df) - window):
            if df['Low'].iloc[i] == df['Low'].iloc[i-window:i+window+1].min():
                lows.append(df['Low'].iloc[i])
        return lows
    
    def analyze(self) -> MeanReversionSignal:
        """
        Analyze current price position relative to support/resistance.
        
        Returns:
            MeanReversionSignal with trade recommendation
        """
        current_price = self.df['Close'].iloc[-1]
        
        # Calculate distances
        dist_to_support = current_price - self.support
        dist_to_resistance = self.resistance - current_price
        
        dist_to_support_pct = (dist_to_support / current_price) * 100
        dist_to_resistance_pct = (dist_to_resistance / current_price) * 100
        
        range_width = self.resistance - self.support
        range_width_pct = (range_width / current_price) * 100
        
        # Determine signal
        if range_width_pct < self.MIN_RANGE_WIDTH_PCT:
            # Range too tight - waiting for breakout
            signal = 'breakout_watch'
            confidence = 30
            reasoning = f"Range too tight ({range_width_pct:.1f}%). Watch for breakout."
        
        elif dist_to_support_pct <= self.PROXIMITY_THRESHOLD:
            # At support - buy signal
            signal = 'buy_at_support'
            confidence = 80
            reasoning = f"Price at support ({self.support:,.0f}). Mean reversion buy opportunity."
        
        elif dist_to_resistance_pct <= self.PROXIMITY_THRESHOLD:
            # At resistance - sell signal
            signal = 'sell_at_resistance'
            confidence = 80
            reasoning = f"Price at resistance ({self.resistance:,.0f}). Mean reversion sell opportunity."
        
        elif dist_to_support_pct < 2.0:
            # Near support
            signal = 'buy_at_support'
            confidence = 60
            reasoning = f"Price near support ({dist_to_support_pct:.1f}% away). Consider buying on dip."
        
        elif dist_to_resistance_pct < 2.0:
            # Near resistance
            signal = 'sell_at_resistance'
            confidence = 60
            reasoning = f"Price near resistance ({dist_to_resistance_pct:.1f}% away). Consider selling on rally."
        
        else:
            # Middle of range - wait
            signal = 'wait'
            confidence = 40
            position_in_range = dist_to_support / range_width * 100
            reasoning = f"Price in middle of range ({position_in_range:.0f}% from support). Wait for extremes."
        
        return MeanReversionSignal(
            signal=signal,
            support_level=round(self.support, 2),
            resistance_level=round(self.resistance, 2),
            current_price=current_price,
            distance_to_support_pct=round(dist_to_support_pct, 2),
            distance_to_resistance_pct=round(dist_to_resistance_pct, 2),
            range_width_pct=round(range_width_pct, 2),
            confidence=confidence,
            reasoning=reasoning
        )
    
    def is_at_support(self) -> bool:
        """Check if price is at or near support."""
        current_price = self.df['Close'].iloc[-1]
        dist_pct = ((current_price - self.support) / current_price) * 100
        return dist_pct <= self.PROXIMITY_THRESHOLD * 2
    
    def is_at_resistance(self) -> bool:
        """Check if price is at or near resistance."""
        current_price = self.df['Close'].iloc[-1]
        dist_pct = ((self.resistance - current_price) / current_price) * 100
        return dist_pct <= self.PROXIMITY_THRESHOLD * 2
    
    def get_stop_loss(self, signal: MeanReversionSignal) -> float:
        """
        Get recommended stop loss for mean reversion trade.
        
        For buy at support: Stop below support
        For sell at resistance: Stop above resistance
        """
        atr = self._calculate_atr()
        
        if signal.signal == 'buy_at_support':
            # Stop 1 ATR below support
            return self.support - atr
        elif signal.signal == 'sell_at_resistance':
            # Stop 1 ATR above resistance
            return self.resistance + atr
        else:
            return 0  # No stop for wait/breakout signals
    
    def get_target(self, signal: MeanReversionSignal) -> float:
        """
        Get target price for mean reversion trade.
        
        Target is opposite side of range.
        """
        if signal.signal == 'buy_at_support':
            # Target is resistance
            return self.resistance
        elif signal.signal == 'sell_at_resistance':
            # Target is support
            return self.support
        else:
            return 0  # No target for wait/breakout signals
    
    def _calculate_atr(self, period: int = 14) -> float:
        """Calculate Average True Range."""
        df = self.df.tail(period + 1).copy()
        
        df['prev_close'] = df['Close'].shift(1)
        df['tr1'] = df['High'] - df['Low']
        df['tr2'] = abs(df['High'] - df['prev_close'])
        df['tr3'] = abs(df['Low'] - df['prev_close'])
        df['tr'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        
        return df['tr'].mean()
