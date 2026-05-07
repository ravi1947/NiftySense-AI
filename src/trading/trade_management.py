"""Trade Management: Trailing Stops and Exit Strategy.

Expert trading wisdom:
- Never let a winning trade become a losing trade
- Move stop to breakeven after 1:1 profit
- Trail stop by 50% of move after 2:1 profit

This module provides trailing stop calculations for active swing trades.
"""

from dataclasses import dataclass
from typing import Optional, Literal


@dataclass
class TrailingStopRecommendation:
    """Recommendation for trailing stop adjustment."""
    
    # Trade context
    entry_price: float
    current_price: float
    initial_stop: float
    current_stop: float
    
    # Calculated values
    profit_points: float
    profit_percent: float
    risk_reward_ratio: float
    
    # Recommendation
    action: str  # 'hold', 'move_to_breakeven', 'trail', 'exit'
    new_stop: float
    stop_move_points: float
    
    # Reasoning
    reasoning: str
    urgency: str  # 'none', 'low', 'medium', 'high'
    
    def to_dict(self) -> dict:
        return {
            'entry_price': round(self.entry_price, 2),
            'current_price': round(self.current_price, 2),
            'initial_stop': round(self.initial_stop, 2),
            'current_stop': round(self.current_stop, 2),
            'profit_points': round(self.profit_points, 2),
            'profit_percent': round(self.profit_percent, 2),
            'risk_reward_ratio': round(self.risk_reward_ratio, 2),
            'action': self.action,
            'new_stop': round(self.new_stop, 2),
            'stop_move_points': round(self.stop_move_points, 2),
            'reasoning': self.reasoning,
            'urgency': self.urgency
        }


@dataclass
class ExitStrategy:
    """Exit strategy with partial booking and time stops."""
    
    # Targets
    t1_price: float
    t2_price: float
    t3_price: Optional[float]
    
    # Partial booking recommendations
    t1_action: str  # "Book 50%, trail rest"
    t2_action: str  # "Book 30%, trail 20%"
    t3_action: Optional[str]
    
    # Time-based rules
    time_stop_days: int  # Exit if no movement in N days
    stall_exit_days: int  # Exit if consolidating for N days
    
    # Current status
    days_in_trade: int
    
    def to_dict(self) -> dict:
        return {
            't1_price': round(self.t1_price, 2),
            't2_price': round(self.t2_price, 2),
            't3_price': round(self.t3_price, 2) if self.t3_price else None,
            't1_action': self.t1_action,
            't2_action': self.t2_action,
            't3_action': self.t3_action,
            'time_stop_days': self.time_stop_days,
            'stall_exit_days': self.stall_exit_days,
            'days_in_trade': self.days_in_trade
        }


