"""Trading Education Content for Learning Tab.

Provides educational explanations for all indicators and concepts
used in the NIFTY prediction system.
"""

from dataclasses import dataclass
from typing import Optional, Callable
import streamlit as st


@dataclass
class EducationTopic:
    """Educational content for a trading concept."""
    id: str
    category: str  # 'volume', 'momentum', 'trend', 'volatility', 'concept'
    title: str
    emoji: str
    what_it_is: str
    interpretation: dict  # {"bullish": str, "bearish": str, "neutral": str}
    key_takeaway: str
    common_mistakes: list


# =============================================================================
# VOLUME INDICATORS
# =============================================================================

VOLUME_EDUCATION = [
    EducationTopic(
        id="avg_volume",
        category="volume",
        emoji="📊",
        title="Average Volume",
        what_it_is="""
The average number of shares/contracts traded over the past 20 trading days.
For NIFTY 50, this tells you how actively the index is being traded compared to normal.
        """.strip(),
        interpretation={
            "high": "**> 1.5x Average**: High interest, strong conviction. Confirms breakouts and trend strength. Professional traders are active.",
            "normal": "**Around Average**: Normal market activity. Trust other indicators for direction.",
            "low": "**< 0.5x Average**: Low participation. Moves are unreliable. Avoid breakout trades — they often fail.",
        },
        key_takeaway="Volume confirms price. Rising price + rising volume = strong trend. Rising price + falling volume = weak rally, likely to reverse.",
        common_mistakes=[
            "Treating low-volume rallies as sustainable",
            "Ignoring volume during consolidation (volume shrinks before breakouts)",
            "Not adjusting for time of day (afternoon volume is typically lower)",
        ]
    ),
    EducationTopic(
        id="volume_divergence",
        category="volume",
        emoji="⚠️",
        title="Volume Divergence",
        what_it_is="""
When price and volume move in opposite directions, it signals weakness in the current move.
This is an early warning that a reversal may be coming.
        """.strip(),
        interpretation={
            "bearish_div": "**Price rising + Volume falling**: Rally losing steam. Smart money may be selling into strength. Prepare for pullback.",
            "bullish_div": "**Price falling + Volume falling**: Selling pressure exhausting. Bottoming process may be underway.",
            "confirming": "**Price and Volume aligned**: Move is healthy and likely to continue.",
        },
        key_takeaway="Divergence = early warning. The move lacks conviction. Wait for confirmation before acting, or tighten stops if already in a trade.",
        common_mistakes=[
            "Ignoring divergence because price is still moving your way",
            "Acting immediately on divergence (it can persist for days)",
            "Not combining with other indicators for confirmation",
        ]
    ),
]


# =============================================================================
# MOMENTUM INDICATORS
# =============================================================================

