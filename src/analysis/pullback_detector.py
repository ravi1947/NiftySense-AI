"""Pullback detection for optimal swing trade entries.

Implements the 3-timeframe rule:
- Monthly: Overall bias direction
- Weekly: Swing entry direction  
- Daily: Tactical pullback entry timing
"""

from dataclasses import dataclass
from typing import Optional, Tuple, List
import pandas as pd
import numpy as np


@dataclass
class PullbackSignal:
    """Represents a pullback entry opportunity."""
    is_pullback: bool
    pullback_level: str  # 'fib_382', 'fib_50', 'fib_618', 'sma_20', 'sma_50', 'bb_lower', 'bb_upper'
    entry_zone: Tuple[float, float]  # (low, high) price range
    confidence: float  # 0-100
    trend_direction: str  # 'bullish', 'bearish'
    reasons: List[str]
    fibonacci_levels: dict  # All fib levels for chart display


class PullbackDetector:
    """Detects pullback entry opportunities for swing trading."""
    
    # Fibonacci retracement levels
    FIB_LEVELS = {
        'fib_236': 0.236,
        'fib_382': 0.382,
        'fib_50': 0.50,
        'fib_618': 0.618,
        'fib_786': 0.786
    }
    
    # RSI thresholds for pullback entries
    RSI_OVERSOLD = 35
    RSI_OVERBOUGHT = 65
    
    def __init__(self, lookback_period: int = 20):
        """
        Initialize pullback detector.
        
        Args:
            lookback_period: Number of bars to look back for swing high/low
        """
        self.lookback_period = lookback_period
    
    def detect_pullback(
        self, 
        df: pd.DataFrame, 
        trend: str,
        current_price: Optional[float] = None
    ) -> PullbackSignal:
        """
        Detect if current price is at a pullback entry zone.
        
        Args:
            df: OHLCV DataFrame with technical indicators
            trend: Overall trend direction ('bullish' or 'bearish')
            current_price: Current price (uses last close if not provided)
            
        Returns:
            PullbackSignal with entry zone information
        """
        if current_price is None:
            current_price = df['Close'].iloc[-1]
        
        # Calculate Fibonacci levels from recent swing
        fib_levels = self._calculate_fibonacci_levels(df, trend)
        
        # Check multiple pullback conditions
        conditions = []
        entry_levels = []
        
        # 1. Fibonacci retracement check
        fib_result = self._check_fibonacci_pullback(current_price, fib_levels, trend)
        if fib_result:
            conditions.append(fib_result['reason'])
            entry_levels.append(fib_result['level'])
        
        # 2. Moving average pullback check
        ma_result = self._check_ma_pullback(df, current_price, trend)
        if ma_result:
            conditions.append(ma_result['reason'])
            entry_levels.append(ma_result['level'])
        
        # 3. Bollinger Band touch check
        bb_result = self._check_bollinger_pullback(df, current_price, trend)
        if bb_result:
            conditions.append(bb_result['reason'])
            entry_levels.append(bb_result['level'])
        
        # 4. RSI oversold/overbought check
        rsi_result = self._check_rsi_pullback(df, trend)
        if rsi_result:
            conditions.append(rsi_result['reason'])
        
        # Determine if valid pullback
        is_pullback = len(conditions) >= 2  # Need at least 2 confirmations
        
        # Calculate confidence based on number of confirmations
        confidence = min(len(conditions) * 25, 100)  # 25% per confirmation, max 100%
        
        # Determine entry zone
        entry_zone = self._calculate_entry_zone(df, trend, fib_levels, current_price)
        
        # Determine primary pullback level
        primary_level = entry_levels[0] if entry_levels else 'none'
        
        return PullbackSignal(
            is_pullback=is_pullback,
            pullback_level=primary_level,
            entry_zone=entry_zone,
            confidence=confidence,
            trend_direction=trend,
            reasons=conditions,
            fibonacci_levels=fib_levels
        )
    
    def _calculate_fibonacci_levels(self, df: pd.DataFrame, trend: str) -> dict:
        """Calculate Fibonacci retracement levels from recent swing."""
        recent_data = df.tail(self.lookback_period)
        
        swing_high = recent_data['High'].max()
        swing_low = recent_data['Low'].min()
        swing_range = swing_high - swing_low
        
        if trend == 'bullish':
            # Bullish: fib from low to high
            levels = {
                name: swing_high - (swing_range * ratio)
                for name, ratio in self.FIB_LEVELS.items()
            }
            levels['swing_high'] = swing_high
            levels['swing_low'] = swing_low
        else:
            # Bearish: fib from high to low
            levels = {
                name: swing_low + (swing_range * ratio)
                for name, ratio in self.FIB_LEVELS.items()
            }
            levels['swing_high'] = swing_high
            levels['swing_low'] = swing_low
        
        return levels
    
    def _check_fibonacci_pullback(
        self, 
        current_price: float, 
        fib_levels: dict, 
        trend: str
    ) -> Optional[dict]:
        """Check if price is at a Fibonacci retracement level."""
        tolerance = 0.005  # 0.5% tolerance
        
        key_levels = ['fib_382', 'fib_50', 'fib_618']
        
        for level_name in key_levels:
            level_price = fib_levels[level_name]
            
            if abs(current_price - level_price) / level_price < tolerance:
                return {
                    'reason': f"Price at {level_name.replace('_', ' ').upper()} retracement ({level_price:.2f})",
                    'level': level_name
                }
        
        # Check if price is between fib levels (in pullback zone)
        if trend == 'bullish':
            if fib_levels['fib_382'] >= current_price >= fib_levels['fib_618']:
                return {
                    'reason': f"Price in golden zone (38.2%-61.8% retracement)",
                    'level': 'fib_50'
                }
        else:
            if fib_levels['fib_382'] <= current_price <= fib_levels['fib_618']:
                return {
                    'reason': f"Price in golden zone (38.2%-61.8% retracement)",
                    'level': 'fib_50'
                }
        
        return None
    
    def _check_ma_pullback(
        self, 
        df: pd.DataFrame, 
        current_price: float, 
        trend: str
    ) -> Optional[dict]:
        """Check if price is at a key moving average."""
        tolerance = 0.01  # 1% tolerance
        
        # Check EMA 20
        if 'EMA_20' in df.columns or 'SMA_20' in df.columns:
            ma_20 = df.get('EMA_20', df.get('SMA_20')).iloc[-1]
            if pd.notna(ma_20) and abs(current_price - ma_20) / ma_20 < tolerance:
                if (trend == 'bullish' and current_price <= ma_20) or \
                   (trend == 'bearish' and current_price >= ma_20):
                    return {
                        'reason': f"Price touching 20-period MA ({ma_20:.2f})",
                        'level': 'sma_20'
                    }
        
        # Check SMA 50
        if 'SMA_50' in df.columns:
            sma_50 = df['SMA_50'].iloc[-1]
            if pd.notna(sma_50) and abs(current_price - sma_50) / sma_50 < tolerance:
                if (trend == 'bullish' and current_price <= sma_50) or \
                   (trend == 'bearish' and current_price >= sma_50):
                    return {
                        'reason': f"Price touching 50-period SMA ({sma_50:.2f})",
                        'level': 'sma_50'
                    }
        
        return None
    
    def _check_bollinger_pullback(
        self, 
        df: pd.DataFrame, 
        current_price: float, 
        trend: str
    ) -> Optional[dict]:
        """Check if price is at a Bollinger Band."""
        if 'BB_Lower' not in df.columns or 'BB_Upper' not in df.columns:
            return None
        
        bb_lower = df['BB_Lower'].iloc[-1]
        bb_upper = df['BB_Upper'].iloc[-1]
        
        tolerance = 0.005  # 0.5% tolerance
        
        if trend == 'bullish':
            # Look for pullback to lower band
            if abs(current_price - bb_lower) / bb_lower < tolerance:
                return {
                    'reason': f"Price at lower Bollinger Band ({bb_lower:.2f})",
                    'level': 'bb_lower'
                }
        else:
            # Look for pullback to upper band
            if abs(current_price - bb_upper) / bb_upper < tolerance:
                return {
                    'reason': f"Price at upper Bollinger Band ({bb_upper:.2f})",
                    'level': 'bb_upper'
                }
        
        return None
    
    def _check_rsi_pullback(self, df: pd.DataFrame, trend: str) -> Optional[dict]:
        """Check if RSI indicates a pullback entry opportunity."""
        if 'RSI' not in df.columns:
            return None
        
        rsi = df['RSI'].iloc[-1]
        
        if pd.isna(rsi):
            return None
        
        if trend == 'bullish' and rsi < self.RSI_OVERSOLD:
            return {'reason': f"RSI oversold at {rsi:.1f} (bullish pullback)"}
        elif trend == 'bearish' and rsi > self.RSI_OVERBOUGHT:
            return {'reason': f"RSI overbought at {rsi:.1f} (bearish pullback)"}
        
        return None
    
    def _calculate_entry_zone(
        self, 
        df: pd.DataFrame, 
        trend: str, 
        fib_levels: dict,
        current_price: float
    ) -> Tuple[float, float]:
        """Calculate the optimal entry price zone."""
        atr = df['ATR'].iloc[-1] if 'ATR' in df.columns else current_price * 0.01
        
        if trend == 'bullish':
            # Entry zone below current price (buying the dip)
            entry_low = min(fib_levels['fib_618'], current_price - atr)
            entry_high = max(fib_levels['fib_382'], current_price)
        else:
            # Entry zone above current price (selling the rally)
            entry_low = min(fib_levels['fib_382'], current_price)
            entry_high = max(fib_levels['fib_618'], current_price + atr)
        
        return (round(entry_low, 2), round(entry_high, 2))
    
    def get_entry_recommendation(self, signal: PullbackSignal) -> dict:
        """
        Generate an actionable entry recommendation.
        
        Args:
            signal: PullbackSignal from detect_pullback()
            
        Returns:
            dict with entry action and details
        """
        if not signal.is_pullback:
            return {
                'action': 'wait',
                'message': 'No pullback entry detected. Wait for price to retrace.',
                'confidence': 0
            }
        
        if signal.confidence >= 75:
            action = 'enter_now'
            message = f"Strong pullback entry at {signal.pullback_level}. Multiple confirmations."
        elif signal.confidence >= 50:
            action = 'prepare_entry'
            message = f"Moderate pullback signal. Set limit order in entry zone."
        else:
            action = 'monitor'
            message = f"Weak pullback signal. Monitor for additional confirmation."
        
        return {
            'action': action,
            'message': message,
            'confidence': signal.confidence,
            'entry_zone': signal.entry_zone,
            'direction': signal.trend_direction,
            'reasons': signal.reasons,
            'fib_levels': signal.fibonacci_levels
        }