class TradeManager:
    """
    Manages active trades with trailing stops and exit strategies.
    
    Rules from expert swing traders:
    1. Move to breakeven after 1:1 profit (initial risk covered)
    2. Trail by 50% of move after 2:1 profit
    3. Never let a winner become a loser
    4. Time stop: Exit if no movement in 5 days
    5. Book partial profits at targets
    """
    
    # Trailing stop thresholds
    BREAKEVEN_THRESHOLD = 1.0  # Move to BE at 1:1 R:R
    TRAIL_THRESHOLD = 2.0  # Start trailing at 2:1 R:R
    TRAIL_PERCENTAGE = 0.50  # Trail by 50% of move
    
    # Time-based rules
    DEFAULT_TIME_STOP_DAYS = 5
    DEFAULT_STALL_DAYS = 3
    
    # Partial profit booking
    T1_BOOK_PERCENT = 50
    T2_BOOK_PERCENT = 30
    T3_BOOK_PERCENT = 20
    
    def calculate_trailing_stop(
        self,
        entry_price: float,
        current_price: float,
        initial_stop: float,
        current_stop: float,
        direction: Literal['bullish', 'bearish'] = 'bullish'
    ) -> TrailingStopRecommendation:
        """
        Calculate trailing stop recommendation.
        
        Args:
            entry_price: Original entry price
            current_price: Current market price
            initial_stop: Original stop loss
            current_stop: Current stop loss (may have been moved)
            direction: Trade direction
            
        Returns:
            TrailingStopRecommendation with action and reasoning
        """
        # Calculate profit and risk
        if direction == 'bullish':
            profit_points = current_price - entry_price
            initial_risk = entry_price - initial_stop
        else:
            profit_points = entry_price - current_price
            initial_risk = initial_stop - entry_price
        
        profit_percent = (profit_points / entry_price) * 100 if entry_price > 0 else 0
        
        # Calculate current R:R ratio
        rr_ratio = profit_points / initial_risk if initial_risk > 0 else 0
        
        # Determine action based on profit level
        new_stop = current_stop
        action = 'hold'
        reasoning = ""
        urgency = 'none'
        
        if profit_points < 0:
            # Trade is in loss
            action = 'hold'
            reasoning = f"Trade in loss ({profit_points:.0f} pts). Hold stop at {current_stop:.0f}."
            urgency = 'low'
            
        elif rr_ratio >= self.TRAIL_THRESHOLD:
            # >= 2:1 R:R - Trail the stop
            # Trail by 50% of the profit
            trail_amount = profit_points * self.TRAIL_PERCENTAGE
            
            if direction == 'bullish':
                # For long trades, stop moves up
                proposed_stop = entry_price + trail_amount
                if proposed_stop > current_stop:
                    new_stop = proposed_stop
                    action = 'trail'
                    reasoning = f"At {rr_ratio:.1f}R profit. Trail stop to {new_stop:.0f} (locking ₹{trail_amount:.0f} profit)."
                    urgency = 'medium'
                else:
                    reasoning = f"At {rr_ratio:.1f}R. Current stop ({current_stop:.0f}) already optimal."
            else:
                # For short trades, stop moves down
                proposed_stop = entry_price - trail_amount
                if proposed_stop < current_stop:
                    new_stop = proposed_stop
                    action = 'trail'
                    reasoning = f"At {rr_ratio:.1f}R profit. Trail stop to {new_stop:.0f} (locking ₹{trail_amount:.0f} profit)."
                    urgency = 'medium'
                else:
                    reasoning = f"At {rr_ratio:.1f}R. Current stop ({current_stop:.0f}) already optimal."
                    
        elif rr_ratio >= self.BREAKEVEN_THRESHOLD:
            # >= 1:1 R:R - Move to breakeven
            if direction == 'bullish':
                if current_stop < entry_price:
                    # Stop still below entry - move to breakeven
                    new_stop = entry_price
                    action = 'move_to_breakeven'
                    reasoning = f"At {rr_ratio:.1f}R profit! Move stop to breakeven ({entry_price:.0f}). Protect capital."
                    urgency = 'high'
                else:
                    reasoning = f"At {rr_ratio:.1f}R. Stop already at/above breakeven."
            else:
                if current_stop > entry_price:
                    new_stop = entry_price
                    action = 'move_to_breakeven'
                    reasoning = f"At {rr_ratio:.1f}R profit! Move stop to breakeven ({entry_price:.0f}). Protect capital."
                    urgency = 'high'
                else:
                    reasoning = f"At {rr_ratio:.1f}R. Stop already at/below breakeven."
                    
        elif rr_ratio >= 0.5:
            # Half way to 1:1 - keep watching
            action = 'hold'
            reasoning = f"At {rr_ratio:.1f}R. Hold position. Breakeven move at 1:0R."
            urgency = 'low'
            
        else:
            # Small profit - hold
            action = 'hold'
            reasoning = f"Small profit ({profit_points:.0f} pts). Hold original stop."
            urgency = 'none'
        
        # Calculate stop move distance
        stop_move_points = abs(new_stop - current_stop) if action in ('trail', 'move_to_breakeven') else 0
        
        return TrailingStopRecommendation(
            entry_price=entry_price,
            current_price=current_price,
            initial_stop=initial_stop,
            current_stop=current_stop,
            profit_points=profit_points,
            profit_percent=profit_percent,
            risk_reward_ratio=rr_ratio,
            action=action,
            new_stop=new_stop,
            stop_move_points=stop_move_points,
            reasoning=reasoning,
            urgency=urgency
        )
    
    def create_exit_strategy(
        self,
        entry_price: float,
        stop_loss: float,
        targets: list,
        days_in_trade: int = 0,
        direction: Literal['bullish', 'bearish'] = 'bullish'
    ) -> ExitStrategy:
        """
        Create exit strategy with partial booking recommendations.
        
        Args:
            entry_price: Entry price
            stop_loss: Stop loss price
            targets: List of target prices [T1, T2, T3, ...]
            days_in_trade: How many days trade has been open
            direction: Trade direction
            
        Returns:
            ExitStrategy with partial booking and time stops
        """
        # Ensure we have at least 2 targets
        if len(targets) < 2:
            # Calculate basic targets from risk
            risk = abs(entry_price - stop_loss)
            if direction == 'bullish':
                targets = [
                    entry_price + risk,  # T1 = 1:1
                    entry_price + (risk * 2),  # T2 = 2:1
                    entry_price + (risk * 3)  # T3 = 3:1
                ]
            else:
                targets = [
                    entry_price - risk,
                    entry_price - (risk * 2),
                    entry_price - (risk * 3)
                ]
        
        t1 = targets[0] if len(targets) > 0 else entry_price
        t2 = targets[1] if len(targets) > 1 else entry_price
        t3 = targets[2] if len(targets) > 2 else None
        
        return ExitStrategy(
            t1_price=t1,
            t2_price=t2,
            t3_price=t3,
            t1_action=f"Book {self.T1_BOOK_PERCENT}% at T1, move stop to breakeven",
            t2_action=f"Book {self.T2_BOOK_PERCENT}% at T2, trail remaining {100 - self.T1_BOOK_PERCENT - self.T2_BOOK_PERCENT}%",
            t3_action=f"Exit remaining {self.T3_BOOK_PERCENT}% at T3" if t3 else None,
            time_stop_days=self.DEFAULT_TIME_STOP_DAYS,
            stall_exit_days=self.DEFAULT_STALL_DAYS,
            days_in_trade=days_in_trade
        )
    
    def should_exit_on_time(self, days_in_trade: int, profit_points: float) -> dict:
        """
        Check if trade should be exited based on time.
        
        Args:
            days_in_trade: Days since entry
            profit_points: Current profit in points
            
        Returns:
            Dict with exit recommendation
        """
        if days_in_trade >= self.DEFAULT_TIME_STOP_DAYS and profit_points <= 0:
            return {
                'should_exit': True,
                'reason': f"Time stop: {days_in_trade} days with no profit. Capital better deployed elsewhere.",
                'urgency': 'high'
            }
        elif days_in_trade >= self.DEFAULT_STALL_DAYS and abs(profit_points) < 50:
            return {
                'should_exit': False,
                'reason': f"Consolidating for {days_in_trade} days. Monitor for breakout or exit soon.",
                'urgency': 'medium'
            }
        else:
            return {
                'should_exit': False,
                'reason': 'Trade within normal time parameters.',
                'urgency': 'none'
            }
