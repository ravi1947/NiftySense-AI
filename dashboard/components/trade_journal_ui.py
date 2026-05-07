"""Trade Journal Dashboard UI Component.

Provides the Trade Journal tab with:
- Trade entry form
- Open positions with live prices
- Trade history
- Performance statistics
"""

import streamlit as st
from datetime import datetime
from typing import Optional
import pandas as pd

# Import trade journal database
try:
    from src.trading.trade_journal_db import TradeJournalDB, Trade, Segment, Direction
    HAS_JOURNAL = True
except ImportError:
    HAS_JOURNAL = False

# Import price fetcher for real-time prices
try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False

# Import visualization libraries
try:
    import plotly.express as px
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False


# Symbol to Yahoo Finance ticker mapping
SYMBOL_MAP = {
    "NIFTY": "^NSEI",
    "BANKNIFTY": "^NSEBANK",
    "NIFTY50": "^NSEI",
    "SENSEX": "^BSESN",
}


def get_current_price(symbol: str) -> Optional[float]:
    """Fetch current price for a symbol.
    
    Handles complex symbols like 'NIFTY FEB 25000 CE' by extracting base symbol.
    """
    if not HAS_YFINANCE:
        return None
    
    # Extract base symbol from complex names (e.g., "NIFTY FEB 25000 CE" -> "NIFTY")
    base_symbol = symbol.split()[0].upper() if symbol else symbol
    
    try:
        ticker_symbol = SYMBOL_MAP.get(base_symbol, f"{base_symbol}.NS")
        ticker = yf.Ticker(ticker_symbol)
        hist = ticker.history(period="1d")
        if not hist.empty:
            return round(hist['Close'].iloc[-1], 2)
    except Exception as e:
        print(f"⚠️ Could not fetch price for {symbol} (tried {base_symbol}): {e}")
    return None


def display_trade_journal():
    """Main trade journal display function."""
    if not HAS_JOURNAL:
        st.error("Trade Journal module not available. Check imports.")
        return
    
    st.header("📔 Trade Journal")
    st.caption("Log your trades, track P&L, and improve AI predictions")
    
    # Initialize database
    journal = TradeJournalDB()
    
    # Create tabs for different sections
    tab1, tab2, tab3, tab4 = st.tabs([
        "📝 Log Trade", 
        "📊 Open Positions", 
        "📈 Trade History",
        "🏆 Performance"
    ])
    
    with tab1:
        display_trade_entry_form(journal)
    
    with tab2:
        display_open_positions(journal)
    
    with tab3:
        display_trade_history(journal)
    
    with tab4:
        display_performance_stats(journal)


