"""Premium UI/UX Styles for Dashboard.

Contains custom CSS and styling functions to create a modern, high-end
financial dashboard aesthetic.
"""

import streamlit as st

def load_premium_styles():
    """Inject custom CSS for premium UI."""
    st.markdown("""
        <style>
        /* Main Container & Background */
        .stApp {
            font-family: 'Inter', sans-serif;
        }
        
        /* Metric Cards - Glassmorphism */
        div[data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            padding: 15px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            transition: transform 0.2s ease;
        }
        
        div[data-testid="stMetric"]:hover {
            transform: translateY(-2px);
            border-color: rgba(255, 255, 255, 0.2);
            background: rgba(255, 255, 255, 0.08);
        }
        
        /* Consistent Headers */
        h1, h2, h3 {
            font-weight: 600 !important;
            letter-spacing: -0.5px;
        }
        
        h1 {
            background: linear-gradient(90deg, #A1C4FD 0%, #C2E9FB 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 2rem !important;
        }
        
        /* Tabs Styling */
        .stTabs [data-baseweb="tab-list"] {
            gap: 20px;
        }
        
        .stTabs [data-baseweb="tab"] {
            height: 50px;
            white-space: pre-wrap;
            border-radius: 8px;
            padding: 0 20px;
            font-weight: 500;
        }
        
        .stTabs [aria-selected="true"] {
            background-color: rgba(255, 255, 255, 0.1);
            border-bottom: 2px solid #00C851;
        }
        
        /* Custom Card Container */
        .premium-card {
            background-color: #1E1E1E;
            border: 1px solid #333;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 15px;
        }
        
        /* Status Badges */
        .badge {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.8em;
            font-weight: 600;
            text-transform: uppercase;
        }
        
        .badge-long {
            background-color: rgba(0, 200, 81, 0.2);
            color: #00C851;
            border: 1px solid rgba(0, 200, 81, 0.4);
        }
        
        .badge-short {
            background-color: rgba(255, 68, 68, 0.2);
            color: #ff4444;
            border: 1px solid rgba(255, 68, 68, 0.4);
        }
        
        /* Table Styling */
        div[data-testid="stDataFrame"] {
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 8px;
            overflow: hidden;
        }
        
        /* Button Gradients */
        div.stButton > button {
            background: linear-gradient(180deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0.05) 100%);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 8px;
            transition: all 0.3s ease;
        }
        
        div.stButton > button:hover {
            border-color: rgba(255,255,255,0.3);
            background: rgba(255,255,255,0.15);
        }
        
        /* Sidebar Polish */
        section[data-testid="stSidebar"] {
            background-color: #0E1117;
            border-right: 1px solid rgba(255,255,255,0.05);
        }
        
        /* Success/Error Message Polish */
        div.stSuccess, div.stError, div.stInfo, div.stWarning {
            border-radius: 8px;
            border: none;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        </style>
    """, unsafe_allow_html=True)

def card_container(content_func):
    """Wrap content in a styled card."""
    st.markdown('<div class="premium-card">', unsafe_allow_html=True)
    content_func()
    st.markdown('</div>', unsafe_allow_html=True)
