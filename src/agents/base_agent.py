"""Base agent class for all specialized agents."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Any
import json


@dataclass
class AgentResponse:
    """Standard response format from agents."""
    agent_name: str
    response_type: str  # 'prediction', 'validation', 'backtest', 'feedback'
    content: dict
    confidence: float  # 0-1
    reasoning: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: dict = field(default_factory=dict)


@dataclass
class MarketContext:
    """Market context passed to agents."""
    nifty_price: float
    nifty_change_percent: float
    technical_summary: dict
    pattern_summary: dict
    sentiment_summary: dict
    global_markets: dict
    news_headlines: list[str]
    historical_accuracy: Optional[float] = None
    similar_experiences: list[dict] = field(default_factory=list)


class BaseAgent(ABC):
    """Base class for all analysis agents."""
    
    def __init__(self, name: str, llm_client: Any = None):
        """
        Initialize agent.
        
        Args:
            name: Agent name
            llm_client: LangChain LLM client (optional)
        """
        self.name = name
        self.llm = llm_client
        self.history: list[AgentResponse] = []
    
    @abstractmethod
    def analyze(self, context: MarketContext) -> AgentResponse:
        """
        Perform analysis based on market context.
        
        Args:
            context: Current market context
            
        Returns:
            AgentResponse with analysis results
        """
        pass
    
    def _format_context_for_llm(self, context: MarketContext) -> str:
        """Format market context as text for LLM prompt."""
        
        # Format similar experiences
        experiences_text = "No similar historical scenarios found."
        if context.similar_experiences:
            experiences_text = "\n".join([
                f"- Date: {e['date']}, Trend: {e['scenario'].split('Trend: ')[1].split(',')[0]}, "
                f"Outcome: {e['outcome'].get('actual_change_percent', 0):+.2f}%"
                for e in context.similar_experiences[:3]
            ])

        return f"""
NIFTY 50 Current Status:
- Price: ₹{context.nifty_price:,.2f}
- Daily Change: {context.nifty_change_percent:+.2f}%

Technical Analysis:
- Overall Signal: {context.technical_summary.get('overall_signal', 'N/A')}
- Bullish Signals: {context.technical_summary.get('bullish_signals', 0)}
- Bearish Signals: {context.technical_summary.get('bearish_signals', 0)}
- RSI: {context.technical_summary.get('indicators', {}).get('rsi', 'N/A')}

Historical Context (RAG):
{experiences_text}

Pattern Analysis:
- Overall Bias: {context.pattern_summary.get('overall_pattern_bias', 'N/A')}
- Patterns Detected: {', '.join(p['name'] for p in context.pattern_summary.get('patterns', []))}

Sentiment Analysis:
- Overall Sentiment: {context.sentiment_summary.get('overall_sentiment', 'N/A')}
- Sentiment Score: {context.sentiment_summary.get('average_score', 0)}

Global Markets:
{self._format_global_markets(context.global_markets)}