MOMENTUM_EDUCATION = [
    EducationTopic(
        id="rsi",
        category="momentum",
        emoji="📈",
        title="RSI (Relative Strength Index)",
        what_it_is="""
RSI measures momentum on a 0-100 scale. It tells you if NIFTY has been bought too aggressively 
(overbought) or sold too aggressively (oversold) recently, based on the last 14 days.
        """.strip(),
        interpretation={
            "overbought": "**RSI > 70 (Overbought)**: NIFTY has risen sharply. Pullback likely. Avoid fresh longs. Consider booking profits.",
            "oversold": "**RSI < 30 (Oversold)**: NIFTY has fallen sharply. Bounce likely. Don't short here. Look for long entry.",
            "neutral": "**RSI 30-70 (Neutral zone)**: No extreme. Follow the trend using other indicators.",
        },
        key_takeaway="RSI extremes are mean-reverting. When RSI > 70 or < 30, expect NIFTY to pull back to normal levels. But in strong trends, RSI can stay extreme for extended periods.",
        common_mistakes=[
            "Selling immediately when RSI hits 70 (in uptrends, RSI can stay overbought for weeks)",
            "Buying at RSI 30 without waiting for confirmation of reversal",
            "Using RSI in isolation without checking trend direction",
        ]
    ),
    EducationTopic(
        id="rsi_divergence",
        category="momentum",
        emoji="🔀",
        title="RSI Divergence",
        what_it_is="""
The most powerful reversal signal. Divergence occurs when price and RSI move in opposite directions,
signaling that momentum is weakening even though price continues in the same direction.
        """.strip(),
        interpretation={
            "bullish": "**Bullish Divergence**: Price makes lower low, but RSI makes higher low. → Selling exhaustion. Potential reversal UP.",
            "bearish": "**Bearish Divergence**: Price makes higher high, but RSI makes lower high. → Buying exhaustion. Potential reversal DOWN.",
            "hidden": "**Hidden Divergence**: Trend continuation signal. Price makes higher low in uptrend but RSI makes lower low. Trend resuming.",
        },
        key_takeaway="Divergence = momentum exhaustion. It's the 'smart money' signal that the current trend is running out of gas. Act when price confirms the reversal.",
        common_mistakes=[
            "Acting on divergence without price confirmation (wait for candle pattern)",
            "Expecting immediate reversal (divergence can take 3-5 bars to play out)",
            "Missing hidden divergence in strong trends",
        ]
    ),
    EducationTopic(
        id="macd",
        category="momentum",
        emoji="📉",
        title="MACD (Moving Average Convergence Divergence)",
        what_it_is="""
MACD shows the relationship between two moving averages. When the faster MA crosses above the slower MA,
momentum is turning bullish. The histogram shows the strength of the momentum.
        """.strip(),
        interpretation={
            "bullish_cross": "**MACD crosses above signal line**: Bullish momentum building. Entry signal for longs.",
            "bearish_cross": "**MACD crosses below signal line**: Bearish momentum building. Exit longs or enter shorts.",
            "histogram": "**Histogram expanding**: Trend strengthening. **Histogram shrinking**: Trend weakening.",
        },
        key_takeaway="MACD crossovers work best in trending markets. In ranging markets, they give many false signals. Always check ADX first.",
        common_mistakes=[
            "Using MACD alone in sideways markets (generates many losses)",
            "Ignoring the histogram (it shows momentum changes before the crossover)",
            "Not confirming with price action or support/resistance",
        ]
    ),
]


# =============================================================================
# TREND INDICATORS
# =============================================================================

TREND_EDUCATION = [
    EducationTopic(
        id="adx",
        category="trend",
        emoji="📏",
        title="ADX (Average Directional Index)",
        what_it_is="""
ADX measures trend STRENGTH, not direction. It tells you whether NIFTY is trending or ranging.
This determines which trading strategy to use.
        """.strip(),
        interpretation={
            "strong_trend": "**ADX > 25 (Trending)**: Market is trending. Use momentum strategies. Follow the trend with wide stops.",
            "ranging": "**ADX < 20 (Ranging)**: Market is choppy. Use mean reversion. Buy at support, sell at resistance. Expect false breakouts.",
            "transitioning": "**ADX 20-25 (Transitioning)**: Market is deciding. Reduce position size. Wait for clarity.",
        },
        key_takeaway="ADX is your 'strategy selector'. Check ADX BEFORE deciding how to trade. Wrong strategy for the regime = guaranteed losses.",
        common_mistakes=[
            "Breakout trading when ADX < 20 (breakouts fail in ranging markets)",
            "Mean reversion when ADX > 30 (trends continue, don't fade them)",
            "Ignoring ADX direction (rising ADX = trend strengthening)",
        ]
    ),
    EducationTopic(
        id="moving_averages",
        category="trend",
        emoji="〰️",
        title="Moving Averages (20/50/200 Day)",
        what_it_is="""
Moving averages smooth out price to show the trend direction.
- 20 SMA: Short-term trend (for swing trading)
- 50 SMA: Medium-term trend  
- 200 SMA: Long-term trend (the 'big picture')
        """.strip(),
        interpretation={
            "bullish_stack": "**Price > 20 > 50 > 200**: Perfect bullish alignment. Strong uptrend. Buy dips to the 20 SMA.",
            "bearish_stack": "**Price < 20 < 50 < 200**: Perfect bearish alignment. Strong downtrend. Sell rallies to the 20 SMA.",
            "mixed": "**MAs intertwined**: No clear trend. Market is deciding direction. Reduce position size.",
        },
        key_takeaway="Trade in the direction of the higher timeframe MAs. Weekly price above 50 SMA = only look for long setups on daily chart.",
        common_mistakes=[
            "Shorting above the 200 SMA (major trend is up)",
            "Buying below the 200 SMA (major trend is down)",
            "Expecting MA touch = automatic bounce (MAs are zones, not exact levels)",
        ]
    ),
    EducationTopic(
        id="golden_death_cross",
        category="trend",
        emoji="✨",
        title="Golden Cross / Death Cross",
        what_it_is="""
Crossovers between major moving averages signal major trend changes.
- Golden Cross: 50 SMA crosses ABOVE 200 SMA = Major bullish shift
- Death Cross: 50 SMA crosses BELOW 200 SMA = Major bearish shift
        """.strip(),
        interpretation={
            "golden": "**Golden Cross**: Long-term trend turning bullish. Historically, NIFTY rallies 15-20% in 6-12 months after golden cross.",
            "death": "**Death Cross**: Long-term trend turning bearish. Expect extended weakness. Raise cash, avoid aggressive longs.",
            "recent": "**Cross < 20 days old**: New trend confirmed. Highest probability setup for swing trades in direction of cross.",
        },
        key_takeaway="These are MAJOR signals. They happen rarely (1-2 times per year). When they occur, align all your trades with the new direction.",
        common_mistakes=[
            "Ignoring the cross because 'it's lagging' (yes, but it confirms the trend)",
            "Fighting the new trend after a cross",
            "Expecting immediate moves (cross signals play out over weeks/months)",
        ]
    ),
]


