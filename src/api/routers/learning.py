"""Learning/Education API Router."""

from fastapi import APIRouter
from dataclasses import asdict

router = APIRouter()


def _get_education_data():
    """Get education topics without importing Streamlit."""
    import sys
    # Prevent Streamlit import by providing a mock
    if 'streamlit' not in sys.modules:
        import types
        mock_st = types.ModuleType('streamlit')
        sys.modules['streamlit'] = mock_st

    from dashboard.components.trading_education import (
        ALL_EDUCATION_TOPICS,
        CATEGORY_META,
        get_topics_by_category,
    )
    return ALL_EDUCATION_TOPICS, CATEGORY_META, get_topics_by_category


@router.get("/topics")
async def get_topics(category: str = None):
    """Get education topics, optionally filtered by category."""
    ALL_EDUCATION_TOPICS, CATEGORY_META, get_topics_by_category = _get_education_data()

    if category and category != "all":
        topics = get_topics_by_category(category)
    else:
        topics = ALL_EDUCATION_TOPICS

    return {
        "topics": [asdict(t) for t in topics],
        "categories": CATEGORY_META
    }


@router.get("/quick-reference")
async def get_quick_reference():
    """Get quick reference data."""
    return {
        "bullish_signals": [
            "RSI < 30 (oversold)",
            "MACD crosses above signal",
            "Price above 50 & 200 SMA",
            "ADX rising + price rising",
            "Volume confirms breakout"
        ],
        "bearish_signals": [
            "RSI > 70 (overbought)",
            "MACD crosses below signal",
            "Price below 50 & 200 SMA",
            "ADX rising + price falling",
            "Volume divergence on rally"
        ],
        "position_sizing": {
            "formula": "Shares = (Capital × Risk%) ÷ Stop Distance",
            "example": "₹10L capital, 1.5% risk, 100pt stop = 150 shares (3 lots)"
        },
        "trailing_stops": [
            {"level": "1:1 R:R", "action": "Move stop to breakeven"},
            {"level": "2:1 R:R", "action": "Trail by 50% of profit"},
            {"level": "3:1 R:R", "action": "Book 50%, trail rest"}
        ]
    }
