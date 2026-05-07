"""
Test suite for Agentic Features.

This module tests all the new agentic capabilities:
1. Conditional routing (quick_validate vs deep_validate)
2. Self-critique and reflection
3. Agent debate mechanism
4. Tool-enabled agents
5. LangGraph workflow
6. Supervisor agent

Run with: pytest src/agents/test_agentic_features.py -v
"""

import pytest
from unittest.mock import Mock, MagicMock
import json

from .base_agent import BaseAgent, AgentResponse, MarketContext


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_context():
    """Create a mock MarketContext for testing."""
    return MarketContext(
        nifty_price=23500.0,
        nifty_change_percent=0.5,
        technical_summary={
            'overall_signal': 'bullish',
            'bullish_signals': 3,
            'bearish_signals': 1,
            'indicators': {'rsi': 55, 'macd': {'signal': 'bullish'}}
        },
        pattern_summary={'overall_pattern_bias': 'bullish', 'patterns': []},
        sentiment_summary={'overall_sentiment': 'positive', 'average_score': 0.3},
        global_markets={'prices': {}, 'sentiment': {'overall': 'bullish'}},
        news_headlines=['NIFTY hits new high', 'FII buying continues']
    )


@pytest.fixture
def mock_prediction():
    """Create a mock prediction for testing."""
    return {
        'direction': 'bullish',
        'confidence': 65,
        'current_price': 23500,
        'target_price_low': 23700,
        'target_price_high': 24000,
        'expected_change_percent': 1.5,
        'supporting_factors': ['Technical bullish', 'Sentiment positive'],
        'risk_factors': ['Global uncertainty']
    }


@pytest.fixture
def high_confidence_prediction():
    """Create a high confidence prediction for quick_validate testing."""
    return {
        'direction': 'bullish',
        'confidence': 82,
        'current_price': 23500,
        'target_price_low': 23800,
        'target_price_high': 24200,
        'expected_change_percent': 2.0,
    }


@pytest.fixture
def low_confidence_prediction():
    """Create a low confidence prediction for deep_validate testing."""
    return {
        'direction': 'bearish',
        'confidence': 45,
        'current_price': 23500,
        'target_price_low': 22800,
        'target_price_high': 23100,
        'expected_change_percent': -2.5,
    }


# ============================================================================
# Test: Conditional Routing (quick_validate / deep_validate)
# ============================================================================

class TestConditionalRouting:
    """Test the conditional routing in ValidatorAgent."""
    
    def test_quick_validate_exists(self):
        """Test that quick_validate method exists."""
        from .validator_agent import ValidatorAgent
        validator = ValidatorAgent(llm_client=None)
        assert hasattr(validator, 'quick_validate')
    
    def test_deep_validate_exists(self):
        """Test that deep_validate method exists."""
        from .validator_agent import ValidatorAgent
        validator = ValidatorAgent(llm_client=None)
        assert hasattr(validator, 'deep_validate')
    
    def test_quick_validate_returns_response(self, mock_context, high_confidence_prediction):
        """Test quick_validate returns an AgentResponse."""
        from .validator_agent import ValidatorAgent
        validator = ValidatorAgent(llm_client=None)
        
        response = validator.quick_validate(mock_context, high_confidence_prediction)
        
        assert isinstance(response, AgentResponse)
        assert response.response_type == 'validation'
        assert 'validation_mode' in response.content
        assert response.content['validation_mode'] == 'quick'
    
    def test_deep_validate_returns_response(self, mock_context, low_confidence_prediction):
        """Test deep_validate returns an AgentResponse with debate_recommended flag."""
        from .validator_agent import ValidatorAgent
        validator = ValidatorAgent(llm_client=None)
        
        response = validator.deep_validate(mock_context, low_confidence_prediction)
        
        assert isinstance(response, AgentResponse)
        assert response.content['validation_mode'] == 'deep'
        assert 'strongly_disagrees' in response.content
        assert 'debate_recommended' in response.content
    
    def test_quick_validate_is_faster(self, mock_context, high_confidence_prediction):
        """Test that quick_validate produces simpler output."""
        from .validator_agent import ValidatorAgent
        validator = ValidatorAgent(llm_client=None)
        
        response = validator.quick_validate(mock_context, high_confidence_prediction)
        
        # Quick validation should have fewer counter_arguments
        assert len(response.content.get('counter_arguments', [])) == 0


# ============================================================================
# Test: Self-Critique and Reflection
# ============================================================================