# =============================================================================
# VOLATILITY INDICATORS
# =============================================================================

VOLATILITY_EDUCATION = [
    EducationTopic(
        id="bollinger_bands",
        category="volatility",
        emoji="📐",
        title="Bollinger Bands",
        what_it_is="""
Bands around price showing volatility. Bands widen when volatility increases, narrow when it decreases.
Upper band = 2 standard deviations above 20 SMA. Lower band = 2 standard deviations below.
        """.strip(),
        interpretation={
            "squeeze": "**Bands narrow (squeeze)**: Volatility compression. Big move coming. Direction unknown. Prepare for breakout.",
            "upper_touch": "**Price at upper band**: In uptrend = strength, can continue. In range = overbought, expect pullback.",
            "lower_touch": "**Price at lower band**: In downtrend = weakness, can continue. In range = oversold, expect bounce.",
        },
        key_takeaway="Bollinger Bands mean different things in trends vs ranges. Always check ADX first to know which interpretation applies.",
        common_mistakes=[
            "Automatically selling at upper band (in trends, price can 'walk the band')",
            "Automatically buying at lower band without confirmation",
            "Missing the squeeze → expansion setup (best breakout entry)",
        ]
    ),
    EducationTopic(
        id="atr",
        category="volatility",
        emoji="📊",
        title="ATR (Average True Range)",
        what_it_is="""
ATR measures how much NIFTY moves in points on an average day. It's used for setting stop losses
and position sizing based on current volatility.
        """.strip(),
        interpretation={
            "high": "**ATR rising**: Volatility increasing. Widen stops. Reduce position size. More risk per trade.",
            "low": "**ATR falling**: Volatility decreasing. Tighten stops. Normal position size. Breakout may be coming.",
            "normal": "**ATR stable**: Normal conditions. Use standard 1.5x ATR for stop loss placement.",
        },
        key_takeaway="Your stop loss should be based on ATR, not a fixed number. Stop = Entry ± (1.5 × ATR). This adapts to current volatility.",
        common_mistakes=[
            "Using fixed 100-point stops regardless of volatility",
            "Not adjusting position size when ATR doubles",
            "Ignoring that ATR expansion often precedes major moves",
        ]
    ),
]


# =============================================================================
# TRADING CONCEPTS
# =============================================================================

