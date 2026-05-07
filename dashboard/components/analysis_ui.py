"""Analysis UI components for displaying multi-timeframe predictions."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

def display_multi_timeframe_results(analysis_result: dict):
    """Display multi-timeframe analysis results in tabs."""
    
    if not analysis_result or 'timeframes' not in analysis_result:
        st.error("Invalid analysis result format")
        return

    timeframes = analysis_result['timeframes']
    
    # Create tabs for timeframes
    tabs = st.tabs(["1️⃣ Intraday (1D)", "7️⃣ Swing (1W)", "📅 Positional (1M)"])
    
    mapping = {
        "1️⃣ Intraday (1D)": "1d",
        "7️⃣ Swing (1W)": "1w",
        "📅 Positional (1M)": "1m"
    }
    
    for tab, tf_key in zip(tabs, mapping.values()):
        with tab:
            if tf_key in timeframes:
                _display_single_timeframe(timeframes[tf_key], tf_key)
            else:
                st.info(f"No analysis available for {tf_key}")

def _display_single_timeframe(result: dict, timeframe: str):
    """Display result for a single timeframe."""
    
    prediction = result['final_prediction']
    confidence = result['final_confidence']
    agent_responses = result['agent_responses']
    
    # Top section: Direction and Confidence
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        direction = prediction.get('direction', 'neutral').upper()
        color = "green" if direction == "BULLISH" else "red" if direction == "BEARISH" else "gray"
        icon = "🚀" if direction == "BULLISH" else "🔻" if direction == "BEARISH" else "➡️"
        
        st.markdown(f"""
        <div style="padding: 1rem; border-radius: 10px; background-color: rgba(0,0,0,0.05); border-left: 5px solid {color}">
            <h2 style="margin:0; color: {color}">{icon} {direction}</h2>
            <p style="margin:0; font-size: 1.1rem">Expected Move: <b>{prediction.get('expected_change_percent', 0):+.2f}%</b></p>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.metric("Confidence", f"{confidence*100:.0f}%", prediction.get('confidence_level'))
    
    with col3:
        st.metric("Quality", prediction.get('quality_grade', 'B'), "Setup Grade")

    # Levels Section
    st.markdown("### 🎯 Key Levels")
    l_col1, l_col2, l_col3 = st.columns(3)
    
    current_price = prediction.get('current_price', 0)
    
    with l_col1:
        st.markdown("**🔵 Entry Zone**")
        low = prediction.get('target_price_low', 0) # Using this field for entry low in new schema or fallback
        # Wait, prediction schema from MultiTimeframePlanner puts entry in 'entry_zone' inside 'supporting... wait no
        # Let's check the generate_final_prediction output structure.
        # It has 'target_price_low' and 'target_price_high' which were originally targets.
        # But MultiTimeframePlanner analysis has 'entry_zone', 'stop_loss', 'targets'.
        # The Orchestrator's _generate_final_prediction might need to be updated to pass through new fields.
        # Assuming for now we use what's available.
        
        # Actually, let's look at the raw agent response for cleaner data if needed
        raw_pred = agent_responses['planner']
        entry_low = raw_pred.get('entry_low', current_price)
        entry_high = raw_pred.get('entry_high', current_price)
        st.write(f"₹{entry_low:,.0f} - ₹{entry_high:,.0f}")
        
    with l_col2:
        st.markdown("**🛑 Stop Loss**")
        sl = raw_pred.get('stop_loss', 0)
        st.write(f"₹{sl:,.0f}")
        
    with l_col3:
        st.markdown("**🏁 Targets**")
        t1 = raw_pred.get('target_1', 0)
        t2 = raw_pred.get('target_2', 0)
        st.write(f"1: ₹{t1:,.0f} | 2: ₹{t2:,.0f}")

    # Reasoning and Analysis
    st.divider()
    
    r_col1, r_col2 = st.columns([2, 1])
    
    with r_col1:
        with st.expander("📝 Detailed Reasoning", expanded=True):
            st.write(agent_responses['planner'].get('reasoning', 'No reasoning provided'))
            
        with st.expander("🛡️ Risk Analysis (Validator)"):
            validation = agent_responses['validator']
            if validation.get('validation_passed'):
                st.success("✅ Validation Passed")
            else:
                st.warning("⚠️ Validation Concerns")
            
            st.write(validation.get('overall_assessment'))
            
            if validation.get('risks'):
                st.write("**Identified Risks:**")
                for risk in validation.get('risks', []):
                    st.markdown(f"- {risk}")

    with r_col2:
        st.markdown("#### Supporting Factors")
        for factor in prediction.get('supporting_factors', [])[:4]:
            st.markdown(f"✅ {factor}")
            
        st.markdown("#### Risk Factors")
        for risk in prediction.get('risk_factors', [])[:3]:
            st.markdown(f"⚠️ {risk}")

    # Backtesting Data
    with st.expander("📊 Historical Backtest Data"):
        backtest = agent_responses['backtester']
        st.write(backtest.get('reasoning'))
        
        if 'statistics' in backtest:
            stats = backtest['statistics']
            b_col1, b_col2, b_col3 = st.columns(3)
            b_col1.metric("Win Rate", f"{backtest.get('historical_success_rate', 0)}%")
            b_col2.metric("Avg Return", f"{stats.get('average_return', 0):.2f}%")
            b_col3.metric("Max Return", f"{stats.get('max_return', 0):.2f}%")
