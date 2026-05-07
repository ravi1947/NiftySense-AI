"""Multi-timeframe prediction engine for swing/positional trading."""

from dataclasses import dataclass, asdict, field
from typing import Optional, Any
from datetime import datetime, timedelta
from enum import Enum
import pandas as pd

from .base_agent import BaseAgent, AgentResponse, MarketContext
from ..analysis.key_levels import KeyLevelsEngine


class Timeframe(Enum):
    """Prediction timeframes."""
    INTRADAY = "1d"
    SWING = "1w"
    POSITIONAL = "1m"
    
    @property
    def display_name(self) -> str:
        names = {
            "1d": "Intraday (Today)",
            "1w": "Swing (3-7 Days)",
            "1m": "Positional (2-4 Weeks)"
        }
        return names.get(self.value, self.value)
    
    @property
    def days(self) -> int:
        """Number of days for this timeframe."""
        mapping = {"1d": 1, "1w": 7, "1m": 30}
        return mapping.get(self.value, 30)


@dataclass
class TimeframePrediction:
    """Prediction for a specific timeframe."""
    timeframe: str  # '1d', '1w', '1m'
    timeframe_name: str
    direction: str  # 'bullish', 'bearish', 'neutral'
    confidence: float  # 0.0 - 1.0
    quality_grade: str  # 'A+', 'A', 'B', 'C', 'F'
    quality_score: float  # 0 - 100
    current_price: float
    entry_low: float
    entry_high: float
    stop_loss: float
    target_1: float
    target_1_prob: float
    target_2: float
    target_2_prob: float
    target_3: float
    target_3_prob: float
    expected_move_points: float
    expected_move_percent: float
    supporting_factors: list
    risk_factors: list
    valid_until: str
    created_at: str
    tradeable: bool  # True if confidence > threshold
    
    def to_dict(self) -> dict:
        return asdict(self)


