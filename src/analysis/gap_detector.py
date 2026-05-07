"""Gap Trading Pattern Detection.

NIFTY frequently gaps up/down based on global cues. 
This module detects and classifies gap patterns for trading signals.

Gap Types:
- Gap up + holds above previous close → Bullish continuation
- Gap up + fills the gap → Bearish reversal
- Gap down + recovers above VWAP → Bullish reversal
- Gap down + extends lower → Bearish continuation
"""

from dataclasses import dataclass
from typing import Optional, Tuple
from enum import Enum
import pandas as pd


class GapType(Enum):
    """Types of gap patterns."""
    GAP_UP = "gap_up"
    GAP_DOWN = "gap_down"
    NO_GAP = "no_gap"


class GapStatus(Enum):
    """Status of gap after open."""
    HOLDING = "holding"  # Gap maintained
    FILLING = "filling"  # Gap being filled
    FILLED = "filled"    # Gap completely filled
    EXTENDING = "extending"  # Moving further in gap direction


@dataclass
class GapSignal:
    """Represents a gap trading signal."""
    gap_type: str  # 'gap_up', 'gap_down', 'no_gap'
    gap_size_pct: float  # Size of gap as percentage
    gap_status: str  # 'holding', 'filling', 'filled', 'extending'
    signal: str  # 'bullish', 'bearish', 'neutral'
    confidence: float  # 0-100
    previous_close: float
    open_price: float
    current_price: float
    gap_fill_level: float  # Price level where gap fills
    reasoning: str


