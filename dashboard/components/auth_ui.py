"""Authentication UI components for Streamlit dashboard."""

import streamlit as st
from typing import Optional
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.auth import AuthManager, User, Roles


def get_auth_manager() -> AuthManager:
    """Get or create AuthManager instance."""
    if 'auth_manager' not in st.session_state:
        st.session_state.auth_manager = AuthManager()
    return st.session_state.auth_manager


def get_current_user() -> Optional[User]:
    """Get currently logged in user."""
    return st.session_state.get('current_user')


def is_logged_in() -> bool:
    """Check if user is logged in."""
    return get_current_user() is not None


def is_admin() -> bool:
    """Check if current user has admin privileges."""
    user = get_current_user()
    return user is not None and user.is_admin()


def is_super_admin() -> bool:
    """Check if current user is super admin."""
    user = get_current_user()
    return user is not None and user.is_super_admin()


def get_view_mode() -> str:
    """Get current view mode (admin/user)."""
    return st.session_state.get('view_mode', 'user')


def display_login_form() -> bool:
    """
    Display login form.
    
    Returns:
        True if login successful, False otherwise.
    """
    st.subheader("🔐 Login")
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", type="primary")
        
        if submitted:
            if not username or not password:
                st.error("Please enter username and password")
                return False
            
            auth_manager = get_auth_manager()
            user = auth_manager.authenticate(username, password)
            
            if user:
                st.session_state.current_user = user
                st.session_state.view_mode = 'admin' if user.is_admin() else 'user'
                st.success(f"Welcome back, {user.username}!")
                st.rerun()
                return True
            else:
                st.error("Invalid username or password")
                return False
    
    return False


def display_signup_form() -> bool:
    """
    Display signup form for new users.
    
    Returns:
        True if signup successful, False otherwise.
    """
    st.subheader("📝 Create Account")
    
    with st.form("signup_form"):
        username = st.text_input("Username", help="Choose a unique username")
        email = st.text_input("Email", help="For notifications")
        password = st.text_input("Password", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")
        submitted = st.form_submit_button("Sign Up", type="primary")
        
        if submitted:
            # Validation
            if not username or not email or not password:
                st.error("Please fill all fields")
                return False
            
            if password != confirm_password:
                st.error("Passwords do not match")
                return False
            
            if len(password) < 6:
                st.error("Password must be at least 6 characters")
                return False
            
            # Register user
            auth_manager = get_auth_manager()
            user, error = auth_manager.register_user(
                username=username,
                email=email,
                password=password,
                role=Roles.USER
            )
            
            if user:
                st.success("Account created! Please login.")
                return True
            else:
                st.error(error or "Registration failed")
                return False
    
    return False


def display_auth_page():
    """Display the authentication page (login/signup)."""
    st.markdown('<h1 class="main-header">🎯 NIFTY Multi-Agent Analyzer</h1>', unsafe_allow_html=True)
    
    st.markdown("""
    <div style="text-align: center; margin-bottom: 2rem;">
        <p style="font-size: 1.2rem; color: #666;">
            AI-powered market movement predictions for confident trading
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Two columns for login and signup
    col1, col2 = st.columns(2)
    
    with col1:
        display_login_form()
    
    with col2:
        display_signup_form()
    
    # Guest preview option
    st.divider()
    st.markdown("### 👁️ Guest Preview")
    st.info("Want to explore first? View our demo predictions.")
    if st.button("Continue as Guest", use_container_width=True):
        # Set guest user
        st.session_state.current_user = None
        st.session_state.view_mode = 'guest'
        st.session_state.is_guest = True
        st.rerun()


def display_user_menu():
    """Display user menu in sidebar."""
    user = get_current_user()
    
    if user:
        with st.sidebar:
            st.divider()
            st.markdown(f"**👤 {user.username}**")
            st.caption(f"Role: {user.role.replace('_', ' ').title()}")
            
            # View toggle for admin users
            if user.is_super_admin():
                current_view = get_view_mode()
                view_options = ["User View", "Admin View"]
                selected = st.radio(
                    "Switch View",
                    view_options,
                    index=0 if current_view == 'user' else 1,
                    horizontal=True,
                    key="view_switcher"
                )
                if selected == "User View" and current_view != 'user':
                    st.session_state.view_mode = 'user'
                    st.rerun()
                elif selected == "Admin View" and current_view != 'admin':
                    st.session_state.view_mode = 'admin'
                    st.rerun()
            
            if st.button("🚪 Logout", use_container_width=True):
                logout()
    else:
        # Guest user
        with st.sidebar:
            st.divider()
            st.markdown("**👁️ Guest Mode**")
            st.caption("Limited access")
            if st.button("🔐 Login / Sign Up", use_container_width=True):
                st.session_state.is_guest = False
                st.rerun()


def logout():
    """Log out current user."""
    if 'current_user' in st.session_state:
        del st.session_state.current_user
    if 'view_mode' in st.session_state:
        del st.session_state.view_mode
    if 'is_guest' in st.session_state:
        del st.session_state.is_guest
    # Clear API key related session state
    if 'api_keys_loaded_for_user' in st.session_state:
        del st.session_state.api_keys_loaded_for_user
    for provider in ['Google Gemini', 'OpenAI', 'Groq']:
        key = f'api_key_{provider}'
        if key in st.session_state:
            del st.session_state[key]
    st.rerun()


def require_auth(min_role: str = 'user'):
    """
    Decorator-like function to check authentication.
    
    Args:
        min_role: Minimum role required ('user', 'admin', 'super_admin')
    
    Returns:
        True if authorized, False otherwise.
    """
    user = get_current_user()
    
    if not user:
        return False
    
    if min_role == 'super_admin':
        return user.is_super_admin()
    elif min_role == 'admin':
        return user.is_admin()
    else:
        return True  # Any authenticated user


def check_guest_access() -> bool:
    """Check if guest access is allowed."""
    return st.session_state.get('is_guest', False)