class TestSelfCritique:
    """Test the self-critique mechanism in BaseAgent."""
    
    def test_analyze_with_reflection_exists(self):
        """Test that analyze_with_reflection method exists."""
        # Create a concrete implementation for testing
        class TestAgent(BaseAgent):
            def analyze(self, context):
                return AgentResponse(
                    agent_name=self.name,
                    response_type='test',
                    content={'test': True},
                    confidence=0.6,
                    reasoning='Test reasoning'
                )
        
        agent = TestAgent("TestAgent", llm_client=None)
        assert hasattr(agent, 'analyze_with_reflection')
    
    def test_analyze_with_reflection_without_llm(self, mock_context):
        """Test that analyze_with_reflection falls back to analyze without LLM."""
        class TestAgent(BaseAgent):
            def analyze(self, context):
                return AgentResponse(
                    agent_name=self.name,
                    response_type='test',
                    content={'test': True},
                    confidence=0.6,
                    reasoning='Test reasoning'
                )
        
        agent = TestAgent("TestAgent", llm_client=None)
        response = agent.analyze_with_reflection(mock_context)
        
        assert isinstance(response, AgentResponse)
        assert response.content['test'] == True


# ============================================================================
# Test: Agent Debate Mechanism
# ============================================================================

class TestAgentDebate:
    """Test the AgentDebate class."""
    
    def test_agent_debate_import(self):
        """Test that AgentDebate can be imported."""
        from .agent_debate import AgentDebate, DebateResult
        assert AgentDebate is not None
    
    def test_debate_respond_exists(self):
        """Test that debate_respond method exists in BaseAgent."""
        class TestAgent(BaseAgent):
            def analyze(self, context):
                return AgentResponse(
                    agent_name=self.name,
                    response_type='test',
                    content={},
                    confidence=0.5,
                    reasoning=''
                )
        
        agent = TestAgent("Test", None)
        assert hasattr(agent, 'debate_respond')
    
    def test_debate_respond_returns_dict(self):
        """Test that debate_respond returns proper dict structure."""
        class TestAgent(BaseAgent):
            def analyze(self, context):
                return AgentResponse(
                    agent_name=self.name,
                    response_type='test',
                    content={},
                    confidence=0.5,
                    reasoning=''
                )
        
        agent = TestAgent("Test", None)
        response = agent.debate_respond(
            topic="Test topic",
            my_position={'direction': 'bullish'},
            opponent_arguments=[],
            round_num=1
        )
        
        assert isinstance(response, dict)
        assert 'counter_arguments' in response
        assert 'strengthened_position' in response
    
    def test_create_debate_helper(self):
        """Test the create_debate helper function."""
        from .agent_debate import create_debate
        
        mock_planner = Mock()
        mock_validator = Mock()
        
        debate = create_debate(mock_planner, mock_validator)
        
        assert debate is not None
        assert 'Planner' in debate.agents
        assert 'Validator' in debate.agents


# ============================================================================
# Test: Agent Tools
# ============================================================================

class TestAgentTools:
    """Test the AgentToolkit class."""
    
    def test_toolkit_import(self):
        """Test AgentToolkit can be imported."""
        from .agent_tools import AgentToolkit
        assert AgentToolkit is not None
    
    def test_toolkit_has_tools(self):
        """Test toolkit provides tools."""
        from .agent_tools import AgentToolkit
        
        toolkit = AgentToolkit()
        tools = toolkit.get_tools()
        
        assert len(tools) > 0
    
    def test_toolkit_has_expected_tools(self):
        """Test toolkit has expected tool names."""
        from .agent_tools import AgentToolkit
        
        toolkit = AgentToolkit()
        tool_names = [t.name for t in toolkit.get_tools()]
        
        expected_tools = ['get_live_price', 'get_technicals', 'search_news', 'query_memory']
        for expected in expected_tools:
            assert expected in tool_names, f"Missing tool: {expected}"
    
    def test_get_tool_by_name(self):
        """Test retrieving a specific tool."""
        from .agent_tools import AgentToolkit
        
        toolkit = AgentToolkit()
        tool = toolkit.get_tool('get_live_price')
        
        assert tool is not None
        assert tool.name == 'get_live_price'


# ============================================================================
# Test: Tool-Enabled Agent
# ============================================================================

