"""Planner Agent - Creates market predictions based on analysis."""

from typing import Any, Optional
import json

from .base_agent import BaseAgent, AgentResponse, MarketContext


class PlannerAgent(BaseAgent):
    """
    Planner Agent analyzes market data and creates predictions.
    
    Responsibilities:
    - Analyze technical indicators
    - Consider global market conditions
    - Factor in news sentiment
    - Generate 1-month prediction with reasoning
    """
    
    SYSTEM_PROMPT = """You are an expert financial analyst specializing in the Indian stock market, 
particularly the NIFTY 50 index. Your role is to analyze market data and create well-reasoned 
predictions for the next 1 month.

You must provide:
1. Direction prediction (bullish/bearish/neutral)
2. Target price range
3. Key supporting factors
4. Risk factors to watch
5. Initial confidence estimate (0-100%)

SIMILAR EXPERIENCES (RAG):
You may receive "Similar Past Experiences". Use these to guide your prediction.
- If past similar scenarios were Bullish, lean Bullish.
- If past scenarios failed, be more cautious.
- Cite these historical examples in your reasoning.

Be data-driven and cite specific indicators that support your analysis.
Always acknowledge uncertainty and provide balanced analysis.

IMPORTANT: This is for educational/analytical purposes only. Not financial advice."""

    ANALYSIS_PROMPT = """Based on the following market data, provide a 1-month prediction for NIFTY 50.

{context}

Provide your analysis in the following JSON format:
{{
    "direction": "bullish" | "bearish" | "neutral",
    "current_price": <current price>,
    "target_price_low": <lower target>,
    "target_price_high": <upper target>,
    "expected_change_percent": <expected % change>,
    "confidence": <0-100>,
    "supporting_factors": [
        "<factor 1>",
        "<factor 2>",
        "<factor 3>"
    ],
    "risk_factors": [
        "<risk 1>",
        "<risk 2>"
    ],
    "key_levels": {{
        "support": <support level>,
        "resistance": <resistance level>
    }},
    "reasoning": "<detailed reasoning for this prediction>"
}}"""

    def __init__(self, llm_client: Any = None):
        super().__init__("Planner Agent", llm_client)
    
    def analyze(self, context: MarketContext) -> AgentResponse:
        """
        Analyze market context and create prediction.
        
        Args:
            context: Current market context
            
        Returns:
            AgentResponse with prediction
        """
        if self.llm:
            return self._analyze_with_llm(context)
        else:
            return self._analyze_rule_based(context)
    
    def _analyze_with_llm(self, context: MarketContext) -> AgentResponse:
        """Use LLM for analysis."""
        from langchain.schema import HumanMessage, SystemMessage
        
        try:
            formatted_context = self._format_context_for_llm(context)
            prompt = self.ANALYSIS_PROMPT.format(context=formatted_context)
            
            messages = [
                SystemMessage(content=self.SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            
            response = self.llm.invoke(messages)
            
            # Parse JSON from response
            response_text = response.content
            
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                prediction = json.loads(json_match.group())
            else:
                raise ValueError("Could not parse JSON from LLM response")
            
            agent_response = AgentResponse(
                agent_name=self.name,
                response_type='prediction',
                content=prediction,
                confidence=prediction.get('confidence', 50) / 100,
                reasoning=prediction.get('reasoning', ''),
                metadata={'method': 'llm'}
            )
            
            self._record_response(agent_response)
            return agent_response
            
        except Exception as e:
            print(f"LLM analysis failed: {e}, falling back to rule-based")
            return self._analyze_rule_based(context)
    
    def _analyze_rule_based(self, context: MarketContext) -> AgentResponse:
        """Rule-based analysis when LLM is not available."""
        
        # Gather signals
        tech_signal = context.technical_summary.get('overall_signal', 'neutral')
        tech_strength = context.technical_summary.get('overall_strength', 0.5)
        pattern_bias = context.pattern_summary.get('overall_pattern_bias', 'neutral')
        sentiment = context.sentiment_summary.get('overall_sentiment', 'neutral')
        sentiment_score = context.sentiment_summary.get('average_score', 0)
        
        # Calculate direction scores
        bullish_score = 0
        bearish_score = 0
        
        # Technical analysis contribution
        if tech_signal == 'bullish':
            bullish_score += tech_strength * 30
        elif tech_signal == 'bearish':
            bearish_score += tech_strength * 30
        
        # Pattern analysis contribution
        if pattern_bias == 'bullish':
            bullish_score += 25
        elif pattern_bias == 'bearish':
            bearish_score += 25
        
        # Sentiment contribution
        if sentiment == 'positive':
            bullish_score += max(0, sentiment_score * 20)
        elif sentiment == 'negative':
            bearish_score += abs(min(0, sentiment_score * 20))
        
        # Global markets contribution
        global_sentiment = context.global_markets.get('sentiment', {}).get('overall', 'mixed')
        if global_sentiment == 'bullish':
            bullish_score += 15
        elif global_sentiment == 'bearish':
            bearish_score += 15
        
        # Determine direction
        net_score = bullish_score - bearish_score
        if net_score > 10:
            direction = 'bullish'
        elif net_score < -10:
            direction = 'bearish'
        else:
            direction = 'neutral'
        
        # Calculate expected change
        if direction == 'bullish':
            expected_change = min(net_score / 10, 5)  # Cap at 5%
        elif direction == 'bearish':
            expected_change = max(net_score / 10, -5)  # Cap at -5%
        else:
            expected_change = 0
        
        # Calculate target prices
        current_price = context.nifty_price
        target_low = current_price * (1 + (expected_change - 2) / 100)
        target_high = current_price * (1 + (expected_change + 2) / 100)
        
        # Calculate confidence
        confidence = min(abs(net_score) + 30, 80)  # 30-80% range
        
        # Get support/resistance from technical analysis
        indicators = context.technical_summary.get('indicators', {})
        support_resistance = indicators.get('support_resistance', {})
        
        # Build supporting and risk factors
        supporting_factors = []
        risk_factors = []
        
        if tech_signal == direction or direction == 'neutral':
            supporting_factors.append(f"Technical analysis shows {tech_signal} signals")
        else:
            risk_factors.append(f"Technical analysis conflicts with prediction ({tech_signal})")
        
        if pattern_bias == direction or direction == 'neutral':
            patterns = context.pattern_summary.get('patterns', [])
            if patterns:
                supporting_factors.append(f"Pattern: {patterns[0]['name']} detected")
        else:
            risk_factors.append(f"Pattern analysis shows {pattern_bias} bias")
        
        if sentiment == 'positive' and direction in ['bullish', 'neutral']:
            supporting_factors.append("Positive news sentiment")
        elif sentiment == 'negative' and direction in ['bearish', 'neutral']:
            supporting_factors.append("Negative news sentiment")
        else:
            risk_factors.append(f"News sentiment is {sentiment}")
        
        global_bullish = context.global_markets.get('sentiment', {}).get('bullish_count', 0)
        global_bearish = context.global_markets.get('sentiment', {}).get('bearish_count', 0)
        
        if global_bullish > global_bearish:
            supporting_factors.append("Global markets showing positive momentum")
        elif global_bearish > global_bullish:
            risk_factors.append("Global markets under pressure")
        
        prediction = {
            'direction': direction,
            'current_price': round(current_price, 2),
            'target_price_low': round(target_low, 2),
            'target_price_high': round(target_high, 2),
            'expected_change_percent': round(expected_change, 2),
            'confidence': round(confidence),
            'supporting_factors': supporting_factors[:5],
            'risk_factors': risk_factors[:3],
            'key_levels': {
                'support': support_resistance.get('support', round(current_price * 0.95, 2)),
                'resistance': support_resistance.get('resistance', round(current_price * 1.05, 2))
            },
            'reasoning': self._generate_reasoning(
                direction, expected_change, supporting_factors, risk_factors
            )
        }
        
        agent_response = AgentResponse(
            agent_name=self.name,
            response_type='prediction',
            content=prediction,
            confidence=confidence / 100,
            reasoning=prediction['reasoning'],
            metadata={'method': 'rule_based'}
        )
        
        self._record_response(agent_response)
        return agent_response
    
    def _generate_reasoning(
        self,
        direction: str,
        expected_change: float,
        supporting_factors: list[str],
        risk_factors: list[str]
    ) -> str:
        """Generate reasoning text for the prediction."""
        direction_text = {
            'bullish': 'upward movement',
            'bearish': 'downward movement',
            'neutral': 'sideways consolidation'
        }
        
        reasoning = f"Based on comprehensive analysis, NIFTY 50 is expected to show {direction_text[direction]} "
        reasoning += f"with an expected change of {expected_change:+.1f}% over the next month. "
        
        if supporting_factors:
            reasoning += f"This is supported by: {'; '.join(supporting_factors[:3])}. "
        
        if risk_factors:
            reasoning += f"Key risks include: {'; '.join(risk_factors[:2])}."
        
        return reasoning