Latest Headlines:
{chr(10).join('- ' + h for h in context.news_headlines[:5])}
"""
    
    def _format_global_markets(self, markets: dict) -> str:
        """Format global markets data."""
        if not markets:
            return "No global market data available"
        
        lines = []
        for name, data in markets.get('prices', {}).items():
            change = data.get('change_percent', 0)
            sign = '+' if change >= 0 else ''
            lines.append(f"- {name}: {sign}{change:.2f}%")
        
        return '\n'.join(lines)
    
    def _record_response(self, response: AgentResponse) -> None:
        """Record response in agent history."""
        self.history.append(response)
        
        # Keep only last 50 responses
        if len(self.history) > 50:
            self.history = self.history[-50:]
    
    def get_last_response(self) -> Optional[AgentResponse]:
        """Get the most recent response."""
        return self.history[-1] if self.history else None
    
    def clear_history(self) -> None:
        """Clear agent history."""
        self.history = []
    
    # ========================================================================
    # AGENTIC ENHANCEMENTS: Self-Critique and Reflection
    # ========================================================================
    
    def analyze_with_reflection(self, context: MarketContext, max_revisions: int = 1) -> AgentResponse:
        """
        Perform analysis with self-critique and optional revision.
        
        Implements a simplified ReAct pattern:
        1. Generate initial analysis
        2. Self-critique to identify flaws
        3. Revise if significant issues found
        
        Args:
            context: Current market context
            max_revisions: Maximum number of revision iterations (default: 1)
            
        Returns:
            AgentResponse with potentially revised analysis
        """
        # Step 1: Initial analysis
        initial_response = self.analyze(context)
        
        # Skip reflection if no LLM or confidence is already very high/low
        if not self.llm or initial_response.confidence > 0.85 or initial_response.confidence < 0.2:
            return initial_response
        
        current_response = initial_response
        revision_count = 0
        
        while revision_count < max_revisions:
            # Step 2: Self-critique
            critique = self._generate_self_critique(current_response, context)
            
            # Step 3: Check if revision needed
            if not critique.get('needs_revision', False):
                # Add critique metadata but don't revise
                current_response.metadata['self_critique'] = critique
                current_response.metadata['revised'] = False
                break
            
            # Step 4: Revise based on critique
            current_response = self._revise_analysis(current_response, critique, context)
            current_response.metadata['revised'] = True
            current_response.metadata['revision_count'] = revision_count + 1
            current_response.metadata['self_critique'] = critique
            
            revision_count += 1
        
        return current_response
    
    def _generate_self_critique(self, response: AgentResponse, context: MarketContext) -> dict:
        """
        Generate self-critique of the analysis.
        
        Args:
            response: The analysis to critique
            context: Original market context
            
        Returns:
            Dict with critique findings and revision recommendations
        """
        if not self.llm:
            return {'needs_revision': False, 'critique': 'No LLM for self-critique'}
        
        try:
            from langchain.schema import HumanMessage, SystemMessage
            
            critique_prompt = f"""You are a critical reviewer evaluating your own analysis.

YOUR PREVIOUS ANALYSIS:
{json.dumps(response.content, indent=2, default=str)}

REASONING PROVIDED:
{response.reasoning}

CONFIDENCE: {response.confidence * 100:.0f}%

MARKET CONTEXT SUMMARY:
- NIFTY Price: {context.nifty_price}
- Technical Signal: {context.technical_summary.get('overall_signal', 'N/A')}
- Sentiment: {context.sentiment_summary.get('overall_sentiment', 'N/A')}

Critically evaluate your analysis:
1. What assumptions might be wrong?
2. What data did you overlook?
3. Is the confidence level appropriate?
4. Are there logical gaps in the reasoning?

Respond in JSON:
{{
    "blind_spots": ["<overlooked factor 1>", "<overlooked factor 2>"],
    "questionable_assumptions": ["<assumption 1>", "<assumption 2>"],
    "confidence_appropriate": true | false,
    "suggested_confidence_adjustment": <-20 to +20>,
    "critical_flaw_found": true | false,
    "revision_suggestion": "<what to change if revision needed>",
    "needs_revision": true | false
}}"""

            messages = [
                SystemMessage(content="You are a self-critical AI analyst reviewing your own work."),
                HumanMessage(content=critique_prompt)
            ]
            
            llm_response = self.llm.invoke(messages)
            
            # Parse response
            import re
            json_match = re.search(r'\{[\s\S]*\}', llm_response.content)
            if json_match:
                critique = json.loads(json_match.group())
                return critique
            else:
                return {'needs_revision': False, 'critique': 'Could not parse critique response'}
                
        except Exception as e:
            print(f"Self-critique failed: {e}")
            return {'needs_revision': False, 'error': str(e)}
    
    def _revise_analysis(
        self, 
        original: AgentResponse, 
        critique: dict, 
        context: MarketContext
    ) -> AgentResponse:
        """
        Revise analysis based on self-critique.
        
        Args:
            original: Original analysis response
            critique: Self-critique findings
            context: Market context
            
        Returns:
            Revised AgentResponse
        """
        if not self.llm:
            return original
        
        try:
            from langchain.schema import HumanMessage, SystemMessage
            
            revision_prompt = f"""Based on self-critique, revise your analysis.

ORIGINAL ANALYSIS:
{json.dumps(original.content, indent=2, default=str)}

SELF-CRITIQUE FINDINGS:
- Blind spots: {critique.get('blind_spots', [])}
- Questionable assumptions: {critique.get('questionable_assumptions', [])}
- Suggested adjustment: {critique.get('suggested_confidence_adjustment', 0)}%
- Revision suggestion: {critique.get('revision_suggestion', 'N/A')}