class MultiTimeframePlanner(BaseAgent):
    """
    Generates predictions for multiple timeframes.
    
    Combines rule-based signals with LLM intelligence to produce
    actionable predictions with key levels.
    """
    
    # Timeframe-specific prompts
    TIMEFRAME_PROMPTS = {
        "1d": """Analyze for INTRADAY (Today) trading:
- Focus on short-term momentum and intraday patterns
- Consider opening gaps, first-hour range
- Weight technical indicators heavily (RSI, VWAP)
- Intraday sentiment from global pre-market
- Expected move: typically 0.3% - 1.0%
- Key: Quick reversals and momentum plays""",
        
        "1w": """Analyze for SWING trading (3-7 Days):
- Focus on medium-term trend and pattern breakouts
- Consider weekly support/resistance levels
- Weight pattern recognition and volume confirmation
- Factor in upcoming events (earnings, policy)
- Expected move: typically 1% - 3%
- Key: Trend continuation or reversal setups""",
        
        "1m": """Analyze for POSITIONAL trading (2-4 Weeks):
- Focus on longer-term trend and market structure
- Consider monthly pivot points and major S/R
- Weight macro factors and FII/DII flows
- Consider sector rotation and global trends
- Expected move: typically 2% - 6%
- Key: Major trend plays with wider stops"""
    }
    
    # Expected move ranges by timeframe (for ATR multiplier)
    MOVE_RANGES = {
        "1d": {"min": 0.3, "max": 1.2, "atr_mult": 1.0},
        "1w": {"min": 1.0, "max": 3.5, "atr_mult": 2.5},
        "1m": {"min": 2.0, "max": 7.0, "atr_mult": 5.0}
    }
    
    # Confidence threshold for "tradeable" flag
    TRADEABLE_THRESHOLD = 0.65
    
    def __init__(self, llm_client: Any = None):
        super().__init__("Multi-Timeframe Planner", llm_client)
        self.historical_df: Optional[pd.DataFrame] = None
        self.key_levels_engine: Optional[KeyLevelsEngine] = None
    
    def set_historical_data(self, df: pd.DataFrame) -> None:
        """Set historical data for key levels calculation."""
        self.historical_df = df.copy()
        self.key_levels_engine = KeyLevelsEngine(df)
    
    def analyze_all_timeframes(self, context: MarketContext) -> dict[str, TimeframePrediction]:
        """
        Generate predictions for all timeframes.
        
        Returns:
            Dict mapping timeframe ('1d', '1w', '1m') to TimeframePrediction
        """
        predictions = {}
        
        for tf in Timeframe:
            prediction = self.analyze_timeframe(context, tf)
            predictions[tf.value] = prediction
        
        return predictions
    
    def analyze_timeframe(self, context: MarketContext, timeframe: Timeframe) -> TimeframePrediction:
        """
        Generate prediction for a specific timeframe.
        """
        if self.llm:
            return self._analyze_with_llm(context, timeframe)
        else:
            return self._analyze_rule_based(context, timeframe)
    
    def _analyze_with_llm(self, context: MarketContext, timeframe: Timeframe) -> TimeframePrediction:
        """LLM-powered analysis for specific timeframe."""
        from langchain.schema import HumanMessage, SystemMessage
        from ..llm import get_llm_logger
        import json
        import re
        import time
        
        llm_logger = get_llm_logger()
        start_time = time.time()
        
        try:
            # Build timeframe-specific prompt
            system_prompt = f"""You are an expert Indian stock market analyst. 
You specialize in NIFTY 50 {timeframe.display_name} trading analysis.

{self.TIMEFRAME_PROMPTS[timeframe.value]}

Provide data-driven analysis with specific entry/exit levels.
This is for educational purposes only, not financial advice."""
            
            formatted_context = self._format_context_for_llm(context)
            
            analysis_prompt = f"""Based on the market data, provide a {timeframe.display_name} prediction.

{formatted_context}

Provide your analysis in JSON format:
{{
    "direction": "bullish" | "bearish" | "neutral",
    "confidence": <0-100>,
    "expected_move_percent": <expected % change>,
    "entry_zone": {{"low": <price>, "high": <price>}},
    "stop_loss": <price>,
    "targets": [
        {{"level": <price>, "probability": <0-100>}},
        {{"level": <price>, "probability": <0-100>}},
        {{"level": <price>, "probability": <0-100>}}
    ],
    "supporting_factors": ["factor1", "factor2", "factor3"],
    "risk_factors": ["risk1", "risk2"],
    "reasoning": "brief reasoning"
}}"""
            
            full_prompt = f"SYSTEM: {system_prompt}\n\nUSER: {analysis_prompt}"
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=analysis_prompt)
            ]
            
            response = self.llm.invoke(messages)
            response_text = response.content
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Log successful request
            llm_logger.log_request(
                agent_name=f"MultiTimeframePlanner ({timeframe.value})",
                provider=getattr(self.llm, '_llm_type', 'unknown'),
                model=getattr(self.llm, 'model_name', 'unknown'),
                prompt=full_prompt,
                response=response_text,
                duration_ms=duration_ms,
                success=True
            )
            
            # Parse JSON
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                analysis = json.loads(json_match.group())
            else:
                raise ValueError("Could not parse JSON from LLM response")
            
            # Build TimeframePrediction
            return self._build_prediction(context, timeframe, analysis)
            
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Log failed request
            llm_logger.log_request(
                agent_name=f"MultiTimeframePlanner ({timeframe.value})",
                provider=getattr(self.llm, '_llm_type', 'unknown') if self.llm else 'none',
                model=getattr(self.llm, 'model_name', 'unknown') if self.llm else 'none',
                prompt=full_prompt if 'full_prompt' in locals() else 'N/A',
                response='',
                duration_ms=duration_ms,
                success=False,
                error=str(e)
            )
            
            print(f"LLM analysis failed for {timeframe.value}: {e}")
            return self._analyze_rule_based(context, timeframe)
    
    def _analyze_rule_based(self, context: MarketContext, timeframe: Timeframe) -> TimeframePrediction:
        """Rule-based analysis for specific timeframe with trend confirmation."""
        
        # Get base signals
        tech_signal = context.technical_summary.get('overall_signal', 'neutral')
        tech_strength = context.technical_summary.get('overall_strength', 0.5)
        pattern_bias = context.pattern_summary.get('overall_pattern_bias', 'neutral')
        sentiment = context.sentiment_summary.get('overall_sentiment', 'neutral')
        
        # NEW: Get trend and volume analysis
        trend = context.technical_summary.get('trend', {})
        volume = context.technical_summary.get('volume', {})
        
        trend_direction = trend.get('direction', 'sideways')
        trend_score = trend.get('score', 0)
        trend_is_strong = trend.get('is_strong', False)
        volume_confirms = volume.get('volume_confirms_move', False)
        volume_divergence = volume.get('divergence')
        
        # Calculate direction scores (timeframe-weighted)
        bullish_score = 0
        bearish_score = 0
        quality_factors = []  # Track what's confirming the signal
        
        # Timeframe-specific weighting
        if timeframe == Timeframe.INTRADAY:
            # Intraday: Heavy weight on technicals and momentum
            tech_weight = 0.4
            pattern_weight = 0.25
            sentiment_weight = 0.15
            trend_weight = 0.2  # NEW
        elif timeframe == Timeframe.SWING:
            # Swing: Trend is very important
            tech_weight = 0.3
            pattern_weight = 0.25
            sentiment_weight = 0.15
            trend_weight = 0.3  # NEW
        else:  # POSITIONAL
            # Positional: Trend dominates
            tech_weight = 0.2
            pattern_weight = 0.2
            sentiment_weight = 0.25
            trend_weight = 0.35  # NEW
        
        # Technical contribution
        if tech_signal == 'bullish':
            bullish_score += tech_strength * 100 * tech_weight
            quality_factors.append(f"Technical {tech_signal} ({tech_strength:.0%})")
        elif tech_signal == 'bearish':
            bearish_score += tech_strength * 100 * tech_weight
            quality_factors.append(f"Technical {tech_signal} ({tech_strength:.0%})")
        
        # Pattern contribution
        if pattern_bias == 'bullish':
            bullish_score += 100 * pattern_weight
            quality_factors.append("Pattern bullish")
        elif pattern_bias == 'bearish':
            bearish_score += 100 * pattern_weight
            quality_factors.append("Pattern bearish")
        
        # Sentiment contribution
        if sentiment == 'positive':
            bullish_score += 100 * sentiment_weight
            quality_factors.append("Positive sentiment")
        elif sentiment == 'negative':
            bearish_score += 100 * sentiment_weight
            quality_factors.append("Negative sentiment")
        
        # NEW: Trend contribution (major improvement)
        if trend_direction in ['strong_uptrend', 'uptrend']:
            bullish_score += abs(trend_score) * trend_weight
            quality_factors.append(f"Trend: {trend_direction}")
        elif trend_direction in ['strong_downtrend', 'downtrend']:
            bearish_score += abs(trend_score) * trend_weight
            quality_factors.append(f"Trend: {trend_direction}")
        
        # Determine preliminary direction
        net_score = bullish_score - bearish_score
        
        # NEW: Check trend alignment - CRITICAL for accuracy
        # If signal direction conflicts with strong trend, reduce confidence
        signal_aligned_with_trend = False
        if net_score > 15:
            preliminary_direction = 'bullish'
            signal_aligned_with_trend = trend_direction in ['strong_uptrend', 'uptrend', 'sideways']
        elif net_score < -15:
            preliminary_direction = 'bearish'
            signal_aligned_with_trend = trend_direction in ['strong_downtrend', 'downtrend', 'sideways']
        else:
            preliminary_direction = 'neutral'
            signal_aligned_with_trend = True  # Neutral is always "aligned"
        
        # Apply trend alignment penalty/boost
        trend_alignment_factor = 1.0
        if preliminary_direction != 'neutral':
            if signal_aligned_with_trend:
                if trend_is_strong:
                    trend_alignment_factor = 1.3  # Boost confidence significantly
                    quality_factors.append("✓ Strong trend confirms signal")
                else:
                    trend_alignment_factor = 1.1  # Slight boost
                    quality_factors.append("✓ Trend aligns with signal")
            else:
                trend_alignment_factor = 0.6  # Major penalty for counter-trend signals
                quality_factors.append("⚠ Signal against trend")
        
        # NEW: Volume confirmation
        volume_factor = 1.0
        if volume.get('available', False):
            if volume_confirms:
                volume_factor = 1.15
                quality_factors.append("✓ Volume confirms move")
            elif volume_divergence == 'bearish_divergence' and preliminary_direction == 'bullish':
                volume_factor = 0.8
                quality_factors.append("⚠ Bearish volume divergence")
            elif volume_divergence == 'bullish_divergence' and preliminary_direction == 'bearish':
                volume_factor = 0.8
                quality_factors.append("⚠ Bullish volume divergence")
        
        # Final direction decision (may change if signals are weak)
        adjusted_net = net_score * trend_alignment_factor * volume_factor
        if adjusted_net > 20:
            direction = 'bullish'
        elif adjusted_net < -20:
            direction = 'bearish'
        else:
            direction = 'neutral'
        
        # Calculate expected move based on timeframe
        move_range = self.MOVE_RANGES[timeframe.value]
        base_move = (move_range["min"] + move_range["max"]) / 2
        
        if direction == 'bullish':
            expected_move = base_move * (1 + abs(adjusted_net) / 100)
        elif direction == 'bearish':
            expected_move = -base_move * (1 + abs(adjusted_net) / 100)
        else:
            expected_move = 0
        
        # Calculate confidence with trend/volume adjustments (20-85 range)
        base_confidence = min(20 + abs(net_score) * 0.5, 70)
        adjusted_confidence = base_confidence * trend_alignment_factor * volume_factor
        confidence = min(max(adjusted_confidence, 20), 85) / 100
        
        # Store quality factors for display
        context._quality_factors = quality_factors

        
        # Build analysis dict for _build_prediction
        current_price = context.nifty_price
        
        # Use KeyLevelsEngine if available for sophisticated calculations
        if self.key_levels_engine:
            key_levels = self.key_levels_engine.get_key_levels(
                current_price, direction, timeframe.value
            )
            
            analysis = {
                "direction": direction,
                "confidence": confidence * 100,
                "expected_move_percent": expected_move,
                "entry_zone": {"low": key_levels.entry_low, "high": key_levels.entry_high},
                "stop_loss": key_levels.stop_loss,
                "targets": [
                    {"level": t['level'], "probability": t['probability']}
                    for t in key_levels.targets
                ],
                "key_levels": key_levels.to_dict(),
                "supporting_factors": self._get_supporting_factors(context, direction),
                "risk_factors": self._get_risk_factors(context, direction),
                "reasoning": f"Rule-based {timeframe.display_name} analysis with Key Levels Engine"
            }
        else:
            # Fallback to simple percentage-based calculations
            if direction == 'bullish':
                entry_low = current_price * 0.998
                entry_high = current_price * 1.002
                stop_loss = current_price * (1 - move_range["min"] / 100 * 1.5)
                target_1 = current_price * (1 + move_range["min"] / 100)
                target_2 = current_price * (1 + base_move / 100)
                target_3 = current_price * (1 + move_range["max"] / 100)
            elif direction == 'bearish':
                entry_low = current_price * 0.998
                entry_high = current_price * 1.002
                stop_loss = current_price * (1 + move_range["min"] / 100 * 1.5)
                target_1 = current_price * (1 - move_range["min"] / 100)
                target_2 = current_price * (1 - base_move / 100)
                target_3 = current_price * (1 - move_range["max"] / 100)
            else:
                entry_low = entry_high = stop_loss = current_price
                target_1 = target_2 = target_3 = current_price
            
            analysis = {
                "direction": direction,
                "confidence": confidence * 100,
                "expected_move_percent": expected_move,
                "entry_zone": {"low": entry_low, "high": entry_high},
                "stop_loss": stop_loss,
                "targets": [
                    {"level": target_1, "probability": 70},
                    {"level": target_2, "probability": 50},
                    {"level": target_3, "probability": 30}
                ],
                "supporting_factors": self._get_supporting_factors(context, direction),
                "risk_factors": self._get_risk_factors(context, direction),
                "reasoning": f"Rule-based {timeframe.display_name} analysis"
            }
        
        return self._build_prediction(context, timeframe, analysis)
    
    def _build_prediction(self, context: MarketContext, timeframe: Timeframe, analysis: dict) -> TimeframePrediction:
        """Build TimeframePrediction from analysis dict."""
        
        current_price = context.nifty_price
        confidence = analysis.get('confidence', 50) / 100
        
        # Calculate quality score (simplified for now)
        quality_score = confidence * 100
        quality_grade = self._get_quality_grade(quality_score)
        
        # Calculate valid until date
        valid_until = (datetime.now() + timedelta(days=timeframe.days)).strftime("%Y-%m-%d")
        
        # Get targets
        targets = analysis.get('targets', [])
        
        return TimeframePrediction(
            timeframe=timeframe.value,
            timeframe_name=timeframe.display_name,
            direction=analysis.get('direction', 'neutral'),
            confidence=confidence,
            quality_grade=quality_grade,
            quality_score=quality_score,
            current_price=current_price,
            entry_low=analysis.get('entry_zone', {}).get('low', current_price),
            entry_high=analysis.get('entry_zone', {}).get('high', current_price),
            stop_loss=analysis.get('stop_loss', current_price),
            target_1=targets[0]['level'] if len(targets) > 0 else current_price,
            target_1_prob=targets[0]['probability'] / 100 if len(targets) > 0 else 0,
            target_2=targets[1]['level'] if len(targets) > 1 else current_price,
            target_2_prob=targets[1]['probability'] / 100 if len(targets) > 1 else 0,
            target_3=targets[2]['level'] if len(targets) > 2 else current_price,
            target_3_prob=targets[2]['probability'] / 100 if len(targets) > 2 else 0,
            expected_move_points=current_price * analysis.get('expected_move_percent', 0) / 100,
            expected_move_percent=analysis.get('expected_move_percent', 0),
            supporting_factors=analysis.get('supporting_factors', []),
            risk_factors=analysis.get('risk_factors', []),
            valid_until=valid_until,
            created_at=datetime.now().isoformat(),
            tradeable=confidence >= self.TRADEABLE_THRESHOLD
        )
    
    def _get_quality_grade(self, score: float) -> str:
        """Convert quality score to grade."""
        if score >= 90:
            return "A+"
        elif score >= 80:
            return "A"
        elif score >= 70:
            return "B"
        elif score >= 60:
            return "C"
        else:
            return "F"
    
    def _get_supporting_factors(self, context: MarketContext, direction: str) -> list:
        """Generate supporting factors based on context."""
        factors = []
        
        tech = context.technical_summary
        if tech.get('overall_signal') == direction.replace('ish', ''):
            factors.append(f"Technical indicators {direction}")
        
        indicators = tech.get('indicators', {})
        # Robustly handle RSI whether it's a dict or a scalar (float/numpy.float)
        rsi = indicators.get('rsi')
        if rsi is not None:
            try:
                if isinstance(rsi, dict):
                    rsi_val = float(rsi.get('value', 50))
                else:
                    rsi_val = float(rsi)
                factors.append(f"RSI at {rsi_val:.0f}")
            except (ValueError, TypeError):
                pass
        
        patterns = context.pattern_summary
        if patterns.get('overall_pattern_bias') == direction.replace('ish', ''):
            factors.append("Pattern analysis supports direction")
        
        if len(factors) < 2:
            factors.append("Multiple timeframe alignment")
        
        return factors[:3]
    
    def _get_risk_factors(self, context: MarketContext, direction: str) -> list:
        """Generate risk factors based on context."""
        risks = []
        
        global_mkts = context.global_markets
        if global_mkts.get('sentiment', {}).get('overall') != direction.replace('ish', ''):
            risks.append("Global markets not aligned")
        
        risks.append("Unexpected news events")
        
        return risks[:2]
    
    def _format_context_for_llm(self, context: MarketContext) -> str:
        """Format context for LLM prompt."""
        return f"""
NIFTY 50 Current Price: ₹{context.nifty_price:,.2f}
Daily Change: {context.nifty_change_percent:+.2f}%

TECHNICAL INDICATORS:
{context.technical_summary}

PATTERN ANALYSIS:
{context.pattern_summary}

SENTIMENT:
{context.sentiment_summary}

GLOBAL MARKETS:
{context.global_markets}
"""
    
    def analyze(self, context: MarketContext) -> AgentResponse:
        """Standard analyze method - returns all timeframe predictions."""
        predictions = self.analyze_all_timeframes(context)
        
        # Convert to dict for JSON serialization
        predictions_dict = {k: v.to_dict() for k, v in predictions.items()}
        
        return AgentResponse(
            agent_name=self.name,
            response_type='multi_timeframe_prediction',
            content=predictions_dict,
            confidence=sum(p.confidence for p in predictions.values()) / len(predictions),
            reasoning="Multi-timeframe analysis complete",
            metadata={'timeframes': list(predictions.keys())}
        )
