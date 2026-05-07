"""Agent Orchestrator - Coordinates multi-agent analysis workflow."""

from typing import Any, Optional, Literal
from dataclasses import dataclass
from datetime import datetime
import json

from .base_agent import MarketContext, AgentResponse
from .planner_agent import PlannerAgent
from .multi_timeframe_planner import MultiTimeframePlanner
from .validator_agent import ValidatorAgent
from .backtesting_agent import BacktestingAgent
from .feedback_agent import FeedbackAgent
from ..config import settings
from ..memory import MarketMemory
from ..trading.trade_quality import TradeQualityScorer, TradeQuality
from ..analysis.mean_reversion import MeanReversionAnalyzer
from ..analysis.pullback_detector import PullbackDetector, PullbackSignal
from ..analysis.gap_detector import GapDetector
from ..analysis.index_correlation import IndexCorrelation
from ..data.fii_dii_fetcher import FIIDIIAnalyzer


@dataclass
class ConfluenceAnalysis:
    """
    Timeframe confluence analysis for swing trading.
    
    When 1W and 1M agree, conviction is high.
    When they conflict, experienced traders sit out.
    """
    score: float  # 0-100
    alignment: str  # 'aligned', 'partial', 'conflicting'
    recommended_size: float  # 1.0 = full, 0.5 = half, 0 = no trade
    swing_direction: str  # 1W direction
    positional_direction: str  # 1M direction
    reasoning: str
    
    def to_dict(self) -> dict:
        return {
            'score': round(self.score, 1),
            'alignment': self.alignment,
            'recommended_size': round(self.recommended_size, 2),
            'swing_direction': self.swing_direction,
            'positional_direction': self.positional_direction,
            'reasoning': self.reasoning
        }


