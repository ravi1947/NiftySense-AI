"""Pattern recognition for historical market patterns."""

from dataclasses import dataclass
from typing import Optional

import pandas as pd
import numpy as np


@dataclass
class Pattern:
    """Represents a detected chart pattern."""
    name: str
    pattern_type: str  # 'bullish', 'bearish', 'neutral'
    confidence: float  # 0-1
    start_date: str
    end_date: str
    description: str
    target_move: Optional[float] = None  # Expected % move


class PatternRecognition:
    """Detects chart patterns in price data."""
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with OHLCV DataFrame.
        
        Args:
            df: DataFrame with Open, High, Low, Close columns
        """
        self.df = df.copy()
        self._calculate_pivots()
    
    def _calculate_pivots(self, window: int = 5) -> None:
        """Calculate pivot highs and lows."""
        self.df['pivot_high'] = self.df['High'].rolling(window=window*2+1, center=True).apply(
            lambda x: x[window] == x.max(), raw=True
        )
        self.df['pivot_low'] = self.df['Low'].rolling(window=window*2+1, center=True).apply(
            lambda x: x[window] == x.min(), raw=True
        )
    
    def detect_double_top(self, lookback: int = 60) -> Optional[Pattern]:
        """Detect double top pattern (bearish reversal)."""
        recent = self.df.tail(lookback)
        highs = recent[recent['pivot_high'] == 1]['High']
        
        if len(highs) < 2:
            return None
        
        # Get the two most recent pivot highs
        last_two = highs.tail(2)
        
        # Check if they're within 2% of each other
        diff_pct = abs(last_two.iloc[0] - last_two.iloc[1]) / last_two.iloc[0] * 100
        
        if diff_pct <= 2:
            return Pattern(
                name='Double Top',
                pattern_type='bearish',
                confidence=max(0.5, 1 - diff_pct/2),
                start_date=str(last_two.index[0].date()),
                end_date=str(last_two.index[1].date()),
                description='Double top pattern detected - potential bearish reversal',
                target_move=-5.0
            )
        
        return None
    
    def detect_double_bottom(self, lookback: int = 60) -> Optional[Pattern]:
        """Detect double bottom pattern (bullish reversal)."""
        recent = self.df.tail(lookback)
        lows = recent[recent['pivot_low'] == 1]['Low']
        
        if len(lows) < 2:
            return None
        
        # Get the two most recent pivot lows
        last_two = lows.tail(2)
        
        # Check if they're within 2% of each other
        diff_pct = abs(last_two.iloc[0] - last_two.iloc[1]) / last_two.iloc[0] * 100
        
        if diff_pct <= 2:
            return Pattern(
                name='Double Bottom',
                pattern_type='bullish',
                confidence=max(0.5, 1 - diff_pct/2),
                start_date=str(last_two.index[0].date()),
                end_date=str(last_two.index[1].date()),
                description='Double bottom pattern detected - potential bullish reversal',
                target_move=5.0
            )
        
        return None
    
    def detect_higher_highs_lows(self, lookback: int = 40) -> Optional[Pattern]:
        """Detect uptrend (higher highs and higher lows)."""
        recent = self.df.tail(lookback)
        
        highs = recent[recent['pivot_high'] == 1]['High'].tail(3)
        lows = recent[recent['pivot_low'] == 1]['Low'].tail(3)
        
        if len(highs) < 3 or len(lows) < 3:
            return None
        
        # Check for higher highs and higher lows
        hh = all(highs.iloc[i] < highs.iloc[i+1] for i in range(len(highs)-1))
        hl = all(lows.iloc[i] < lows.iloc[i+1] for i in range(len(lows)-1))
        
        if hh and hl:
            return Pattern(
                name='Uptrend',
                pattern_type='bullish',
                confidence=0.7,
                start_date=str(min(highs.index[0], lows.index[0]).date()),
                end_date=str(recent.index[-1].date()),
                description='Higher highs and higher lows - confirmed uptrend',
                target_move=3.0
            )
        
        return None
    
    def detect_lower_highs_lows(self, lookback: int = 40) -> Optional[Pattern]:
        """Detect downtrend (lower highs and lower lows)."""
        recent = self.df.tail(lookback)
        
        highs = recent[recent['pivot_high'] == 1]['High'].tail(3)
        lows = recent[recent['pivot_low'] == 1]['Low'].tail(3)
        
        if len(highs) < 3 or len(lows) < 3:
            return None
        
        # Check for lower highs and lower lows
        lh = all(highs.iloc[i] > highs.iloc[i+1] for i in range(len(highs)-1))
        ll = all(lows.iloc[i] > lows.iloc[i+1] for i in range(len(lows)-1))
        
        if lh and ll:
            return Pattern(
                name='Downtrend',
                pattern_type='bearish',
                confidence=0.7,
                start_date=str(min(highs.index[0], lows.index[0]).date()),
                end_date=str(recent.index[-1].date()),
                description='Lower highs and lower lows - confirmed downtrend',
                target_move=-3.0
            )
        
        return None
    
    def detect_consolidation(self, lookback: int = 20) -> Optional[Pattern]:
        """Detect consolidation/sideways pattern."""
        recent = self.df.tail(lookback)
        
        high_max = recent['High'].max()
        low_min = recent['Low'].min()
        range_pct = (high_max - low_min) / low_min * 100
        
        # If range is less than 5%, it's consolidation
        if range_pct < 5:
            return Pattern(
                name='Consolidation',
                pattern_type='neutral',
                confidence=0.6,
                start_date=str(recent.index[0].date()),
                end_date=str(recent.index[-1].date()),
                description=f'Price consolidating in {range_pct:.1f}% range - breakout expected',
                target_move=None
            )
        
        return None
    
    def detect_breakout(self, lookback: int = 30) -> Optional[Pattern]:
        """Detect potential breakout from consolidation."""
        recent = self.df.tail(lookback)
        
        # Check if recent volume is above average
        avg_volume = recent['Volume'].iloc[:-5].mean()
        recent_volume = recent['Volume'].iloc[-5:].mean()
        volume_surge = recent_volume > avg_volume * 1.5
        
        # Check if price is near resistance
        resistance = recent['High'].iloc[:-5].max()
        current = recent['Close'].iloc[-1]
        near_resistance = current >= resistance * 0.98
        
        if volume_surge and near_resistance:
            return Pattern(
                name='Potential Breakout',
                pattern_type='bullish',
                confidence=0.6,
                start_date=str(recent.index[-5].date()),
                end_date=str(recent.index[-1].date()),
                description='Volume surge near resistance - potential breakout',
                target_move=5.0
            )
        
        # Check for breakdown
        support = recent['Low'].iloc[:-5].min()
        near_support = current <= support * 1.02
        
        if volume_surge and near_support:
            return Pattern(
                name='Potential Breakdown',
                pattern_type='bearish',
                confidence=0.6,
                start_date=str(recent.index[-5].date()),
                end_date=str(recent.index[-1].date()),
                description='Volume surge near support - potential breakdown',
                target_move=-5.0
            )
        
        return None
    
    def detect_all_patterns(self) -> list[Pattern]:
        """Detect all patterns in the data."""
        patterns = []
        
        detectors = [
            self.detect_double_top,
            self.detect_double_bottom,
            self.detect_higher_highs_lows,
            self.detect_lower_highs_lows,
            self.detect_consolidation,
            self.detect_breakout
        ]
        
        for detector in detectors:
            pattern = detector()
            if pattern:
                patterns.append(pattern)
        
        return patterns
    
    def get_summary(self) -> dict:
        """Get summary of pattern analysis."""
        patterns = self.detect_all_patterns()
        
        bullish_patterns = [p for p in patterns if p.pattern_type == 'bullish']
        bearish_patterns = [p for p in patterns if p.pattern_type == 'bearish']
        
        # Determine overall bias based on patterns
        if len(bullish_patterns) > len(bearish_patterns):
            overall = 'bullish'
        elif len(bearish_patterns) > len(bullish_patterns):
            overall = 'bearish'
        else:
            overall = 'neutral'
        
        return {
            'overall_pattern_bias': overall,
            'bullish_patterns': len(bullish_patterns),
            'bearish_patterns': len(bearish_patterns),
            'patterns': [
                {
                    'name': p.name,
                    'type': p.pattern_type,
                    'confidence': p.confidence,
                    'description': p.description,
                    'target_move': p.target_move
                }
                for p in patterns
            ]
        }
