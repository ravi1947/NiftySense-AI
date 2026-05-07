"""Dashboard UI components."""

from .auth_ui import (
    get_auth_manager,
    get_current_user,
    is_logged_in,
    is_admin,
    is_super_admin,
    get_view_mode,
    display_login_form,
    display_signup_form,
    display_auth_page,
    display_user_menu,
    logout,
    require_auth,
    check_guest_access
)

from .landing import display_landing_page
from .analysis_ui import display_multi_timeframe_results
from .llm_debug_ui import render_llm_debug_panel, render_llm_status_badge
from .agentic_status_ui import (
    render_agentic_status_panel,
    render_agentic_mini_status,
    render_agentic_explainer,
    log_routing_event,
    log_debate_event,
    log_tool_event,
    log_critique_event
)

__all__ = [
    'get_auth_manager',
    'get_current_user',
    'is_logged_in',
    'is_admin',
    'is_super_admin',
    'get_view_mode',
    'display_login_form',
    'display_signup_form',
    'display_auth_page',
    'display_user_menu',
    'logout',
    'require_auth',
    'check_guest_access',
    'display_landing_page',
    'display_multi_timeframe_results',
    'render_llm_debug_panel',
    'render_llm_status_badge',
    'render_agentic_status_panel',
    'render_agentic_mini_status',
    'render_agentic_explainer',
    'log_routing_event',
    'log_debate_event',
    'log_tool_event',
    'log_critique_event'
]


