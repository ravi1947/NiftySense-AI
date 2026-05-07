"""Multi-agent system for market analysis with agentic enhancements."""

from .base_agent import BaseAgent, AgentResponse, MarketContext
from .planner_agent import PlannerAgent
from .validator_agent import ValidatorAgent
from .backtesting_agent import BacktestingAgent
from .feedback_agent import FeedbackAgent
from .orchestrator import AgentOrchestrator
from .multi_timeframe_planner import MultiTimeframePlanner, Timeframe, TimeframePrediction

# Agentic enhancements
from .agent_debate import AgentDebate, DebateResult, create_debate
from .agent_tools import AgentToolkit, AgentTool, create_langchain_tools
from .tool_enabled_agent import ToolEnabledAgent
from .agentic_workflow import create_agentic_workflow, run_agentic_analysis, TradingAgentState
from .supervisor_agent import SupervisorAgent, AnalysisGoal, create_supervisor

__all__ = [
    # Core agents
    "BaseAgent",
    "AgentResponse",
    "MarketContext",
    "PlannerAgent", 
    "ValidatorAgent",
    "BacktestingAgent",
    "FeedbackAgent",
    "AgentOrchestrator",
    "MultiTimeframePlanner",
    "Timeframe",
    "TimeframePrediction",
    
    # Agentic enhancements
    "AgentDebate",
    "DebateResult",
    "create_debate",
    "AgentToolkit",
    "AgentTool",
    "create_langchain_tools",
    "ToolEnabledAgent",
    "create_agentic_workflow",
    "run_agentic_analysis",
    "TradingAgentState",
    "SupervisorAgent",
    "AnalysisGoal",
    "create_supervisor"
]

