"""
LangGraph-based Agentic Workflow for iterative analysis.

This module implements a state-based workflow using LangGraph that enables:
- Conditional routing between agents
- Iterative refinement of predictions
- Autonomous decision-making about when to continue or finalize

This represents Tier 3 of the agentic evolution.
"""

from typing import Any, TypedDict, Literal, Optional, Annotated
from dataclasses import dataclass, asdict
import json


# State definition for the workflow
class TradingAgentState(TypedDict):
    """State passed through the LangGraph workflow."""
    
    # Market context
    nifty_price: float
    nifty_change: float
    technical_signal: str
    sentiment: str
    
    # Predictions
    current_prediction: dict
    validation_result: dict
    backtest_result: dict
    
    # Control flow
    confidence: float
    iteration: int
    max_iterations: int
    validation_status: str  # 'pending', 'passed', 'failed', 'debate_needed'
    
    # Results
    final_prediction: Optional[dict]
    reasoning_trace: list
    

def create_initial_state(context: Any) -> TradingAgentState:
    """Create initial state from MarketContext."""
    return TradingAgentState(
        nifty_price=context.nifty_price,
        nifty_change=context.nifty_change_percent,
        technical_signal=context.technical_summary.get('overall_signal', 'neutral'),
        sentiment=context.sentiment_summary.get('overall_sentiment', 'neutral'),
        current_prediction={},
        validation_result={},
        backtest_result={},
        confidence=0.0,
        iteration=0,
        max_iterations=3,
        validation_status='pending',
        final_prediction=None,
        reasoning_trace=[]
    )


def should_continue(state: TradingAgentState) -> Literal["validate", "reanalyze", "finalize"]:
    """
    Determine the next step based on current state.
    
    This is the core routing logic that makes the workflow agentic.
    """
    # If we've reached max iterations or have high confidence, finalize
    if state["iteration"] >= state["max_iterations"]:
        return "finalize"
    
    if state["confidence"] >= 0.75:
        return "finalize"
    
    # If validation failed/needs debate, reanalyze
    if state["validation_status"] in ("failed", "debate_needed"):
        return "reanalyze"
    
    # If first iteration or prediction exists but not validated, validate
    if state["validation_status"] == "pending":
        return "validate"
    
    # Default to finalize
    return "finalize"


def plan_node(state: TradingAgentState, planner: Any) -> TradingAgentState:
    """
    Planning node - generates or refines prediction.
    """
    from .base_agent import MarketContext
    
    # Reconstruct context from state
    context = MarketContext(
        nifty_price=state["nifty_price"],
        nifty_change_percent=state["nifty_change"],
        technical_summary={'overall_signal': state["technical_signal"]},
        pattern_summary={},
        sentiment_summary={'overall_sentiment': state["sentiment"]},
        global_markets={},
        news_headlines=[]
    )
    
    # Generate prediction
    if state["iteration"] > 0 and state["validation_status"] == "debate_needed":
        # Use reflection for reanalysis
        response = planner.analyze_with_reflection(context)
    else:
        response = planner.analyze(context)
    
    # Extract the 1-week prediction (for simplicity)
    prediction = response.content.get('1w', response.content)
    
    # Update state
    new_state = state.copy()
    new_state["current_prediction"] = prediction
    new_state["confidence"] = response.confidence
    new_state["iteration"] = state["iteration"] + 1
    new_state["validation_status"] = "pending"
    new_state["reasoning_trace"] = state["reasoning_trace"] + [
        {"step": "plan", "iteration": new_state["iteration"], "direction": prediction.get("direction")}
    ]
    
    return new_state


def validate_node(state: TradingAgentState, validator: Any) -> TradingAgentState:
    """
    Validation node - validates current prediction.
    """
    from .base_agent import MarketContext
    
    context = MarketContext(
        nifty_price=state["nifty_price"],
        nifty_change_percent=state["nifty_change"],
        technical_summary={'overall_signal': state["technical_signal"]},
        pattern_summary={},
        sentiment_summary={'overall_sentiment': state["sentiment"]},
        global_markets={},
        news_headlines=[]
    )
    
    prediction = state["current_prediction"]
    confidence = prediction.get('confidence', 50)
    
    # Use appropriate validation method based on confidence
    if confidence >= 75:
        response = validator.quick_validate(context, prediction)
    else:
        response = validator.deep_validate(context, prediction)
    
    validation = response.content
    
    # Determine validation status
    if validation.get('strongly_disagrees', False):
        status = "debate_needed"
    elif validation.get('validation_passed', True):
        status = "passed"
    else:
        status = "failed"
    
    # Update state
    new_state = state.copy()
    new_state["validation_result"] = validation
    new_state["validation_status"] = status
    new_state["confidence"] = response.confidence
    new_state["reasoning_trace"] = state["reasoning_trace"] + [
        {"step": "validate", "status": status, "confidence": response.confidence}
    ]
    
    return new_state


