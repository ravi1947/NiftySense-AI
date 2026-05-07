"""
Agentic Status UI - Dashboard component showing agentic behaviors in real-time.

This component displays:
1. Current agentic mode (quick/deep validation)
2. Self-critique status
3. Debate status when triggered
4. Tool usage logs
5. LangGraph workflow state
6. Supervisor decisions
"""

import streamlit as st
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
import json


@dataclass
class AgenticEvent:
    """Represents an agentic event for display."""
    timestamp: str
    event_type: str  # 'routing', 'critique', 'debate', 'tool', 'workflow', 'supervisor'
    title: str
    details: dict
    icon: str = "🤖"
    
    @classmethod
    def create(cls, event_type: str, title: str, details: dict):
        icons = {
            'routing': '🔀',
            'critique': '🔍',
            'debate': '⚔️',
            'tool': '🔧',
            'workflow': '🔄',
            'supervisor': '👔'
        }
        return cls(
            timestamp=datetime.now().strftime('%H:%M:%S'),
            event_type=event_type,
            title=title,
            details=details,
            icon=icons.get(event_type, '🤖')
        )


class AgenticEventLog:
    """Singleton event log for agentic behaviors."""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.events = []
            cls._instance.max_events = 50
        return cls._instance
    
    def add_event(self, event: AgenticEvent):
        self.events.insert(0, event)
        if len(self.events) > self.max_events:
            self.events = self.events[:self.max_events]
    
    def get_events(self, event_type: Optional[str] = None) -> List[AgenticEvent]:
        if event_type:
            return [e for e in self.events if e.event_type == event_type]
        return self.events
    
    def clear(self):
        self.events = []
    
    def get_summary(self) -> dict:
        """Get summary statistics."""
        return {
            'total_events': len(self.events),
            'routing_events': len([e for e in self.events if e.event_type == 'routing']),
            'debate_events': len([e for e in self.events if e.event_type == 'debate']),
            'tool_events': len([e for e in self.events if e.event_type == 'tool']),
        }


# Global event log instance
_event_log = AgenticEventLog()


def log_agentic_event(event_type: str, title: str, details: dict):
    """Log an agentic event (call this from agents)."""
    event = AgenticEvent.create(event_type, title, details)
    _event_log.add_event(event)