class AgentOrchestrator:
    """
    Orchestrates the multi-agent analysis workflow.
    """
    
    def __init__(
        self,
        llm_client: Any = None,
        mode: Optional[Literal["llm", "rule_based", "hybrid"]] = None
    ):
        """
        Initialize orchestrator with all agents.
        """
        self.mode = mode or settings.get_effective_mode()
        
        # Get or create LLM client based on mode
        effective_llm = self._get_llm_client(llm_client)
        
        self.planner = MultiTimeframePlanner(effective_llm)
        self.validator = ValidatorAgent(effective_llm)
        self.backtester = BacktestingAgent(effective_llm)
        
        # Initialize Memory (RAG)
        self.memory = MarketMemory()
        
        self.feedback = FeedbackAgent(effective_llm, memory=self.memory)
        
        self.last_analysis: Optional[dict] = None
        
        # Log current mode
        if effective_llm:
            print(f"🤖 Running in {self.mode.upper()} mode with LLM enabled")
        else:
            print(f"📋 Running in RULE-BASED mode (no LLM)")

    def _get_llm_client(self, provided_client: Any = None) -> Optional[Any]:
        # ... (same as before) ...
        if self.mode == "rule_based":
            return None
        
        if provided_client:
            return provided_client
        
        if self.mode in ("llm", "hybrid"):
            try:
                from ..llm import get_llm_client
                return get_llm_client()
            except Exception as e:
                print(f"Warning: Could not create LLM client: {e}")
                if self.mode == "hybrid":
                    return None
                raise
        
        return None
    
    def set_historical_data(self, df) -> None:
        """Set historical data for backtesting and key levels calculation."""
        self.backtester.set_historical_data(df)
        self.planner.set_historical_data(df)
        self._historical_data = df  # Store for trade quality and mean reversion
    
    def _log_agentic_event(self, event_type: str, title: str, details: dict) -> None:
        """
        Log an agentic event to the dashboard UI.
        
        Args:
            event_type: Type of event ('routing', 'debate', 'tool', 'critique', etc.)
            title: Human-readable title for the event
            details: Dict of event details
        """
        try:
            from dashboard.components.agentic_status_ui import log_agentic_event
            log_agentic_event(event_type, title, details)
        except Exception:
            # Silently fail if dashboard not available (e.g., running in script mode)
            pass
    
    def run_full_analysis(self, context: MarketContext) -> dict:
        """
        Run the complete multi-agent analysis workflow.
        
        Now with AGENTIC ENHANCEMENTS:
        - Conditional routing: quick_validate for high confidence, deep_validate for low
        - Debate mechanism: When validator strongly disagrees, trigger structured debate
        """
        # Add historical accuracy to context
        context.historical_accuracy = self.feedback.get_historical_accuracy()
        
        # RAG Step: Retrieve similar past experiences
        try:
            similar_experiences = self.memory.find_similar_experiences(context)
            context.similar_experiences = similar_experiences
            print(f"🧠 Retrieved {len(similar_experiences)} similar past experiences")
        except Exception as e:
            print(f"⚠️ Memory retrieval failed: {e}")
            context.similar_experiences = []
        
        # Step 1: Planner creates predictions for all timeframes
        planner_response = self.planner.analyze(context)
        predictions_map = planner_response.content  # {'1d': {...}, '1w': {...}}
        
        # Step 2: Get historical context (applies to all timeframes)
        feedback_response = self.feedback.analyze(context)
        
        results = {}
        
        # Iterate through each timeframe result
        for tf_key, prediction in predictions_map.items():
            print(f"🔄 Processing {tf_key} timeframe...")
            
            # Get prediction confidence for routing decision
            pred_confidence = prediction.get('confidence', 50)
            if isinstance(pred_confidence, float) and pred_confidence <= 1:
                pred_confidence = pred_confidence * 100  # Normalize to 0-100
            
            # AGENTIC ENHANCEMENT: Conditional routing based on confidence
            if pred_confidence >= 75:
                # High confidence: Quick validation (lightweight)
                print(f"   ⚡ High confidence ({pred_confidence:.0f}%) - using quick validation")
                validator_response = self.validator.quick_validate(context, prediction)
                # Log agentic event
                self._log_agentic_event('routing', f'Quick validation ({tf_key})', {
                    'mode': 'quick',
                    'confidence': f'{pred_confidence:.0f}%',
                    'timeframe': tf_key
                })
            else:
                # Lower confidence: Deep validation (comprehensive)
                print(f"   🔍 Standard confidence ({pred_confidence:.0f}%) - using deep validation")
                validator_response = self.validator.deep_validate(context, prediction)
                # Log agentic event
                self._log_agentic_event('routing', f'Deep validation ({tf_key})', {
                    'mode': 'deep',
                    'confidence': f'{pred_confidence:.0f}%',
                    'timeframe': tf_key
                })
            
            validation = validator_response.content
            
            # AGENTIC ENHANCEMENT: Debate when validator strongly disagrees
            if validation.get('strongly_disagrees', False):
                print(f"   ⚔️ Validator strongly disagrees - initiating debate...")
                # Log debate initiation
                self._log_agentic_event('debate', 'Debate initiated', {
                    'topic': f'NIFTY {tf_key} direction',
                    'participants': 'Planner vs Validator',
                    'trigger': 'strong disagreement'
                })
                
                debate_result = self._run_agent_debate(context, prediction, validation, tf_key)
                
                # Log debate resolution
                self._log_agentic_event('debate', 'Debate resolved', {
                    'consensus': debate_result.get('consensus_reached', False),
                    'direction': debate_result.get('final_direction', 'neutral'),
                    'rounds': debate_result.get('rounds', 0)
                })
                
                # Use debate result to update prediction
                prediction = self._apply_debate_result(prediction, debate_result)
                validation['debate_occurred'] = True
                validation['debate_summary'] = debate_result.get('summary', '')

            
            # Step 4: Backtester tests this timeframe
            backtest_response = self.backtester.analyze(context, prediction)
            backtest = backtest_response.content
            
            # Step 5: Calculate final confidence for this timeframe
            final_confidence = self._calculate_final_confidence(
                planner=AgentResponse(  # Create dummy response for this specific prediction confidence
                    agent_name="Planner", response_type="prediction", 
                    content=prediction, confidence=prediction.get('confidence', 0.5), reasoning=""
                ),
                validator=validator_response,
                backtester=backtest_response,
                feedback=feedback_response
            )
            
            # Step 5: Generate final prediction for this timeframe
            final_prediction = self._generate_final_prediction(
                prediction,
                validation,
                backtest,
                final_confidence
            )
            
            # Step 6: Store prediction
            prediction_id = self.feedback.store_prediction(
                final_prediction,
                final_confidence,
                context=context
            )
            
            results[tf_key] = {
                'prediction_id': prediction_id,
                'final_prediction': final_prediction,
                'final_confidence': final_confidence,
                'agent_responses': {
                    'planner': prediction,
                    'validator': validation,
                    'backtester': backtest
                }
            }
        
        # Calculate timeframe confluence (expert swing trading insight)
        confluence = self._calculate_confluence(results)
        
        # NEW: Calculate trade quality score
        trade_quality = self._calculate_trade_quality(context, confluence, results)
        
        # NEW: Get mean reversion signal if ranging
        mean_reversion = self._get_mean_reversion_signal()
        
        # NEW: Determine strategy mode based on regime
        strategy_mode = self._determine_strategy_mode(mean_reversion)
        
        # NEW: Detect pullback entry opportunities
        pullback_entry = self._detect_pullback_entry(confluence)
        
        # NEW: Get FII/DII institutional flow
        fii_dii_flow = self._get_fii_dii_flow()
        
        # NEW: Detect gap patterns
        gap_analysis = self._detect_gap()
        
        # NEW: Analyze Bank NIFTY correlation
        index_correlation = self._get_index_correlation()
        
        # Compile full analysis
        analysis = {
            'timestamp': datetime.now().isoformat(),
            'timeframes': results,  # Main change: results nested by timeframe
            'confluence': confluence.to_dict(),  # Confluence analysis
            'trade_quality': trade_quality,  # Trade quality gate
            'strategy_mode': strategy_mode,  # Momentum or Mean Reversion
            'mean_reversion': mean_reversion,  # S/R levels for ranging
            'pullback_entry': pullback_entry,  # Pullback entry zones
            'fii_dii_flow': fii_dii_flow,  # NEW: Institutional flow
            'gap_analysis': gap_analysis,  # NEW: Gap patterns
            'index_correlation': index_correlation,  # NEW: NIFTY vs Bank NIFTY
            'historical_accuracy': context.historical_accuracy,
            'feedback_summary': feedback_response.reasoning,
            'summary': self._generate_multi_timeframe_summary(results)
        }
        
        self.last_analysis = analysis
        return analysis
    
    def _calculate_final_confidence(
        self,
        planner: AgentResponse,
        validator: AgentResponse,
        backtester: AgentResponse,
        feedback: AgentResponse
    ) -> float:
        """Calculate aggregated final confidence."""
        
        # Weights for each agent's confidence
        weights = {
            'planner': 0.25,
            'validator': 0.35,  # Validator has highest weight
            'backtester': 0.25,
            'historical': 0.15
        }
        
        # Get historical accuracy (default to 0.5 if not available)
        historical_accuracy = feedback.content.get('overall_metrics', {}).get(
            'accuracy_rate', 50
        ) / 100
        
        # Calculate weighted confidence
        weighted_sum = (
            planner.confidence * weights['planner'] +
            validator.confidence * weights['validator'] +
            backtester.confidence * weights['backtester'] +
            historical_accuracy * weights['historical']
        )
        
        # Apply bounds
        final_confidence = max(0.15, min(0.85, weighted_sum))
        
        return round(final_confidence, 2)
    
    def _calculate_confluence(self, results: dict) -> ConfluenceAnalysis:
        """
        Calculate timeframe confluence score.
        
        Expert trading wisdom: When 1W and 1M agree, conviction is high.
        When they conflict, experienced traders sit out.
        
        Args:
            results: Dict with '1w' and '1m' timeframe results
            
        Returns:
            ConfluenceAnalysis with score, alignment, and sizing recommendation
        """
        # Get directions from swing (1W) and positional (1M) timeframes
        swing = results.get('1w', {}).get('final_prediction', {})
        positional = results.get('1m', {}).get('final_prediction', {})
        
        swing_dir = swing.get('direction', 'neutral')
        positional_dir = positional.get('direction', 'neutral')
        
        swing_conf = swing.get('confidence', 0.5)
        positional_conf = positional.get('confidence', 0.5)
        
        # Calculate alignment
        if swing_dir == positional_dir:
            if swing_dir == 'neutral':
                # Both neutral - no clear direction
                alignment = 'partial'
                score = 40.0
                size = 0.5
                reasoning = "Both timeframes neutral - wait for clearer direction."
            else:
                # Both aligned in same direction - high conviction
                alignment = 'aligned'
                base_score = 80.0
                # Boost score if both have high confidence
                conf_boost = (swing_conf + positional_conf) / 2 * 20
                score = min(base_score + conf_boost, 100)
                size = 1.0
                reasoning = f"Strong {swing_dir} alignment across 1W and 1M. High conviction trade."
                
        elif swing_dir == 'neutral' or positional_dir == 'neutral':
            # One is neutral, one has direction - partial alignment
            alignment = 'partial'
            active_dir = swing_dir if swing_dir != 'neutral' else positional_dir
            score = 55.0
            size = 0.5
            reasoning = f"{active_dir.title()} signal on one timeframe, neutral on other. Use reduced position."
            
        else:
            # Conflicting directions - AVOID
            alignment = 'conflicting'
            score = 15.0
            size = 0.0
            reasoning = f"⚠️ CONFLICTING: 1W {swing_dir}, 1M {positional_dir}. Experienced traders sit this out."
        
        return ConfluenceAnalysis(
            score=score,
            alignment=alignment,
            recommended_size=size,
            swing_direction=swing_dir,
            positional_direction=positional_dir,
            reasoning=reasoning
        )
    
    def _calculate_trade_quality(
        self,
        context: MarketContext,
        confluence: ConfluenceAnalysis,
        results: dict
    ) -> dict:
        """
        Calculate trade quality score to gate execution.
        
        Only executes trades above quality threshold.
        """
        # Get regime info if available
        regime = 'unknown'
        trend_direction = 'neutral'
        
        try:
            from ..analysis.market_regime import MarketRegimeDetector
            if hasattr(self, '_historical_data') and self._historical_data is not None:
                detector = MarketRegimeDetector(self._historical_data)
                regime_info = detector.detect_regime()
                regime = regime_info.regime
                trend_direction = regime_info.trend_direction
        except Exception:
            pass
        
        # Get volume info from technical summary
        relative_volume = 1.0  # Default
        rsi_divergence = None
        current_rsi = None
        
        try:
            tech_summary = context.technical_summary
            if 'volume' in tech_summary:
                relative_volume = tech_summary['volume'].get('relative_volume', 1.0)
            if 'indicators' in tech_summary:
                current_rsi = tech_summary['indicators'].get('rsi')
            if 'divergence' in tech_summary:
                div_info = tech_summary.get('divergence', {})
                rsi_divergence = div_info.get('rsi_divergence')
        except Exception:
            pass
        
        # Get strategy direction from confluence
        strategy_direction = confluence.swing_direction
        
        # Calculate quality
        scorer = TradeQualityScorer(
            historical_accuracy=context.historical_accuracy or 60.0
        )
        
        quality = scorer.calculate_quality(
            confluence_score=confluence.score,
            regime=regime,
            strategy_direction=strategy_direction,
            trend_direction=trend_direction,
            relative_volume=relative_volume,
            rsi_divergence=rsi_divergence,
            current_rsi=current_rsi
        )
        
        # Return dict format for JSON serialization
        return {
            'score': quality.score,
            'recommendation': quality.recommendation,
            'components': quality.components,
            'reasoning': quality.reasoning,
            'warnings': quality.warnings,
            'position_size_multiplier': scorer.get_position_size_multiplier(quality)
        }
    
    def _get_mean_reversion_signal(self) -> dict:
        """
        Get mean reversion signal for ranging markets.
        
        Returns support/resistance levels and trade recommendation.
        """
        try:
            if hasattr(self, '_historical_data') and self._historical_data is not None:
                analyzer = MeanReversionAnalyzer(self._historical_data)
                signal = analyzer.analyze()
                
                return {
                    'signal': signal.signal,
                    'support_level': signal.support_level,
                    'resistance_level': signal.resistance_level,
                    'current_price': signal.current_price,
                    'distance_to_support_pct': signal.distance_to_support_pct,
                    'distance_to_resistance_pct': signal.distance_to_resistance_pct,
                    'range_width_pct': signal.range_width_pct,
                    'confidence': signal.confidence,
                    'reasoning': signal.reasoning,
                    'stop_loss': analyzer.get_stop_loss(signal),
                    'target': analyzer.get_target(signal)
                }
        except Exception as e:
            print(f"⚠️ Mean reversion analysis failed: {e}")
        
        return None
    
    def _determine_strategy_mode(self, mean_reversion: dict) -> dict:
        """
        Determine whether to use momentum or mean reversion strategy.
        
        Based on market regime (ADX).
        """
        strategy_mode = 'momentum'  # Default
        regime = 'unknown'
        reasoning = "Using momentum strategy by default."
        
        try:
            from ..analysis.market_regime import MarketRegimeDetector
            if hasattr(self, '_historical_data') and self._historical_data is not None:
                detector = MarketRegimeDetector(self._historical_data)
                regime_info = detector.detect_regime()
                regime = regime_info.regime
                
                if regime == 'ranging':
                    strategy_mode = 'mean_reversion'
                    if mean_reversion:
                        reasoning = f"ADX < 20 (ranging). Using mean reversion: {mean_reversion.get('reasoning', '')}"
                    else:
                        reasoning = "ADX < 20 (ranging). Using mean reversion strategy."
                elif regime == 'trending':
                    strategy_mode = 'momentum'
                    reasoning = f"ADX > 25 ({regime_info.trend_direction} trend). Follow momentum with wide stops."
                elif regime == 'volatile':
                    strategy_mode = 'reduced'
                    reasoning = "High volatility. Reduce position size or stay flat."
                else:
                    strategy_mode = 'cautious'
                    reasoning = "Market transitioning. Wait for clarity."
        except Exception as e:
            print(f"⚠️ Strategy mode detection failed: {e}")
        
        return {
            'mode': strategy_mode,
            'regime': regime,
            'reasoning': reasoning
        }
    
    def _detect_pullback_entry(self, confluence: ConfluenceAnalysis) -> dict:
        """
        Detect pullback entry opportunities for optimal swing trade entries.
        
        Uses the 3-timeframe rule:
        - Monthly (1M): Overall bias direction
        - Weekly (1W): Swing entry direction
        - Daily: Pullback entry timing
        
        Args:
            confluence: ConfluenceAnalysis with timeframe alignment
            
        Returns:
            dict with pullback entry information
        """
        try:
            if not hasattr(self, '_historical_data') or self._historical_data is None:
                return None
            
            # Determine trend from confluence
            if confluence.alignment == 'conflicting':
                return {
                    'has_entry': False,
                    'action': 'wait',
                    'message': 'Timeframes conflicting. No pullback entry recommended.',
                    'confidence': 0
                }
            
            # Use swing direction from confluence
            trend = 'bullish' if confluence.swing_direction == 'bullish' else 'bearish'
            
            # Create pullback detector and analyze
            detector = PullbackDetector(lookback_period=20)
            signal = detector.detect_pullback(self._historical_data, trend)
            recommendation = detector.get_entry_recommendation(signal)
            
            return {
                'has_entry': signal.is_pullback,
                'action': recommendation['action'],
                'message': recommendation['message'],
                'confidence': signal.confidence,
                'entry_zone': signal.entry_zone,
                'pullback_level': signal.pullback_level,
                'trend_direction': signal.trend_direction,
                'reasons': signal.reasons,
                'fibonacci_levels': {
                    k: round(v, 2) for k, v in signal.fibonacci_levels.items()
                }
            }
            
        except Exception as e:
            print(f"⚠️ Pullback detection failed: {e}")
            return None
    
    def _get_fii_dii_flow(self) -> dict:
        """
        Get FII/DII institutional flow analysis.
        
        Tracks foreign and domestic institutional investor activity
        to gauge market sentiment.
        
        Returns:
            dict with flow summary or None if unavailable
        """
        try:
            # Use FIIDIIAnalyzer (currently uses simulated data)
            analyzer = FIIDIIAnalyzer()
            return analyzer.get_flow_summary()
        except Exception as e:
            print(f"⚠️ FII/DII analysis failed: {e}")
            return None
    
    def _detect_gap(self) -> dict:
        """
        Detect gap up/down patterns from today's open.
        
        Returns:
            dict with gap analysis or None if unavailable
        """
        try:
            if not hasattr(self, '_historical_data') or self._historical_data is None:
                return None
            
            detector = GapDetector(self._historical_data)
            return detector.get_gap_summary()
        except Exception as e:
            print(f"⚠️ Gap detection failed: {e}")
            return None
    
    def _get_index_correlation(self) -> dict:
        """
        Analyze NIFTY vs Bank NIFTY correlation and divergence.
        
        Returns:
            dict with correlation analysis or None if unavailable
        """
        try:
            if not hasattr(self, '_historical_data') or self._historical_data is None:
                return None
            
            # Use simulated Bank NIFTY data for now
            correlator = IndexCorrelation(self._historical_data)
            return correlator.get_correlation_summary()
        except Exception as e:
            print(f"⚠️ Index correlation failed: {e}")
            return None
    
    def _generate_final_prediction(
        self,
        prediction: dict,
        validation: dict,
        backtest: dict,
        final_confidence: float
    ) -> dict:
        """Generate the final prediction incorporating all agent inputs."""
        
        # Use validator's suggested direction if different
        suggested = validation.get('suggested_adjustments', {})
        final_direction = suggested.get('direction', prediction.get('direction', 'neutral'))
        
        # Adjust targets conservatively if validation flagged issues
        target_adjustment = suggested.get('target_price_adjustment', 'same')
        target_low = prediction.get('target_price_low', 0)
        target_high = prediction.get('target_price_high', 0)
        current = prediction.get('current_price', 0)
        
        if target_adjustment == 'conservative':
            # Move targets closer to current price
            target_low = current + (target_low - current) * 0.7
            target_high = current + (target_high - current) * 0.7
        
        # Adjust expected change based on backtesting
        backtest_avg = backtest.get('statistics', {}).get('average_return', 0)
        predicted_change = prediction.get('expected_change_percent', 0)
        
        # Blend prediction with historical average
        final_change = (predicted_change * 0.7) + (backtest_avg * 0.3)
        
        return {
            'direction': final_direction,
            'current_price': prediction.get('current_price'),
            'target_price_low': round(target_low, 2),
            'target_price_high': round(target_high, 2),
            'expected_change_percent': round(final_change, 2),
            'confidence': round(final_confidence * 100),
            'confidence_level': self._get_confidence_level(final_confidence),
            'supporting_factors': prediction.get('supporting_factors', []),
            'risk_factors': (
                prediction.get('risk_factors', []) +
                validation.get('weaknesses', [])[:2]
            ),
            'key_levels': prediction.get('key_levels', {}),
            'validation_passed': validation.get('validation_passed', True),
            'historical_success_rate': backtest.get('historical_success_rate')
        }
    
    def _get_confidence_level(self, confidence: float) -> str:
        """Get human-readable confidence level."""
        if confidence >= 0.7:
            return "High"
        elif confidence >= 0.5:
            return "Medium"
        elif confidence >= 0.3:
            return "Low"
        else:
            return "Very Low"
    
    def _generate_multi_timeframe_summary(self, results: dict) -> str:
        """Generate executive summary for multi-timeframe analysis."""
        
        summary = "NIFTY 50 Multi-Timeframe Analysis\n"
        summary += "================================\n\n"
        
        # Sort timeframes logically
        order = ['1d', '1w', '1m']
        timeframe_names = {
            '1d': 'INTRADAY (Today)',
            '1w': 'SWING (3-7 Days)',
            '1m': 'POSITIONAL (2-4 Weeks)'
        }
        
        for tf in order:
            if tf not in results:
                continue
            
            res = results[tf]
            pred = res['final_prediction']
            conf = res['final_confidence']
            
            direction = pred.get('direction', 'neutral').upper()
            change = pred.get('expected_change_percent', 0)
            
            # Icon based on direction
            icon = "➡️"
            if direction == "BULLISH": icon = "🚀"
            elif direction == "BEARISH": icon = "🔻"
            
            name = timeframe_names.get(tf, tf)
            summary += f"{name}\n"
            summary += f"{icon} {direction} ({change:+.1f}%) | Confidence: {conf*100:.0f}%\n"
            
            # Key levels
            if direction != "NEUTRAL":
                summary += f"   Entry: {pred.get('target_price_low', 0):,.0f}-{pred.get('target_price_high', 0):,.0f}"
                summary += f" | SL: {pred.get('key_levels', {}).get('stop_loss', 0):,.0f}\n"
            
            summary += "\n"
        
        summary += "⚠️ DISCLAIMER: Educational purpose only. Not financial advice."
        return summary
    
    def get_quick_prediction(self, context: MarketContext) -> dict:
        """
        Get a quick prediction without full agent workflow.
        Uses only Planner and Validator for faster response.
        """
        # Get Swing (1w) prediction for quick analysis
        planner_response = self.planner.analyze(context)
        predictions = planner_response.content
        swing_prediction = predictions.get('1w', predictions.get('1d', {}))
        
        validator_response = self.validator.analyze(context, swing_prediction)
        
        final_confidence = (
            planner_response.confidence * 0.4 +
            validator_response.confidence * 0.6
        )
        
        return {
            'direction': swing_prediction.get('direction'),
            'confidence': round(final_confidence * 100),
            'quick_summary': f"Swing (1W): {planner_response.reasoning}",
            'validation': validator_response.content.get('overall_assessment')
        }
    
    def evaluate_past_prediction(
        self,
        prediction_id: str,
        actual_price: float
    ) -> dict:
        """
        Evaluate a past prediction against actual outcome.
        
        Args:
            prediction_id: ID of prediction to evaluate
            actual_price: Actual NIFTY price at prediction date
            
        Returns:
            Evaluation results
        """
        return self.feedback.evaluate_prediction(prediction_id, actual_price)
    
    def get_system_accuracy(self) -> dict:
        """Get overall system accuracy metrics."""
        return self.feedback.analyze(MarketContext(
            nifty_price=0,
            nifty_change_percent=0,
            technical_summary={},
            pattern_summary={},
            sentiment_summary={},
            global_markets={},
            news_headlines=[]
        )).content
    
    def get_pending_evaluations(self) -> list[dict]:
        """Get list of predictions pending evaluation."""
        return self.feedback.get_pending_predictions()
    
    def get_learning_insights(self) -> list[dict]:
        """Get recent learning insights."""
        return self.feedback.get_recent_learnings()
    
    # ========================================================================
    # AGENTIC ENHANCEMENTS: Debate Integration
    # ========================================================================
    
    def _run_agent_debate(
        self, 
        context: MarketContext, 
        prediction: dict, 
        validation: dict,
        timeframe: str
    ) -> dict:
        """
        Run a structured debate between planner and validator.
        
        Args:
            context: Market context
            prediction: Planner's prediction
            validation: Validator's response with strongly_disagrees=True
            timeframe: Timeframe being debated (e.g., '1w')
            
        Returns:
            Debate result dict with resolved position
        """
        try:
            from .agent_debate import AgentDebate
            
            # Create debate instance
            debate = AgentDebate(
                agents={
                    'Planner': self.planner,
                    'Validator': self.validator
                },
                llm_client=self.planner.llm,
                max_rounds=3
            )
            
            # Set initial positions
            initial_positions = {
                'Planner': {
                    'direction': prediction.get('direction', 'neutral'),
                    'confidence': prediction.get('confidence', 50),
                    'reasoning': prediction.get('reasoning', '')
                },
                'Validator': {
                    'direction': validation.get('suggested_adjustments', {}).get('direction', 'neutral'),
                    'confidence': validation.get('revised_confidence', 30),
                    'reasoning': validation.get('overall_assessment', '')
                }
            }
            
            # Run debate
            topic = f"NIFTY {timeframe} direction prediction"
            result = debate.run_debate(topic, initial_positions, context)
            
            return {
                'consensus_reached': result.consensus_reached,
                'final_direction': result.final_direction,
                'final_confidence': result.final_confidence,
                'summary': result.debate_summary,
                'winning_arguments': result.winning_arguments,
                'rounds': len(result.rounds)
            }
            
        except Exception as e:
            print(f"⚠️ Debate failed: {e}, using conservative fallback")
            # Fallback: Average the positions
            return {
                'consensus_reached': False,
                'final_direction': 'neutral',
                'final_confidence': 0.35,
                'summary': f"Debate failed ({e}), defaulting to neutral",
                'winning_arguments': [],
                'rounds': 0
            }
    
    def _apply_debate_result(self, prediction: dict, debate_result: dict) -> dict:
        """
        Apply debate result to update the prediction.
        
        Args:
            prediction: Original prediction
            debate_result: Result from _run_agent_debate
            
        Returns:
            Updated prediction dict
        """
        updated = prediction.copy()
        
        if debate_result.get('consensus_reached', False):
            # Full consensus: Apply debate results
            updated['direction'] = debate_result.get('final_direction', prediction.get('direction'))
            updated['confidence'] = debate_result.get('final_confidence', prediction.get('confidence', 0.5))
            if isinstance(updated['confidence'], float) and updated['confidence'] <= 1:
                updated['confidence'] = updated['confidence'] * 100
        else:
            # No consensus: Be conservative
            updated['direction'] = 'neutral'
            updated['confidence'] = max(25, prediction.get('confidence', 50) * 0.5)
        
        # Add debate metadata
        updated['debate_resolved'] = True
        updated['debate_summary'] = debate_result.get('summary', '')
        
        return updated