class TestToolEnabledAgent:
    """Test the ToolEnabledAgent class."""
    
    def test_tool_enabled_agent_import(self):
        """Test ToolEnabledAgent can be imported."""
        from .tool_enabled_agent import ToolEnabledAgent
        assert ToolEnabledAgent is not None
    
    def test_tool_enabled_agent_has_analyze_with_tools(self):
        """Test ToolEnabledAgent has analyze_with_tools method."""
        from .tool_enabled_agent import ToolEnabledAgent
        from .agent_tools import AgentToolkit
        
        class TestToolAgent(ToolEnabledAgent):
            def analyze(self, context):
                return AgentResponse(
                    agent_name=self.name,
                    response_type='test',
                    content={'direction': 'neutral'},
                    confidence=0.5,
                    reasoning='Test'
                )
        
        agent = TestToolAgent("Test", None, AgentToolkit())
        assert hasattr(agent, 'analyze_with_tools')
    
    def test_get_reasoning_trace(self):
        """Test that reasoning trace can be retrieved."""
        from .tool_enabled_agent import ToolEnabledAgent
        
        class TestToolAgent(ToolEnabledAgent):
            def analyze(self, context):
                return AgentResponse(
                    agent_name=self.name,
                    response_type='test',
                    content={'direction': 'neutral'},
                    confidence=0.5,
                    reasoning='Test'
                )
        
        agent = TestToolAgent("Test", None)
        trace = agent.get_reasoning_trace()
        
        assert isinstance(trace, list)


# ============================================================================
# Test: LangGraph Workflow
# ============================================================================

class TestAgenticWorkflow:
    """Test the LangGraph-based workflow."""
    
    def test_workflow_module_import(self):
        """Test workflow module can be imported."""
        from .agentic_workflow import create_initial_state, should_continue
        assert create_initial_state is not None
    
    def test_create_initial_state(self, mock_context):
        """Test creating initial workflow state."""
        from .agentic_workflow import create_initial_state
        
        state = create_initial_state(mock_context)
        
        assert state['nifty_price'] == mock_context.nifty_price
        assert state['iteration'] == 0
        assert state['validation_status'] == 'pending'
    
    def test_should_continue_routing(self):
        """Test the should_continue routing logic."""
        from .agentic_workflow import should_continue
        
        # Test finalize on high confidence
        high_conf_state = {
            'confidence': 0.85,
            'iteration': 1,
            'max_iterations': 3,
            'validation_status': 'passed'
        }
        assert should_continue(high_conf_state) == 'finalize'
        
        # Test reanalyze on debate needed
        debate_state = {
            'confidence': 0.5,
            'iteration': 1,
            'max_iterations': 3,
            'validation_status': 'debate_needed'
        }
        assert should_continue(debate_state) == 'reanalyze'


# ============================================================================
# Test: Supervisor Agent
# ============================================================================

class TestSupervisorAgent:
    """Test the SupervisorAgent class."""
    
    def test_supervisor_import(self):
        """Test SupervisorAgent can be imported."""
        from .supervisor_agent import SupervisorAgent, AnalysisGoal
        assert SupervisorAgent is not None
        assert AnalysisGoal is not None
    
    def test_interpret_query(self):
        """Test query interpretation."""
        from .supervisor_agent import SupervisorAgent, AnalysisGoal
        
        supervisor = SupervisorAgent()
        
        assert supervisor.interpret_query("quick analysis") == AnalysisGoal.QUICK_SCAN
        assert supervisor.interpret_query("what are the risks?") == AnalysisGoal.RISK_ASSESSMENT
        assert supervisor.interpret_query("is this a good time to buy?") == AnalysisGoal.OPPORTUNITY_SCAN
        assert supervisor.interpret_query("full market analysis") == AnalysisGoal.FULL_ANALYSIS
    
    def test_create_plan(self):
        """Test plan creation."""
        from .supervisor_agent import SupervisorAgent, AnalysisGoal
        
        supervisor = SupervisorAgent()
        plan = supervisor.create_plan(AnalysisGoal.FULL_ANALYSIS)
        
        assert plan is not None
        assert len(plan.steps) > 0
        assert len(plan.expected_agents) > 0
    
    def test_create_supervisor_helper(self):
        """Test the create_supervisor helper function."""
        from .supervisor_agent import create_supervisor
        
        mock_orchestrator = Mock()
        mock_orchestrator.planner = Mock()
        mock_orchestrator.planner.llm = None
        mock_orchestrator.validator = Mock()
        mock_orchestrator.backtester = Mock()
        mock_orchestrator.feedback = Mock()
        mock_orchestrator.memory = Mock()
        
        supervisor = create_supervisor(mock_orchestrator)
        
        assert supervisor is not None
        assert 'Planner' in supervisor.agents


# ============================================================================
# Integration Test: Orchestrator with Conditional Routing
# ============================================================================

class TestOrchestratorIntegration:
    """Integration tests for the enhanced orchestrator."""
    
    def test_orchestrator_has_debate_methods(self):
        """Test orchestrator has new debate methods."""
        from .orchestrator import AgentOrchestrator
        
        # This might need configuration, so just check method existence
        import inspect
        source = inspect.getsource(AgentOrchestrator)
        
        assert '_run_agent_debate' in source
        assert '_apply_debate_result' in source


# ============================================================================
# Run tests if called directly
# ============================================================================

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
