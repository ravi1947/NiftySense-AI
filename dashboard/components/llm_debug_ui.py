"""LLM Debug Panel UI component for Super Admin."""

import streamlit as st
from typing import Optional


def render_llm_debug_panel():
    """
    Render LLM Debug Panel for Super Admin.
    
    Shows:
    - LLM mode status (active/inactive)
    - Provider and model info
    - Request/Response logs
    - Statistics
    """
    from src.llm import get_llm_logger
    
    st.markdown("## 🔧 LLM Debug Panel")
    st.caption("Monitor LLM requests and responses for debugging")
    
    llm_logger = get_llm_logger()
    stats = llm_logger.get_stats()
    
    # Status banner
    if stats['is_llm_active']:
        st.success(f"🟢 **LLM Mode Active** | Provider: `{stats['current_provider']}` | Model: `{stats['current_model']}`")
    else:
        st.warning("🔴 **Rule-Based Mode** | LLM is not active")
    
    # Statistics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Requests", stats['total_requests'])
    with col2:
        st.metric("Successful", stats['successful_requests'], delta_color="normal")
    with col3:
        st.metric("Failed", stats['failed_requests'], delta_color="inverse" if stats['failed_requests'] > 0 else "off")
    with col4:
        success_rate = f"{stats['success_rate']:.1f}%" if stats['total_requests'] > 0 else "N/A"
        st.metric("Success Rate", success_rate)
    
    st.divider()
    
    # Request logs
    st.markdown("### 📋 Recent LLM Requests")
    
    logs = llm_logger.get_recent_logs(limit=20)
    
    if not logs:
        st.info("No LLM requests recorded yet. Run an analysis in LLM or Hybrid mode to see logs.")
    else:
        for i, log in enumerate(logs):
            status_icon = "✅" if log.success else "❌"
            with st.expander(
                f"{status_icon} {log.agent_name} | {log.duration_ms}ms | {log.timestamp[:19]}",
                expanded=(i == 0)  # Expand first log
            ):
                # Metadata row
                meta_col1, meta_col2, meta_col3 = st.columns(3)
                with meta_col1:
                    st.markdown(f"**Provider:** `{log.provider}`")
                with meta_col2:
                    st.markdown(f"**Model:** `{log.model}`")
                with meta_col3:
                    st.markdown(f"**Duration:** `{log.duration_ms}ms`")
                
                if log.error:
                    st.error(f"**Error:** {log.error}")
                
                # Request/Response tabs
                tab1, tab2 = st.tabs(["📤 Request (Prompt)", "📥 Response"])
                
                with tab1:
                    st.code(log.full_prompt[:2000] + ("..." if len(log.full_prompt) > 2000 else ""), language="text")
                
                with tab2:
                    if log.full_response:
                        st.code(log.full_response[:2000] + ("..." if len(log.full_response) > 2000 else ""), language="json")
                    else:
                        st.warning("No response (request failed)")
    
    # Clear logs button
    st.divider()
    if st.button("🗑️ Clear All Logs", type="secondary"):
        llm_logger.clear_logs()
        st.success("Logs cleared!")
        st.rerun()


def render_llm_status_badge():
    """Render a compact LLM status badge for sidebar."""
    from src.llm import get_llm_logger
    
    llm_logger = get_llm_logger()
    stats = llm_logger.get_stats()
    
    if stats['is_llm_active']:
        st.sidebar.success(f"🤖 LLM: {stats['current_provider']}")
    else:
        st.sidebar.warning("📋 Rule-Based Mode")
    
    if stats['total_requests'] > 0:
        st.sidebar.caption(f"LLM calls: {stats['total_requests']} ({stats['success_rate']:.0f}% success)")
