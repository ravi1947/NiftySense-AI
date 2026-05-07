"""
Supervisor Agent - High-level orchestrator for goal-oriented agent coordination.

The Supervisor represents the highest level of agentic autonomy:
- It sets and monitors goals
- It dynamically assigns tasks to specialist agents
- It decides when analysis is complete
- It can override individual agent decisions

This is the "meta-agent" that manages the entire trading analysis system.
"""

from typing import Any, Optional, Literal
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json


class AnalysisGoal(Enum):
    """High-level goals the supervisor can pursue."""
    QUICK_SCAN = "quick_scan"  # Fast market assessment
    FULL_ANALYSIS = "full_analysis"  # Complete multi-agent analysis
    RISK_ASSESSMENT = "risk_assessment"  # Focus on risk factors
    OPPORTUNITY_SCAN = "opportunity_scan"  # Look for trading opportunities
    VALIDATION_FOCUS = "validation_focus"  # Deep validation of specific hypothesis


@dataclass
class SupervisorDecision:
    """A decision made by the supervisor."""
    action: str
    reasoning: str
    assigned_agent: Optional[str]
    parameters: dict
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class AnalysisPlan:
    """High-level plan for analysis."""
    goal: AnalysisGoal
    steps: list[str]
    expected_agents: list[str]
    timeout_seconds: int
    risk_tolerance: str  # 'low', 'medium', 'high'
    