def display_trade_entry_form(journal: 'TradeJournalDB'):
    """Display form for logging new trades."""
    st.subheader("Log New Trade")
    
    with st.form("new_trade_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        
        with col1:
            segment = st.selectbox(
                "Segment",
                options=["STOCK", "FUTURE"],
                help="Select trading segment"
            )
            
            entity = st.text_input(
                "Symbol",
                placeholder="NIFTY, BANKNIFTY, RELIANCE...",
                help="Enter the trading symbol"
            ).upper()
            
            direction = st.radio(
                "Direction",
                options=["LONG", "SHORT"],
                horizontal=True
            )
        
        with col2:
            entry_price = st.number_input(
                "Entry Price",
                min_value=0.0,
                step=0.05,
                format="%.2f"
            )
            
            quantity = st.number_input(
                "Quantity",
                min_value=1,
                value=1,
                step=1
            )
            
            lot_size = st.number_input(
                "Lot Size",
                min_value=1,
                value=50 if segment == "FUTURE" else 1,
                step=1,
                help="Contract size for futures, 1 for stocks"
            )
        
        # Try to capture current AI prediction
        ai_prediction = None
        ai_confidence = None
        market_regime = None
        
        if 'analysis_result' in st.session_state and st.session_state.analysis_result:
            result = st.session_state.analysis_result
            try:
                # Get AI prediction from analysis
                if 'timeframes' in result and '1d' in result['timeframes']:
                    day_pred = result['timeframes']['1d'].get('prediction', {})
                    ai_prediction = day_pred.get('direction', 'NEUTRAL')
                    ai_confidence = day_pred.get('confidence', 0)
                
                # Get market regime
                if 'strategy_mode' in result:
                    market_regime = result['strategy_mode'].get('mode', 'UNKNOWN')
            except:
                pass
        
        submitted = st.form_submit_button("✅ Log Trade", use_container_width=True)
        
        if submitted:
            if not entity:
                st.error("Please enter a symbol")
            elif entry_price <= 0:
                st.error("Please enter a valid entry price")
            else:
                trade = Trade(
                    segment=segment,
                    entity=entity,
                    direction=direction,
                    entry_price=entry_price,
                    quantity=quantity,
                    lot_size=lot_size,
                    notes="",  # Notes added when closing trade
                    ai_prediction=ai_prediction,
                    ai_confidence=ai_confidence,
                    market_regime=market_regime,
                    status="OPEN"
                )
                
                trade_id = journal.create_trade(trade)
                st.success(f"✅ Trade logged! ID: {trade_id}")
                st.rerun()


def display_open_positions(journal: 'TradeJournalDB'):
    """Display open positions with live P&L."""
    st.subheader("Open Positions")
    
    open_trades = journal.get_open_trades()
    
    if not open_trades:
        st.info("No open positions. Log a trade to get started!")
        return
    
    # Fetch current prices and calculate unrealized P&L
    for trade in open_trades:
        current_price = get_current_price(trade.entity)
        unrealized_pnl = trade.calculate_pnl(current_price) if current_price else 0
        
        # Create position card with premium styling
        st.markdown('<div class="premium-card">', unsafe_allow_html=True)
        col1, col2, col3, col4, col5 = st.columns([2, 1, 1.5, 1.5, 1])
        
        with col1:
            direction_emoji = "🟢" if trade.direction == "LONG" else "🔴"
            st.markdown(f"**{direction_emoji} {trade.entity}**")
            st.caption(f"{trade.segment} • {trade.direction} • Qty: {trade.quantity}")
        
        with col2:
            st.metric("Entry", f"₹{trade.entry_price:,.0f}")
        
        with col3:
            if current_price:
                change = current_price - trade.entry_price
                st.metric("Current", f"₹{current_price:,.0f}", f"₹{change:+,.0f}")
            else:
                st.metric("Current", "N/A", "Manual →")
        
        with col4:
            if current_price:
                pnl_color = "green" if unrealized_pnl >= 0 else "red"
                st.markdown(f"""
                <div style="text-align: center;">
                    <p style="font-size: 0.8em; color: gray; margin: 0;">Unrealized P&L</p>
                    <h3 style="color: {pnl_color}; margin: 0;">₹{unrealized_pnl:,.0f}</h3>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.caption("Enter exit price")
        
        with col5:
            if st.button("Close", key=f"close_{trade.id}"):
                st.session_state[f'closing_trade_{trade.id}'] = True
        
        # Close trade dialog
        if st.session_state.get(f'closing_trade_{trade.id}', False):
            with st.expander("Close Trade", expanded=True):
                exit_price = st.number_input(
                    "Exit Price",
                    value=current_price or trade.entry_price,
                    key=f"exit_price_{trade.id}"
                )
                
                # Calculate preview P&L
                preview_pnl = trade.calculate_pnl(exit_price)
                pnl_color = "green" if preview_pnl >= 0 else "red"
                st.markdown(f"**Projected P&L:** <span style='color:{pnl_color}'>₹{preview_pnl:,.0f}</span>", unsafe_allow_html=True)
                
                # Notes for lessons learned
                notes = st.text_area(
                    "📝 Lessons Learned",
                    placeholder="What did you learn from this trade? What would you do differently?",
                    help="This note will be saved and used for AI training",
                    key=f"notes_{trade.id}"
                )
                
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("✅ Confirm Close", key=f"confirm_{trade.id}"):
                        closed_trade = journal.close_trade(trade.id, exit_price)
                        if notes:
                            journal.update_notes(trade.id, notes)
                        st.session_state[f'closing_trade_{trade.id}'] = False
                        st.success("Trade closed!")
                        st.rerun()
                with col_b:
                    if st.button("❌ Cancel", key=f"cancel_{trade.id}"):
                        st.session_state[f'closing_trade_{trade.id}'] = False
                        st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)  # Spacer


def display_trade_history(journal: 'TradeJournalDB'):
    """Display closed trade history in a dense, list-based view."""
    
    # --- CSS for Dense Layout & Sticky Note Look ---
    st.markdown("""
        <style>
            /* Tighten row spacing */
            .trade-row {
                padding: 8px 0;
                border-bottom: 1px solid #f0f2f6;
            }
            /* Adjust headers to match row padding */
            .trade-header {
                padding-bottom: 8px;
                border-bottom: 2px solid #e0e3e7;
                font-weight: 600;
                color: #555;
            }
            /* Make action buttons smaller and fit the dense row */
            .stButton button {
                padding: 4px 8px !important;
                font-size: 1.1em !important;
                line-height: 1 !important;
                min-height: 0px !important;
                border: none !important;
                background: transparent !important;
            }
            .stButton button:hover {
                background: #f0f2f6 !important;
            }
            /* Styling for badges and P&L */
            .badge-long { background-color: #e6f4ea; color: #137333; padding: 2px 6px; border-radius: 4px; font-weight: 600; font-size: 0.85em; }
            .badge-short { background-color: #fce8e6; color: #c5221f; padding: 2px 6px; border-radius: 4px; font-weight: 600; font-size: 0.85em; }
            .pnl-green { color: #00C851; font-weight: 700; }
            .pnl-red { color: #ff4444; font-weight: 700; }
            .secondary-text { color: #888; font-size: 0.85em; }
        </style>
    """, unsafe_allow_html=True)

    # --- 1. Get Data & Apply Filters ---
    all_closed_trades = journal.get_closed_trades(limit=200)
    if not all_closed_trades:
        st.info("No closed trades to display.")
        return

    # Controls & Filters (Compact layout)
    fc1, fc2, fc3 = st.columns([2, 1, 1])
    with fc1:
        search_query = st.text_input("Search", placeholder="Symbol...", label_visibility="collapsed")
    with fc2:
        filter_segment = st.selectbox("Segment", ["All", "STOCK", "FUTURE"], label_visibility="collapsed")
    with fc3:
        df_export = pd.DataFrame([t.to_dict() for t in all_closed_trades])
        csv = df_export.to_csv(index=False)
        st.download_button("📥 Export CSV", csv, "trades.csv", "text/csv", use_container_width=True)

    # Filter Logic
    filtered_trades = all_closed_trades
    if search_query:
        filtered_trades = [t for t in filtered_trades if search_query.upper() in t.entity]
    if filter_segment != "All":
        filtered_trades = [t for t in filtered_trades if t.segment == filter_segment]
    
    st.markdown("<br>", unsafe_allow_html=True)

    # --- 2. The Table Header ---
    # Define column proportions for perfect alignment
    col_props = [0.8, 1.2, 0.8, 1.5, 1, 0.8]

    h1, h2, h3, h4, h5, h6 = st.columns(col_props)
    h1.markdown("<div class='trade-header'>Date</div>", unsafe_allow_html=True)
    h2.markdown("<div class='trade-header'>Symbol</div>", unsafe_allow_html=True)
    h3.markdown("<div class='trade-header'>Side</div>", unsafe_allow_html=True)
    h4.markdown("<div class='trade-header'>Entry → Exit</div>", unsafe_allow_html=True)
    h5.markdown("<div class='trade-header'>P&L</div>", unsafe_allow_html=True)
    h6.markdown("<div class='trade-header'>Notes</div>", unsafe_allow_html=True) # Changed label to Notes

    # --- 3. The Dense Trade List ---
    if not filtered_trades:
        st.info("No trades found matching criteria.")
        return

    container_counter = 0
    for t in filtered_trades:
        container_counter += 1
        # Styling prep
        pnl = t.realized_pnl or 0
        pnl_class = "pnl-green" if pnl >= 0 else "pnl-red"
        dir_badge = f"<span class='badge-long'>LONG</span>" if t.direction == "LONG" else f"<span class='badge-short'>SHORT</span>"
        
        # Start Row container
        st.markdown(f"<div class='trade-row'>", unsafe_allow_html=True)
        r1, r2, r3, r4, r5, r6 = st.columns(col_props)
        
        with r1:
            date_str = t.exit_time.strftime("%d %b") if t.exit_time else "-"
            time_str = t.exit_time.strftime("%H:%M") if t.exit_time else ""
            st.markdown(f"{date_str} <span class='secondary-text'>{time_str}</span>", unsafe_allow_html=True)
        
        with r2:
             # Truncate very long symbols if necessary
            sym_disp = t.entity[:10] + "..." if len(t.entity) > 10 else t.entity
            st.markdown(f"**{sym_disp}**")
            
        with r3:
            st.markdown(dir_badge, unsafe_allow_html=True)
            
        with r4:
            st.markdown(f"{t.entry_price:,.0f} <span class='secondary-text'>→</span> {t.exit_price:,.0f}", unsafe_allow_html=True)
            
        with r5:
            st.markdown(f"<span class='{pnl_class}'>₹{pnl:,.0f}</span>", unsafe_allow_html=True)
            
        with r6:
            # Actions: Sticky Note Icon and Delete Icon positioned closely
            b1, b2 = st.columns([1, 1], gap="small")
            with b1:
                # Use a notepad/memo emoji for the "sticky note" look
                note_icon = "🗒️" if not t.notes else "📝" # Change icon if note exists
                if st.button(note_icon, key=f"note_{t.id}_{container_counter}", help="View/Edit Notes"):
                    st.session_state[f'edit_mode_{t.id}'] = not st.session_state.get(f'edit_mode_{t.id}')
            with b2:
                if st.button("🗑️", key=f"del_{t.id}_{container_counter}", help="Delete Trade"):
                    st.session_state[f'del_confirm_{t.id}'] = True
        
        st.markdown("</div>", unsafe_allow_html=True) # End Row container

        # --- Expanded Section (Notes or Delete Confirm) ---
        # This opens *between* the dense rows
        if st.session_state.get(f'edit_mode_{t.id}', False):
            with st.container():
                st.markdown(f"""<div style="background-color: #fffbe6; padding: 15px; border-left: 4px solid #ffd700; margin: 5px 0;">
                                <small style="color:#666;">Sticky Note for {t.entity}</small>""", unsafe_allow_html=True)
                
                new_note = st.text_area("Content", value=t.notes or "", height=100, label_visibility="collapsed", key=f"ta_{t.id}")
                
                sc1, sc2 = st.columns([1, 5])
                with sc1:
                    if st.button("💾 Save", key=f"save_{t.id}"):
                        journal.update_notes(t.id, new_note)
                        st.session_state[f'edit_mode_{t.id}'] = False
                        st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)

        if st.session_state.get(f'del_confirm_{t.id}', False):
            with st.container():
                st.markdown(f"""<div style="background-color: #fce8e6; padding: 10px; margin: 5px 0; border-radius: 4px;">
                                <strong style="color: #c5221f;">Delete this trade on {t.entity}?</strong></div>""", unsafe_allow_html=True)
                dc1, dc2 = st.columns([1, 5])
                with dc1:
                    if st.button("Yes, Delete", key=f"yd_{t.id}", type="primary"):
                        journal.delete_trade(t.id)
                        st.session_state[f'del_confirm_{t.id}'] = False
                        st.rerun()
                with dc2:
                    if st.button("Cancel", key=f"nd_{t.id}"):
                        st.session_state[f'del_confirm_{t.id}'] = False
                        st.rerun()
    """Display closed trade history."""
    st.subheader("Trade History")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        filter_segment = st.selectbox("Segment", ["All", "STOCK", "FUTURE"], key="hist_segment")
    with col2:
        filter_result = st.selectbox("Result", ["All", "Winners", "Losers"], key="hist_result")
    with col3:
        limit = st.selectbox("Show", [10, 25, 50, 100], key="hist_limit")
    
    closed_trades = journal.get_closed_trades(limit=limit)
    
    if not closed_trades:
        st.info("No closed trades yet.")
        return
    
    # Apply filters
    filtered_trades = closed_trades
    if filter_segment != "All":
        filtered_trades = [t for t in filtered_trades if t.segment == filter_segment]
    if filter_result == "Winners":
        filtered_trades = [t for t in filtered_trades if t.realized_pnl and t.realized_pnl > 0]
    elif filter_result == "Losers":
        filtered_trades = [t for t in filtered_trades if t.realized_pnl and t.realized_pnl < 0]
    
    # Display as compact table with actions
    if filtered_trades:
        # Build table data
        data = []
        for t in filtered_trades:
            pnl_display = f"₹{t.realized_pnl:,.0f}" if t.realized_pnl else "-"
            has_note = "📝" if t.notes else ""
            data.append({
                "Date": t.exit_time.strftime("%m/%d") if t.exit_time else "",
                "Symbol": t.entity[:12],  # Truncate long names
                "Dir": "L" if t.direction == "LONG" else "S",
                "Entry": f"{t.entry_price:,.0f}",
                "Exit": f"{t.exit_price:,.0f}" if t.exit_price else "-",
                "P&L": pnl_display,
                "Note": has_note,
            })
        
        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True, hide_index=True, height=300)
        
        # Action buttons row - compact
        st.caption("📝 View/Edit Note  |  🗑️ Delete Trade")
        
        # Select trade for action
        trade_options = {f"{t.entity} ({t.exit_time.strftime('%m/%d') if t.exit_time else 'N/A'}) - ₹{t.realized_pnl:,.0f}": t.id for t in filtered_trades}
        
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            selected = st.selectbox("Select trade", options=list(trade_options.keys()), label_visibility="collapsed", key="trade_select")
        
        selected_id = trade_options.get(selected)
        selected_trade = next((t for t in filtered_trades if t.id == selected_id), None)
        
        with col2:
            if st.button("📝 Note", key="view_note_btn"):
                st.session_state['show_note_panel'] = True
        
        with col3:
            if st.button("🗑️ Del", key="delete_btn"):
                st.session_state['show_delete_confirm'] = True
        
        # Note panel
        if st.session_state.get('show_note_panel', False) and selected_trade:
            with st.container():
                current_note = selected_trade.notes or ""
                if current_note:
                    st.info(f"**Lesson:** {current_note}")
                new_note = st.text_input("Edit note:", value=current_note, key="edit_note_input")
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("💾 Save", key="save_note"):
                        journal.update_notes(selected_id, new_note)
                        st.session_state['show_note_panel'] = False
                        st.rerun()
                with col_b:
                    if st.button("Close", key="close_note"):
                        st.session_state['show_note_panel'] = False
                        st.rerun()
        
        # Delete confirmation
        if st.session_state.get('show_delete_confirm', False) and selected_trade:
            st.warning(f"Delete {selected_trade.entity}?")
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("Yes, Delete", key="confirm_del"):
                    journal.delete_trade(selected_id)
                    st.session_state['show_delete_confirm'] = False
                    st.rerun()
            with col_b:
                if st.button("Cancel", key="cancel_del"):
                    st.session_state['show_delete_confirm'] = False
                    st.rerun()
        
        st.divider()
        
        # Export
        csv = df.to_csv(index=False)
        st.download_button("📥 Export CSV", csv, "trades.csv", "text/csv")
    else:
        st.info("No trades match the filters.")


def display_performance_stats(journal: 'TradeJournalDB'):
    """Display trading performance statistics with Plotly charts."""
    st.subheader("Performance Dashboard")
    
    stats = journal.get_statistics()
    
    if stats['total_trades'] == 0:
        st.info("No completed trades yet. Close some trades to see statistics.")
        return
    
    # --- Top Metrics Row ---
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total P&L", f"₹{stats['total_pnl']:,.0f}")
    
    with col2:
        st.metric("Win Rate", f"{stats['win_rate']:.1f}%", f"{stats['winning_trades']} wins")
    
    with col3:
        profit_factor = abs(stats['total_pnl'] / (stats['losing_trades'] * stats['avg_pnl'])) if stats['losing_trades'] > 0 and stats['avg_pnl'] != 0 else 0
        st.metric("Avg Trade", f"₹{stats['avg_pnl']:,.0f}")
    
    with col4:
        st.metric("AI Accuracy", f"{stats['ai_accuracy']:.1f}%")
    
    st.divider()
    
    # --- Performance Charts ---
    if not HAS_PLOTLY:
        st.warning("Plotly not installed. Charts unavailable.")
        return

    # Fetch all closed trades for charting
    all_trades = journal.get_closed_trades(limit=500)
    if not all_trades:
        return
        
    df = pd.DataFrame([t.to_dict() for t in all_trades])
    # Ensure sorted by exit time ASC for equity curve
    df['exit_time'] = pd.to_datetime(df['exit_time'])
    df = df.sort_values('exit_time')
    df['cumulative_pnl'] = df['realized_pnl'].cumsum()
    df['pnl_color'] = df['realized_pnl'].apply(lambda x: 'green' if x >= 0 else 'red')
    
    col_chart1, col_chart2 = st.columns([2, 1])
    
    with col_chart1:
        # Equity Curve Area Chart
        fig_equity = go.Figure()
        fig_equity.add_trace(go.Scatter(
            x=df['exit_time'], 
            y=df['cumulative_pnl'],
            mode='lines',
            fill='tozeroy',
            name='Equity',
            line=dict(color='#00C851', width=2),
            fillcolor='rgba(0, 200, 81, 0.1)'
        ))
        
        fig_equity.update_layout(
            title='Equity Curve (Cumulative P&L)',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            margin=dict(l=20, r=20, t=40, b=20),
            height=350,
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)')
        )
        st.plotly_chart(fig_equity, use_container_width=True)
    
    with col_chart2:
        # Win/Loss Pie Chart
        labels = ['Wins', 'Losses']
        values = [stats['winning_trades'], stats['losing_trades']]
        colors = ['#00C851', '#ff4444']
        
        fig_pie = go.Figure(data=[go.Pie(
            labels=labels, 
            values=values,
            hole=0.6,
            marker=dict(colors=colors),
            textinfo='label+percent',
            hoverinfo='label+value'
        )])
        
        fig_pie.update_layout(
            title='Win Rate Distribution',
            showlegend=False,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            margin=dict(l=20, r=20, t=40, b=20),
            height=350
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    
    # --- Monthly P&L Bar Chart ---
    st.caption("Daily P&L Performance")
    fig_bar = px.bar(
        df, 
        x='exit_time', 
        y='realized_pnl',
        color='pnl_color',
        color_discrete_map={'green': '#00C851', 'red': '#ff4444'}
    )
    
    fig_bar.update_layout(
        showlegend=False,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        margin=dict(l=20, r=20, t=20, b=20),
        height=250,
        xaxis_title=None,
        yaxis_title="P&L (₹)"
    )
    st.plotly_chart(fig_bar, use_container_width=True)
