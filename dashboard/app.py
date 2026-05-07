"""NIFTY Multi-Agent Analysis Dashboard."""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import pandas as pd
import sys
import os
from dotenv import load_dotenv
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data import NiftyFetcher, GlobalMarketsFetcher, NewsFetcher
from src.data.nifty_calendar import NiftyCalendar
from src.analysis import TechnicalAnalyzer, PatternRecognition, SentimentAnalyzer, MarketRegimeDetector
from src.agents import AgentOrchestrator
from src.agents.base_agent import MarketContext
from src.rules import RulesEngine, Rule
from dashboard.components import (
    is_logged_in, check_guest_access, display_auth_page,
    display_user_menu, get_view_mode, is_admin, get_current_user,
    display_landing_page, display_multi_timeframe_results
)
from dashboard.components.trade_journal_ui import display_trade_journal
from dashboard.styles import load_premium_styles

# Page configuration
st.set_page_config(
    page_title="NiftySense AI",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load premium styles
load_premium_styles()

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 1rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
    }
    .bullish { color: #00C851; font-weight: bold; }
    .bearish { color: #ff4444; font-weight: bold; }
    .neutral { color: #ffbb33; font-weight: bold; }
    .confidence-high { background-color: #00C851; color: white; padding: 5px 10px; border-radius: 5px; }
    .confidence-medium { background-color: #ffbb33; color: black; padding: 5px 10px; border-radius: 5px; }
    .confidence-low { background-color: #ff4444; color: white; padding: 5px 10px; border-radius: 5px; }
    .agent-card {
        border: 1px solid #ddd;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    .disclaimer {
        background-color: #fff3cd;
        border: 1px solid #ffc107;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .rule-card {
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        padding: 0.75rem;
        margin: 0.5rem 0;
        background: white;
    }
    .rule-enabled { border-left: 4px solid #00C851; }
    .rule-disabled { border-left: 4px solid #ccc; opacity: 0.7; }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables."""
    if 'analysis_result' not in st.session_state:
        st.session_state.analysis_result = None
    if 'nifty_data' not in st.session_state:
        st.session_state.nifty_data = None
    if 'last_refresh' not in st.session_state:
        st.session_state.last_refresh = None
    if 'analysis_mode' not in st.session_state:
        st.session_state.analysis_mode = 'rule_based'
    if 'rules_engine' not in st.session_state:
        st.session_state.rules_engine = RulesEngine()
    # Initialize API keys - load from user account first, then environment
    if 'api_keys_loaded' not in st.session_state:
        st.session_state.api_keys_loaded = False
    
    # Provider name mapping for consistency
    provider_map = {
        'Google Gemini': 'google_gemini',
        'OpenAI': 'openai', 
        'Groq': 'groq'
    }
    
    # Initialize with environment variables as defaults
    if 'api_key_Google Gemini' not in st.session_state:
        st.session_state['api_key_Google Gemini'] = os.getenv('GOOGLE_API_KEY', '')
    if 'api_key_OpenAI' not in st.session_state:
        st.session_state['api_key_OpenAI'] = os.getenv('OPENAI_API_KEY', '')
    if 'api_key_Groq' not in st.session_state:
        st.session_state['api_key_Groq'] = os.getenv('GROQ_API_KEY', '')


def load_user_api_keys():
    """Load saved API keys from user account into session state."""
    from dashboard.components import get_current_user, get_auth_manager
    
    user = get_current_user()
    if not user:
        return
    
    # Track which user's keys are loaded to handle user switching
    current_user_id = st.session_state.get('api_keys_loaded_for_user')
    
    # Only skip if we've already loaded for this exact user in this session
    if current_user_id == user.id:
        return
    
    auth_manager = get_auth_manager()
    saved_keys = auth_manager.get_all_api_keys(user.id)
    
    # Map internal provider names to UI names
    provider_ui_map = {
        'google_gemini': 'Google Gemini',
        'openai': 'OpenAI',
        'groq': 'Groq'
    }
    
    for internal_name, key in saved_keys.items():
        if key:
            ui_name = provider_ui_map.get(internal_name)
            if ui_name:
                st.session_state[f'api_key_{ui_name}'] = key
    
    # Mark that we've loaded keys for this specific user
    st.session_state.api_keys_loaded_for_user = user.id


def get_direction_emoji(direction: str) -> str:
    """Get emoji for direction."""
    return {'bullish': '🚀', 'bearish': '📉', 'neutral': '➡️'}.get(direction, '❓')


def create_confidence_gauge(confidence: float) -> go.Figure:
    """Create a gauge chart for confidence."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=confidence * 100,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': "Confidence Score", 'font': {'size': 20}},
        gauge={
            'axis': {'range': [0, 100], 'tickwidth': 1},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [0, 30], 'color': "#ff4444"},
                {'range': [30, 50], 'color': "#ffbb33"},
                {'range': [50, 70], 'color': "#00C851"},
                {'range': [70, 100], 'color': "#007E33"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': confidence * 100
            }
        }
    ))
    fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20))
    return fig


def create_price_chart(df: pd.DataFrame) -> go.Figure:
    """Create candlestick price chart."""
    fig = go.Figure()
    
    # Candlestick
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df['Open'],
        high=df['High'],
        low=df['Low'],
        close=df['Close'],
        name='NIFTY 50'
    ))
    
    # Moving averages
    if 'SMA_20' in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df['SMA_20'],
            mode='lines', name='SMA 20',
            line=dict(color='orange', width=1)
        ))
    
    if 'SMA_50' in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df['SMA_50'],
            mode='lines', name='SMA 50',
            line=dict(color='blue', width=1)
        ))
    
    fig.update_layout(
        title='NIFTY 50 Price Chart',
        xaxis_title='Date',
        yaxis_title='Price (₹)',
        xaxis_rangeslider_visible=False,
        height=400,
        template='plotly_dark'
    )
    
    return fig


def create_indicator_chart(df: pd.DataFrame) -> go.Figure:
    """Create RSI indicator chart."""
    fig = go.Figure()
    
    if 'RSI' in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df['RSI'],
            mode='lines', name='RSI',
            line=dict(color='purple', width=2)
        ))
        
        # Overbought/Oversold lines
        fig.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Overbought")
        fig.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="Oversold")
    
    fig.update_layout(
        title='RSI (14)',
        xaxis_title='Date',
        yaxis_title='RSI',
        height=200,
        template='plotly_dark'
    )
    
    return fig


def display_agent_response(agent_name: str, response: dict, emoji: str):
    """Display an agent's response in a card."""
    with st.expander(f"{emoji} {agent_name}", expanded=False):
        confidence = response.get('confidence', 0)
        st.metric("Confidence", f"{confidence*100:.0f}%")
        st.write("**Reasoning:**")
        st.write(response.get('reasoning', 'No reasoning provided'))
        
        if 'response' in response:
            st.json(response['response'])


def display_market_context():
    """Display market regime, calendar warnings, and trading context."""
    if st.session_state.nifty_data is None:
        return
    
    # Get NIFTY calendar context
    from datetime import date
    warnings = NiftyCalendar.get_market_warnings(date.today())
    expiry_date, days_to_expiry = NiftyCalendar.get_monthly_expiry(date.today())
    
    # Display calendar warnings if any
    if warnings:
        st.subheader("⚠️ Market Alerts")
        for warning in warnings:
            severity_color = {
                'critical': '🔴',
                'warning': '🟡',
                'info': '🔵'
            }.get(warning.severity, '⚪')
            
            with st.container():
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #2d2d2d 0%, #1a1a1a 100%); 
                            padding: 12px; border-radius: 8px; margin: 8px 0;
                            border-left: 4px solid {'#ff4444' if warning.severity == 'critical' else '#ffbb33'};">
                    <b>{severity_color} {warning.title}</b><br/>
                    <span style="color: #aaa;">{warning.description}</span><br/>
                    <span style="color: #4CAF50;"><b>Action:</b> {warning.action}</span>
                </div>
                """, unsafe_allow_html=True)
    
    # Market Regime (if we have data)
    try:
        df = st.session_state.nifty_data
        if len(df) > 50:  # Need enough data
            regime_detector = MarketRegimeDetector(df)
            regime = regime_detector.detect_regime()
            
            # Regime display
            col1, col2, col3, col4 = st.columns(4)
            
            regime_emoji = {
                'trending': '📈',
                'ranging': '↔️',
                'volatile': '⚡',
                'transitioning': '🔄'
            }.get(regime.regime, '❓')
            
            direction_emoji = '🟢' if regime.trend_direction == 'bullish' else '🔴' if regime.trend_direction == 'bearish' else '⚪'
            
            with col1:
                st.metric(
                    "Market Regime",
                    f"{regime_emoji} {regime.regime.upper()}"
                )
            
            with col2:
                st.metric(
                    "ADX (Trend Strength)",
                    f"{regime.adx:.1f}",
                    delta=f"{regime.adx_trend}" if regime.adx_trend != 'flat' else None
                )
            
            with col3:
                st.metric(
                    "Position Sizing",
                    f"{regime.position_size_multiplier:.0%}",
                    delta="Full" if regime.position_size_multiplier == 1.0 else "Reduced"
                )
            
            with col4:
                st.metric(
                    "Monthly Expiry",
                    f"In {days_to_expiry} days",
                    delta=expiry_date.strftime("%b %d")
                )
            
            # Strategy recommendation
            st.caption(f"💡 **Strategy:** {regime.description}")
            
            # Warnings from regime
            if regime.warnings:
                for w in regime.warnings:
                    st.warning(w)
                    
    except Exception as e:
        pass  # Silently fail if regime detection fails


def display_confluence_score(analysis_result: dict):
    """Display timeframe confluence score."""
    if not analysis_result or 'confluence' not in analysis_result:
        return
    
    confluence = analysis_result['confluence']
    
    alignment_emoji = {
        'aligned': '✅',
        'partial': '⚠️',
        'conflicting': '❌'
    }.get(confluence['alignment'], '❓')
    
    alignment_color = {
        'aligned': '#00C851',
        'partial': '#ffbb33',
        'conflicting': '#ff4444'
    }.get(confluence['alignment'], '#888')
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); 
                padding: 15px; border-radius: 10px; margin: 10px 0;">
        <h3 style="margin: 0; color: white;">📊 Timeframe Confluence</h3>
        <div style="display: flex; justify-content: space-between; margin-top: 10px;">
            <div>
                <span style="color: #aaa;">Alignment:</span>
                <span style="color: {alignment_color}; font-weight: bold; font-size: 1.2em;">
                    {alignment_emoji} {confluence['alignment'].upper()}
                </span>
            </div>
            <div>
                <span style="color: #aaa;">Score:</span>
                <span style="color: white; font-weight: bold; font-size: 1.2em;">
                    {confluence['score']:.0f}/100
                </span>
            </div>
            <div>
                <span style="color: #aaa;">Recommended Size:</span>
                <span style="color: white; font-weight: bold; font-size: 1.2em;">
                    {confluence['recommended_size']:.0%}
                </span>
            </div>
        </div>
        <p style="color: #ddd; margin: 10px 0 0 0; font-size: 0.9em;">
            {confluence['reasoning']}
        </p>
    </div>
    """, unsafe_allow_html=True)


def display_trade_quality_and_strategy(analysis_result: dict):
    """Display trade quality score and strategy mode."""
    if not analysis_result:
        return
    
    trade_quality = analysis_result.get('trade_quality', {})
    strategy_mode = analysis_result.get('strategy_mode', {})
    mean_reversion = analysis_result.get('mean_reversion')
    
    if not trade_quality and not strategy_mode:
        return
    
    # Trade Quality Score
    if trade_quality:
        score = trade_quality.get('score', 0)
        recommendation = trade_quality.get('recommendation', 'skip')
        
        # Color based on recommendation
        if recommendation == 'execute':
            score_color = '#00C851'
            score_emoji = '✅'
        elif recommendation == 'reduce_size':
            score_color = '#ffbb33'
            score_emoji = '⚠️'
        else:
            score_color = '#ff4444'
            score_emoji = '❌'
        
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #2d2d2d 0%, #1a1a1a 100%); 
                    padding: 15px; border-radius: 10px; margin: 10px 0;
                    border-left: 4px solid {score_color};">
            <h3 style="margin: 0; color: white;">🎯 Trade Quality</h3>
            <div style="display: flex; justify-content: space-between; margin-top: 10px;">
                <div>
                    <span style="color: #aaa;">Quality Score:</span>
                    <span style="color: {score_color}; font-weight: bold; font-size: 1.5em;">
                        {score_emoji} {score:.0f}/100
                    </span>
                </div>
                <div>
                    <span style="color: #aaa;">Recommendation:</span>
                    <span style="color: {score_color}; font-weight: bold; font-size: 1.2em;">
                        {recommendation.replace('_', ' ').upper()}
                    </span>
                </div>
                <div>
                    <span style="color: #aaa;">Position Size:</span>
                    <span style="color: white; font-weight: bold; font-size: 1.2em;">
                        {trade_quality.get('position_size_multiplier', 0):.0%}
                    </span>
                </div>
            </div>
            <p style="color: #ddd; margin: 10px 0 0 0; font-size: 0.9em;">
                {trade_quality.get('reasoning', '')}
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        # Show warnings if any
        warnings = trade_quality.get('warnings', [])
        if warnings:
            for warning in warnings:
                st.warning(warning)
    
    # Strategy Mode
    if strategy_mode:
        mode = strategy_mode.get('mode', 'momentum')
        
        mode_emoji = {
            'momentum': '🚀',
            'mean_reversion': '↔️',
            'reduced': '⚠️',
            'cautious': '🔄'
        }.get(mode, '❓')
        
        mode_color = {
            'momentum': '#4CAF50',
            'mean_reversion': '#2196F3',
            'reduced': '#ffbb33',
            'cautious': '#ff9800'
        }.get(mode, '#888')
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.metric(
                "Strategy Mode",
                f"{mode_emoji} {mode.replace('_', ' ').title()}",
                delta=strategy_mode.get('regime', 'unknown').title()
            )
        
        with col2:
            st.caption(strategy_mode.get('reasoning', ''))
        
        # Show support/resistance levels if mean reversion mode
        if mode == 'mean_reversion' and mean_reversion:
            st.markdown(f"""
            <div style="background: #1e3c72; padding: 10px; border-radius: 8px; margin-top: 10px;">
                <span style="color: #aaa;">Support:</span>
                <span style="color: #00C851; font-weight: bold;">{mean_reversion.get('support_level', 0):,.0f}</span>
                &nbsp;|&nbsp;
                <span style="color: #aaa;">Resistance:</span>
                <span style="color: #ff4444; font-weight: bold;">{mean_reversion.get('resistance_level', 0):,.0f}</span>
                &nbsp;|&nbsp;
                <span style="color: #aaa;">Signal:</span>
                <span style="color: white; font-weight: bold;">{mean_reversion.get('signal', 'wait').replace('_', ' ').title()}</span>
            </div>
            """, unsafe_allow_html=True)


def display_pullback_entry(analysis_result: dict):
    """Display pullback entry zone information."""
    if not analysis_result:
        return
    
    pullback = analysis_result.get('pullback_entry')
    if not pullback:
        return
    
    has_entry = pullback.get('has_entry', False)
    action = pullback.get('action', 'wait')
    confidence = pullback.get('confidence', 0)
    
    # Color and emoji based on action
    if action == 'enter_now':
        color = '#00C851'
        emoji = '🎯'
        border_color = '#00C851'
    elif action == 'prepare_entry':
        color = '#ffbb33'
        emoji = '⏳'
        border_color = '#ffbb33'
    else:
        color = '#888'
        emoji = '👀'
        border_color = '#444'
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); 
                padding: 15px; border-radius: 10px; margin: 10px 0;
                border-left: 4px solid {border_color};">
        <h3 style="margin: 0; color: white;">{emoji} Pullback Entry</h3>
        <div style="display: flex; justify-content: space-between; margin-top: 10px; flex-wrap: wrap;">
            <div style="min-width: 120px;">
                <span style="color: #aaa;">Status:</span>
                <span style="color: {color}; font-weight: bold; font-size: 1.2em;">
                    {action.replace('_', ' ').upper()}
                </span>
            </div>
            <div style="min-width: 120px;">
                <span style="color: #aaa;">Confidence:</span>
                <span style="color: white; font-weight: bold; font-size: 1.2em;">
                    {confidence:.0f}%
                </span>
            </div>
            <div style="min-width: 180px;">
                <span style="color: #aaa;">Entry Zone:</span>
                <span style="color: #00ff88; font-weight: bold; font-size: 1.1em;">
                    {pullback.get('entry_zone', (0, 0))[0]:,.0f} - {pullback.get('entry_zone', (0, 0))[1]:,.0f}
                </span>
            </div>
        </div>
        <p style="color: #ddd; margin: 10px 0 0 0; font-size: 0.9em;">
            {pullback.get('message', '')}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Show Fibonacci levels if available and entry detected
    fib_levels = pullback.get('fibonacci_levels', {})
    if has_entry and fib_levels:
        with st.expander("📐 Fibonacci Levels"):
            cols = st.columns(5)
            level_names = ['fib_236', 'fib_382', 'fib_50', 'fib_618', 'fib_786']
            level_labels = ['23.6%', '38.2%', '50%', '61.8%', '78.6%']
            
            for i, (name, label) in enumerate(zip(level_names, level_labels)):
                level = fib_levels.get(name, 0)
                cols[i].metric(label, f"{level:,.0f}")
            
            # Show reasons
            reasons = pullback.get('reasons', [])
            if reasons:
                st.markdown("**Confirmations:**")
                for reason in reasons:
                    st.markdown(f"✅ {reason}")


def display_fii_dii_flow(analysis_result: dict):
    """Display FII/DII institutional flow information."""
    if not analysis_result:
        return
    
    flow = analysis_result.get('fii_dii_flow')
    if not flow:
        return
    
    overall_bias = flow.get('overall_bias', 'neutral')
    confidence = flow.get('confidence', 0)
    
    # Color based on bias
    colors = {
        'bullish': ('#00C851', '📈'),
        'bearish': ('#ff4444', '📉'),
        'neutral': ('#ffbb33', '↔️')
    }
    color, emoji = colors.get(overall_bias, ('#888', '❓'))
    
    fii_streak = flow.get('fii_streak', 0)
    dii_streak = flow.get('dii_streak', 0)
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #0f2027 0%, #203a43 100%); 
                padding: 15px; border-radius: 10px; margin: 10px 0;
                border-left: 4px solid {color};">
        <h3 style="margin: 0; color: white;">{emoji} Institutional Flow (FII/DII)</h3>
        <div style="display: flex; justify-content: space-between; margin-top: 10px; flex-wrap: wrap;">
            <div style="min-width: 100px;">
                <span style="color: #aaa;">FII:</span>
                <span style="color: {'#00C851' if fii_streak > 0 else '#ff4444' if fii_streak < 0 else '#888'}; font-weight: bold;">
                    {fii_streak:+d} days
                </span>
            </div>
            <div style="min-width: 100px;">
                <span style="color: #aaa;">DII:</span>
                <span style="color: {'#00C851' if dii_streak > 0 else '#ff4444' if dii_streak < 0 else '#888'}; font-weight: bold;">
                    {dii_streak:+d} days
                </span>
            </div>
            <div style="min-width: 100px;">
                <span style="color: #aaa;">Bias:</span>
                <span style="color: {color}; font-weight: bold;">{overall_bias.upper()}</span>
            </div>
            <div style="min-width: 80px;">
                <span style="color: #aaa;">Conf:</span>
                <span style="color: white; font-weight: bold;">{confidence:.0f}%</span>
            </div>
        </div>
        <p style="color: #ddd; margin: 8px 0 0 0; font-size: 0.85em;">
            {flow.get('reasoning', '')}
        </p>
        <p style="color: {'#00ff88' if flow.get('data_source') not in ['unavailable', None] else '#ff4444'}; margin: 4px 0 0 0; font-size: 0.7em;">
            📊 Data: {flow.get('data_source', 'unknown').upper()}
        </p>
    </div>
    """, unsafe_allow_html=True)


def display_gap_analysis(analysis_result: dict):
    """Display gap pattern analysis."""
    if not analysis_result:
        return
    
    gap = analysis_result.get('gap_analysis')
    if not gap or gap.get('gap_type') == 'no_gap':
        return  # Don't show if no significant gap
    
    gap_type = gap.get('gap_type', 'no_gap')
    gap_pct = gap.get('gap_size_pct', 0)
    gap_status = gap.get('gap_status', 'unknown')
    signal = gap.get('signal', 'neutral')
    
    # Styling based on gap type
    if gap_type == 'gap_up':
        emoji = '🚀'
        type_color = '#00C851'
    else:
        emoji = '📉'
        type_color = '#ff4444'
    
    signal_colors = {'bullish': '#00C851', 'bearish': '#ff4444', 'neutral': '#ffbb33'}
    signal_color = signal_colors.get(signal, '#888')
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); 
                padding: 12px; border-radius: 10px; margin: 10px 0;
                border-left: 4px solid {type_color};">
        <h3 style="margin: 0; color: white;">{emoji} Gap Pattern</h3>
        <div style="display: flex; gap: 20px; margin-top: 8px; flex-wrap: wrap;">
            <div>
                <span style="color: #aaa;">Type:</span>
                <span style="color: {type_color}; font-weight: bold;">{gap_type.replace('_', ' ').upper()} {gap_pct:+.1f}%</span>
            </div>
            <div>
                <span style="color: #aaa;">Status:</span>
                <span style="color: white; font-weight: bold;">{gap_status.upper()}</span>
            </div>
            <div>
                <span style="color: #aaa;">Signal:</span>
                <span style="color: {signal_color}; font-weight: bold;">{signal.upper()}</span>
            </div>
        </div>
        <p style="color: #ddd; margin: 6px 0 0 0; font-size: 0.85em;">{gap.get('reasoning', '')}</p>
    </div>
    """, unsafe_allow_html=True)


def display_index_correlation(analysis_result: dict):
    """Display NIFTY vs Bank NIFTY correlation."""
    if not analysis_result:
        return
    
    corr = analysis_result.get('index_correlation')
    if not corr:
        return
    
    divergence = corr.get('divergence_type', 'none')
    signal = corr.get('signal', 'neutral')
    correlation = corr.get('correlation_30d', 0)
    nifty_chg = corr.get('nifty_change_pct', 0)
    bn_chg = corr.get('banknifty_change_pct', 0)
    
    # Divergence indicator
    if divergence == 'bullish':
        div_emoji = '⚡'
        div_color = '#00C851'
    elif divergence == 'bearish':
        div_emoji = '⚠️'
        div_color = '#ff4444'
    else:
        div_emoji = '🔗'
        div_color = '#888'
    
    signal_colors = {'bullish': '#00C851', 'bearish': '#ff4444', 'neutral': '#ffbb33'}
    signal_color = signal_colors.get(signal, '#888')
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); 
                padding: 12px; border-radius: 10px; margin: 10px 0;
                border-left: 4px solid {signal_color};">
        <h3 style="margin: 0; color: white;">{div_emoji} Index Correlation</h3>
        <div style="display: flex; gap: 15px; margin-top: 8px; flex-wrap: wrap;">
            <div>
                <span style="color: #aaa;">NIFTY:</span>
                <span style="color: {'#00C851' if nifty_chg > 0 else '#ff4444'}; font-weight: bold;">{nifty_chg:+.1f}%</span>
            </div>
            <div>
                <span style="color: #aaa;">Bank NIFTY:</span>
                <span style="color: {'#00C851' if bn_chg > 0 else '#ff4444'}; font-weight: bold;">{bn_chg:+.1f}%</span>
            </div>
            <div>
                <span style="color: #aaa;">Corr:</span>
                <span style="color: white; font-weight: bold;">{correlation:.0%}</span>
            </div>
            <div>
                <span style="color: #aaa;">Signal:</span>
                <span style="color: {signal_color}; font-weight: bold;">{signal.upper()}</span>
            </div>
        </div>
        <p style="color: #ddd; margin: 6px 0 0 0; font-size: 0.85em;">{corr.get('reasoning', '')}</p>
        <p style="color: {'#00ff88' if corr.get('data_source') not in ['unavailable', None] else '#ff4444'}; margin: 4px 0 0 0; font-size: 0.7em;">
            📊 Data: {corr.get('data_source', 'unknown').upper()}
        </p>
    </div>
    """, unsafe_allow_html=True)


def main():
    """Main dashboard function."""
    load_dotenv()
    initialize_session_state()
    
    # Initialize landing page state
    if 'show_landing' not in st.session_state:
        st.session_state.show_landing = True
    
    # Check authentication
    if not is_logged_in() and not check_guest_access():
        # Show landing page first, then auth page on click
        if st.session_state.show_landing:
            display_landing_page()
            return
        else:
            display_auth_page()
            return
    
    # Load saved API keys for logged-in user
    load_user_api_keys()
    
    # Display user menu in sidebar
    display_user_menu()
    
    # Header
    st.markdown('<h1 class="main-header">🎯 NiftySense AI</h1>', unsafe_allow_html=True)
    
    # Disclaimer
    st.markdown("""
    <div class="disclaimer">
        ⚠️ <strong>DISCLAIMER:</strong> This tool is for educational and analytical purposes only. 
        It does not constitute financial advice. Always do your own research before making investment decisions.
    </div>
    """, unsafe_allow_html=True)
    
    # Create tabs - Admin gets extra tabs
    view_mode = get_view_mode()
    if view_mode == 'admin' and is_admin():
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📊 Analysis", "🤖 Agentic", "⚙️ Trading Rules", "📚 Learning", "📔 Journal", "🔧 Admin"])
    else:
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Analysis", "🤖 Agentic", "⚙️ Trading Rules", "📚 Learning", "📔 Journal"])
        tab6 = None
    
    with tab1:
        display_analysis_tab()
    
    with tab2:
        display_agentic_tab()
    
    with tab3:
        display_rules_tab()
    
    with tab4:
        display_learning_tab()
    
    with tab5:
        display_trade_journal()
    
    # Admin tab (only if available)
    if tab6 is not None:
        with tab6:
            display_admin_tab()



def display_analysis_tab():
    """Display main analysis tab."""
    # Sidebar content
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # Analysis Mode Toggle
        st.subheader("Analysis Mode")
        mode = st.radio(
            "Select Mode:",
            options=["rule_based", "llm", "hybrid"],
            format_func=lambda x: {
                "rule_based": "📋 Rule-Based",
                "llm": "🤖 LLM-Powered",
                "hybrid": "🔀 Hybrid (LLM + Rules)"
            }[x],
            index=["rule_based", "llm", "hybrid"].index(st.session_state.analysis_mode),
            help="Rule-Based: Uses configurable trading rules\nLLM: Uses AI for analysis\nHybrid: AI with rule fallback"
        )
        st.session_state.analysis_mode = mode
        
        # LLM Configuration (only show if LLM mode selected)
        if mode in ["llm", "hybrid"]:
            st.subheader("LLM Configuration")
            llm_provider = st.selectbox("Provider", ["Google Gemini", "OpenAI", "Groq"])
            
            # Provider name mapping
            provider_internal_map = {
                'Google Gemini': 'google_gemini',
                'OpenAI': 'openai',
                'Groq': 'groq'
            }
            internal_provider = provider_internal_map[llm_provider]
            
            # Get saved key for current user
            from dashboard.components import get_current_user, get_auth_manager
            user = get_current_user()
            saved_key = None
            if user:
                auth_manager = get_auth_manager()
                saved_key = auth_manager.get_api_key(user.id, internal_provider)
            
            # Use saved key as default if available
            default_key = saved_key or st.session_state.get(f'api_key_{llm_provider}', '')
            
            # Use specific key for each provider to persist values
            api_key = st.text_input(
                "API Key", 
                value=default_key,
                type="password",
                key=f"api_key_{llm_provider}"
            )
            
            # Show save/delete buttons if user is logged in
            if user:
                col1, col2 = st.columns(2)
                with col1:
                    if api_key and st.button("💾 Save Key", key=f"save_{llm_provider}", use_container_width=True):
                        success, msg = auth_manager.save_api_key(user.id, internal_provider, api_key)
                        if success:
                            st.success("✅ Key saved!")
                        else:
                            st.error(msg)
                
                with col2:
                    if saved_key and st.button("🗑️ Delete", key=f"del_{llm_provider}", use_container_width=True):
                        success, msg = auth_manager.delete_api_key(user.id, internal_provider)
                        if success:
                            st.session_state[f'api_key_{llm_provider}'] = ''
                            st.success("Key removed")
                            st.rerun()
                
                if saved_key:
                    st.caption("✅ Key saved to your account")
            else:
                st.caption("👁️ Guest mode - keys won't persist")
            
            if not api_key:
                st.warning("⚠️ API key required for LLM mode")
        else:
            llm_provider = None
            api_key = None
        
        st.divider()
        
        # Actions
        st.subheader("Actions")
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.session_state.nifty_data = None
            st.rerun()
        
        if st.button("📊 Run Full Analysis", type="primary", use_container_width=True):
            with st.spinner("Running multi-agent analysis..."):
                run_analysis(mode, api_key, llm_provider)
        
        st.divider()
        
        # Mode indicator
        st.subheader("📈 Current Mode")
        if mode == "rule_based":
            st.info("📋 Using configurable trading rules")
        elif mode == "llm":
            st.info("🤖 Using LLM-powered analysis")
        else:
            st.info("🔀 Hybrid: LLM with rule fallback")
    
    # Main content
    display_market_overview()
    
    # Market Context: Regime, Calendar Warnings, Expiry
    display_market_context()
    
    st.divider()
    
    if st.session_state.analysis_result:
        # Confluence Score (1W vs 1M alignment)
        display_confluence_score(st.session_state.analysis_result)
        
        # Trade Quality and Strategy Mode (NEW)
        display_trade_quality_and_strategy(st.session_state.analysis_result)
        
        # Pullback Entry Zones (NEW)
        display_pullback_entry(st.session_state.analysis_result)
        
        # FII/DII Institutional Flow (NEW)
        display_fii_dii_flow(st.session_state.analysis_result)
        
        # Gap Pattern Analysis (NEW)
        display_gap_analysis(st.session_state.analysis_result)
        
        # Index Correlation (NEW)
        display_index_correlation(st.session_state.analysis_result)
        
        st.subheader("🎯 Multi-Timeframe Predictions")
        display_multi_timeframe_results(st.session_state.analysis_result)
        
        # Display agent reasoning (collapsed)
        with st.expander("🤖 Agent Details (Debug View)"):
             st.json(st.session_state.analysis_result['timeframes'])
    else:
        st.info("👆 Click 'Run Full Analysis' in the sidebar to generate predictions")
    
    # Charts section
    if st.session_state.nifty_data is not None:
        st.subheader("📊 Price Charts")
        display_charts()
    
    # Analysis details
    if st.session_state.analysis_result:
        st.subheader("🤖 Agent Analysis Details")
        display_agent_details()


def display_rules_tab():
    """Display and manage trading rules."""
    st.header("⚙️ Trading Rules Configuration")
    
    rules_engine = st.session_state.rules_engine
    
    # Mode explanation
    st.info("""
    **Trading Rules** are used in Rule-Based and Hybrid modes.
    Each rule defines conditions that trigger bullish or bearish signals.
    You can enable/disable rules and add custom rules based on your experience.
    """)
    
    # Rule categories
    col1, col2 = st.columns([1, 3])
    
    with col1:
        category = st.selectbox(
            "Filter by Category",
            options=["all", "technical", "sentiment", "pattern", "global", "custom"],
            format_func=lambda x: x.title()
        )
        
        st.divider()
        
        # Add new rule button
        if st.button("➕ Add Custom Rule", use_container_width=True):
            st.session_state.show_add_rule = True
        
        if st.button("🔄 Reset to Defaults", use_container_width=True):
            rules_engine.reset_to_defaults()
            st.success("Rules reset to defaults!")
            st.rerun()
    
    with col2:
        # Get rules
        if category == "all":
            rules = rules_engine.get_all_rules()
        else:
            rules = rules_engine.get_rules_by_category(category)
        
        # Display rules
        for rule in rules:
            display_rule_card(rule, rules_engine)
    
    # Add new rule form
    if st.session_state.get('show_add_rule', False):
        display_add_rule_form(rules_engine)


def display_rule_card(rule: Rule, engine: RulesEngine):
    """Display a single rule card with edit controls."""
    status_class = "rule-enabled" if rule.enabled else "rule-disabled"
    
    with st.container():
        col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
        
        with col1:
            # Rule name and description
            status = "✅" if rule.enabled else "⭕"
            builtin = "🔒" if rule.is_builtin else "✏️"
            st.markdown(f"**{status} {rule.name}** {builtin}")
            st.caption(rule.description)
            st.code(rule.condition, language=None)
        
        with col2:
            # Signal type
            signal_emoji = {"bullish": "🟢", "bearish": "🔴", "neutral": "🟡"}[rule.signal]
            st.markdown(f"**Signal:** {signal_emoji} {rule.signal.title()}")
        
        with col3:
            # Weight
            st.markdown(f"**Weight:** {rule.weight:.1f}")
        
        with col4:
            # Actions
            if rule.enabled:
                if st.button("Disable", key=f"disable_{rule.id}"):
                    engine.disable_rule(rule.id)
                    st.rerun()
            else:
                if st.button("Enable", key=f"enable_{rule.id}"):
                    engine.enable_rule(rule.id)
                    st.rerun()
            
            if not rule.is_builtin:
                if st.button("🗑️", key=f"delete_{rule.id}"):
                    engine.delete_rule(rule.id)
                    st.rerun()
        
        st.divider()


def display_add_rule_form(engine: RulesEngine):
    """Display form to add a new custom rule."""
    st.subheader("➕ Add Custom Rule")
    
    with st.form("add_rule_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("Rule Name", placeholder="My Custom Rule")
            category = st.selectbox("Category", ["custom", "technical", "sentiment"])
            condition = st.text_input(
                "Condition",
                placeholder="rsi < 25",
                help="Examples: 'rsi < 30', 'price > sma_50', 'sentiment_score > 0.5'"
            )
        
        with col2:
            description = st.text_area("Description", placeholder="Describe what this rule does")
            signal = st.selectbox("Signal", ["bullish", "bearish", "neutral"])
            weight = st.slider("Weight", 0.1, 1.0, 0.5, 0.1)
        
        st.markdown("""
        **Condition Syntax Help:**
        - Use operators: `<`, `>`, `<=`, `>=`, `==`, `!=`
        - Available variables: `rsi`, `price`, `sma_20`, `sma_50`, `sma_200`, `macd`, `macd_signal`, `bb_upper`, `bb_lower`, `atr_percent`, `daily_change`, `sentiment_score`
        - Example: `rsi < 25` triggers when RSI is below 25
        - Example: `price > sma_200` triggers when price is above 200-day SMA
        """)
        
        submitted = st.form_submit_button("Add Rule")
        
        if submitted:
            if name and condition:
                try:
                    rule_id = f"custom_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    new_rule = Rule(
                        id=rule_id,
                        name=name,
                        description=description or f"Custom rule: {condition}",
                        category=category,
                        condition=condition,
                        signal=signal,
                        weight=weight,
                        enabled=True,
                        is_builtin=False
                    )
                    engine.add_rule(new_rule)
                    st.success(f"✅ Rule '{name}' added successfully!")
                    st.session_state.show_add_rule = False
                    st.rerun()
                except Exception as e:
                    st.error(f"Error adding rule: {e}")
            else:
                st.warning("Please fill in Name and Condition")
    
    if st.button("Cancel"):
        st.session_state.show_add_rule = False
        st.rerun()


def display_learning_tab():
    """Display trading education and learning insights."""
    from dashboard.components.education_ui import render_education_tab
    
    # Get current data for live interpretation
    nifty_data = st.session_state.get('nifty_data')
    technical_summary = None
    
    # Extract technical summary if analysis has been run
    if st.session_state.analysis_result:
        # Try to get technical summary from any timeframe
        timeframes = st.session_state.analysis_result.get('timeframes', {})
        for tf_key in ['1w', '1m', '1d']:
            if tf_key in timeframes:
                agent_responses = timeframes[tf_key].get('agent_responses', {})
                planner = agent_responses.get('planner', {})
                if 'technical' in planner:
                    technical_summary = planner['technical']
                    break
    
    # Render the education tab
    render_education_tab(nifty_data, technical_summary)
    
    # Also show system accuracy at the bottom (original content)
    st.divider()
    st.subheader("📊 System Learning & Accuracy")
    
    if st.session_state.analysis_result:
        feedback = st.session_state.analysis_result.get('agent_responses', {}).get('feedback', {}).get('response', {})
        
        col1, col2 = st.columns(2)
        
        with col1:
            metrics = feedback.get('overall_metrics', {})
            if metrics:
                st.metric("Total Predictions", metrics.get('total_predictions', 0))
                st.metric("Accuracy Rate", f"{metrics.get('accuracy_rate', 'N/A')}%")
                st.metric("Avg Confidence", f"{metrics.get('average_confidence', 'N/A')}%")
            else:
                st.info("No accuracy data yet")
        
        with col2:
            insights = feedback.get('recent_insights', [])
            if insights:
                st.markdown("**💡 Recent Insights**")
                for insight in insights[:5]:
                    with st.expander(f"{insight.get('type', '').title()}: {insight.get('title', '')[:40]}"):
                        for rec in insight.get('recommendations', []):
                            st.markdown(f"• {rec}")
            else:
                st.info("No insights generated yet")
    else:
        st.info("Run an analysis to see system accuracy metrics")


def display_agentic_tab():
    """Display agentic intelligence status and event log."""
    from dashboard.components import (
        render_agentic_status_panel,
        render_agentic_explainer
    )
    
    st.header("🤖 Agentic Intelligence")
    
    # Explainer section
    render_agentic_explainer()
    
    # Main status panel
    render_agentic_status_panel()


def display_admin_tab():

    """Display admin dashboard tab."""
    from dashboard.components import get_current_user, get_auth_manager
    
    st.header("🔧 Admin Dashboard")
    
    user = get_current_user()
    if not user or not user.is_admin():
        st.error("Access denied")
        return
    
    # Admin sub-tabs
    admin_tab1, admin_tab2, admin_tab3, admin_tab4 = st.tabs(["👥 Users", "⚙️ System", "🧠 Memory", "🤖 LLM Debug"])
    
    with admin_tab1:
        st.subheader("👥 User Management")
        auth_manager = get_auth_manager()
        users = auth_manager.get_all_users()
        
        # User stats
        counts = auth_manager.get_user_count()
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Users", len(users))
        col2.metric("Admins", counts.get('admin', 0) + counts.get('super_admin', 0))
        col3.metric("Regular Users", counts.get('user', 0))
        
        # User list
        st.divider()
        for u in users:
            with st.expander(f"{'👑' if u.is_super_admin() else '🔧' if u.is_admin() else '👤'} {u.username}"):
                st.write(f"**Email:** {u.email}")
                st.write(f"**Role:** {u.role.replace('_', ' ').title()}")
                st.write(f"**Status:** {'Active' if u.is_active else 'Inactive'}")
                st.write(f"**Created:** {u.created_at[:10]}")
                
                if user.is_super_admin() and u.id != user.id:
                    col1, col2 = st.columns(2)
                    if u.role == 'user' and col1.button(f"Promote to Admin##{u.id}"):
                        success, msg = auth_manager.promote_to_admin(u.id, user)
                        if success:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    
                    if u.is_active and col2.button(f"Deactivate##{u.id}"):
                        success, msg = auth_manager.deactivate_user(u.id, user)
                        if success:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
    
    with admin_tab2:
        st.subheader("⚙️ System Settings")
        
        # LLM Configuration
        st.markdown("### LLM Provider")
        st.info("LLM settings are configured per-session in the sidebar.")
        
        # Rules Engine Stats
        st.markdown("### Trading Rules")
        rules_engine = st.session_state.rules_engine
        all_rules = rules_engine.get_all_rules()
        enabled_rules = [r for r in all_rules if r.enabled]
        st.metric("Total Rules", len(all_rules))
        st.metric("Enabled Rules", len(enabled_rules))
    
    with admin_tab3:
        st.subheader("🧠 RAG Memory")
        
        try:
            from src.memory import MarketMemory
            memory = MarketMemory()
            st.metric("Stored Experiences", memory.count())
            
            if st.button("🗑️ Clear Memory", type="secondary"):
                # Note: This would need a clear method in MarketMemory
                st.warning("Memory clear not implemented yet")
        except Exception as e:
            st.error(f"Memory system error: {e}")
    
    with admin_tab4:
        from dashboard.components.llm_debug_ui import render_llm_debug_panel
        render_llm_debug_panel()

def display_market_overview():
    """Display market overview section."""
    st.subheader("📈 Market Overview")
    
    try:
        if st.session_state.nifty_data is None:
            with st.spinner("Fetching market data..."):
                nifty_fetcher = NiftyFetcher()
                st.session_state.nifty_data = nifty_fetcher.fetch()
                st.session_state.last_refresh = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        df = st.session_state.nifty_data
        
        nifty_fetcher = NiftyFetcher()
        current = nifty_fetcher.get_current_price()
        summary = nifty_fetcher.get_summary(df)
        
        # Display metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "NIFTY 50",
                f"{current['current_price']:,.2f}",
                f"{current['change']:+.2f} ({current['change_percent']:+.2f}%)"
            )
        
        with col2:
            st.metric("Week Change", f"{summary['week_change']:+.2f}%")
        
        with col3:
            st.metric("Month Change", f"{summary['month_change']:+.2f}%")
        
        with col4:
            st.metric("YTD Change", f"{summary['ytd_change']:+.2f}%")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("52W High", f"{summary['52_week_high']:,.2f}")
        
        with col2:
            st.metric("52W Low", f"{summary['52_week_low']:,.2f}")
        
        with col3:
            st.metric("Volatility", f"{summary['volatility']:.2f}%")
        
        with col4:
            # Enhanced volume display with interpretation
            avg_vol = summary['avg_volume']
            today_vol = df['Volume'].iloc[-1] if 'Volume' in df.columns else avg_vol
            
            # Calculate relative volume
            rel_volume = today_vol / avg_vol if avg_vol > 0 else 1.0
            
            # Determine interpretation
            if rel_volume >= 1.5:
                vol_delta = "High conviction ✅"
            elif rel_volume >= 0.8:
                vol_delta = "Normal activity"  
            else:
                vol_delta = "Low conviction ⚠️"
            
            st.metric(
                "Today's Volume",
                f"{rel_volume:.2f}x avg",
                delta=vol_delta
            )
        
    except Exception as e:
        st.error(f"Error fetching market data: {str(e)}")


def display_prediction_card():
    """Display the prediction card."""
    result = st.session_state.analysis_result
    if not result:
        return
    
    prediction = result.get('final_prediction', {})
    confidence = result.get('final_confidence', 0)
    
    direction = prediction.get('direction', 'neutral')
    emoji = get_direction_emoji(direction)
    
    st.markdown(f"### {emoji} Prediction: **{direction.upper()}**")
    
    fig = create_confidence_gauge(confidence)
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("**Target Range (1 Month):**")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Low", f"₹{prediction.get('target_price_low', 0):,.0f}")
    with col2:
        st.metric("High", f"₹{prediction.get('target_price_high', 0):,.0f}")
    
    st.metric("Expected Change", f"{prediction.get('expected_change_percent', 0):+.2f}%")
    
    st.markdown("**Key Factors:**")
    for factor in prediction.get('supporting_factors', [])[:3]:
        st.markdown(f"✅ {factor}")
    
    st.markdown("**Risks:**")
    for risk in prediction.get('risk_factors', [])[:2]:
        st.markdown(f"⚠️ {risk}")


def display_charts():
    """Display price and indicator charts."""
    if st.session_state.nifty_data is None:
        return
    
    df = st.session_state.nifty_data.copy()
    
    analyzer = TechnicalAnalyzer(df)
    df = analyzer.df
    
    fig = create_price_chart(df.tail(90))
    st.plotly_chart(fig, use_container_width=True)
    
    fig = create_indicator_chart(df.tail(90))
    st.plotly_chart(fig, use_container_width=True)


def display_agent_details():
    """Display detailed agent responses."""
    result = st.session_state.analysis_result
    if not result:
        return
    
    agent_responses = result.get('agent_responses', {})
    
    col1, col2 = st.columns(2)
    
    with col1:
        display_agent_response("Planner Agent", agent_responses.get('planner', {}), "📋")
        display_agent_response("Backtester Agent", agent_responses.get('backtester', {}), "🔬")
    
    with col2:
        display_agent_response("Validator Agent", agent_responses.get('validator', {}), "✅")
        display_agent_response("Feedback Agent", agent_responses.get('feedback', {}), "🔄")
    
    st.text_area(
        "📝 Executive Summary",
        result.get('summary', 'No summary available'),
        height=200
    )


def run_analysis(mode: str, api_key: str = None, provider: str = None):
    """Run the full multi-agent analysis."""
    try:
        llm_client = None
        if mode in ["llm", "hybrid"] and api_key:
            if provider == "Google Gemini":
                from langchain_google_genai import ChatGoogleGenerativeAI
                llm_client = ChatGoogleGenerativeAI(
                    model="gemini-1.5-flash",
                    google_api_key=api_key
                )
                # Track LLM mode
                from src.llm import get_llm_logger
                get_llm_logger().set_mode_info("Google Gemini", "gemini-1.5-flash")
            elif provider == "OpenAI":
                from langchain_openai import ChatOpenAI
                llm_client = ChatOpenAI(
                    model="gpt-4-turbo-preview",
                    openai_api_key=api_key
                )
                # Track LLM mode
                from src.llm import get_llm_logger
                get_llm_logger().set_mode_info("OpenAI", "gpt-4-turbo-preview")
            elif provider == "Groq":
                from langchain_groq import ChatGroq
                llm_client = ChatGroq(
                    model_name="llama-3.3-70b-versatile",
                    groq_api_key=api_key,
                    temperature=0.3
                )
                # Track LLM mode
                from src.llm import get_llm_logger
                get_llm_logger().set_mode_info("Groq", "llama-3.3-70b-versatile")
        else:
            # Clear LLM mode info for rule-based
            from src.llm import get_llm_logger
            get_llm_logger().clear_mode_info()
        
        # Fetch all data
        nifty_fetcher = NiftyFetcher()
        global_fetcher = GlobalMarketsFetcher()
        news_fetcher = NewsFetcher()
        
        nifty_df = nifty_fetcher.fetch()
        nifty_current = nifty_fetcher.get_current_price()
        global_markets = global_fetcher.get_summary()
        news = news_fetcher.fetch()
        
        # Run analysis
        tech_analyzer = TechnicalAnalyzer(nifty_df)
        pattern_analyzer = PatternRecognition(nifty_df)
        sentiment_analyzer = SentimentAnalyzer()
        
        # Create market context
        context = MarketContext(
            nifty_price=nifty_current['current_price'],
            nifty_change_percent=nifty_current['change_percent'],
            technical_summary=tech_analyzer.get_summary(),
            pattern_summary=pattern_analyzer.get_summary(),
            sentiment_summary=sentiment_analyzer.analyze_news_items(news),
            global_markets=global_markets,
            news_headlines=[item.title for item in news[:10]]
        )
        
        # Run orchestrator with mode
        orchestrator = AgentOrchestrator(llm_client, mode=mode)
        orchestrator.set_historical_data(nifty_df)
        
        result = orchestrator.run_full_analysis(context)
        
        st.session_state.analysis_result = result
        st.session_state.nifty_data = nifty_df
        st.success("✅ Analysis complete!")
        st.rerun()
        
    except Exception as e:
        st.error(f"Error running analysis: {str(e)}")
        import traceback
        st.code(traceback.format_exc())


if __name__ == "__main__":
    main()
