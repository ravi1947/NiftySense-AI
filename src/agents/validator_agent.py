"""Validator Agent - Critiques predictions and adjusts confidence."""

from typing import Any, Optional
import json

from .base_agent import BaseAgent, AgentResponse, MarketContext


class ValidatorAgent(BaseAgent):
    """
    Validator Agent critiques predictions from the Planner Agent.
    
    Responsibilities:
    - Identify potential flaws in prediction
    - Consider counter-arguments
    - Assess risk factors
    - Adjust confidence score
    - Provide critique and suggestions
    """
    
    SYSTEM_PROMPT = """You are a critical financial analyst who evaluates market predictions.
Your role is to challenge predictions, identify blind spots, and ensure balanced analysis.

You must:
1. Identify potential flaws or biases in the prediction
2. Consider scenarios where the prediction could fail
3. Evaluate if confidence level is appropriate
4. Suggest adjustments to the prediction
5. Provide a revised confidence score

Be constructive but thorough in your critique. Consider black swan events,
market sentiment shifts, and technical invalidation levels."""

    VALIDATION_PROMPT = """Evaluate the following NIFTY 50 prediction:

PREDICTION:
{prediction}

CURRENT MARKET CONTEXT:
{context}

Provide your validation in the following JSON format:
{{
    "validation_passed": true | false,
    "original_confidence": <original confidence %>,
    "revised_confidence": <your revised confidence %>,
    "confidence_adjustment_reason": "<why you adjusted confidence>",
    "strengths": [
        "<strength 1>",
        "<strength 2>"
    ],
    "weaknesses": [
        "<weakness 1>",
        "<weakness 2>"
    ],
    "counter_arguments": [
        "<counter argument 1>",
        "<counter argument 2>"
    ],
    "failure_scenarios": [
        "<scenario 1>",
        "<scenario 2>"
    ],
    "suggested_adjustments": {{
        "direction": "<same or revised direction>",
        "target_price_adjustment": "<higher/lower/same>",
        "key_recommendation": "<main suggestion>"
    }},
    "risk_rating": "low" | "medium" | "high",
    "overall_assessment": "<summary of validation>"
}}"""

    def __init__(self, llm_client: Any = None):
        super().__init__("Validator Agent", llm_client)
    
    def analyze(self, context: MarketContext, prediction: Optional[dict] = None) -> AgentResponse:
        """
        Validate a prediction from the Planner Agent.
        
        Args:
            context: Current market context
            prediction: Prediction to validate (from Planner Agent)
            
        Returns:
            AgentResponse with validation results
        """
        if prediction is None:
            return AgentResponse(
                agent_name=self.name,
                response_type='validation',
                content={'error': 'No prediction provided for validation'},
                confidence=0,
                reasoning='Cannot validate without a prediction'
            )
        
        if self.llm:
            return self._validate_with_llm(context, prediction)
        else:
            return self._validate_rule_based(context, prediction)
    
    def _validate_with_llm(self, context: MarketContext, prediction: dict) -> AgentResponse:
        """Use LLM for validation."""
        from langchain.schema import HumanMessage, SystemMessage
        from ..llm import get_llm_logger
        import time
        
        llm_logger = get_llm_logger()
        start_time = time.time()
        
        try:
            formatted_context = self._format_context_for_llm(context)
            prediction_text = json.dumps(prediction, indent=2)
            prompt = self.VALIDATION_PROMPT.format(
                prediction=prediction_text,
                context=formatted_context
            )
            
            full_prompt = f"SYSTEM: {self.SYSTEM_PROMPT}\n\nUSER: {prompt}"
            
            messages = [
                SystemMessage(content=self.SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            
            response = self.llm.invoke(messages)
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Log successful request
            llm_logger.log_request(
                agent_name="ValidatorAgent",
                provider=getattr(self.llm, '_llm_type', 'unknown'),
                model=getattr(self.llm, 'model_name', 'unknown'),
                prompt=full_prompt,
                response=response.content,
                duration_ms=duration_ms,
                success=True
            )
            
            # Parse JSON from response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response.content)
            if json_match:
                validation = json.loads(json_match.group())
            else:
                raise ValueError("Could not parse JSON from LLM response")
            
            agent_response = AgentResponse(
                agent_name=self.name,
                response_type='validation',
                content=validation,
                confidence=validation.get('revised_confidence', 50) / 100,
                reasoning=validation.get('overall_assessment', ''),
                metadata={'method': 'llm'}
            )
            
            self._record_response(agent_response)
            return agent_response
            
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Log failed request
            llm_logger.log_request(
                agent_name="ValidatorAgent",
                provider=getattr(self.llm, '_llm_type', 'unknown') if self.llm else 'none',
                model=getattr(self.llm, 'model_name', 'unknown') if self.llm else 'none',
                prompt=full_prompt if 'full_prompt' in locals() else 'N/A',
                response='',
                duration_ms=duration_ms,
                success=False,
                error=str(e)
            )
            
            print(f"LLM validation failed: {e}, falling back to rule-based")
            return self._validate_rule_based(context, prediction)
    
    def _validate_rule_based(self, context: MarketContext, prediction: dict) -> AgentResponse:
        """Rule-based validation when LLM is not available."""
        
        original_confidence = prediction.get('confidence', 50)
        direction = prediction.get('direction', 'neutral')
        expected_change = prediction.get('expected_change_percent', 0)
        
        strengths = []
        weaknesses = []
        counter_arguments = []
        failure_scenarios = []
        confidence_adjustment = 0
        
        # Check technical alignment
        tech_signal = context.technical_summary.get('overall_signal', 'neutral')
        if tech_signal == direction:
            strengths.append("Technical analysis aligns with prediction")
            confidence_adjustment += 5
        elif tech_signal != 'neutral' and tech_signal != direction:
            weaknesses.append(f"Technical analysis shows {tech_signal}, contradicting {direction} prediction")
            confidence_adjustment -= 10
            counter_arguments.append(f"Technical indicators suggest {tech_signal} movement")
        
        # Check RSI extremes
        rsi_raw = context.technical_summary.get('indicators', {}).get('rsi', 50)
        try:
            if isinstance(rsi_raw, dict):
                rsi = float(rsi_raw.get('value', 50))
            else:
                rsi = float(rsi_raw)
        except (ValueError, TypeError):
            rsi = 50.0
        
        if direction == 'bullish' and rsi > 70:
            weaknesses.append(f"RSI at {rsi:.0f} indicates overbought conditions")
            counter_arguments.append("Market may be due for a pullback given overbought RSI")
            confidence_adjustment -= 10
        elif direction == 'bearish' and rsi < 30:
            weaknesses.append(f"RSI at {rsi} indicates oversold conditions")
            counter_arguments.append("Market may bounce given oversold RSI")
            confidence_adjustment -= 10
        
        # Check pattern alignment
        pattern_bias = context.pattern_summary.get('overall_pattern_bias', 'neutral')
        if pattern_bias == direction:
            strengths.append(f"Chart patterns support {direction} outlook")
            confidence_adjustment += 5
        elif pattern_bias != 'neutral' and pattern_bias != direction:
            weaknesses.append(f"Chart patterns show {pattern_bias} bias")
            confidence_adjustment -= 5
        
        # Check sentiment alignment
        sentiment = context.sentiment_summary.get('overall_sentiment', 'neutral')
        if (sentiment == 'positive' and direction == 'bullish') or \
           (sentiment == 'negative' and direction == 'bearish'):
            strengths.append("News sentiment supports prediction")
        elif sentiment != 'neutral':
            sentiment_mapping = {'positive': 'bullish', 'negative': 'bearish'}
            if sentiment_mapping.get(sentiment) != direction:
                weaknesses.append(f"News sentiment is {sentiment}, contradicting prediction")
                counter_arguments.append(f"Market sentiment may shift based on {sentiment} news flow")
                confidence_adjustment -= 5
        
        # Check global markets
        global_sentiment = context.global_markets.get('sentiment', {}).get('overall', 'mixed')
        if global_sentiment == 'bullish' and direction == 'bearish':
            counter_arguments.append("Global markets are positive which may limit downside")
            confidence_adjustment -= 5
        elif global_sentiment == 'bearish' and direction == 'bullish':
            counter_arguments.append("Global weakness may drag down Indian markets")
            confidence_adjustment -= 5
        
        # Check volatility
        atr_percent = context.technical_summary.get('indicators', {}).get('volatility', {}).get('atr_percent', 1)
        if atr_percent > 2:
            weaknesses.append(f"High volatility (ATR {atr_percent:.1f}%) increases prediction uncertainty")
            confidence_adjustment -= 10
            failure_scenarios.append("High volatility could trigger unexpected moves")
        
        # Check prediction magnitude
        if abs(expected_change) > 5:
            weaknesses.append(f"Expected change of {expected_change:+.1f}% is aggressive for 1 month")
            counter_arguments.append("Historical monthly moves rarely exceed 5%")
            confidence_adjustment -= 5
        
        # Generate failure scenarios
        if direction == 'bullish':
            failure_scenarios.extend([
                "Unexpected negative news or earnings disappointment",
                "Global market correction dragging down Indian indices",
                "RBI hawkish policy surprise or inflation spike"
            ])
        elif direction == 'bearish':
            failure_scenarios.extend([
                "Strong earnings season lifting market sentiment",
                "FII inflows reversing the trend",
                "Positive global cues overcoming local weakness"
            ])
        else:
            failure_scenarios.extend([
                "Breakout from consolidation range in either direction",
                "Major macro event shifting market direction"
            ])
        
        # Calculate revised confidence
        revised_confidence = max(20, min(90, original_confidence + confidence_adjustment))
        
        # Determine risk rating
        if abs(confidence_adjustment) > 15 or len(weaknesses) > 3:
            risk_rating = 'high'
        elif abs(confidence_adjustment) > 8 or len(weaknesses) > 1:
            risk_rating = 'medium'
        else:
            risk_rating = 'low'
        
        # Determine if validation passed
        validation_passed = revised_confidence >= 40 and len(weaknesses) <= 3
        
        # Generate suggested adjustments
        suggested_adjustments = {
            'direction': direction if validation_passed else 'neutral',
            'target_price_adjustment': 'same' if validation_passed else 'conservative',
            'key_recommendation': self._generate_recommendation(
                validation_passed, weaknesses, risk_rating
            )
        }
        
        validation = {
            'validation_passed': validation_passed,
            'original_confidence': original_confidence,
            'revised_confidence': revised_confidence,
            'confidence_adjustment_reason': self._generate_adjustment_reason(
                confidence_adjustment, weaknesses, strengths
            ),
            'strengths': strengths[:3],
            'weaknesses': weaknesses[:3],
            'counter_arguments': counter_arguments[:3],
            'failure_scenarios': failure_scenarios[:3],
            'suggested_adjustments': suggested_adjustments,
            'risk_rating': risk_rating,
            'overall_assessment': self._generate_assessment(
                validation_passed, revised_confidence, risk_rating, direction
            )
        }
        
        agent_response = AgentResponse(
            agent_name=self.name,
            response_type='validation',
            content=validation,
            confidence=revised_confidence / 100,
            reasoning=validation['overall_assessment'],
            metadata={'method': 'rule_based'}
        )
        
        self._record_response(agent_response)
        return agent_response
    
    def _generate_adjustment_reason(
        self,
        adjustment: int,
        weaknesses: list[str],
        strengths: list[str]
    ) -> str:
        """Generate reason for confidence adjustment."""
        if adjustment > 0:
            return f"Increased by {adjustment}% due to confirming signals: {'; '.join(strengths[:2])}"
        elif adjustment < 0:
            return f"Decreased by {abs(adjustment)}% due to concerns: {'; '.join(weaknesses[:2])}"
        else:
            return "No adjustment needed - analysis is balanced"
    
    def _generate_recommendation(
        self,
        passed: bool,
        weaknesses: list[str],
        risk_rating: str
    ) -> str:
        """Generate key recommendation."""
        if passed and risk_rating == 'low':
            return "Prediction appears solid. Monitor key support/resistance levels."
        elif passed and risk_rating == 'medium':
            return "Proceed with caution. Keep position sizes moderate."
        elif passed and risk_rating == 'high':
            return "High uncertainty. Consider reducing target or waiting for confirmation."
        else:
            return "Multiple concerns identified. Recommend reassessing or staying neutral."
    
    def _generate_assessment(
        self,
        passed: bool,
        confidence: int,
        risk_rating: str,
        direction: str
    ) -> str:
        """Generate overall assessment."""
        if passed:
            return (f"Validation PASSED with revised confidence of {confidence}%. "
                    f"The {direction} prediction has merit but carries {risk_rating} risk. "
                    "Key assumptions should be monitored closely.")
        else:
            return (f"Validation FLAGGED concerns. Confidence reduced to {confidence}%. "
                    f"The {direction} prediction has significant weaknesses. "
                    "Recommend more conservative positioning or waiting for clarity.")
    
    # ========================================================================
    # AGENTIC ENHANCEMENTS: Conditional Routing Methods
    # ========================================================================
    
    def quick_validate(self, context: MarketContext, prediction: dict) -> AgentResponse:
        """
        Lightweight validation for high-confidence predictions (>75%).
        
        Performs only essential checks:
        - Technical alignment
        - Basic sentiment check
        - No deep counter-argument analysis
        
        Args:
            context: Current market context
            prediction: High-confidence prediction to validate
            
        Returns:
            AgentResponse with quick validation results
        """
        original_confidence = prediction.get('confidence', 50)
        direction = prediction.get('direction', 'neutral')
        
        strengths = []
        weaknesses = []
        confidence_adjustment = 0
        
        # Quick technical check
        tech_signal = context.technical_summary.get('overall_signal', 'neutral')
        if tech_signal == direction:
            strengths.append("Technical confirmation")
            confidence_adjustment += 3
        elif tech_signal != 'neutral' and tech_signal != direction:
            weaknesses.append(f"Technical divergence: {tech_signal}")
            confidence_adjustment -= 5
        
        # Quick sentiment check
        sentiment = context.sentiment_summary.get('overall_sentiment', 'neutral')
        sentiment_map = {'positive': 'bullish', 'negative': 'bearish'}
        if sentiment_map.get(sentiment) == direction:
            strengths.append("Sentiment aligned")
        elif sentiment != 'neutral' and sentiment_map.get(sentiment) != direction:
            weaknesses.append("Sentiment divergence")
            confidence_adjustment -= 3
        
        # Quick RSI extreme check
        rsi = context.technical_summary.get('indicators', {}).get('rsi', 50)
        try:
            rsi = float(rsi) if not isinstance(rsi, dict) else float(rsi.get('value', 50))
        except:
            rsi = 50.0
            
        if (direction == 'bullish' and rsi > 75) or (direction == 'bearish' and rsi < 25):
            weaknesses.append("RSI at extreme")
            confidence_adjustment -= 5
        
        revised_confidence = max(40, min(95, original_confidence + confidence_adjustment))
        
        validation = {
            'validation_passed': True,  # Quick validation is generally permissive
            'original_confidence': original_confidence,
            'revised_confidence': revised_confidence,
            'confidence_adjustment_reason': "Quick validation with minimal adjustment",
            'strengths': strengths,
            'weaknesses': weaknesses,
            'counter_arguments': [],
            'failure_scenarios': ["Unexpected macro shock", "Black swan event"],
            'suggested_adjustments': {
                'direction': direction,
                'target_price_adjustment': 'same',
                'key_recommendation': "High confidence prediction - monitor for invalidation signals"
            },
            'risk_rating': 'low' if len(weaknesses) == 0 else 'medium',
            'overall_assessment': f"Quick validation PASSED. Prediction maintains {direction} outlook with {revised_confidence}% confidence.",
            'validation_mode': 'quick',
            'strongly_disagrees': False
        }
        
        agent_response = AgentResponse(
            agent_name=self.name,
            response_type='validation',
            content=validation,
            confidence=revised_confidence / 100,
            reasoning=validation['overall_assessment'],
            metadata={'method': 'quick_validate'}
        )
        
        self._record_response(agent_response)
        return agent_response
    
    def deep_validate(self, context: MarketContext, prediction: dict) -> AgentResponse:
        """
        Comprehensive validation for low-confidence or uncertain predictions.
        
        Performs extensive checks:
        - Full technical analysis
        - Sentiment analysis with counter-arguments
        - Historical pattern matching
        - Failure scenario generation  
        - VIX/volatility impact assessment
        - Multiple timeframe alignment check
        
        Args:
            context: Current market context
            prediction: Prediction requiring deep validation
            
        Returns:
            AgentResponse with comprehensive validation results
        """
        original_confidence = prediction.get('confidence', 50)
        direction = prediction.get('direction', 'neutral')
        expected_change = prediction.get('expected_change_percent', 0)
        
        strengths = []
        weaknesses = []
        counter_arguments = []
        failure_scenarios = []
        confidence_adjustment = 0
        
        # === TECHNICAL DEEP DIVE ===
        tech_signal = context.technical_summary.get('overall_signal', 'neutral')
        
        # Check alignment
        if tech_signal == direction:
            strengths.append("Strong technical alignment with prediction")
            confidence_adjustment += 7
        elif tech_signal != 'neutral' and tech_signal != direction:
            weaknesses.append(f"CRITICAL: Technical signal ({tech_signal}) contradicts {direction} prediction")
            counter_arguments.append(f"Technical indicators favor {tech_signal} move")
            confidence_adjustment -= 15
        
        # RSI analysis
        rsi = context.technical_summary.get('indicators', {}).get('rsi', 50)
        try:
            rsi = float(rsi) if not isinstance(rsi, dict) else float(rsi.get('value', 50))
        except:
            rsi = 50.0
            
        if direction == 'bullish':
            if rsi > 70:
                weaknesses.append(f"Overbought RSI ({rsi:.0f}) - mean reversion risk")
                counter_arguments.append("RSI divergence could trigger pullback")
                confidence_adjustment -= 12
                failure_scenarios.append("RSI-driven profit booking cascade")
            elif rsi < 40:
                strengths.append("RSI has room to expand higher")
        elif direction == 'bearish':
            if rsi < 30:
                weaknesses.append(f"Oversold RSI ({rsi:.0f}) - bounce risk")
                counter_arguments.append("Oversold conditions often trigger relief rallies")
                confidence_adjustment -= 12
                failure_scenarios.append("Short-covering rally from oversold levels")
            elif rsi > 60:
                strengths.append("RSI has room to decline")
        
        # === PATTERN ANALYSIS ===
        pattern_bias = context.pattern_summary.get('overall_pattern_bias', 'neutral')
        patterns = context.pattern_summary.get('patterns', [])
        
        if pattern_bias == direction:
            strengths.append(f"Chart patterns confirm {direction} outlook")
            confidence_adjustment += 5
        elif pattern_bias != 'neutral' and pattern_bias != direction:
            weaknesses.append(f"Chart pattern bias ({pattern_bias}) conflicts with prediction")
            confidence_adjustment -= 8
        
        # Check for specific high-risk patterns
        high_risk_patterns = ['head_and_shoulders', 'double_top', 'double_bottom', 'wedge']
        for pattern in patterns:
            if any(hrp in pattern.get('name', '').lower() for hrp in high_risk_patterns):
                if pattern.get('bias') != direction:
                    failure_scenarios.append(f"Pattern breakdown: {pattern.get('name')}")
        
        # === SENTIMENT DEEP ANALYSIS ===
        sentiment = context.sentiment_summary.get('overall_sentiment', 'neutral')
        sentiment_score = context.sentiment_summary.get('average_score', 0)
        
        sentiment_map = {'positive': 'bullish', 'negative': 'bearish'}
        if sentiment_map.get(sentiment) == direction:
            strengths.append(f"News sentiment supports {direction} view (score: {sentiment_score:.2f})")
            confidence_adjustment += 5
        elif sentiment != 'neutral':
            if sentiment_map.get(sentiment) != direction:
                weaknesses.append(f"Sentiment ({sentiment}) contradicts prediction")
                counter_arguments.append(f"Market mood is {sentiment} which may override technicals")
                confidence_adjustment -= 8
        
        # Check sentiment extremes (contrarian)
        if abs(sentiment_score) > 0.7:
            counter_arguments.append(f"Extreme sentiment ({sentiment_score:.2f}) often precedes reversals")
            failure_scenarios.append("Contrarian reversal from extreme sentiment")
        
        # === GLOBAL MARKETS IMPACT ===
        global_markets = context.global_markets.get('prices', {})
        global_sentiment = context.global_markets.get('sentiment', {}).get('overall', 'mixed')
        
        if global_sentiment == 'bullish' and direction == 'bearish':
            counter_arguments.append("Global markets positive - may limit downside")
            failure_scenarios.append("Global risk-on rally lifting all markets")
            confidence_adjustment -= 7
        elif global_sentiment == 'bearish' and direction == 'bullish':
            counter_arguments.append("Global weakness may drag Indian markets")
            failure_scenarios.append("Global sell-off triggering FII exit")
            confidence_adjustment -= 7
        
        # === VOLATILITY ASSESSMENT ===
        volatility = context.technical_summary.get('indicators', {}).get('volatility', {})
        atr_percent = volatility.get('atr_percent', 1) if isinstance(volatility, dict) else 1
        
        if atr_percent > 2:
            weaknesses.append(f"High volatility (ATR: {atr_percent:.1f}%) increases uncertainty")
            confidence_adjustment -= 10
            failure_scenarios.append("Volatility spike causing erratic price action")
        
        # === PREDICTION MAGNITUDE CHECK ===
        if abs(expected_change) > 5:
            weaknesses.append(f"Target move ({expected_change:+.1f}%) is aggressive")
            counter_arguments.append("Historical monthly moves rarely exceed 5%")
            confidence_adjustment -= 7
        elif abs(expected_change) > 3:
            counter_arguments.append(f"Above-average expected move may face resistance")
        
        # === BLACK SWAN SCENARIOS ===
        failure_scenarios.extend([
            "Geopolitical shock or global crisis",
            "Unexpected central bank policy action",
            "Major fraud or corporate scandal in index heavyweight"
        ])
        
        # === CALCULATE FINAL METRICS ===
        revised_confidence = max(15, min(85, original_confidence + confidence_adjustment))
        
        # Determine strongly_disagrees flag (key for debate triggering)
        strongly_disagrees = (
            confidence_adjustment <= -20 or
            len(weaknesses) >= 4 or
            (tech_signal != 'neutral' and tech_signal != direction and abs(confidence_adjustment) >= 15)
        )
        
        # Determine risk rating
        if abs(confidence_adjustment) > 20 or len(weaknesses) >= 4:
            risk_rating = 'high'
        elif abs(confidence_adjustment) > 10 or len(weaknesses) >= 2:
            risk_rating = 'medium'
        else:
            risk_rating = 'low'
        
        # Validation passes if reasonable confidence remains
        validation_passed = revised_confidence >= 35 and not strongly_disagrees
        
        # Generate adjustments
        suggested_direction = direction if validation_passed else 'neutral'
        target_adjustment = 'same' if validation_passed else 'conservative'
        
        if strongly_disagrees:
            suggested_direction = tech_signal if tech_signal != 'neutral' else 'neutral'
            target_adjustment = 'reject'
        
        validation = {
            'validation_passed': validation_passed,
            'original_confidence': original_confidence,
            'revised_confidence': revised_confidence,
            'confidence_adjustment_reason': self._generate_adjustment_reason(
                confidence_adjustment, weaknesses, strengths
            ),
            'strengths': strengths[:4],
            'weaknesses': weaknesses[:4],
            'counter_arguments': counter_arguments[:4],
            'failure_scenarios': failure_scenarios[:5],
            'suggested_adjustments': {
                'direction': suggested_direction,
                'target_price_adjustment': target_adjustment,
                'key_recommendation': self._generate_recommendation(
                    validation_passed, weaknesses, risk_rating
                )
            },
            'risk_rating': risk_rating,
            'overall_assessment': self._generate_deep_assessment(
                validation_passed, revised_confidence, risk_rating, 
                direction, strongly_disagrees
            ),
            'validation_mode': 'deep',
            'strongly_disagrees': strongly_disagrees,
            'debate_recommended': strongly_disagrees
        }
        
        agent_response = AgentResponse(
            agent_name=self.name,
            response_type='validation',
            content=validation,
            confidence=revised_confidence / 100,
            reasoning=validation['overall_assessment'],
            metadata={'method': 'deep_validate', 'strongly_disagrees': strongly_disagrees}
        )
        
        self._record_response(agent_response)
        return agent_response
    
    def _generate_deep_assessment(
        self,
        passed: bool,
        confidence: int,
        risk_rating: str,
        direction: str,
        strongly_disagrees: bool
    ) -> str:
        """Generate assessment for deep validation."""
        if strongly_disagrees:
            return (f"STRONGLY DISAGREES with {direction} prediction. "
                    f"Revised confidence: {confidence}%. Multiple critical concerns identified. "
                    "Recommending debate for resolution or alternative position.")
        elif passed:
            return (f"Deep validation PASSED with {confidence}% confidence. "
                    f"The {direction} prediction is viable but carries {risk_rating} risk. "
                    "Proceed with appropriate position sizing.")
        else:
            return (f"Deep validation FLAGGED significant concerns. Confidence: {confidence}%. "
                    f"The {direction} prediction has material weaknesses. "
                    "Recommend neutral stance or reduced exposure.")

