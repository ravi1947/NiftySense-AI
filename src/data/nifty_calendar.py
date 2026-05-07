"""NIFTY 50 Specific Calendar and Market Events.

India-specific trading insights:
- Monthly Expiry (last Thursday) - increased volatility
- RBI Policy Days - 200-400 point swings
- Budget/Election Periods - special event mode
- India VIX awareness for position sizing
"""

from dataclasses import dataclass
from datetime import datetime, date, timedelta
from typing import Optional, List, Tuple
import calendar


@dataclass
class MarketWarning:
    """Warning about market event."""
    event_type: str  # 'expiry', 'rbi_policy', 'budget', 'election', 'holiday'
    severity: str  # 'info', 'warning', 'critical'
    title: str
    description: str
    date: date
    days_until: int
    action: str  # Recommended action
    
    def to_dict(self) -> dict:
        return {
            'event_type': self.event_type,
            'severity': self.severity,
            'title': self.title,
            'description': self.description,
            'date': self.date.isoformat(),
            'days_until': self.days_until,
            'action': self.action
        }


@dataclass
class VIXAnalysis:
    """India VIX analysis for position sizing."""
    vix_value: float
    vix_level: str  # 'low', 'normal', 'elevated', 'high'
    market_mood: str  # 'complacent', 'cautious', 'nervous', 'fearful'
    position_multiplier: float  # 0.5 to 1.0
    description: str
    
    def to_dict(self) -> dict:
        return {
            'vix_value': round(self.vix_value, 2),
            'vix_level': self.vix_level,
            'market_mood': self.market_mood,
            'position_multiplier': round(self.position_multiplier, 2),
            'description': self.description
        }


