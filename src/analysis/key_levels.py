"""Key Levels Engine for calculating Entry/Stop Loss/Target levels."""

from dataclasses import dataclass, field
from typing import Optional, List, Dict
import pandas as pd
import numpy as np


@dataclass
class KeyLevels:
    """Calculated key trading levels with metadata."""
    
    # Entry Zone
    entry_low: float
    entry_high: float
    entry_type: str  # 'breakout', 'pullback', 'range'
    
    # Stop Loss
    stop_loss: float
    stop_loss_type: str  # 'atr_based', 'swing_low', 'support'
    risk_points: float
    risk_percent: float
    
    # Targets with probability and R-multiple
    targets: List[Dict]  # [{level, probability, type, r_multiple}]
    
    # Risk-Reward metrics
    risk_reward_ratio: float
    max_gain_percent: float
    
    # Pivot levels for reference
    pivot_point: float
    support_levels: List[float]  # S1, S2, S3
    resistance_levels: List[float]  # R1, R2, R3
    
    def to_dict(self) -> dict:
        return {
            'entry_low': round(self.entry_low, 2),
            'entry_high': round(self.entry_high, 2),
            'entry_type': self.entry_type,
            'stop_loss': round(self.stop_loss, 2),
            'stop_loss_type': self.stop_loss_type,
            'risk_points': round(self.risk_points, 2),
            'risk_percent': round(self.risk_percent, 2),
            'targets': [
                {
                    'level': round(t['level'], 2),
                    'probability': t['probability'],
                    'type': t['type'],
                    'r_multiple': round(t['r_multiple'], 1)
                }
                for t in self.targets
            ],
            'risk_reward_ratio': round(self.risk_reward_ratio, 2),
            'max_gain_percent': round(self.max_gain_percent, 2),
            'pivot_point': round(self.pivot_point, 2),
            'support_levels': [round(s, 2) for s in self.support_levels],
            'resistance_levels': [round(r, 2) for r in self.resistance_levels]
        }