def render_agentic_status_panel():
    """Render the main agentic status panel."""
    
    st.markdown("""
        <style>
        .agentic-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 15px 20px;
            border-radius: 10px;
            margin-bottom: 20px;
        }
        .agentic-header h3 {
            color: white;
            margin: 0;
            font-weight: 600;
        }
        .agentic-header p {
            color: rgba(255,255,255,0.8);
            margin: 5px 0 0 0;
            font-size: 0.9em;
        }
        .event-card {
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 10px 15px;
            margin-bottom: 10px;
            border-radius: 0 8px 8px 0;
        }
        .event-card.routing { border-left-color: #28a745; }
        .event-card.debate { border-left-color: #dc3545; }
        .event-card.tool { border-left-color: #ffc107; }
        .event-card.critique { border-left-color: #17a2b8; }
        .event-card.workflow { border-left-color: #6f42c1; }
        .event-card.supervisor { border-left-color: #fd7e14; }
        .status-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 0.8em;
            font-weight: 600;
        }
        .badge-active { background: #d4edda; color: #155724; }
        .badge-inactive { background: #f8d7da; color: #721c24; }
        </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown("""
        <div class="agentic-header">
            <h3>🤖 Agentic Intelligence Status</h3>
            <p>Real-time visibility into autonomous agent behaviors</p>
        </div>
    """, unsafe_allow_html=True)
    
    # Feature Status Cards
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("##### 🔀 Conditional Routing")
        routing_events = _event_log.get_events('routing')
        if routing_events:
            last = routing_events[0]
            mode = last.details.get('mode', 'unknown')
            st.success(f"Last: {mode.upper()} validation")
        else:
            st.info("Waiting for analysis...")
    
    with col2:
        st.markdown("##### ⚔️ Agent Debate")
        debate_events = _event_log.get_events('debate')
        if debate_events:
            st.warning(f"Debates triggered: {len(debate_events)}")
        else:
            st.info("No debates yet")
    
    with col3:
        st.markdown("##### 🔧 Tool Usage")
        tool_events = _event_log.get_events('tool')
        if tool_events:
            st.success(f"Tools used: {len(tool_events)}")
        else:
            st.info("No tools used yet")
    
    st.divider()
    
    # Event Log
    st.markdown("#### 📋 Agentic Event Log")
    
    events = _event_log.get_events()
    
    if not events:
        st.info("No agentic events recorded yet. Run an analysis to see agent behaviors.")
        
        # Show demo events option
        if st.button("🎭 Load Demo Events"):
            _load_demo_events()
            st.rerun()
    else:
        # Filter
        filter_type = st.selectbox(
            "Filter by type:",
            ["All", "Routing", "Debate", "Tool", "Critique", "Workflow", "Supervisor"],
            key="agentic_filter"
        )
        
        filtered = events
        if filter_type != "All":
            filtered = [e for e in events if e.event_type == filter_type.lower()]
        
        # Display events
        for event in filtered[:20]:
            _render_event_card(event)
        
        # Clear button
        if st.button("🗑️ Clear Event Log"):
            _event_log.clear()
            st.rerun()


def _render_event_card(event: AgenticEvent):
    """Render a single event card."""
    
    with st.container():
        col1, col2 = st.columns([1, 5])
        
        with col1:
            st.markdown(f"### {event.icon}")
            st.caption(event.timestamp)
        
        with col2:
            st.markdown(f"**{event.title}**")
            
            # Display key details
            if event.details:
                details_md = " | ".join([
                    f"`{k}`: {v}" for k, v in list(event.details.items())[:3]
                ])
                st.caption(details_md)
        
        st.markdown("---")


def _load_demo_events():
    """Load demo events to show functionality."""
    demo_events = [
        AgenticEvent.create('routing', 'Quick Validation Triggered', {
            'mode': 'quick',
            'confidence': '82%',
            'timeframe': '1w'
        }),
        AgenticEvent.create('routing', 'Deep Validation Triggered', {
            'mode': 'deep',
            'confidence': '55%',
            'timeframe': '1m'
        }),
        AgenticEvent.create('critique', 'Self-Critique Completed', {
            'agent': 'Planner',
            'revised': True,
            'confidence_change': '-5%'
        }),
        AgenticEvent.create('debate', 'Agent Debate Initiated', {
            'topic': 'NIFTY 1w direction',
            'participants': 'Planner vs Validator',
            'rounds': 2
        }),
        AgenticEvent.create('debate', 'Debate Resolved', {
            'consensus': True,
            'winner': 'Planner',
            'direction': 'bullish'
        }),
        AgenticEvent.create('tool', 'Tool Used: get_live_price', {
            'agent': 'ToolPlanner',
            'result': 'success'
        }),
        AgenticEvent.create('workflow', 'LangGraph State Transition', {
            'from': 'plan',
            'to': 'validate',
            'iteration': 1
        }),
        AgenticEvent.create('supervisor', 'Goal Interpreted', {
            'query': 'Full analysis please',
            'goal': 'full_analysis',
            'agents': 4
        }),
    ]
    
    for event in demo_events:
        _event_log.add_event(event)


def render_agentic_mini_status():
    """Render a compact status indicator for the sidebar."""
    
    summary = _event_log.get_summary()
    
    st.markdown("#### 🤖 Agentic Status")
    
    cols = st.columns(3)
    cols[0].metric("Events", summary['total_events'])
    cols[1].metric("Routes", summary['routing_events'])
    cols[2].metric("Debates", summary['debate_events'])
    
    # Show last event
    events = _event_log.get_events()
    if events:
        st.caption(f"Last: {events[0].icon} {events[0].title}")


def render_agentic_explainer():
    """Render an explainer section about agentic features."""
    
    with st.expander("ℹ️ What are Agentic Features?"):
        st.markdown("""
        **Agentic AI** means the system can make autonomous decisions about how to analyze data.
        
        | Feature | What It Does |
        |---------|--------------|
        | **Conditional Routing** | High-confidence predictions get quick checks; low-confidence get deep analysis |
        | **Self-Critique** | Agents review their own output and revise if needed |
        | **Agent Debate** | When agents disagree strongly, they debate to resolve conflicts |
        | **Tool Usage** | Agents can autonomously gather fresh data when needed |
        | **LangGraph Workflow** | Iterative analysis that loops until confident |
        | **Supervisor** | Meta-agent that interprets your goals and coordinates others |
        
        **Watch the Event Log** to see these behaviors in real-time!
        """)


# Integration helper - call from orchestrator to log events
def log_routing_event(mode: str, confidence: float, timeframe: str):
    """Log a routing decision."""
    log_agentic_event('routing', f'{mode.title()} Validation', {
        'mode': mode,
        'confidence': f'{confidence:.0f}%',
        'timeframe': timeframe
    })


def log_debate_event(topic: str, consensus: bool, winner: str = None):
    """Log a debate event."""
    if winner:
        log_agentic_event('debate', 'Debate Resolved', {
            'topic': topic,
            'consensus': consensus,
            'winner': winner
        })
    else:
        log_agentic_event('debate', 'Debate Initiated', {
            'topic': topic
        })


def log_tool_event(tool_name: str, agent: str, success: bool):
    """Log a tool usage event."""
    log_agentic_event('tool', f'Tool: {tool_name}', {
        'agent': agent,
        'result': 'success' if success else 'failed'
    })


def log_critique_event(agent: str, revised: bool, change: float = 0):
    """Log a self-critique event."""
    log_agentic_event('critique', 'Self-Critique', {
        'agent': agent,
        'revised': revised,
        'change': f'{change:+.0f}%' if change else 'none'
    })
