"""
Tool-Enabled Agent - Base class for agents that can use tools autonomously.

This extends BaseAgent with the ability to:
1. Decide which tools to use based on the situation
2. Execute tools and incorporate results
3. Iterate through ReAct-style reasoning loops
"""

from typing import Any, Optional
from dataclasses import dataclass
import json

from .base_agent import BaseAgent, AgentResponse, MarketContext
from .agent_tools import AgentToolkit


@dataclass
class ThoughtAction:
    """Represents a thought-action pair in ReAct reasoning."""
    thought: str
    action: str
    action_input: str
    observation: dict
    

class ToolEnabledAgent(BaseAgent):
    """
    Agent that can autonomously use tools to gather information.
    
    Implements a simplified ReAct (Reason + Act) pattern:
    1. Think about what information is needed
    2. Select and execute appropriate tool
    3. Observe result and update analysis
    4. Repeat until confident or max iterations reached
    """
    
    def __init__(
        self, 
        name: str, 
        llm_client: Any = None,
        toolkit: Optional[AgentToolkit] = None,
        max_iterations: int = 5
    ):
        """
        Initialize tool-enabled agent.
        
        Args:
            name: Agent name
            llm_client: LangChain LLM client
            toolkit: AgentToolkit with available tools
            max_iterations: Maximum tool use iterations
        """
        super().__init__(name, llm_client)
        self.toolkit = toolkit
        self.max_iterations = max_iterations
        self.reasoning_trace: list[ThoughtAction] = []
    
    def analyze_with_tools(self, context: MarketContext, goal: str = "") -> AgentResponse:
        """
        Analyze using tools autonomously.
        
        Args:
            context: Market context
            goal: Specific analysis goal (optional)
            
        Returns:
            AgentResponse with tool-augmented analysis
        """
        if not self.toolkit or not self.llm:
            # Fall back to standard analysis if no tools/LLM
            return self.analyze(context)
        
        self.reasoning_trace = []
        accumulated_info = {}
        
        goal = goal or f"Generate a comprehensive market prediction for NIFTY 50"
        
        print(f"🔧 {self.name} starting tool-enabled analysis...")
        
        for iteration in range(self.max_iterations):
            # Step 1: Think about what's needed
            thought_action = self._think_and_act(
                context, 
                goal, 
                accumulated_info,
                iteration
            )
            
            if thought_action is None:
                # Agent decided no more tools needed
                print(f"   ✅ Analysis complete after {iteration} tool calls")
                break
            
            self.reasoning_trace.append(thought_action)
            
            # Step 2: Execute the tool
            if thought_action.action == "FINISH":
                break
            
            observation = self.toolkit.execute_tool(
                thought_action.action,
                thought_action.action_input
            )
            
            thought_action.observation = observation
            
            # Step 3: Accumulate information
            accumulated_info[thought_action.action] = observation
            
            print(f"   🔧 Used tool: {thought_action.action}")
        
        # Generate final analysis incorporating tool results
        return self._generate_final_analysis(context, accumulated_info, goal)
    
    def _think_and_act(
        self,
        context: MarketContext,
        goal: str,
        accumulated_info: dict,
        iteration: int
    ) -> Optional[ThoughtAction]:
        """
        Think about what action to take next.
        
        Returns None if no action needed.
        """
        if not self.llm:
            return None
        
        try:
            from langchain.schema import HumanMessage, SystemMessage
            
            # Build context of what we already know
            known_info = "\n".join([
                f"- {tool}: {json.dumps(result, default=str)[:200]}..."
                for tool, result in accumulated_info.items()
            ]) if accumulated_info else "No tools used yet."
            
            # Build available tools description
            tools_desc = "\n".join([
                f"- {tool.name}: {tool.description}"
                for tool in self.toolkit.get_tools()
            ])
            
            prompt = f"""You are {self.name} working towards: {goal}

CURRENT MARKET CONTEXT:
- NIFTY Price: {context.nifty_price}
- Change: {context.nifty_change_percent:.2f}%
- Technical Signal: {context.technical_summary.get('overall_signal', 'N/A')}
- Sentiment: {context.sentiment_summary.get('overall_sentiment', 'N/A')}

INFORMATION GATHERED SO FAR:
{known_info}

AVAILABLE TOOLS:
{tools_desc}

ITERATION: {iteration + 1}/{self.max_iterations}

Based on what you know and what you still need, decide your next action.
If you have enough information to make a confident prediction, respond with FINISH.

Respond in JSON:
{{
    "thought": "<your reasoning about what information is needed>",
    "action": "<tool_name or FINISH>",
    "action_input": "<input for the tool, or empty if FINISH>"
}}"""

            messages = [
                SystemMessage(content="You are a tool-using agent. Decide which tool to use or finish."),
                HumanMessage(content=prompt)
            ]
            
            response = self.llm.invoke(messages)
            
            # Parse response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response.content)
            if json_match:
                result = json.loads(json_match.group())
                
                action = result.get('action', 'FINISH')
                
                if action == 'FINISH':
                    return None
                
                return ThoughtAction(
                    thought=result.get('thought', ''),
                    action=action,
                    action_input=result.get('action_input', ''),
                    observation={}
                )
            
        except Exception as e:
            print(f"Think-and-act failed: {e}")
        
        return None
    
    def _generate_final_analysis(
        self,
        context: MarketContext,
        tool_results: dict,
        goal: str
    ) -> AgentResponse:
        """
        Generate final analysis incorporating tool results.
        """
        if not self.llm:
            # Rule-based fallback
            return self.analyze(context)
        
        try:
            from langchain.schema import HumanMessage, SystemMessage
            
            # Format tool results
            tools_info = "\n".join([
                f"### {tool}:\n{json.dumps(result, indent=2, default=str)}"
                for tool, result in tool_results.items()
            ]) if tool_results else "No additional tool information gathered."
            
            prompt = f"""Generate final analysis for: {goal}

MARKET CONTEXT:
- NIFTY Price: {context.nifty_price}
- Change: {context.nifty_change_percent:.2f}%
- Technical Signal: {context.technical_summary.get('overall_signal', 'N/A')}
- Patterns: {context.pattern_summary.get('overall_pattern_bias', 'N/A')}
- Sentiment: {context.sentiment_summary.get('overall_sentiment', 'N/A')}

TOOL-GATHERED INFORMATION:
{tools_info}

REASONING STEPS TAKEN:
{json.dumps([{'thought': t.thought, 'action': t.action} for t in self.reasoning_trace], indent=2)}

Generate a comprehensive prediction in JSON:
{{
    "direction": "bullish" | "bearish" | "neutral",
    "confidence": <0-100>,
    "current_price": <price>,
    "target_price_low": <conservative target>,
    "target_price_high": <optimistic target>,
    "expected_change_percent": <expected % move>,
    "supporting_factors": ["<factor 1>", "<factor 2>"],
    "risk_factors": ["<risk 1>", "<risk 2>"],
    "tools_used": ["<tool names>"],
    "reasoning": "<comprehensive reasoning>"
}}"""

            messages = [
                SystemMessage(content=f"You are {self.name} generating a final prediction."),
                HumanMessage(content=prompt)
            ]
            
            response = self.llm.invoke(messages)
            
            # Parse response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response.content)
            if json_match:
                content = json.loads(json_match.group())
                
                return AgentResponse(
                    agent_name=self.name,
                    response_type='prediction',
                    content=content,
                    confidence=content.get('confidence', 50) / 100,
                    reasoning=content.get('reasoning', ''),
                    metadata={
                        'method': 'tool_enabled',
                        'tools_used': list(tool_results.keys()),
                        'iterations': len(self.reasoning_trace)
                    }
                )
            
        except Exception as e:
            print(f"Final analysis generation failed: {e}")
        
        # Fallback to standard analysis
        return self.analyze(context)
    
    def get_reasoning_trace(self) -> list[dict]:
        """Get the reasoning trace as a list of dicts."""
        return [
            {
                'thought': t.thought,
                'action': t.action,
                'action_input': t.action_input,
                'observation': t.observation
            }
            for t in self.reasoning_trace
        ]