class GapDetector:
    """Detects and analyzes gap patterns for trading signals."""
    
    # Minimum gap size to consider significant (percentage)
    MIN_GAP_THRESHOLD = 0.3  # 0.3%
    
    # Large gap threshold for high-significance moves
    LARGE_GAP_THRESHOLD = 0.8  # 0.8%
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with OHLCV DataFrame.
        
        Args:
            df: DataFrame with Open, High, Low, Close columns
        """
        self.df = df.copy()
    
    def detect_gap(self, current_price: Optional[float] = None) -> GapSignal:
        """
        Detect gap pattern from today's open vs yesterday's close.
        
        Args:
            current_price: Current price (uses last close if not provided)
            
        Returns:
            GapSignal with gap classification and trading signal
        """
        if len(self.df) < 2:
            return self._no_gap_signal()
        
        # Get relevant prices
        prev_close = self.df['Close'].iloc[-2]
        today_open = self.df['Open'].iloc[-1]
        today_high = self.df['High'].iloc[-1]
        today_low = self.df['Low'].iloc[-1]
        today_close = self.df['Close'].iloc[-1]
        
        current = current_price if current_price else today_close
        
        # Calculate gap
        gap_size = today_open - prev_close
        gap_pct = (gap_size / prev_close) * 100
        
        # Determine gap type
        if gap_pct >= self.MIN_GAP_THRESHOLD:
            gap_type = GapType.GAP_UP
        elif gap_pct <= -self.MIN_GAP_THRESHOLD:
            gap_type = GapType.GAP_DOWN
        else:
            return self._no_gap_signal(prev_close, today_open, current)
        
        # Determine gap status
        gap_status = self._determine_gap_status(
            gap_type, prev_close, today_open, current, today_high, today_low
        )
        
        # Generate trading signal
        signal, confidence, reasoning = self._generate_signal(
            gap_type, gap_status, gap_pct, prev_close, today_open, current
        )
        
        # Calculate gap fill level
        gap_fill_level = prev_close  # Gap fills when price returns to prev close
        
        return GapSignal(
            gap_type=gap_type.value,
            gap_size_pct=round(gap_pct, 2),
            gap_status=gap_status.value,
            signal=signal,
            confidence=confidence,
            previous_close=prev_close,
            open_price=today_open,
            current_price=current,
            gap_fill_level=gap_fill_level,
            reasoning=reasoning
        )
    
    def _no_gap_signal(
        self, 
        prev_close: float = 0, 
        open_price: float = 0,
        current: float = 0
    ) -> GapSignal:
        """Return signal for no significant gap."""
        return GapSignal(
            gap_type='no_gap',
            gap_size_pct=0,
            gap_status='none',
            signal='neutral',
            confidence=0,
            previous_close=prev_close,
            open_price=open_price,
            current_price=current,
            gap_fill_level=prev_close,
            reasoning="No significant gap detected from previous close."
        )
    
    def _determine_gap_status(
        self,
        gap_type: GapType,
        prev_close: float,
        open_price: float,
        current: float,
        high: float,
        low: float
    ) -> GapStatus:
        """Determine current status of the gap."""
        
        if gap_type == GapType.GAP_UP:
            # Gap up scenarios
            if current < prev_close:
                return GapStatus.FILLED
            elif current < open_price and current >= prev_close:
                return GapStatus.FILLING
            elif current > open_price:
                return GapStatus.EXTENDING
            else:
                return GapStatus.HOLDING
                
        elif gap_type == GapType.GAP_DOWN:
            # Gap down scenarios
            if current > prev_close:
                return GapStatus.FILLED
            elif current > open_price and current <= prev_close:
                return GapStatus.FILLING
            elif current < open_price:
                return GapStatus.EXTENDING
            else:
                return GapStatus.HOLDING
        
        return GapStatus.HOLDING
    
    def _generate_signal(
        self,
        gap_type: GapType,
        gap_status: GapStatus,
        gap_pct: float,
        prev_close: float,
        open_price: float,
        current: float
    ) -> Tuple[str, float, str]:
        """
        Generate trading signal based on gap pattern.
        
        Returns:
            Tuple of (signal, confidence, reasoning)
        """
        is_large_gap = abs(gap_pct) >= self.LARGE_GAP_THRESHOLD
        
        if gap_type == GapType.GAP_UP:
            if gap_status == GapStatus.EXTENDING:
                return ('bullish', 80 if is_large_gap else 65,
                        f"Gap up {gap_pct:.1f}% and extending. Strong bullish momentum.")
            elif gap_status == GapStatus.HOLDING:
                return ('bullish', 70 if is_large_gap else 55,
                        f"Gap up {gap_pct:.1f}% holding. Buyers defending the gap.")
            elif gap_status == GapStatus.FILLING:
                return ('neutral', 50,
                        f"Gap up {gap_pct:.1f}% filling. Wait for direction clarity.")
            else:  # FILLED
                return ('bearish', 75,
                        f"Gap up {gap_pct:.1f}% completely filled. Bearish reversal likely.")
                
        elif gap_type == GapType.GAP_DOWN:
            if gap_status == GapStatus.EXTENDING:
                return ('bearish', 80 if is_large_gap else 65,
                        f"Gap down {abs(gap_pct):.1f}% and extending. Strong bearish momentum.")
            elif gap_status == GapStatus.HOLDING:
                return ('bearish', 70 if is_large_gap else 55,
                        f"Gap down {abs(gap_pct):.1f}% holding. Sellers in control.")
            elif gap_status == GapStatus.FILLING:
                return ('neutral', 50,
                        f"Gap down {abs(gap_pct):.1f}% recovering. Watch for breakout.")
            else:  # FILLED
                return ('bullish', 75,
                        f"Gap down {abs(gap_pct):.1f}% filled. Bullish reversal underway.")
        
        return ('neutral', 40, "No clear gap pattern detected.")
    
    def get_gap_summary(self) -> dict:
        """Get summary for dashboard display."""
        signal = self.detect_gap()
        
        return {
            'gap_type': signal.gap_type,
            'gap_size_pct': signal.gap_size_pct,
            'gap_status': signal.gap_status,
            'signal': signal.signal,
            'confidence': signal.confidence,
            'gap_fill_level': signal.gap_fill_level,
            'reasoning': signal.reasoning
        }
