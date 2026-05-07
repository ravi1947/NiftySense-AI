"""Feedback Agent - Tracks predictions and generates learning insights."""

from typing import Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import json

from .base_agent import BaseAgent, AgentResponse, MarketContext
from ..config import settings, DATA_DIR
from ..memory import MarketMemory


@dataclass
class StoredPrediction:
    """A stored prediction for tracking."""
    prediction_id: str
    created_at: str
    prediction_date: str  # Date the prediction is for
    direction: str
    current_price: float
    target_price_low: float
    target_price_high: float
    expected_change_percent: float
    final_confidence: float
    supporting_factors: list[str]
    risk_factors: list[str]
    status: str  # 'pending', 'evaluated', 'expired'
    actual_price: Optional[float] = None
    actual_change_percent: Optional[float] = None
    evaluation_date: Optional[str] = None
    was_correct: Optional[bool] = None
    accuracy_score: Optional[float] = None
    market_context: Optional[dict] = None  # Full context for RAG


@dataclass
class LearningInsight:
    """A learning insight from prediction evaluation."""
    insight_id: str
    created_at: str
    insight_type: str  # 'success', 'failure', 'calibration', 'pattern'
    title: str
    description: str
    recommendations: list[str]
    related_predictions: list[str]


class FeedbackAgent(BaseAgent):
    """
    Feedback Agent tracks predictions and generates learning insights.
    """
    
    def __init__(self, llm_client: Any = None, memory: Optional[MarketMemory] = None):
        super().__init__("Feedback Agent", llm_client)
        self.predictions_file = settings.prediction_tracking_file
        self.learnings_file = settings.learnings_file
        self.memory = memory
        self._ensure_files_exist()
    
    def _ensure_files_exist(self) -> None:
        """Ensure tracking files exist."""
        if not self.predictions_file.exists():
            self._save_predictions([])
        if not self.learnings_file.exists():
            self._save_learnings([])
    
    def _load_predictions(self) -> list[StoredPrediction]:
        """Load stored predictions."""
        try:
            with open(self.predictions_file, 'r') as f:
                data = json.load(f)
            return [StoredPrediction(**p) for p in data]
        except Exception:
            return []
    
    def _save_predictions(self, predictions: list[StoredPrediction]) -> None:
        """Save predictions to file."""
        with open(self.predictions_file, 'w') as f:
            json.dump([asdict(p) for p in predictions], f, indent=2)
    
    def _load_learnings(self) -> list[LearningInsight]:
        """Load learning insights."""
        try:
            with open(self.learnings_file, 'r') as f:
                data = json.load(f)
            return [LearningInsight(**l) for l in data]
        except Exception:
            return []
    
    def _save_learnings(self, learnings: list[LearningInsight]) -> None:
        """Save learnings to file."""
        with open(self.learnings_file, 'w') as f:
            json.dump([asdict(l) for l in learnings], f, indent=2)
    
    def store_prediction(
        self,
        prediction: dict,
        final_confidence: float,
        context: Optional[MarketContext] = None
    ) -> str:
        """
        Store a prediction for future evaluation.
        
        Args:
            prediction: Prediction from Planner Agent
            final_confidence: Final confidence after validation
            context: Market context (optional, for RAG)
            
        Returns:
            Prediction ID
        """
        predictions = self._load_predictions()
        
        prediction_id = f"pred_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        prediction_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
        
        # Serialize context if provided
        context_dict = None
        if context:
            # Convert dataclass to dict
            context_dict = asdict(context) if hasattr(context, '__dataclass_fields__') else context
            # Remove non-serializable objects if any (like similar_experiences might be large, but it's dicts so ok)
        
        stored = StoredPrediction(
            prediction_id=prediction_id,
            created_at=datetime.now().isoformat(),
            prediction_date=prediction_date,
            direction=prediction.get('direction', 'neutral'),
            current_price=prediction.get('current_price', 0),
            target_price_low=prediction.get('target_price_low', 0),
            target_price_high=prediction.get('target_price_high', 0),
            expected_change_percent=prediction.get('expected_change_percent', 0),
            final_confidence=final_confidence,
            supporting_factors=prediction.get('supporting_factors', []),
            risk_factors=prediction.get('risk_factors', []),
            status='pending',
            market_context=context_dict
        )
        
        predictions.append(stored)
        self._save_predictions(predictions)
        
        return prediction_id
    
    def evaluate_prediction(
        self,
        prediction_id: str,
        actual_price: float
    ) -> dict:
        """
        Evaluate a prediction against actual outcome.
        
        Args:
            prediction_id: ID of prediction to evaluate
            actual_price: Actual price at prediction date
            
        Returns:
            Evaluation results
        """
        predictions = self._load_predictions()
        
        # Find prediction
        pred = None
        pred_idx = None
        for i, p in enumerate(predictions):
            if p.prediction_id == prediction_id:
                pred = p
                pred_idx = i
                break
        
        if pred is None:
            return {'error': f'Prediction {prediction_id} not found'}
        
        # Calculate actual change
        actual_change = ((actual_price - pred.current_price) / pred.current_price) * 100
        
        # Determine if direction was correct
        if pred.direction == 'bullish':
            was_correct = actual_change > 0
        elif pred.direction == 'bearish':
            was_correct = actual_change < 0
        else:  # neutral
            was_correct = abs(actual_change) < 3  # Within 3% is neutral
        
        # Calculate accuracy score (0-1)
        expected = pred.expected_change_percent
        error = abs(actual_change - expected)
        accuracy_score = max(0, 1 - (error / 10))
        
        # Update prediction
        pred.actual_price = actual_price
        pred.actual_change_percent = round(actual_change, 2)
        pred.evaluation_date = datetime.now().isoformat()
        pred.was_correct = was_correct
        pred.accuracy_score = round(accuracy_score, 2)
        pred.status = 'evaluated'
        
        predictions[pred_idx] = pred
        self._save_predictions(predictions)
        
        # RAG Integration: Store experience in memory
        if self.memory and pred.market_context:
            try:
                # Reconstruct context object (simplified)
                # We need a context object that matches what MarketMemory expects
                # MarketMemory expects: technical_summary, nifty_price, sentiment_summary, pattern_summary
                
                # Create a temporary object with attribute access
                class ContextWrapper:
                    def __init__(self, data):
                        self.__dict__.update(data)
                
                context_obj = ContextWrapper(pred.market_context)
                
                prediction_dict = {
                    'direction': pred.direction,
                    'confidence': pred.final_confidence,
                    'expected_change': pred.expected_change_percent
                }
                
                outcome_dict = {
                    'actual_price': actual_price,
                    'actual_change_percent': round(actual_change, 2),
                    'was_correct': was_correct
                }
                
                self.memory.store_experience(context_obj, prediction_dict, outcome_dict)
                print(f"🧠 Stored experience for prediction {prediction_id} in memory")
            except Exception as e:
                print(f"⚠️ Failed to store experience in memory: {e}")
        
        # Generate learning insight
        self._generate_insight_from_evaluation(pred)
        
        return {
            'prediction_id': prediction_id,
            'direction_predicted': pred.direction,
            'expected_change': pred.expected_change_percent,
            'actual_change': round(actual_change, 2),
            'was_correct': was_correct,
            'accuracy_score': round(accuracy_score, 2),
            'confidence_was': pred.final_confidence
        }
    
    def _generate_insight_from_evaluation(self, pred: StoredPrediction) -> None:
        """Generate learning insight from prediction evaluation."""
        learnings = self._load_learnings()
        
        if pred.was_correct:
            insight_type = 'success'
            title = f"Successful {pred.direction} prediction"
            description = (
                f"Predicted {pred.expected_change_percent:+.1f}% change, "
                f"actual was {pred.actual_change_percent:+.1f}%. "
                f"Confidence was {pred.final_confidence:.0%}."
            )
            recommendations = [
                "Continue using similar analysis approach for this pattern",
                f"Factors that worked: {', '.join(pred.supporting_factors[:2])}"
            ]
        else:
            insight_type = 'failure'
            title = f"Incorrect {pred.direction} prediction"
            description = (
                f"Predicted {pred.expected_change_percent:+.1f}% change, "
                f"actual was {pred.actual_change_percent:+.1f}%. "
                f"Direction was wrong despite {pred.final_confidence:.0%} confidence."
            )
            
            # Generate recommendations based on what went wrong
            recommendations = []
            
            if pred.final_confidence > 0.6:
                recommendations.append(
                    "High confidence predictions failing - consider lowering confidence adjustments"
                )
            
            if pred.risk_factors:
                recommendations.append(
                    f"Risk factors that materialized: {', '.join(pred.risk_factors[:2])}"
                )
            
            recommendations.append(
                "Review technical signals that were weighted in this prediction"
            )
        
        insight = LearningInsight(
            insight_id=f"insight_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            created_at=datetime.now().isoformat(),
            insight_type=insight_type,
            title=title,
            description=description,
            recommendations=recommendations,
            related_predictions=[pred.prediction_id]
        )
        
        learnings.append(insight)
        
        # Keep only last 50 insights
        if len(learnings) > 50:
            learnings = learnings[-50:]
        
        self._save_learnings(learnings)
    
    def analyze(self, context: MarketContext) -> AgentResponse:
        """
        Analyze historical accuracy and provide feedback.
        
        Args:
            context: Current market context (used for context)
            
        Returns:
            AgentResponse with accuracy metrics and insights
        """
        predictions = self._load_predictions()
        learnings = self._load_learnings()
        
        # Filter evaluated predictions
        evaluated = [p for p in predictions if p.status == 'evaluated']
        pending = [p for p in predictions if p.status == 'pending']
        
        if not evaluated:
            return AgentResponse(
                agent_name=self.name,
                response_type='feedback',
                content={
                    'message': 'No evaluated predictions yet',
                    'pending_predictions': len(pending),
                    'historical_accuracy': None
                },
                confidence=0.5,
                reasoning='No historical predictions to analyze yet'
            )
        
        # Calculate metrics
        correct = sum(1 for p in evaluated if p.was_correct)
        total = len(evaluated)
        accuracy = correct / total * 100
        
        avg_confidence = sum(p.final_confidence for p in evaluated) / total
        avg_accuracy_score = sum(p.accuracy_score for p in evaluated if p.accuracy_score) / total
        
        # Calibration analysis
        high_conf = [p for p in evaluated if p.final_confidence >= 0.6]
        low_conf = [p for p in evaluated if p.final_confidence < 0.6]
        
        high_conf_accuracy = (
            sum(1 for p in high_conf if p.was_correct) / len(high_conf) * 100
            if high_conf else None
        )
        low_conf_accuracy = (
            sum(1 for p in low_conf if p.was_correct) / len(low_conf) * 100
            if low_conf else None
        )
        
        # Direction-specific accuracy
        bullish_preds = [p for p in evaluated if p.direction == 'bullish']
        bearish_preds = [p for p in evaluated if p.direction == 'bearish']
        
        bullish_accuracy = (
            sum(1 for p in bullish_preds if p.was_correct) / len(bullish_preds) * 100
            if bullish_preds else None
        )
        bearish_accuracy = (
            sum(1 for p in bearish_preds if p.was_correct) / len(bearish_preds) * 100
            if bearish_preds else None
        )
        
        # Recent insights
        recent_insights = learnings[-5:]
        
        feedback_content = {
            'overall_metrics': {
                'total_predictions': total,
                'correct_predictions': correct,
                'accuracy_rate': round(accuracy, 1),
                'average_confidence': round(avg_confidence * 100, 1),
                'average_accuracy_score': round(avg_accuracy_score, 2)
            },
            'calibration': {
                'high_confidence_accuracy': round(high_conf_accuracy, 1) if high_conf_accuracy else None,
                'low_confidence_accuracy': round(low_conf_accuracy, 1) if low_conf_accuracy else None,
                'is_well_calibrated': (
                    high_conf_accuracy and low_conf_accuracy and 
                    high_conf_accuracy > low_conf_accuracy
                )
            },
            'by_direction': {
                'bullish_accuracy': round(bullish_accuracy, 1) if bullish_accuracy else None,
                'bearish_accuracy': round(bearish_accuracy, 1) if bearish_accuracy else None
            },
            'pending_evaluations': len(pending),
            'recent_insights': [
                {
                    'type': i.insight_type,
                    'title': i.title,
                    'recommendations': i.recommendations[:2]
                }
                for i in recent_insights
            ],
            'improvement_suggestions': self._generate_improvement_suggestions(
                accuracy, high_conf_accuracy, bullish_accuracy, bearish_accuracy
            )
        }
        
        reasoning = self._generate_reasoning(feedback_content)
        
        agent_response = AgentResponse(
            agent_name=self.name,
            response_type='feedback',
            content=feedback_content,
            confidence=min(0.5 + (accuracy / 200), 0.9),  # Higher accuracy = higher confidence
            reasoning=reasoning,
            metadata={'evaluated_count': total}
        )
        
        self._record_response(agent_response)
        return agent_response
    
    def _generate_improvement_suggestions(
        self,
        overall: float,
        high_conf: Optional[float],
        bullish: Optional[float],
        bearish: Optional[float]
    ) -> list[str]:
        """Generate improvement suggestions based on metrics."""
        suggestions = []
        
        if overall < 50:
            suggestions.append(
                "Overall accuracy below 50% - consider reviewing analysis methodology"
            )
        
        if high_conf is not None:
            if high_conf < 60:
                suggestions.append(
                    "High confidence predictions underperforming - recalibrate confidence scoring"
                )
        
        if bullish and bearish:
            if bullish < bearish - 20:
                suggestions.append(
                    "Bullish predictions underperforming bearish - may have bullish bias"
                )
            elif bearish < bullish - 20:
                suggestions.append(
                    "Bearish predictions underperforming bullish - may have bearish bias"
                )
        
        if not suggestions:
            suggestions.append("System performing within expectations - continue monitoring")
        
        return suggestions
    
    def _generate_reasoning(self, content: dict) -> str:
        """Generate reasoning for feedback."""
        metrics = content['overall_metrics']
        accuracy = metrics['accuracy_rate']
        total = metrics['total_predictions']
        
        reasoning = f"Analyzed {total} historical predictions. "
        
        if accuracy >= 60:
            reasoning += f"Strong accuracy rate of {accuracy}% indicates reliable predictions. "
        elif accuracy >= 50:
            reasoning += f"Moderate accuracy rate of {accuracy}% suggests room for improvement. "
        else:
            reasoning += f"Low accuracy rate of {accuracy}% requires attention. "
        
        if content['calibration']['is_well_calibrated']:
            reasoning += "Confidence calibration is good - high confidence predictions outperform low confidence. "
        else:
            reasoning += "Confidence calibration needs improvement. "
        
        return reasoning
    
    def get_historical_accuracy(self) -> Optional[float]:
        """Get overall historical accuracy for other agents."""
        predictions = self._load_predictions()
        evaluated = [p for p in predictions if p.status == 'evaluated']
        
        if not evaluated:
            return None
        
        correct = sum(1 for p in evaluated if p.was_correct)
        return correct / len(evaluated)
    
    def get_pending_predictions(self) -> list[dict]:
        """Get list of pending predictions for evaluation."""
        predictions = self._load_predictions()
        pending = [p for p in predictions if p.status == 'pending']
        
        return [
            {
                'id': p.prediction_id,
                'created': p.created_at,
                'target_date': p.prediction_date,
                'direction': p.direction,
                'expected_change': p.expected_change_percent,
                'confidence': p.final_confidence
            }
            for p in pending
        ]
    
    def get_recent_learnings(self, limit: int = 10) -> list[dict]:
        """Get recent learning insights."""
        learnings = self._load_learnings()
        return [asdict(l) for l in learnings[-limit:]]
