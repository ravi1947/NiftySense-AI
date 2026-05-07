"""Education UI Components for Learning Tab.

Renders educational content in beautiful Streamlit cards.
"""

import streamlit as st
from typing import Optional
from .trading_education import (
    EducationTopic,
    ALL_EDUCATION_TOPICS,
    CATEGORY_META,
    get_topics_by_category,
    get_topic_by_id,
)


def render_education_card(topic: EducationTopic, current_data: Optional[dict] = None):
    """
    Render an educational topic card.
    
    Args:
        topic: The EducationTopic to display
        current_data: Optional dict with current indicator values for live interpretation
    """
    with st.expander(f"{topic.emoji} {topic.title}", expanded=False):
        # What it is
        st.markdown("### 📖 What It Is")
        st.markdown(topic.what_it_is)
        
        st.divider()
        
        # How to interpret
        st.markdown("### 🔍 How to Interpret")
        for key, interpretation in topic.interpretation.items():
            st.markdown(f"- {interpretation}")
        
        # Live data interpretation (if available)
        if current_data and topic.id in current_data:
            st.divider()
            st.markdown("### 📊 Current Reading")
            data = current_data[topic.id]
            
            # Display current value with interpretation
            col1, col2 = st.columns([1, 2])
            with col1:
                st.metric(
                    label=topic.title,
                    value=data.get('value', 'N/A'),
                    delta=data.get('delta', None)
                )
            with col2:
                interpretation_text = data.get('interpretation', '')
                interpretation_emoji = data.get('emoji', '➡️')
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
                            padding: 15px; border-radius: 8px; margin-top: 5px;">
                    <span style="font-size: 1.5em;">{interpretation_emoji}</span>
                    <span style="color: white; margin-left: 10px;">{interpretation_text}</span>
                </div>
                """, unsafe_allow_html=True)
        
        st.divider()
        
        # Key takeaway
        st.markdown("### 💡 Key Takeaway")
        st.info(topic.key_takeaway)
        
        # Common mistakes
        st.markdown("### ❌ Common Mistakes to Avoid")
        for mistake in topic.common_mistakes:
            st.markdown(f"- {mistake}")


def render_category_section(category: str, current_data: Optional[dict] = None):
    """Render all topics in a category."""
    meta = CATEGORY_META.get(category, {})
    topics = get_topics_by_category(category)
    
    if not topics:
        return
    
    st.subheader(meta.get('title', category.title()))
    st.caption(meta.get('description', ''))
    
    for topic in topics:
        render_education_card(topic, current_data)


def render_education_tab(nifty_data=None, technical_summary=None):
    """
    Render the full Education tab content.
    
    Args:
        nifty_data: DataFrame with NIFTY price data
        technical_summary: Dict with current technical indicator values
    """
    st.header("📚 Trading Education Center")
    
    st.markdown("""
    Learn the meaning behind every indicator and concept used in this prediction system.
    Understanding **why** matters more than knowing **what** — it helps you trade with confidence.
    """)
    
    # Prepare current data for live interpretation
    current_data = _prepare_current_data(nifty_data, technical_summary)
    
    # Create sub-tabs for organization
    tab_volume, tab_momentum, tab_trend, tab_volatility, tab_concepts = st.tabs([
        "📊 Volume",
        "📈 Momentum", 
        "〰️ Trend",
        "📐 Volatility",
        "🎯 Concepts"
    ])
    
    with tab_volume:
        render_category_section("volume", current_data)
    
    with tab_momentum:
        render_category_section("momentum", current_data)
    
    with tab_trend:
        render_category_section("trend", current_data)
    
    with tab_volatility:
        render_category_section("volatility", current_data)
    
    with tab_concepts:
        render_category_section("concept", current_data)
    
    # Quick reference section at the bottom
    st.divider()
    _render_quick_reference()


def _prepare_current_data(nifty_data, technical_summary) -> dict:
    """Prepare current indicator values for live interpretation."""
    current_data = {}
    
    if technical_summary is None:
        return current_data
    
    indicators = technical_summary.get('indicators', {})
    
    # RSI
    rsi = indicators.get('rsi')
    if rsi is not None:
        if rsi > 70:
            interp = "Overbought - Pullback likely. Avoid fresh longs."
            emoji = "🔴"
        elif rsi < 30:
            interp = "Oversold - Bounce likely. Look for long entry."
            emoji = "🟢"
        else:
            interp = "Neutral zone - Follow trend direction."
            emoji = "⚪"
        
        current_data['rsi'] = {
            'value': f"{rsi:.1f}",
            'interpretation': interp,
            'emoji': emoji
        }
    
    # Volume
    volume_info = technical_summary.get('volume', {})
    rel_volume = volume_info.get('relative_volume', 1.0)
    if rel_volume:
        if rel_volume > 1.5:
            interp = "High volume - Confirms current move."
            emoji = "✅"
        elif rel_volume < 0.5:
            interp = "Low volume - Move is weak, may reverse."
            emoji = "⚠️"
        else:
            interp = "Normal volume - Check other indicators."
            emoji = "➡️"
        
        current_data['avg_volume'] = {
            'value': f"{rel_volume:.2f}x avg",
            'interpretation': interp,
            'emoji': emoji
        }
    
    # Trend
    trend_info = technical_summary.get('trend', {})
    trend_dir = trend_info.get('direction', 'neutral')
    trend_strength = trend_info.get('strength', 0)
    
    if trend_dir != 'neutral':
        current_data['moving_averages'] = {
            'value': trend_dir.title(),
            'delta': f"{trend_strength:.0%} strength",
            'interpretation': f"Market is in {trend_dir} trend. Trade with the trend.",
            'emoji': "📈" if 'up' in trend_dir.lower() or 'bull' in trend_dir.lower() else "📉"
        }
    
    return current_data


def _render_quick_reference():
    """Render a quick reference table."""
    st.subheader("📋 Quick Reference")
    
    with st.expander("Indicator Cheat Sheet", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            **Bullish Signals** 🟢
            - RSI < 30 (oversold)
            - MACD crosses above signal
            - Price above 50 & 200 SMA
            - ADX rising + price rising
            - Volume confirms breakout
            """)
        
        with col2:
            st.markdown("""
            **Bearish Signals** 🔴
            - RSI > 70 (overbought)
            - MACD crosses below signal
            - Price below 50 & 200 SMA
            - ADX rising + price falling
            - Volume divergence on rally
            """)
        
        st.divider()
        
        st.markdown("""
        **Position Sizing Formula**
        ```
        Shares = (Capital × Risk%) ÷ Stop Distance
        
        Example: ₹10L capital, 1.5% risk, 100pt stop
        = (10,00,000 × 0.015) ÷ 100
        = 150 shares (3 lots)
        ```
        """)
        
        st.markdown("""
        **Trailing Stop Rules**
        | Profit Level | Action |
        |--------------|--------|
        | 1:1 R:R | Move stop to breakeven |
        | 2:1 R:R | Trail by 50% of profit |
        | 3:1 R:R | Book 50%, trail rest |
        """)