def finalize_node(state: TradingAgentState) -> TradingAgentState:
    """
    Finalization node - produces final prediction.
    """
    prediction = state["current_prediction"]
    validation = state["validation_result"]
    
    # Apply any validation adjustments
    final_direction = prediction.get('direction', 'neutral')
    final_confidence = state["confidence"]
    
    if validation.get('suggested_adjustments', {}).get('direction'):
        suggested = validation['suggested_adjustments']['direction']
        if suggested != final_direction and state["validation_status"] != "passed":
            final_direction = 'neutral'  # Be conservative on disagreement
            final_confidence = min(final_confidence, 0.4)
    
    final_prediction = {
        'direction': final_direction,
        'confidence': final_confidence,
        'current_price': state["nifty_price"],
        'target_price_low': prediction.get('target_price_low', 0),
        'target_price_high': prediction.get('target_price_high', 0),
        'expected_change_percent': prediction.get('expected_change_percent', 0),
        'supporting_factors': prediction.get('supporting_factors', []),
        'risk_factors': prediction.get('risk_factors', []) + validation.get('weaknesses', []),
        'iterations': state["iteration"],
        'workflow': 'langgraph_agentic'
    }
    
    new_state = state.copy()
    new_state["final_prediction"] = final_prediction
    new_state["reasoning_trace"] = state["reasoning_trace"] + [
        {"step": "finalize", "direction": final_direction, "confidence": final_confidence}
    ]
    
    return new_state


def create_agentic_workflow(planner: Any, validator: Any):
    """
    Create the LangGraph workflow for agentic analysis.
    
    Args:
        planner: MultiTimeframePlanner instance
        validator: ValidatorAgent instance
        
    Returns:
        Compiled LangGraph workflow
    """
    try:
        from langgraph.graph import StateGraph, END
        
        # Create the graph
        workflow = StateGraph(TradingAgentState)
        
        # Add nodes with bound agents
        workflow.add_node("plan", lambda state: plan_node(state, planner))
        workflow.add_node("validate", lambda state: validate_node(state, validator))
        workflow.add_node("reanalyze", lambda state: plan_node(state, planner))  # Same as plan but for retry
        workflow.add_node("finalize", finalize_node)
        
        # Set entry point
        workflow.set_entry_point("plan")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "plan",
            should_continue,
            {
                "validate": "validate",
                "reanalyze": "reanalyze",
                "finalize": "finalize"
            }
        )
        
        workflow.add_conditional_edges(
            "validate",
            should_continue,
            {
                "validate": "validate",
                "reanalyze": "reanalyze",
                "finalize": "finalize"
            }
        )
        
        workflow.add_conditional_edges(
            "reanalyze",
            should_continue,
            {
                "validate": "validate",
                "reanalyze": "reanalyze",
                "finalize": "finalize"
            }
        )
        
        # Finalize goes to END
        workflow.add_edge("finalize", END)
        
        # Compile the graph
        return workflow.compile()
        
    except ImportError as e:
        print(f"⚠️ LangGraph not available: {e}")
        return None


def run_agentic_analysis(planner: Any, validator: Any, context: Any) -> dict:
    """
    Run the full agentic workflow.
    
    Args:
        planner: MultiTimeframePlanner instance
        validator: ValidatorAgent instance
        context: MarketContext
        
    Returns:
        Final prediction dict
    """
    workflow = create_agentic_workflow(planner, validator)
    
    if workflow is None:
        # Fallback to standard analysis
        print("⚠️ LangGraph unavailable, using standard analysis")
        response = planner.analyze(context)
        return response.content.get('1w', response.content)
    
    # Create initial state
    initial_state = create_initial_state(context)
    
    # Run the workflow
    print("🔄 Running agentic workflow...")
    
    try:
        final_state = workflow.invoke(initial_state)
        
        print(f"✅ Workflow complete after {final_state['iteration']} iterations")
        print(f"   Reasoning trace: {len(final_state['reasoning_trace'])} steps")
        
        return final_state.get('final_prediction', {})
        
    except Exception as e:
        print(f"⚠️ Workflow failed: {e}")
        response = planner.analyze(context)
        return response.content.get('1w', response.content)