class NiftyCalendar:
    """
    NIFTY 50 specific calendar for trading events.
    
    Key events that affect swing trading:
    1. Monthly Expiry - Last Thursday of month (high volatility)
    2. RBI Policy - Monetary policy announcements
    3. Budget - Annual Union Budget
    4. Elections - State/General elections
    """
    
    # RBI Monetary Policy Dates (2025-2026)
    # Source: RBI Calendar - these are approximate, update as needed
    RBI_POLICY_DATES = [
        # 2025
        date(2025, 2, 5),   # Feb 2025
        date(2025, 4, 9),   # Apr 2025
        date(2025, 6, 6),   # Jun 2025
        date(2025, 8, 8),   # Aug 2025
        date(2025, 10, 8),  # Oct 2025
        date(2025, 12, 5),  # Dec 2025
        # 2026
        date(2026, 2, 4),   # Feb 2026
        date(2026, 4, 8),   # Apr 2026
        date(2026, 6, 3),   # Jun 2026
        date(2026, 8, 5),   # Aug 2026
        date(2026, 10, 7),  # Oct 2026
        date(2026, 12, 4),  # Dec 2026
    ]
    
    # Budget dates (typically Feb 1)
    BUDGET_DATES = [
        date(2025, 2, 1),
        date(2026, 2, 1),
        date(2027, 2, 1),
    ]
    
    # Special events (elections, etc.) - update as known
    SPECIAL_EVENTS = {
        # Example: date(2024, 5, 1): "General Elections 2024"
    }
    
    @classmethod
    def get_monthly_expiry(cls, check_date: Optional[date] = None) -> Tuple[date, int]:
        """
        Get the monthly F&O expiry date (last Thursday of month).
        
        Args:
            check_date: Date to check (defaults to today)
            
        Returns:
            Tuple of (expiry_date, days_until_expiry)
        """
        if check_date is None:
            check_date = date.today()
        
        year = check_date.year
        month = check_date.month
        
        # Find last Thursday of the month
        last_day = calendar.monthrange(year, month)[1]
        last_date = date(year, month, last_day)
        
        # weekday(): Monday=0, Thursday=3
        days_from_thursday = (last_date.weekday() - 3) % 7
        expiry_date = last_date - timedelta(days=days_from_thursday)
        
        # If expiry has passed, get next month's expiry
        if check_date > expiry_date:
            if month == 12:
                year += 1
                month = 1
            else:
                month += 1
            
            last_day = calendar.monthrange(year, month)[1]
            last_date = date(year, month, last_day)
            days_from_thursday = (last_date.weekday() - 3) % 7
            expiry_date = last_date - timedelta(days=days_from_thursday)
        
        days_until = (expiry_date - check_date).days
        return expiry_date, days_until
    
    @classmethod
    def is_expiry_week(cls, check_date: Optional[date] = None) -> bool:
        """Check if current week is expiry week."""
        if check_date is None:
            check_date = date.today()
        
        expiry_date, days_until = cls.get_monthly_expiry(check_date)
        return 0 <= days_until <= 4  # Within 4 days of expiry
    
    @classmethod
    def is_expiry_day(cls, check_date: Optional[date] = None) -> bool:
        """Check if today is expiry day."""
        if check_date is None:
            check_date = date.today()
        
        expiry_date, days_until = cls.get_monthly_expiry(check_date)
        return days_until == 0
    
    @classmethod
    def get_next_rbi_policy(cls, check_date: Optional[date] = None) -> Tuple[Optional[date], int]:
        """
        Get next RBI policy date.
        
        Returns:
            Tuple of (policy_date, days_until)
        """
        if check_date is None:
            check_date = date.today()
        
        for policy_date in cls.RBI_POLICY_DATES:
            if policy_date >= check_date:
                days_until = (policy_date - check_date).days
                return policy_date, days_until
        
        return None, -1
    
    @classmethod
    def is_rbi_policy_week(cls, check_date: Optional[date] = None) -> bool:
        """Check if we're within a week of RBI policy."""
        policy_date, days_until = cls.get_next_rbi_policy(check_date)
        if policy_date is None:
            return False
        return 0 <= days_until <= 7
    
    @classmethod
    def is_budget_period(cls, check_date: Optional[date] = None) -> Tuple[bool, Optional[date]]:
        """
        Check if we're in budget period (1 week before to 1 week after).
        
        Returns:
            Tuple of (is_budget_period, budget_date)
        """
        if check_date is None:
            check_date = date.today()
        
        for budget_date in cls.BUDGET_DATES:
            days_diff = (check_date - budget_date).days
            if -7 <= days_diff <= 7:
                return True, budget_date
        
        return False, None
    
    @classmethod
    def get_special_event(cls, check_date: Optional[date] = None) -> Optional[str]:
        """Get special event name if any."""
        if check_date is None:
            check_date = date.today()
        
        # Check exact date
        if check_date in cls.SPECIAL_EVENTS:
            return cls.SPECIAL_EVENTS[check_date]
        
        # Check if within a week of any special event
        for event_date, event_name in cls.SPECIAL_EVENTS.items():
            days_diff = abs((check_date - event_date).days)
            if days_diff <= 7:
                return event_name
        
        return None
    
    @classmethod
    def get_market_warnings(cls, check_date: Optional[date] = None) -> List[MarketWarning]:
        """
        Get all relevant market warnings for a date.
        
        Args:
            check_date: Date to check (defaults to today)
            
        Returns:
            List of MarketWarning objects
        """
        if check_date is None:
            check_date = date.today()
        
        warnings = []
        
        # Check Monthly Expiry
        expiry_date, days_until_expiry = cls.get_monthly_expiry(check_date)
        if days_until_expiry == 0:
            warnings.append(MarketWarning(
                event_type='expiry',
                severity='critical',
                title='📅 Monthly Expiry Today',
                description='Last Thursday of month - expect high volatility',
                date=expiry_date,
                days_until=0,
                action='Reduce position size or avoid new entries'
            ))
        elif days_until_expiry <= 2:
            warnings.append(MarketWarning(
                event_type='expiry',
                severity='warning',
                title=f'📅 Monthly Expiry in {days_until_expiry} days',
                description='Approaching month-end - volatility may increase',
                date=expiry_date,
                days_until=days_until_expiry,
                action='Consider reducing exposure'
            ))
        
        # Check RBI Policy
        rbi_date, days_until_rbi = cls.get_next_rbi_policy(check_date)
        if rbi_date:
            if days_until_rbi == 0:
                warnings.append(MarketWarning(
                    event_type='rbi_policy',
                    severity='critical',
                    title='🏦 RBI Policy Decision Today',
                    description='Monetary policy announcement - expect 200-400 pt swings',
                    date=rbi_date,
                    days_until=0,
                    action='AVOID new entries. Close or hedge existing positions.'
                ))
            elif days_until_rbi == 1:
                warnings.append(MarketWarning(
                    event_type='rbi_policy',
                    severity='critical',
                    title='🏦 RBI Policy Tomorrow',
                    description='Avoid new entries 1 day before policy',
                    date=rbi_date,
                    days_until=1,
                    action='No new entries. Let existing trades run with stops.'
                ))
            elif days_until_rbi <= 3:
                warnings.append(MarketWarning(
                    event_type='rbi_policy',
                    severity='warning',
                    title=f'🏦 RBI Policy in {days_until_rbi} days',
                    description='Policy week - reduced predictability',
                    date=rbi_date,
                    days_until=days_until_rbi,
                    action='Consider smaller position sizes'
                ))
        
        # Check Budget Period
        is_budget, budget_date = cls.is_budget_period(check_date)
        if is_budget and budget_date:
            days_from_budget = (check_date - budget_date).days
            if days_from_budget == 0:
                warnings.append(MarketWarning(
                    event_type='budget',
                    severity='critical',
                    title='📊 Union Budget Today',
                    description='Major market-moving event - unpredictable swings',
                    date=budget_date,
                    days_until=0,
                    action='SPECIAL EVENT MODE: Avoid swing trading'
                ))
            elif days_from_budget < 0:
                warnings.append(MarketWarning(
                    event_type='budget',
                    severity='warning',
                    title=f'📊 Budget in {abs(days_from_budget)} days',
                    description='Pre-budget volatility expected',
                    date=budget_date,
                    days_until=abs(days_from_budget),
                    action='Reduce exposure, tighten stops'
                ))
        
        # Check Special Events
        special_event = cls.get_special_event(check_date)
        if special_event:
            warnings.append(MarketWarning(
                event_type='special',
                severity='critical',
                title=f'⚠️ {special_event}',
                description='Special market event - not normal trading conditions',
                date=check_date,
                days_until=0,
                action='SPECIAL EVENT MODE: Consider sitting out'
            ))
        
        return warnings
    
    @classmethod
    def analyze_vix(cls, vix_value: float) -> VIXAnalysis:
        """
        Analyze India VIX for position sizing.
        
        VIX Levels:
        - < 12: Complacent market - breakouts likely
        - 12-15: Normal conditions
        - 15-20: Elevated - cautious
        - > 20: High fear - reduce size significantly
        - > 25: Extreme fear - stay flat or very small
        
        Args:
            vix_value: Current India VIX value
            
        Returns:
            VIXAnalysis with sizing recommendation
        """
        if vix_value < 12:
            return VIXAnalysis(
                vix_value=vix_value,
                vix_level='low',
                market_mood='complacent',
                position_multiplier=1.0,
                description='Low VIX - markets calm. Breakouts more likely to succeed.'
            )
        elif vix_value < 15:
            return VIXAnalysis(
                vix_value=vix_value,
                vix_level='normal',
                market_mood='cautious',
                position_multiplier=1.0,
                description='Normal VIX range - standard trading conditions.'
            )
        elif vix_value < 20:
            return VIXAnalysis(
                vix_value=vix_value,
                vix_level='elevated',
                market_mood='nervous',
                position_multiplier=0.75,
                description='Elevated VIX - reduce position size by 25%.'
            )
        elif vix_value < 25:
            return VIXAnalysis(
                vix_value=vix_value,
                vix_level='high',
                market_mood='fearful',
                position_multiplier=0.5,
                description='High VIX - reduce position size by 50%.'
            )
        else:
            return VIXAnalysis(
                vix_value=vix_value,
                vix_level='extreme',
                market_mood='panicked',
                position_multiplier=0.25,
                description='Extreme VIX - minimal positions or stay flat.'
            )
    
    @classmethod
    def get_trading_context(cls, check_date: Optional[date] = None, vix: Optional[float] = None) -> dict:
        """
        Get complete trading context for a date.
        
        Args:
            check_date: Date to check
            vix: Current India VIX (optional)
            
        Returns:
            Complete trading context dict
        """
        if check_date is None:
            check_date = date.today()
        
        expiry_date, days_to_expiry = cls.get_monthly_expiry(check_date)
        rbi_date, days_to_rbi = cls.get_next_rbi_policy(check_date)
        warnings = cls.get_market_warnings(check_date)
        
        context = {
            'date': check_date.isoformat(),
            'weekday': check_date.strftime('%A'),
            'expiry': {
                'date': expiry_date.isoformat(),
                'days_until': days_to_expiry,
                'is_expiry_week': cls.is_expiry_week(check_date),
                'is_expiry_day': cls.is_expiry_day(check_date)
            },
            'rbi_policy': {
                'next_date': rbi_date.isoformat() if rbi_date else None,
                'days_until': days_to_rbi if rbi_date else None,
                'is_policy_week': cls.is_rbi_policy_week(check_date)
            },
            'warnings': [w.to_dict() for w in warnings],
            'warning_count': len(warnings),
            'has_critical_warning': any(w.severity == 'critical' for w in warnings)
        }
        
        if vix is not None:
            vix_analysis = cls.analyze_vix(vix)
            context['vix'] = vix_analysis.to_dict()
        
        return context