class SupervisorAgent:
    """
    Meta-agent that orchestrates the entire analysis workflow.
    
    Key capabilities:
    1. Goal interpretation from natural language queries
    2. Dynamic agent selection based on market conditions
    3. Quality control - decides when to accept or retry analysis
    4. Learning from outcomes to improve future decisions
    """
    
    def __init__(
        self,
        llm_client: Any = None,
        agents: Optional[dict[str, Any]] = None,
        memory: Any = None
    ):
        """
        Initialize supervisor.
        
        Args:
            llm_client: LLM for decision-making
            agents: Dict of available agents
            memory: MarketMemory for learning
        """
        self.llm = llm_client
        self.agents = agents or {}
        self.memory = memory
        self.decision_history: list[SupervisorDecision] = []
        self.current_goal: Optional[AnalysisGoal] = None
        self.analysis_in_progress = False
    
    def interpret_query(self, user_query: str) -> AnalysisGoal:
        """
        Interpret a natural language query into an analysis goal.
        
        Args:
            user_query: User's question or request
            
        Returns:
            Appropriate AnalysisGoal
        """
        query_lower = user_query.lower()
        
        # Quick pattern matching for common queries
        if any(w in query_lower for w in ['quick', 'fast', 'brief', 'summary']):
            return AnalysisGoal.QUICK_SCAN
        
        if any(w in query_lower for w in ['risk', 'danger', 'warning', 'caution']):
            return AnalysisGoal.RISK_ASSESSMENT
        
        if any(w in query_lower for w in ['opportunity', 'buy', 'entry', 'invest']):
            return AnalysisGoal.OPPORTUNITY_SCAN
        
        if any(w in query_lower for w in ['validate', 'check', 'verify', 'confirm']):
            return AnalysisGoal.VALIDATION_FOCUS
        
        # Default to full analysis
        return AnalysisGoal.FULL_ANALYSIS
    
    def create_plan(self, goal: AnalysisGoal, context: Any = None) -> AnalysisPlan:
        """
        Create an analysis plan based on the goal.
        
        Args:
            goal: The analysis goal
            context: Optional market context for tailoring
            
        Returns:
            AnalysisPlan with steps and agent assignments
        """
        self.current_goal = goal
        
        plans = {
            AnalysisGoal.QUICK_SCAN: AnalysisPlan(
                goal=goal,
                steps=["Get current price", "Quick technical check", "Generate brief outlook"],
                expected_agents=["Planner"],
                timeout_seconds=30,
                risk_tolerance='medium'
            ),
            AnalysisGoal.FULL_ANALYSIS: AnalysisPlan(
                goal=goal,
                steps=[
                    "Retrieve historical context",
                    "Multi-timeframe prediction",
                    "Conditional validation",
                    "Historical pattern check",
                    "Confidence synthesis"
                ],
                expected_agents=["Planner", "Validator", "Backtester", "Feedback"],
                timeout_seconds=120,
                risk_tolerance='medium'
            ),
            AnalysisGoal.RISK_ASSESSMENT: AnalysisPlan(
                goal=goal,
                steps=[
                    "Deep technical analysis",
                    "Global market impact",
                    "Failure scenario generation",
                    "Risk factor synthesis"
                ],
                expected_agents=["Validator", "Backtester"],
                timeout_seconds=60,
                risk_tolerance='low'  # Conservative
            ),
            AnalysisGoal.OPPORTUNITY_SCAN: AnalysisPlan(
                goal=goal,
                steps=[
                    "Trend identification",
                    "Entry level calculation",
                    "Risk/reward assessment",
                    "Timing optimization"
                ],
                expected_agents=["Planner", "Validator"],
                timeout_seconds=60,
                risk_tolerance='medium'
            ),
            AnalysisGoal.VALIDATION_FOCUS: AnalysisPlan(
                goal=goal,
                steps=[
                    "Generate hypothesis",
                    "Deep validation",
                    "Counter-argument generation",
                    "Strength assessment"
                ],
                expected_agents=["Planner", "Validator"],
                timeout_seconds=90,
                risk_tolerance='low'
            )
        }
        
        return plans.get(goal, plans[AnalysisGoal.FULL_ANALYSIS])
    
    def execute_plan(self, plan: AnalysisPlan, context: Any) -> dict:
        """
        Execute an analysis plan by coordinating agents.
        
        Args:
            plan: The analysis plan to execute
            context: Market context
            
        Returns:
            Analysis results dict
        """
        self.analysis_in_progress = True
        results = {
            'goal': plan.goal.value,
            'steps_completed': [],
            'agent_outputs': {},
            'final_decision': None
        }
        
        try:
            # Execute each step with appropriate agent
            for step in plan.steps:
                step_result = self._execute_step(step, plan, context, results)
                results['steps_completed'].append({
                    'step': step,
                    'success': step_result.get('success', False)
                })
                
                # Check quality and decide whether to continue
                if not self._quality_check(step_result, plan):
                    print(f"⚠️ Quality check failed at step: {step}")
                    results['quality_issue'] = step
                    break
            
            # Synthesize final decision
            results['final_decision'] = self._synthesize_decision(results, plan, context)
            
        except Exception as e:
            results['error'] = str(e)
            results['final_decision'] = self._fallback_decision(context)
        
        self.analysis_in_progress = False
        return results
    
    def _execute_step(
        self, 
        step: str, 
        plan: AnalysisPlan, 
        context: Any,
        current_results: dict
    ) -> dict:
        """Execute a single step of the plan."""
        
        step_lower = step.lower()
        
        # Retrieve appropriate agent
        if 'price' in step_lower or 'prediction' in step_lower or 'trend' in step_lower:
            agent_name = 'Planner'
        elif 'valid' in step_lower or 'counter' in step_lower or 'risk' in step_lower:
            agent_name = 'Validator'
        elif 'pattern' in step_lower or 'historical' in step_lower:
            agent_name = 'Backtester'
        else:
            agent_name = plan.expected_agents[0] if plan.expected_agents else 'Planner'
        
        agent = self.agents.get(agent_name)
        
        if agent is None:
            return {'success': False, 'error': f'Agent {agent_name} not available'}
        
        # Execute the step
        try:
            response = agent.analyze(context)
            
            # Record decision
            decision = SupervisorDecision(
                action=step,
                reasoning=f"Assigned to {agent_name} based on step requirements",
                assigned_agent=agent_name,
                parameters={'confidence': response.confidence}
            )
            self.decision_history.append(decision)
            
            current_results['agent_outputs'][agent_name] = {
                'content': response.content,
                'confidence': response.confidence,
                'reasoning': response.reasoning
            }
            
            return {'success': True, 'agent': agent_name, 'confidence': response.confidence}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _quality_check(self, step_result: dict, plan: AnalysisPlan) -> bool:
        """Check if step result meets quality threshold."""
        if not step_result.get('success', False):
            return False
        
        confidence = step_result.get('confidence', 0)
        
        # Thresholds based on risk tolerance
        thresholds = {
            'low': 0.4,    # Conservative - need higher confidence
            'medium': 0.25,
            'high': 0.15   # Aggressive - accept lower confidence
        }
        
        threshold = thresholds.get(plan.risk_tolerance, 0.25)
        return confidence >= threshold
    
    def _synthesize_decision(self, results: dict, plan: AnalysisPlan, context: Any) -> dict:
        """Synthesize final decision from all agent outputs."""
        outputs = results.get('agent_outputs', {})
        
        if not outputs:
            return self._fallback_decision(context)
        
        # Combine predictions from different agents
        directions = []
        confidences = []
        
        for agent_name, output in outputs.items():
            content = output.get('content', {})
            
            # Handle multi-timeframe predictions
            if isinstance(content, dict):
                for key, value in content.items():
                    if isinstance(value, dict) and 'direction' in value:
                        directions.append(value['direction'])
                        conf = value.get('confidence', output.get('confidence', 0.5))
                        if isinstance(conf, (int, float)):
                            confidences.append(conf if conf > 1 else conf * 100)
                    elif key == 'direction':
                        directions.append(value)
                        conf = content.get('confidence', output.get('confidence', 0.5))
                        if isinstance(conf, (int, float)):
                            confidences.append(conf if conf > 1 else conf * 100)
        
        # Determine consensus direction
        if directions:
            bullish_count = sum(1 for d in directions if d == 'bullish')
            bearish_count = sum(1 for d in directions if d == 'bearish')
            
            if bullish_count > bearish_count:
                final_direction = 'bullish'
            elif bearish_count > bullish_count:
                final_direction = 'bearish'
            else:
                final_direction = 'neutral'
        else:
            final_direction = 'neutral'
        
        # Average confidence
        avg_confidence = sum(confidences) / len(confidences) if confidences else 50
        
        return {
            'direction': final_direction,
            'confidence': round(avg_confidence, 1),
            'method': 'supervisor_synthesis',
            'agents_consulted': list(outputs.keys()),
            'goal_achieved': len(results.get('steps_completed', [])) == len(plan.steps)
        }
    
    def _fallback_decision(self, context: Any) -> dict:
        """Generate fallback decision when synthesis fails."""
        return {
            'direction': 'neutral',
            'confidence': 30,
            'method': 'fallback',
            'agents_consulted': [],
            'goal_achieved': False,
            'note': 'Analysis incomplete, defaulting to neutral stance'
        }
    
    def should_intervene(self, agent_outputs: dict) -> bool:
        """
        Decide if supervisor should intervene in agent workflow.
        
        Intervention triggers:
        - Conflicting directions with similar confidence
        - Very low confidence from primary agent
        - Detection of unusual market conditions
        """
        if len(agent_outputs) < 2:
            return False
        
        directions = []
        confidences = []
        
        for output in agent_outputs.values():
            content = output.get('content', {})
            if isinstance(content, dict):
                if 'direction' in content:
                    directions.append(content['direction'])
                    confidences.append(output.get('confidence', 0.5))
        
        # Intervene if significant conflict
        if len(set(directions)) > 1:
            conf_range = max(confidences) - min(confidences) if confidences else 0
            if conf_range < 0.2:  # Similar confidence but different directions
                return True
        
        # Intervene if overall confidence is very low
        if confidences and max(confidences) < 0.35:
            return True
        
        return False
    
    def get_decision_history(self) -> list[dict]:
        """Get the supervisor's decision history."""
        return [
            {
                'action': d.action,
                'reasoning': d.reasoning,
                'agent': d.assigned_agent,
                'timestamp': d.timestamp
            }
            for d in self.decision_history
        ]


def create_supervisor(orchestrator) -> SupervisorAgent:
    """
    Create a supervisor agent from an existing orchestrator.
    
    Args:
        orchestrator: AgentOrchestrator instance
        
    Returns:
        Configured SupervisorAgent
    """
    return SupervisorAgent(
        llm_client=orchestrator.planner.llm,
        agents={
            'Planner': orchestrator.planner,
            'Validator': orchestrator.validator,
            'Backtester': orchestrator.backtester,
            'Feedback': orchestrator.feedback
        },
        memory=orchestrator.memory
    )
