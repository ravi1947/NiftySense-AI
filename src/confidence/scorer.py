"""Confidence scoring system for predictions."""

from dataclasses import dataclass
from typing import Optional

from ..config import settings


@dataclass
class ConfidenceScore:
    """Detailed confidence score breakdown."""
    final_score: float
    technical_score: float
    agent_agreement_score: float
    historical_pattern_score: float
    sentiment_score: float
    historical_accuracy_score: float
    adjustments: list[tuple[str, float]]
    explanation: str


class ConfidenceScorer:
    """
    Calculates multi-factor confidence scores for predictions.
    
    Factors:
    - Technical consensus (25%)
    - Agent agreement (25%)
    - Historical pattern success (20%)
    - Sentiment alignment (15%)
    - Historical accuracy (15%)
    """
    
    def __init__(self):
        self.weights = settings.confidence
    
    def calculate(
        self,
        technical_summary: dict,
        agent_responses: dict,
        backtest_result: dict,
        sentiment_summary: dict,
        historical_accuracy: Optional[float] = None
    ) -> ConfidenceScore:
        """
        Calculate comprehensive confidence score.
        
        Args:
            technical_summary: Technical analysis summary
            agent_responses: Responses from all agents
            backtest_result: Backtesting results
            sentiment_summary: Sentiment analysis summary
            historical_accuracy: Historical prediction accuracy (0-1)
            
        Returns:
            ConfidenceScore with detailed breakdown
        """
        adjustments = []
        
        # 1. Technical Consensus Score
        technical_score = self._calculate_technical_score(technical_summary)
        
        # 2. Agent Agreement Score
        agent_agreement_score = self._calculate_agent_agreement(agent_responses)
        
        # 3. Historical Pattern Score
        pattern_score = self._calculate_pattern_score(backtest_result)
        
        # 4. Sentiment Score
        sentiment_score = self._calculate_sentiment_score(sentiment_summary)
        
        # 5. Historical Accuracy Score
        accuracy_score = self._calculate_accuracy_score(historical_accuracy)
        
        # Calculate weighted base score
        base_score = (
            technical_score * self.weights.technical_weight +
            agent_agreement_score * self.weights.agent_agreement_weight +
            pattern_score * self.weights.historical_pattern_weight +
            sentiment_score * self.weights.sentiment_weight +
            accuracy_score * self.weights.historical_accuracy_weight
        )
        
        # Apply adjustments
        final_score = base_score
        
        # Volatility adjustment
        volatility = technical_summary.get('indicators', {}).get('volatility', {}).get('atr_percent', 1)
        if volatility > 2:
            adjustment = self.weights.high_volatility_penalty * (volatility / 3)
            final_score += adjustment
            adjustments.append(('High volatility', adjustment))
        
        # Counter-argument penalty from validator
        validator_response = agent_responses.get('validator', {}).get('response', {})
        counter_args = len(validator_response.get('counter_arguments', []))
        if counter_args > 2:
            adjustment = self.weights.counter_argument_penalty * counter_args
            final_score += adjustment
            adjustments.append((f'{counter_args} counter-arguments', adjustment))
        
        # Clamp final score
        final_score = max(0.15, min(0.85, final_score))
        
        explanation = self._generate_explanation(
            final_score,
            technical_score,
            agent_agreement_score,
            pattern_score,
            sentiment_score,
            accuracy_score,
            adjustments
        )
        
        return ConfidenceScore(
            final_score=round(final_score, 2),
            technical_score=round(technical_score, 2),
            agent_agreement_score=round(agent_agreement_score, 2),
            historical_pattern_score=round(pattern_score, 2),
            sentiment_score=round(sentiment_score, 2),
            historical_accuracy_score=round(accuracy_score, 2),
            adjustments=adjustments,
            explanation=explanation
        )
    
    def _calculate_technical_score(self, summary: dict) -> float:
        """Calculate technical consensus score."""
        if not summary:
            return 0.5
        
        bullish = summary.get('bullish_signals', 0)
        bearish = summary.get('bearish_signals', 0)
        total = bullish + bearish
        
        if total == 0:
            return 0.5
        
        # Higher score when signals align
        consensus = abs(bullish - bearish) / total
        strength = summary.get('overall_strength', 0.5)
        
        return (consensus + strength) / 2
    
    def _calculate_agent_agreement(self, responses: dict) -> float:
        """Calculate agent agreement score."""
        confidences = []
        
        for agent_name in ['planner', 'validator', 'backtester']:
            if agent_name in responses:
                conf = responses[agent_name].get('confidence', 0.5)
                confidences.append(conf)
        
        if not confidences:
            return 0.5
        
        # Agreement = low standard deviation of confidences
        avg = sum(confidences) / len(confidences)
        variance = sum((c - avg) ** 2 for c in confidences) / len(confidences)
        std = variance ** 0.5
        
        # Convert to agreement score (lower std = higher agreement)
        agreement = max(0, 1 - (std * 2))
        
        return (agreement + avg) / 2
    
    def _calculate_pattern_score(self, backtest: dict) -> float:
        """Calculate historical pattern success score."""
        if not backtest or 'error' in backtest:
            return 0.5
        
        success_rate = backtest.get('historical_success_rate')
        if success_rate is None:
            return 0.5
        
        return success_rate / 100
    
    def _calculate_sentiment_score(self, summary: dict) -> float:
        """Calculate sentiment alignment score."""
        if not summary:
            return 0.5
        
        sentiment = summary.get('overall_sentiment', 'neutral')
        score = summary.get('average_score', 0)
        
        # Map sentiment to score
        if sentiment == 'positive':
            return min(0.5 + score * 0.5, 1.0)
        elif sentiment == 'negative':
            return max(0.5 + score * 0.5, 0.0)
        else:
            return 0.5
    
    def _calculate_accuracy_score(self, accuracy: Optional[float]) -> float:
        """Calculate historical accuracy score."""
        if accuracy is None:
            return 0.5  # Neutral if no history
        
        return accuracy
    
    def _generate_explanation(
        self,
        final: float,
        technical: float,
        agreement: float,
        pattern: float,
        sentiment: float,
        accuracy: float,
        adjustments: list
    ) -> str:
        """Generate human-readable explanation of confidence score."""
        
        level = 'high' if final >= 0.7 else ('medium' if final >= 0.5 else 'low')
        
        explanation = f"Confidence Level: {level.upper()} ({final*100:.0f}%)\n\n"
        explanation += "Score Breakdown:\n"
        explanation += f"• Technical Consensus: {technical*100:.0f}%\n"
        explanation += f"• Agent Agreement: {agreement*100:.0f}%\n"
        explanation += f"• Historical Patterns: {pattern*100:.0f}%\n"
        explanation += f"• Sentiment Alignment: {sentiment*100:.0f}%\n"
        explanation += f"• Historical Accuracy: {accuracy*100:.0f}%\n"
        
        if adjustments:
            explanation += "\nAdjustments Applied:\n"
            for reason, adj in adjustments:
                explanation += f"• {reason}: {adj*100:+.0f}%\n"
        
        return explanation
