"""Position Sizing Calculator for Risk Management.

Calculates optimal position size based on:
- Account capital
- Risk per trade (1-2%)
- Stop loss distance
- Maximum portfolio risk

Expert trading principle: Risk management > Entry quality.
A mediocre entry with good risk management beats a perfect entry with bad sizing.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class PositionSize:
    """Calculated position size with risk metrics."""
    
    # Account parameters
    account_capital: float
    risk_percent: float
    
    # Trade parameters
    entry_price: float
    stop_loss: float
    stop_distance: float
    stop_distance_percent: float
    
    # Calculated sizes
    recommended_shares: int
    recommended_lots: int  # NIFTY lot size = 50
    lot_size: int
    
    # Risk amounts
    max_loss_amount: float
    actual_risk_amount: float
    actual_risk_percent: float
    
    # Position value
    position_value: float
    position_percent_of_capital: float
    
    # Validation
    is_valid: bool
    warnings: list
    
    def to_dict(self) -> dict:
        return {
            'account_capital': round(self.account_capital, 0),
            'risk_percent': round(self.risk_percent, 2),
            'entry_price': round(self.entry_price, 2),
            'stop_loss': round(self.stop_loss, 2),
            'stop_distance': round(self.stop_distance, 2),
            'stop_distance_percent': round(self.stop_distance_percent, 2),
            'recommended_shares': self.recommended_shares,
            'recommended_lots': self.recommended_lots,
            'lot_size': self.lot_size,
            'max_loss_amount': round(self.max_loss_amount, 0),
            'actual_risk_amount': round(self.actual_risk_amount, 0),
            'actual_risk_percent': round(self.actual_risk_percent, 2),
            'position_value': round(self.position_value, 0),
            'position_percent_of_capital': round(self.position_percent_of_capital, 2),
            'is_valid': self.is_valid,
            'warnings': self.warnings
        }


class PositionSizer:
    """
    Risk-based position sizing calculator.
    
    Expert trading principles:
    - Never risk more than 1-2% of capital per trade
    - Never risk more than 6% of capital across all open positions
    - Position size = (Capital × Risk%) / Stop Distance
    
    Example:
    - Account = ₹10,00,000
    - Max risk per trade = 1.5% = ₹15,000
    - Stop distance = 100 points
    - Max shares = 15,000 / 100 = 150 shares = 3 lots
    """
    
    # Constants
    NIFTY_LOT_SIZE = 50
    DEFAULT_RISK_PERCENT = 1.5  # Conservative default
    MAX_RISK_PERCENT = 3.0  # Never exceed this
    MIN_RISK_PERCENT = 0.5  # Minimum meaningful risk
    MAX_PORTFOLIO_RISK = 6.0  # Total across all positions
    
    def __init__(
        self,
        account_capital: float,
        risk_percent: Optional[float] = None,
        lot_size: int = None
    ):
        """
        Initialize position sizer.
        
        Args:
            account_capital: Total trading capital in ₹
            risk_percent: Risk per trade (default 1.5%)
            lot_size: Lot size for futures (default 50 for NIFTY)
        """
        self.account_capital = account_capital
        self.risk_percent = risk_percent or self.DEFAULT_RISK_PERCENT
        self.lot_size = lot_size or self.NIFTY_LOT_SIZE
        
        # Validate risk percent
        if self.risk_percent > self.MAX_RISK_PERCENT:
            self.risk_percent = self.MAX_RISK_PERCENT
        elif self.risk_percent < self.MIN_RISK_PERCENT:
            self.risk_percent = self.MIN_RISK_PERCENT
    
    def calculate_position_size(
        self,
        entry_price: float,
        stop_loss: float,
        direction: str = 'bullish'
    ) -> PositionSize:
        """
        Calculate optimal position size based on risk parameters.
        
        Args:
            entry_price: Planned entry price
            stop_loss: Stop loss price
            direction: 'bullish' or 'bearish'
            
        Returns:
            PositionSize with all calculations and validations
        """
        warnings = []
        
        # Calculate stop distance
        if direction == 'bullish':
            stop_distance = entry_price - stop_loss
        else:
            stop_distance = stop_loss - entry_price
        
        # Validate stop distance
        if stop_distance <= 0:
            return self._invalid_position(
                entry_price, stop_loss, 
                f"Invalid stop loss: must be {'below' if direction == 'bullish' else 'above'} entry"
            )
        
        stop_distance_percent = (stop_distance / entry_price) * 100
        
        # Check for unusually tight or wide stop
        if stop_distance_percent < 0.3:
            warnings.append("⚠️ Very tight stop - high chance of being stopped out")
        elif stop_distance_percent > 3.0:
            warnings.append("⚠️ Wide stop - consider reducing position size further")
        
        # Calculate max loss amount based on risk percentage
        max_loss_amount = self.account_capital * (self.risk_percent / 100)
        
        # Calculate number of shares
        # Formula: Shares = Max Loss / Stop Distance
        recommended_shares = int(max_loss_amount / stop_distance)
        
        # Round down to nearest lot
        recommended_lots = recommended_shares // self.lot_size
        
        # Recalculate shares based on lots (must be multiples of lot size)
        recommended_shares = recommended_lots * self.lot_size
        
        # Validate minimum position
        if recommended_lots < 1:
            # Can't even buy 1 lot - either stop is too wide or capital too small
            warnings.append("⚠️ Cannot afford 1 lot with current risk parameters")
            warnings.append(f"Consider: Increase capital, widen risk %, or tighter stop")
            recommended_lots = 0
            recommended_shares = 0
        
        # Calculate actual risk values
        actual_risk_amount = recommended_shares * stop_distance
        actual_risk_percent = (actual_risk_amount / self.account_capital) * 100 if self.account_capital > 0 else 0
        
        # Calculate position value
        position_value = recommended_shares * entry_price
        position_percent = (position_value / self.account_capital) * 100 if self.account_capital > 0 else 0
        
        # Warnings for high position concentration
        if position_percent > 30:
            warnings.append(f"⚠️ High position concentration ({position_percent:.0f}% of capital)")
        
        is_valid = recommended_lots > 0 and len([w for w in warnings if w.startswith("⚠️")]) == 0
        
        return PositionSize(
            account_capital=self.account_capital,
            risk_percent=self.risk_percent,
            entry_price=entry_price,
            stop_loss=stop_loss,
            stop_distance=stop_distance,
            stop_distance_percent=stop_distance_percent,
            recommended_shares=recommended_shares,
            recommended_lots=recommended_lots,
            lot_size=self.lot_size,
            max_loss_amount=max_loss_amount,
            actual_risk_amount=actual_risk_amount,
            actual_risk_percent=actual_risk_percent,
            position_value=position_value,
            position_percent_of_capital=position_percent,
            is_valid=is_valid,
            warnings=warnings
        )
    
    def _invalid_position(
        self, 
        entry: float, 
        stop: float, 
        error: str
    ) -> PositionSize:
        """Return an invalid position with error message."""
        return PositionSize(
            account_capital=self.account_capital,
            risk_percent=self.risk_percent,
            entry_price=entry,
            stop_loss=stop,
            stop_distance=0,
            stop_distance_percent=0,
            recommended_shares=0,
            recommended_lots=0,
            lot_size=self.lot_size,
            max_loss_amount=0,
            actual_risk_amount=0,
            actual_risk_percent=0,
            position_value=0,
            position_percent_of_capital=0,
            is_valid=False,
            warnings=[f"❌ {error}"]
        )
    
    def calculate_with_confluence(
        self,
        entry_price: float,
        stop_loss: float,
        confluence_multiplier: float,
        direction: str = 'bullish'
    ) -> PositionSize:
        """
        Calculate position size adjusted by confluence score.
        
        Args:
            entry_price: Planned entry price
            stop_loss: Stop loss price
            confluence_multiplier: From ConfluenceAnalysis (0.0 to 1.0)
            direction: 'bullish' or 'bearish'
            
        Returns:
            PositionSize adjusted by confluence
        """
        base_position = self.calculate_position_size(entry_price, stop_loss, direction)
        
        if not base_position.is_valid or confluence_multiplier >= 1.0:
            return base_position
        
        # Adjust lots based on confluence
        adjusted_lots = int(base_position.recommended_lots * confluence_multiplier)
        adjusted_shares = adjusted_lots * self.lot_size
        
        # Recalculate values
        actual_risk = adjusted_shares * base_position.stop_distance
        actual_risk_pct = (actual_risk / self.account_capital) * 100
        position_value = adjusted_shares * entry_price
        position_pct = (position_value / self.account_capital) * 100
        
        warnings = base_position.warnings.copy()
        if confluence_multiplier < 1.0:
            warnings.append(f"📉 Position reduced by confluence ({confluence_multiplier:.0%})")
        
        return PositionSize(
            account_capital=self.account_capital,
            risk_percent=self.risk_percent,
            entry_price=entry_price,
            stop_loss=stop_loss,
            stop_distance=base_position.stop_distance,
            stop_distance_percent=base_position.stop_distance_percent,
            recommended_shares=adjusted_shares,
            recommended_lots=adjusted_lots,
            lot_size=self.lot_size,
            max_loss_amount=base_position.max_loss_amount,
            actual_risk_amount=actual_risk,
            actual_risk_percent=actual_risk_pct,
            position_value=position_value,
            position_percent_of_capital=position_pct,
            is_valid=adjusted_lots > 0,
            warnings=warnings
        )
    
    @staticmethod
    def quick_calculate(
        capital: float,
        entry: float,
        stop: float,
        risk_pct: float = 1.5
    ) -> dict:
        """
        Quick position size calculation.
        
        Returns simplified dict for quick reference.
        """
        sizer = PositionSizer(capital, risk_pct)
        result = sizer.calculate_position_size(entry, stop)
        
        return {
            'lots': result.recommended_lots,
            'shares': result.recommended_shares,
            'max_loss': f"₹{result.max_loss_amount:,.0f}",
            'stop_distance': f"{result.stop_distance:.0f} pts ({result.stop_distance_percent:.1f}%)",
            'valid': result.is_valid
        }