CONCEPT_EDUCATION = [
    EducationTopic(
        id="market_regime",
        category="concept",
        emoji="🌡️",
        title="Market Regime",
        what_it_is="""
Markets operate in different 'regimes' (modes). Each regime requires a different strategy.
Using the wrong strategy for the current regime is the #1 cause of trading losses.
        """.strip(),
        interpretation={
            "trending": "**Trending Regime**: Follow momentum. Buy breakouts. Use wide stops. Don't fade moves.",
            "ranging": "**Ranging Regime**: Mean reversion. Buy support, sell resistance. Use tight stops. Fade extremes.",
            "volatile": "**Volatile Regime**: Reduce size or sit out. Elevated risk. Wait for clarity.",
        },
        key_takeaway="Before every trade, ask: 'What regime is the market in?' Your strategy must match the regime.",
        common_mistakes=[
            "Using the same strategy in all market conditions",
            "Breakout trading in ranging markets (breakouts fail 70% of the time)",
            "Mean reversion in trending markets (trends continue longer than expected)",
        ]
    ),
    EducationTopic(
        id="confluence",
        category="concept",
        emoji="🎯",
        title="Confluence Scoring",
        what_it_is="""
Confluence means multiple factors agreeing on the same direction. When 1W and 1M timeframes
both say 'bullish', confidence is high. When they conflict, the trade is low quality.
        """.strip(),
        interpretation={
            "aligned": "**Full Alignment (1W = 1M)**: High conviction. Full position size. Best setups.",
            "partial": "**Partial Alignment**: One timeframe neutral. Reduced conviction. Half position size.",
            "conflicting": "**Conflicting (1W ≠ 1M)**: Avoid the trade entirely. No edge. Wait for alignment.",
        },
        key_takeaway="Only take trades when higher timeframes agree. Conflicting signals = no trade. Patience pays.",
        common_mistakes=[
            "Trading against the monthly trend because daily looks bullish",
            "Ignoring confluence to 'get into the action'",
            "Full position size on partial alignment",
        ]
    ),
    EducationTopic(
        id="position_sizing",
        category="concept",
        emoji="💰",
        title="Position Sizing",
        what_it_is="""
Position sizing determines HOW MUCH to risk on each trade. It's more important than entry timing.
The rule: Never risk more than 1-2% of capital on any single trade.
        """.strip(),
        interpretation={
            "formula": "**Position Size = (Capital × Risk%) ÷ Stop Distance**. Example: ₹10L capital, 1.5% risk, 100 pt stop = 150 shares (3 lots).",
            "adjustment": "**Adjust for confidence**: High confluence → 1.5% risk. Partial confluence → 1% risk. Low ADX → 0.75% risk.",
            "max_exposure": "**Max Portfolio Risk**: Never risk more than 6% of capital across ALL open positions.",
        },
        key_takeaway="Proper sizing means you survive losing streaks. 5 losses in a row should NOT cripple your account.",
        common_mistakes=[
            "Same position size regardless of stop distance",
            "Risking 5-10% on 'high conviction' trades (one loss ruins the month)",
            "Not accounting for existing open positions when sizing new trades",
        ]
    ),
    EducationTopic(
        id="trailing_stop",
        category="concept",
        emoji="🛡️",
        title="Trailing Stops",
        what_it_is="""
A trailing stop moves in your favor as the trade profits, locking in gains while allowing 
the trade to run. Never let a winning trade become a losing trade.
        """.strip(),
        interpretation={
            "breakeven": "**At 1:1 Risk-Reward**: Move stop to breakeven. You're now risk-free.",
            "trailing": "**At 2:1 Risk-Reward**: Trail stop by 50% of profit. Locks in gains, allows runners.",
            "exit": "**At 3:1 Risk-Reward**: Consider booking 50% at T1, trail the rest to T2/T3.",
        },
        key_takeaway="Trailing stops transform small wins into big wins. They enforce discipline when greed says 'let it ride'.",
        common_mistakes=[
            "Never moving stop (letting 100pt winner turn into 50pt loser)",
            "Trailing too tight (getting stopped out on normal pullbacks)",
            "Moving stop manually based on emotion instead of price levels",
        ]
    ),
]


# =============================================================================
# ALL TOPICS COMBINED
# =============================================================================

ALL_EDUCATION_TOPICS = (
    VOLUME_EDUCATION + 
    MOMENTUM_EDUCATION + 
    TREND_EDUCATION + 
    VOLATILITY_EDUCATION + 
    CONCEPT_EDUCATION
)

CATEGORY_META = {
    "volume": {"title": "📊 Volume Indicators", "description": "Volume confirms price. Learn to read market conviction."},
    "momentum": {"title": "📈 Momentum Indicators", "description": "Measure speed and strength of price moves."},
    "trend": {"title": "〰️ Trend Indicators", "description": "Identify the direction of the market."},
    "volatility": {"title": "📐 Volatility Indicators", "description": "Measure market uncertainty and set proper stops."},
    "concept": {"title": "🎯 Trading Concepts", "description": "Core principles for consistent profitability."},
}


def get_topics_by_category(category: str) -> list:
    """Get all topics for a category."""
    return [t for t in ALL_EDUCATION_TOPICS if t.category == category]


def get_topic_by_id(topic_id: str) -> Optional[EducationTopic]:
    """Get a specific topic by ID."""
    for topic in ALL_EDUCATION_TOPICS:
        if topic.id == topic_id:
            return topic
    return None