class KeyLevelsEngine:
    """
    Engine for calculating key trading levels.
    
    Uses multiple technical analysis methods:
    - Pivot Points (Standard and Fibonacci)
    - ATR-based stop loss and targets
    - Support/Resistance levels
    - Fibonacci extensions
    """
    
    # ATR multipliers by timeframe
    ATR_MULTIPLIERS = {
        '1d': {'stop': 1.0, 'min_stop_pct': 0.3},
        '1w': {'stop': 2.0, 'min_stop_pct': 0.8},
        '1m': {'stop': 3.0, 'min_stop_pct': 1.5}
    }
    
    # Target R-multiples
    TARGET_R_MULTIPLES = [1.0, 1.618, 2.618]
    TARGET_PROBABILITIES = [70, 50, 30]
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with OHLCV DataFrame.
        
        Args:
            df: DataFrame with Open, High, Low, Close, Volume columns
        """
        self.df = df.copy()
        self._calculate_base_levels()
    
    def _calculate_base_levels(self) -> None:
        """Pre-calculate base technical levels."""
        self._calculate_atr()
        self._calculate_pivot_points()
        self._calculate_swing_points()
    
    def _calculate_atr(self, period: int = 14) -> None:
        """Calculate Average True Range."""
        high_low = self.df['High'] - self.df['Low']
        high_close = abs(self.df['High'] - self.df['Close'].shift())
        low_close = abs(self.df['Low'] - self.df['Close'].shift())
        
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        self.df['ATR'] = true_range.rolling(window=period).mean()
    
    def _calculate_pivot_points(self) -> None:
        """Calculate Standard Pivot Points."""
        # Use previous day's OHLC for pivot calculation
        prev = self.df.iloc[-2] if len(self.df) > 1 else self.df.iloc[-1]
        
        high = prev['High']
        low = prev['Low']
        close = prev['Close']
        
        # Standard Pivot Point
        self.pivot = (high + low + close) / 3
        
        # Support and Resistance levels
        self.r1 = 2 * self.pivot - low
        self.r2 = self.pivot + (high - low)
        self.r3 = high + 2 * (self.pivot - low)
        
        self.s1 = 2 * self.pivot - high
        self.s2 = self.pivot - (high - low)
        self.s3 = low - 2 * (high - self.pivot)
    
    def _calculate_swing_points(self, lookback: int = 20) -> None:
        """Identify recent swing highs and lows."""
        recent = self.df.tail(lookback)
        
        self.swing_high = recent['High'].max()
        self.swing_low = recent['Low'].min()
        
        # Get indices for swing high/low
        self.swing_high_idx = recent['High'].idxmax()
        self.swing_low_idx = recent['Low'].idxmin()
    
    def get_fibonacci_levels(self, direction: str) -> Dict[str, float]:
        """
        Calculate Fibonacci retracement and extension levels.
        
        Args:
            direction: 'bullish' or 'bearish'
            
        Returns:
            Dict with fib levels
        """
        range_size = self.swing_high - self.swing_low
        
        if direction == 'bullish':
            # For bullish - extensions above swing high
            return {
                'fib_0': self.swing_low,
                'fib_236': self.swing_low + range_size * 0.236,
                'fib_382': self.swing_low + range_size * 0.382,
                'fib_500': self.swing_low + range_size * 0.500,
                'fib_618': self.swing_low + range_size * 0.618,
                'fib_786': self.swing_low + range_size * 0.786,
                'fib_100': self.swing_high,
                'fib_1272': self.swing_high + range_size * 0.272,
                'fib_1618': self.swing_high + range_size * 0.618,
                'fib_2618': self.swing_high + range_size * 1.618
            }
        else:
            # For bearish - extensions below swing low
            return {
                'fib_0': self.swing_high,
                'fib_236': self.swing_high - range_size * 0.236,
                'fib_382': self.swing_high - range_size * 0.382,
                'fib_500': self.swing_high - range_size * 0.500,
                'fib_618': self.swing_high - range_size * 0.618,
                'fib_786': self.swing_high - range_size * 0.786,
                'fib_100': self.swing_low,
                'fib_1272': self.swing_low - range_size * 0.272,
                'fib_1618': self.swing_low - range_size * 0.618,
                'fib_2618': self.swing_low - range_size * 1.618
            }
    
    def calculate_entry_zone(
        self, 
        current_price: float, 
        direction: str,
        timeframe: str = '1d'
    ) -> tuple[float, float, str]:
        """
        Calculate optimal entry zone based on direction and market structure.
        
        Returns:
            (entry_low, entry_high, entry_type)
        """
        atr = self.df['ATR'].iloc[-1]
        
        if direction == 'bullish':
            # Bullish entry: near support or on pullback
            if current_price < self.pivot:
                # Price below pivot - pullback entry
                entry_low = max(self.s1, current_price - atr * 0.3)
                entry_high = current_price + atr * 0.2
                entry_type = 'pullback'
            elif current_price > self.r1:
                # Price breaking resistance - breakout entry
                entry_low = self.r1
                entry_high = current_price + atr * 0.2
                entry_type = 'breakout'
            else:
                # Range entry
                entry_low = current_price - atr * 0.2
                entry_high = current_price + atr * 0.2
                entry_type = 'range'
                
        elif direction == 'bearish':
            # Bearish entry: near resistance or on rally
            if current_price > self.pivot:
                # Price above pivot - rally to sell
                entry_low = current_price - atr * 0.2
                entry_high = min(self.r1, current_price + atr * 0.3)
                entry_type = 'pullback'
            elif current_price < self.s1:
                # Price breaking support - breakdown entry
                entry_low = current_price - atr * 0.2
                entry_high = self.s1
                entry_type = 'breakout'
            else:
                # Range entry
                entry_low = current_price - atr * 0.2
                entry_high = current_price + atr * 0.2
                entry_type = 'range'
        else:
            # Neutral - tight range around current
            entry_low = current_price - atr * 0.1
            entry_high = current_price + atr * 0.1
            entry_type = 'range'
        
        return entry_low, entry_high, entry_type
    
    def calculate_stop_loss(
        self,
        entry_price: float,
        direction: str,
        timeframe: str = '1d'
    ) -> tuple[float, str, float, float]:
        """
        Calculate dynamic stop loss based on ATR and structure.
        
        Returns:
            (stop_loss, stop_type, risk_points, risk_percent)
        """
        atr = self.df['ATR'].iloc[-1]
        multiplier = self.ATR_MULTIPLIERS[timeframe]['stop']
        min_stop_pct = self.ATR_MULTIPLIERS[timeframe]['min_stop_pct']
        
        atr_stop_distance = atr * multiplier
        min_stop_distance = entry_price * min_stop_pct / 100
        
        # Use the larger of ATR-based or minimum stop
        stop_distance = max(atr_stop_distance, min_stop_distance)
        
        if direction == 'bullish':
            # Stop below entry
            structural_stop = min(self.swing_low, self.s1)
            atr_stop = entry_price - stop_distance
            
            # Use the tighter of structural or ATR stop (but not too tight)
            if structural_stop > atr_stop:
                stop_loss = structural_stop - (atr * 0.1)  # Small buffer
                stop_type = 'swing_low'
            else:
                stop_loss = atr_stop
                stop_type = 'atr_based'
                
        elif direction == 'bearish':
            # Stop above entry
            structural_stop = max(self.swing_high, self.r1)
            atr_stop = entry_price + stop_distance
            
            if structural_stop < atr_stop:
                stop_loss = structural_stop + (atr * 0.1)
                stop_type = 'swing_high'
            else:
                stop_loss = atr_stop
                stop_type = 'atr_based'
        else:
            # Neutral - tight ATR stop
            stop_loss = entry_price - (atr * 0.5)
            stop_type = 'atr_based'
        
        risk_points = abs(entry_price - stop_loss)
        risk_percent = (risk_points / entry_price) * 100
        
        return stop_loss, stop_type, risk_points, risk_percent
    
    def calculate_targets(
        self,
        entry_price: float,
        stop_loss: float,
        direction: str,
        timeframe: str = '1d'
    ) -> List[Dict]:
        """
        Calculate profit targets based on R-multiples and pivot levels.
        
        Returns:
            List of target dicts with level, probability, type, r_multiple
        """
        risk = abs(entry_price - stop_loss)
        fib_levels = self.get_fibonacci_levels(direction)
        
        targets = []
        
        for i, (r_mult, prob) in enumerate(zip(self.TARGET_R_MULTIPLES, self.TARGET_PROBABILITIES)):
            if direction == 'bullish':
                r_target = entry_price + (risk * r_mult)
                
                # Check against pivot levels
                if i == 0:
                    pivot_target = self.r1
                elif i == 1:
                    pivot_target = self.r2
                else:
                    pivot_target = fib_levels['fib_1618']
                
                # Use the closer target (more achievable)
                if pivot_target < r_target and pivot_target > entry_price:
                    target_level = pivot_target
                    target_type = f'pivot_R{i+1}'
                else:
                    target_level = r_target
                    target_type = f'{r_mult}R'
                    
            elif direction == 'bearish':
                r_target = entry_price - (risk * r_mult)
                
                if i == 0:
                    pivot_target = self.s1
                elif i == 1:
                    pivot_target = self.s2
                else:
                    pivot_target = fib_levels['fib_1618']
                
                if pivot_target > r_target and pivot_target < entry_price:
                    target_level = pivot_target
                    target_type = f'pivot_S{i+1}'
                else:
                    target_level = r_target
                    target_type = f'{r_mult}R'
            else:
                # Neutral - minimal targets
                target_level = entry_price
                target_type = 'range'
            
            actual_r = abs(target_level - entry_price) / risk if risk > 0 else 0
            
            targets.append({
                'level': target_level,
                'probability': prob,
                'type': target_type,
                'r_multiple': actual_r
            })
        
        return targets
    
    def get_key_levels(
        self,
        current_price: float,
        direction: str,
        timeframe: str = '1d'
    ) -> KeyLevels:
        """
        Main method to calculate all key trading levels.
        
        Args:
            current_price: Current market price
            direction: 'bullish', 'bearish', or 'neutral'
            timeframe: '1d', '1w', or '1m'
            
        Returns:
            KeyLevels dataclass with all calculated levels
        """
        # Calculate entry zone
        entry_low, entry_high, entry_type = self.calculate_entry_zone(
            current_price, direction, timeframe
        )
        
        # Use midpoint of entry zone as reference for stop/targets
        entry_price = (entry_low + entry_high) / 2
        
        # Calculate stop loss
        stop_loss, stop_type, risk_points, risk_percent = self.calculate_stop_loss(
            entry_price, direction, timeframe
        )
        
        # Calculate targets
        targets = self.calculate_targets(entry_price, stop_loss, direction, timeframe)
        
        # Calculate risk-reward ratio (using T2 as primary target)
        if len(targets) >= 2 and risk_points > 0:
            potential_gain = abs(targets[1]['level'] - entry_price)
            risk_reward = potential_gain / risk_points
        else:
            risk_reward = 0
        
        # Max gain percent (to T3)
        if len(targets) >= 3:
            max_gain = abs(targets[2]['level'] - entry_price) / entry_price * 100
        else:
            max_gain = 0
        
        return KeyLevels(
            entry_low=float(entry_low),
            entry_high=float(entry_high),
            entry_type=str(entry_type),
            stop_loss=float(stop_loss),
            stop_loss_type=str(stop_type),
            risk_points=float(risk_points),
            risk_percent=float(risk_percent),
            targets=[
                {
                    'level': float(t['level']),
                    'probability': int(t['probability']),
                    'type': str(t['type']),
                    'r_multiple': float(t['r_multiple'])
                }
                for t in targets
            ],
            risk_reward_ratio=float(risk_reward),
            max_gain_percent=float(max_gain),
            pivot_point=float(self.pivot),
            support_levels=[float(self.s1), float(self.s2), float(self.s3)],
            resistance_levels=[float(self.r1), float(self.r2), float(self.r3)]
        )
