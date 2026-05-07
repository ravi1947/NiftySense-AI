"""Landing page component - matching reference design."""

import streamlit as st


def display_landing_page():
    """Display landing page matching the provided reference design."""
    
    # CSS matching reference design
    st.markdown("""
    <style>
        /* === GLOBAL === */
        .stApp { background: linear-gradient(180deg, #1a1d2e 0%, #0f1119 100%); }
        
        /* === NAVIGATION === */
        .nav-container {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 1rem 2rem;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }
        .nav-logo { display: flex; align-items: center; gap: 10px; }
        .nav-logo-icon { font-size: 1.5rem; }
        .nav-logo-text { font-size: 1.2rem; font-weight: 600; color: white; }
        .nav-logo-tagline { font-size: 0.75rem; color: #888; font-style: italic; }
        .nav-links { display: flex; gap: 2rem; }
        .nav-links a { color: #aaa; text-decoration: none; font-size: 0.9rem; }
        .nav-links a:hover { color: white; }
        
        /* === HERO === */
        .hero-section { display: flex; align-items: center; padding: 3rem 2rem; gap: 2rem; }
        .hero-text { flex: 1; }
        .hero-text h1 { font-size: 2rem; font-weight: 700; color: white; line-height: 1.4; margin: 0; }
        .hero-text .highlight { color: #f5a623; }
        .hero-visual { flex: 1; display: flex; justify-content: center; }
        
        /* Agent Network */
        .agent-network { position: relative; width: 320px; height: 280px; }
        .agent-node {
            position: absolute;
            width: 55px; height: 55px;
            border-radius: 50%;
            border: 2px solid #4fc3f7;
            display: flex; align-items: center; justify-content: center;
            font-size: 1.4rem;
            background: rgba(79, 195, 247, 0.1);
            box-shadow: 0 0 15px rgba(79, 195, 247, 0.3);
        }
        .agent-center {
            left: 50%; top: 50%; transform: translate(-50%, -50%);
            width: 90px; height: 90px;
            border: 3px solid #f5a623;
            background: rgba(245, 166, 35, 0.15);
            box-shadow: 0 0 25px rgba(245, 166, 35, 0.4);
            font-size: 2rem;
        }
        .agent-1 { top: 5%; left: 50%; transform: translateX(-50%); }
        .agent-2 { top: 25%; right: 5%; }
        .agent-3 { bottom: 15%; right: 10%; }
        .agent-4 { bottom: 15%; left: 10%; }
        .agent-5 { top: 25%; left: 5%; }
        .agent-network::before {
            content: '';
            position: absolute; top: 50%; left: 50%;
            width: 200px; height: 200px;
            transform: translate(-50%, -50%);
            border: 1px dashed rgba(79, 195, 247, 0.3);
            border-radius: 50%;
        }
        
        /* === FEATURE CARDS === */
        .feature-card {
            background: #252836;
            border-radius: 12px;
            padding: 1.2rem;
            border: 1px solid rgba(255,255,255,0.05);
            height: 100%;
        }
        .feature-card h3 {
            color: white;
            font-size: 1rem;
            margin: 0 0 0.8rem 0;
            padding-bottom: 0.5rem;
            border-bottom: 2px solid #f5a623;
            display: inline-block;
        }
        .terminal-box {
            background: #1a1d2e;
            border-radius: 6px;
            padding: 0.8rem;
            font-family: monospace;
            font-size: 0.75rem;
            margin-bottom: 0.8rem;
        }
        .terminal-row { display: flex; justify-content: space-between; margin-bottom: 4px; }
        .terminal-label { color: #4fc3f7; }
        .terminal-value { color: white; }
        .terminal-highlight { color: #f5a623; }
        .icon-row {
            display: flex;
            justify-content: space-around;
            padding-top: 0.6rem;
            border-top: 1px solid rgba(255,255,255,0.05);
        }
        .icon-item { text-align: center; }
        .icon-item .icon { font-size: 1.3rem; }
        .icon-item .label { font-size: 0.6rem; color: #888; display: block; margin-top: 2px; }
        
        /* Grades */
        .grades-row { display: flex; gap: 6px; margin-bottom: 0.8rem; }
        .grade-box { flex: 1; background: #1a1d2e; border-radius: 6px; padding: 6px; text-align: center; }
        .grade-box .grade { font-size: 1.1rem; font-weight: bold; }
        .grade-box .pct { font-size: 0.6rem; color: #888; }
        .grade-a { color: #00C851; }
        .grade-b { color: #4fc3f7; }
        .grade-c { color: #f5a623; }
        .grade-f { color: #ff4444; }
        .win-rate-row {
            display: flex; align-items: center; gap: 0.8rem;
            background: #1a1d2e; padding: 0.6rem; border-radius: 6px;
        }
        .win-circle {
            width: 45px; height: 45px;
            border-radius: 50%;
            border: 3px solid #f5a623;
            display: flex; align-items: center; justify-content: center;
            font-weight: bold; color: #f5a623; font-size: 0.85rem;
        }
        .win-text strong { color: white; font-size: 0.85rem; }
        .win-text span { color: #888; font-size: 0.65rem; display: block; }
        
        /* === TESTIMONIALS === */
        .testimonial-card {
            background: #f5f5f5;
            border-radius: 10px;
            padding: 1rem;
            display: flex; gap: 0.8rem; align-items: flex-start;
        }
        .testimonial-avatar {
            width: 45px; height: 45px;
            border-radius: 50%;
            background: linear-gradient(135deg, #667eea, #764ba2);
            display: flex; align-items: center; justify-content: center;
            font-size: 1.3rem; flex-shrink: 0;
        }
        .testimonial-quote { color: #333; font-size: 0.9rem; font-style: italic; margin-bottom: 4px; }
        .testimonial-author { color: #666; font-size: 0.75rem; }
        .testimonial-badge {
            display: inline-block;
            background: #4fc3f7; color: white;
            padding: 2px 6px; border-radius: 3px;
            font-size: 0.6rem; margin-top: 4px;
        }
        
        /* === CTA === */
        .cta-button {
            display: inline-block;
            background: linear-gradient(90deg, #f5a623 0%, #ff8c00 100%);
            color: #1a1d2e !important;
            font-weight: 700; font-size: 0.95rem;
            padding: 0.8rem 2rem;
            border-radius: 6px;
            box-shadow: 0 4px 15px rgba(245, 166, 35, 0.4);
        }
        
        /* === FOOTER === */
        .footer-bar {
            display: flex; justify-content: space-between; align-items: center;
            padding: 1rem 2rem;
            border-top: 1px solid rgba(255,255,255,0.05);
            color: #888; font-size: 0.75rem;
        }
        .footer-links a { color: #888; text-decoration: none; margin-right: 1rem; }
        .footer-links a:hover { color: white; }
        
        /* Nav Login Button */
        .nav-login-btn {
            background: #f5a623;
            color: #1a1d2e !important;
            padding: 8px 20px;
            border-radius: 6px;
            font-weight: 600;
            font-size: 0.9rem;
            text-decoration: none;
            margin-left: 1rem;
        }
        .nav-login-btn:hover {
            background: #ff8c00;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # === NAVIGATION BAR ===
    st.markdown("""
    <div class="nav-container">
        <div class="nav-logo">
            <span class="nav-logo-icon">✦</span>
            <div>
                <div class="nav-logo-text">NiftySense AI</div>
                <div class="nav-logo-tagline">Intelligent Debates. Smarter Trades.</div>
            </div>
        </div>
        <div class="nav-links">
            <a href="#features">Features</a>
            <a href="#testimonials">Testimonials</a>
            <a href="#signup">Sign Up</a>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Functional login button row at top
    _, top_btn_col = st.columns([4, 1])
    with top_btn_col:
        if st.button("🔐 Login", key="top_login", use_container_width=True):
            st.session_state.show_landing = False
            st.rerun()

    
    # === HERO SECTION ===
    st.markdown("""
    <div class="hero-section">
        <div class="hero-text">
            <h1>FIVE SPECIALIZED AGENTS<br>DEBATE to Uncover<br><span class="highlight">HIGH-PROBABILITY SETUPS</span></h1>
        </div>
        <div class="hero-visual">
            <div class="agent-network">
                <div class="agent-node agent-1">👤</div>
                <div class="agent-node agent-2">📊</div>
                <div class="agent-node agent-center">📈</div>
                <div class="agent-node agent-3">🎯</div>
                <div class="agent-node agent-4">🧠</div>
                <div class="agent-node agent-5">⚡</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # === FEATURE CARDS (using Streamlit columns) ===
    st.markdown("<div id='features'></div>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <h3>Precision Planning</h3>
            <div class="terminal-box">
                <div class="terminal-row">
                    <span class="terminal-label">ENTRY</span>
                    <span class="terminal-label">STOP-LOSS</span>
                    <span class="terminal-highlight">$3028</span>
                </div>
                <div class="terminal-row">
                    <span class="terminal-label">RISK/REWARD:</span>
                    <span class="terminal-value">1:3.5</span>
                </div>
                <div class="terminal-row">
                    <span class="terminal-label">TARGETS</span>
                    <span class="terminal-value">Milestones</span>
                </div>
            </div>
            <div class="icon-row">
                <div class="icon-item"><span class="icon">📊</span><span class="label">Intraday</span></div>
                <div class="icon-item"><span class="icon">📈</span><span class="label">Swing</span></div>
                <div class="icon-item"><span class="icon">📉</span><span class="label">Positional</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <h3>Performance Tracking</h3>
            <div class="terminal-box">
                <div class="terminal-row">
                    <span class="terminal-label">P&L</span>
                    <span class="terminal-highlight">LOGS</span>
                    <span class="terminal-value">8.0%</span>
                </div>
                <div style="height:40px; background:linear-gradient(90deg, transparent, rgba(79,195,247,0.2), transparent); border-radius:4px; margin-top:8px;"></div>
            </div>
            <div class="icon-row">
                <div class="icon-item"><span class="icon">📋</span><span class="label">Log Trades</span></div>
                <div class="icon-item"><span class="icon">📚</span><span class="label">Learn History</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="feature-card">
            <h3>Reliability Rating</h3>
            <div class="grades-row">
                <div class="grade-box"><div class="grade grade-a">A+</div><div class="pct">1%</div></div>
                <div class="grade-box"><div class="grade grade-b">B-</div><div class="pct">7%</div></div>
                <div class="grade-box"><div class="grade grade-c">C-</div><div class="pct">C5</div></div>
                <div class="grade-box"><div class="grade grade-f">F</div><div class="pct">75%</div></div>
            </div>
            <div class="win-rate-row">
                <div class="win-circle">72%</div>
                <div class="win-text">
                    <strong>WIN RATE: 72%</strong>
                    <span>SETUP RELIABILITY</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # === TESTIMONIALS ===
    st.markdown("<div id='testimonials'></div>", unsafe_allow_html=True)
    st.subheader("Testimonials")
    
    t1, t2 = st.columns(2)
    
    with t1:
        st.markdown("""
        <div class="testimonial-card">
            <div class="testimonial-avatar">👨</div>
            <div>
                <div class="testimonial-quote">"Finally clarity in trading!"</div>
                <div class="testimonial-author">— Rajesh K., Swing Trader</div>
                <div class="testimonial-badge">Verified</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with t2:
        st.markdown("""
        <div class="testimonial-card">
            <div class="testimonial-avatar">👩</div>
            <div>
                <div class="testimonial-quote">"The predictions are spot-on."</div>
                <div class="testimonial-author">— Priya M., Options Trader</div>
                <div class="testimonial-badge">5+ Months</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # === CTA SECTION ===
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<div id='signup'></div>", unsafe_allow_html=True)
    
    col_a, col_b, col_c = st.columns([1, 2, 1])
    with col_b:
        st.markdown('<p style="text-align:center;"><span class="cta-button">START YOUR FREE TRIAL TODAY</span></p>', unsafe_allow_html=True)
        
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🔐 Login", use_container_width=True):
                st.session_state.show_landing = False
                st.rerun()
        with c2:
            if st.button("📝 Sign Up", use_container_width=True):
                st.session_state.show_landing = False
                st.session_state.show_signup = True
                st.rerun()
    
    # === FOOTER ===
    st.markdown("""
    <div class="footer-bar">
        <div class="footer-links">
            <a href="#">Privacy</a>
            <a href="#">Terms</a>
        </div>
        <div>Unlock smarter trading decisions</div>
        <div>Contact</div>
    </div>
    """, unsafe_allow_html=True)
