"""Trade Quality Scoring System.

Calculates a quality score to gate trade execution.
Only executes trades above the quality threshold.
"""

from dataclasses import dataclass
from typing import Optional, Literal


@dataclass
class TradeQuality:
    """Trade quality assessment result."""
    score: float                    # 0-100
    recommendation: Literal['execute', 'reduce_size', 'skip']
    components: dict                # Breakdown of score by component
    reasoning: str
    warnings: list


class TradeQualityScorer:
    """
    Calculates trade quality score based on multiple factors.
    
    Scoring weights:
    - Confluence: 30% (1W/1M alignment)
    - Regime Fit: 25% (strategy matches market regime)
    - Volume Confirmation: 20% (volume supports move)
    - RSI Divergence: 15% (divergence bonus/penalty)
    - Historical Accuracy: 10% (system's recent performance)
    """
    
    # Scoring weights
    WEIGHTS = {
        'confluence': 0.30,
        'regime_fit': 0.25,
        'volume_confirmation': 0.20,
        'rsi_divergence': 0.15,
        'historical_accuracy': 0.10
    }
    
    # Thresholds
    EXECUTE_THRESHOLD = 70       # Score >= 70: Full execution
    REDUCE_SIZE_THRESHOLD = 50   # Score 50-70: Reduce position size
    # Score < 50: Skip trade
    
    def __init__(self, historical_accuracy: float = 60.0):
        """
        Initialize scorer.
        
        Args:
            historical_accuracy: System's historical accuracy percentage (0-100)
        """
        self.historical_accuracy = historical_accuracy
    
    def calculate_quality(
        self,
        confluence_score: float,
        regime: str,
        strategy_direction: str,
        trend_direction: str,
        relative_volume: float,
        rsi_divergence: Optional[str] = None,
        current_rsi: Optional[float] = None
    ) -> TradeQuality:
        """
        Calculate overall trade quality score.
        
        Args:
            confluence_score: Confluence score from orchestrator (0-100)
            regime: Market regime ('trending', 'ranging', 'volatile', 'transitioning')
            strategy_direction: Proposed trade direction ('bullish', 'bearish', 'neutral')
            trend_direction: Current trend direction from regime detector
            relative_volume: Today's volume relative to average (e.g., 1.5 = 150% of avg)
            rsi_divergence: RSI divergence type ('bullish', 'bearish', None)
            current_rsi: Current RSI value
        
        Returns:
            TradeQuality with score, recommendation, and detailed breakdown
        """
        components = {}
        warnings = []
        
        # 1. Confluence Score (30%)
        confluence_component = min(confluence_score, 100)
        components['confluence'] = confluence_component
        
        if confluence_component < 50:
            warnings.append("⚠️ Low confluence - timeframes not aligned")
        
        # 2. Regime Fit Score (25%)
        regime_fit = self._calculate_regime_fit(
            regime, strategy_direction, trend_direction
        )
        components['regime_fit'] = regime_fit['score']
        
        if regime_fit['warning']:
            warnings.append(regime_fit['warning'])
        
        # 3. Volume Confirmation (20%)
        volume_score = self._calculate_volume_score(relative_volume, strategy_direction)
        components['volume_confirmation'] = volume_score['score']
        
        if volume_score['warning']:
            warnings.append(volume_score['warning'])
        
        # 4. RSI Divergence (15%)
        divergence_score = self._calculate_divergence_score(
            rsi_divergence, strategy_direction, current_rsi
        )
        components['rsi_divergence'] = divergence_score['score']
        
        if divergence_score['warning']:
            warnings.append(divergence_score['warning'])
        
        # 5. Historical Accuracy (10%)
        components['historical_accuracy'] = self.historical_accuracy
        
        # Calculate weighted total
        total_score = sum(
            components[key] * self.WEIGHTS[key]
            for key in self.WEIGHTS
        )
        
        # Determine recommendation
        if total_score >= self.EXECUTE_THRESHOLD:
            recommendation = 'execute'
            reasoning = f"✅ High quality trade ({total_score:.0f}/100). Execute with full position."
        elif total_score >= self.REDUCE_SIZE_THRESHOLD:
            recommendation = 'reduce_size'
            reasoning = f"⚠️ Medium quality ({total_score:.0f}/100). Execute with 50% position size."
        else:
            recommendation = 'skip'
            reasoning = f"❌ Low quality trade ({total_score:.0f}/100). Skip this trade."
        
        return TradeQuality(
            score=round(total_score, 1),
            recommendation=recommendation,
            components=components,
            reasoning=reasoning,
            warnings=warnings
        )
    
    def _calculate_regime_fit(
        self,
        regime: str,
        strategy_direction: str,
        trend_direction: str
    ) -> dict:
        """
        Calculate how well the strategy fits the current regime.
        
        - Trending + following trend = 100
        - Ranging + mean reversion = 100
        - Trending + counter-trend = 20
        - Volatile = 40 (reduced score due to uncertainty)
        """
        score = 50  # Default
        warning = None
        
        if regime == 'trending':
            # Check if strategy follows trend
            if strategy_direction == trend_direction:
                score = 100  # Perfect fit
            elif strategy_direction == 'neutral':
                score = 60  # Acceptable
            else:
                score = 20  # Counter-trend in trending market
                warning = "⚠️ Counter-trend trade in trending market"
        
        elif regime == 'ranging':
            # Mean reversion is appropriate
            score = 80  # Good for mean reversion
            # Note: We'll check for actual S/R in the mean reversion module
        
        elif regime == 'volatile':
            score = 40  # Reduced confidence in volatile markets
            warning = "⚠️ High volatility - trade with caution"
        
        elif regime == 'transitioning':
            score = 50  # Uncertain regime
            warning = "⚠️ Market transitioning - wait for clarity"
        
        return {'score': score, 'warning': warning}
    
    def _calculate_volume_score(
        self,
        relative_volume: float,
        strategy_direction: str
    ) -> dict:
        """
        Calculate volume confirmation score.
        
        - Volume > 1.5x avg = 100 (strong conviction)
        - Volume 0.8-1.5x avg = 70 (normal)
        - Volume < 0.8x avg = 40 (weak, unreliable move)
        """
        warning = None
        
        if relative_volume >= 1.5:
            score = 100
        elif relative_volume >= 1.2:
            score = 85
        elif relative_volume >= 0.8:
            score = 70
        elif relative_volume >= 0.5:
            score = 40
            warning = "⚠️ Low volume - move may not sustain"
        else:
            score = 20
            warning = "⚠️ Very low volume - high risk of failure"
        
        return {'score': score, 'warning': warning}
    
    def _calculate_divergence_score(
        self,
        rsi_divergence: Optional[str],
        strategy_direction: str,
        current_rsi: Optional[float]
    ) -> dict:
        """
        Calculate RSI divergence score.
        
        - Divergence confirms trade direction = 100 (bonus)
        - No divergence = 60 (neutral)
        - Divergence contradicts trade = 20 (warning)
        - RSI extreme aligned with direction = bonus
        """
        score = 60  # Default: no divergence
        warning = None
        
        if rsi_divergence:
            if rsi_divergence == 'bullish' and strategy_direction == 'bullish':
                score = 100  # Bullish divergence + bullish trade = strong
            elif rsi_divergence == 'bearish' and strategy_direction == 'bearish':
                score = 100  # Bearish divergence + bearish trade = strong
            elif rsi_divergence == 'bullish' and strategy_direction == 'bearish':
                score = 20  # Divergence contradicts trade
                warning = "⚠️ Bullish divergence contradicts bearish trade"
            elif rsi_divergence == 'bearish' and strategy_direction == 'bullish':
                score = 20  # Divergence contradicts trade
                warning = "⚠️ Bearish divergence contradicts bullish trade"
        
        # RSI extreme bonus/penalty
        if current_rsi is not None:
            if current_rsi < 30 and strategy_direction == 'bullish':
                score = min(score + 15, 100)  # Oversold + bullish = bonus
            elif current_rsi > 70 and strategy_direction == 'bearish':
                score = min(score + 15, 100)  # Overbought + bearish = bonus
            elif current_rsi > 70 and strategy_direction == 'bullish':
                score = max(score - 10, 0)  # Overbought + bullish = risky
                if not warning:
                    warning = "⚠️ RSI overbought - late entry risk"
            elif current_rsi < 30 and strategy_direction == 'bearish':
                score = max(score - 10, 0)  # Oversold + bearish = risky
                if not warning:
                    warning = "⚠️ RSI oversold - late entry risk"
        
        return {'score': score, 'warning': warning}
    
    def get_position_size_multiplier(self, quality: TradeQuality) -> float:
        """
        Get position size multiplier based on quality.
        
        Returns:
            1.0 for execute, 0.5 for reduce_size, 0.0 for skip
        """
        if quality.recommendation == 'execute':
            return 1.0
        elif quality.recommendation == 'reduce_size':
            return 0.5
        else:
            return 0.0
