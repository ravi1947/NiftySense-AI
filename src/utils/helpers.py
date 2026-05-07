"""Utility helper functions."""

from datetime import datetime
from typing import Union


def format_currency(value: float, currency: str = "₹") -> str:
    """Format a number as currency."""
    if abs(value) >= 10_000_000:  # Crore
        return f"{currency}{value / 10_000_000:.2f} Cr"
    elif abs(value) >= 100_000:  # Lakh
        return f"{currency}{value / 100_000:.2f} L"
    else:
        return f"{currency}{value:,.2f}"


def format_percentage(value: float, decimal_places: int = 2) -> str:
    """Format a number as percentage."""
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.{decimal_places}f}%"


def format_date(date: Union[datetime, str], format_str: str = "%d %b %Y") -> str:
    """Format a date for display."""
    if isinstance(date, str):
        date = datetime.fromisoformat(date)
    return date.strftime(format_str)


def calculate_change(current: float, previous: float) -> tuple[float, float]:
    """Calculate absolute and percentage change."""
    absolute_change = current - previous
    percentage_change = ((current - previous) / previous) * 100 if previous != 0 else 0
    return absolute_change, percentage_change


def classify_trend(percentage_change: float) -> str:
    """Classify the trend based on percentage change."""
    if percentage_change >= 5:
        return "strongly_bullish"
    elif percentage_change >= 2:
        return "bullish"
    elif percentage_change >= 0.5:
        return "slightly_bullish"
    elif percentage_change >= -0.5:
        return "neutral"
    elif percentage_change >= -2:
        return "slightly_bearish"
    elif percentage_change >= -5:
        return "bearish"
    else:
        return "strongly_bearish"


def get_trend_emoji(trend: str) -> str:
    """Get emoji for trend classification."""
    emoji_map = {
        "strongly_bullish": "🚀",
        "bullish": "📈",
        "slightly_bullish": "↗️",
        "neutral": "➡️",
        "slightly_bearish": "↘️",
        "bearish": "📉",
        "strongly_bearish": "💥"
    }
    return emoji_map.get(trend, "❓")