MARKET CONTEXT:
- NIFTY: {context.nifty_price}, Change: {context.nifty_change_percent:.2f}%
- Technical: {context.technical_summary.get('overall_signal', 'N/A')}

Generate a revised analysis addressing the critique. Respond in the same JSON format as before, with improved reasoning."""

            messages = [
                SystemMessage(content=f"You are {self.name}, revising your analysis based on self-reflection."),
                HumanMessage(content=revision_prompt)
            ]
            
            llm_response = self.llm.invoke(messages)
            
            # Parse revised content
            import re
            json_match = re.search(r'\{[\s\S]*\}', llm_response.content)
            if json_match:
                revised_content = json.loads(json_match.group())
                
                # Apply confidence adjustment
                adjustment = critique.get('suggested_confidence_adjustment', 0)
                revised_confidence = max(0.1, min(0.9, original.confidence + (adjustment / 100)))
                
                revised_response = AgentResponse(
                    agent_name=self.name,
                    response_type=original.response_type,
                    content=revised_content,
                    confidence=revised_confidence,
                    reasoning=revised_content.get('reasoning', original.reasoning),
                    metadata={
                        'method': 'revised_with_reflection',
                        'original_confidence': original.confidence,
                        'adjustment_applied': adjustment
                    }
                )
                
                self._record_response(revised_response)
                return revised_response
            
        except Exception as e:
            print(f"Revision failed: {e}")
        
        return original
    
    # ========================================================================
    # AGENTIC ENHANCEMENTS: Debate Support
    # ========================================================================
    
    def debate_respond(
        self, 
        topic: str, 
        my_position: dict, 
        opponent_arguments: list[dict],
        round_num: int = 1
    ) -> dict:
        """
        Respond to opponent's arguments in a structured debate.
        
        Args:
            topic: The debate topic (e.g., "NIFTY direction")
            my_position: This agent's position/prediction
            opponent_arguments: List of opponent's arguments from previous rounds
            round_num: Current debate round
            
        Returns:
            Dict with counter-arguments and updated position
        """
        if not self.llm:
            # Rule-based debate response
            return self._rule_based_debate_response(topic, my_position, opponent_arguments)
        
        try:
            from langchain.schema import HumanMessage, SystemMessage
            
            opponent_text = "\n".join([
                f"- {arg.get('agent', 'Opponent')}: {arg.get('argument', '')}"
                for arg in opponent_arguments
            ]) if opponent_arguments else "No opponent arguments yet."
            
            debate_prompt = f"""DEBATE ROUND {round_num}: {topic}

YOUR POSITION:
{json.dumps(my_position, indent=2, default=str)}

OPPONENT'S ARGUMENTS:
{opponent_text}

As {self.name}, respond to the opponent's arguments while defending your position.
Be logical, cite evidence, and acknowledge valid points while refuting weak ones.

Respond in JSON:
{{
    "counter_arguments": [
        {{"point": "<opponent point>", "rebuttal": "<your rebuttal>"}},
    ],
    "concessions": ["<any valid opponent points you acknowledge>"],
    "strengthened_position": "<your refined position after debate>",
    "confidence_change": <-10 to +10>,
    "key_argument": "<your strongest single argument>"
}}"""

            messages = [
                SystemMessage(content=f"You are {self.name} in a structured debate."),
                HumanMessage(content=debate_prompt)
            ]
            
            llm_response = self.llm.invoke(messages)
            
            import re
            json_match = re.search(r'\{[\s\S]*\}', llm_response.content)
            if json_match:
                return json.loads(json_match.group())
                
        except Exception as e:
            print(f"Debate response failed: {e}")
        
        return self._rule_based_debate_response(topic, my_position, opponent_arguments)
    
    def _rule_based_debate_response(
        self, 
        topic: str, 
        my_position: dict, 
        opponent_arguments: list[dict]
    ) -> dict:
        """Generate simple rule-based debate response when LLM unavailable."""
        return {
            'counter_arguments': [
                {'point': 'Opponent view', 'rebuttal': 'My analysis remains consistent'}
            ],
            'concessions': [],
            'strengthened_position': my_position.get('direction', 'neutral'),
            'confidence_change': 0,
            'key_argument': f"Based on {self.name}'s analysis methodology"
        }

