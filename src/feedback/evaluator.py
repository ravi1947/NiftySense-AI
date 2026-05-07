"""Outcome evaluator for predictions."""

from typing import Optional


class OutcomeEvaluator:
    """Evaluates prediction outcomes against actual results."""
    
    def evaluate(self, prediction_id: str, actual_price: float) -> dict:
        """
        Evaluate a prediction against actual outcome.
        
        Args:
            prediction_id: ID of prediction to evaluate
            actual_price: Actual price at prediction date
            
        Returns:
            Evaluation results
        """
        from ..agents.feedback_agent import FeedbackAgent
        agent = FeedbackAgent()
        return agent.evaluate_prediction(prediction_id, actual_price)
    
    def bulk_evaluate(self, evaluations: list[dict]) -> list[dict]:
        """
        Evaluate multiple predictions.
        
        Args:
            evaluations: List of {prediction_id, actual_price} dicts
            
        Returns:
            List of evaluation results
        """
        results = []
        for eval_data in evaluations:
            result = self.evaluate(
                eval_data['prediction_id'],
                eval_data['actual_price']
            )
            results.append(result)
        return results
    
    def calculate_accuracy_metrics(self) -> dict:
        """Calculate overall accuracy metrics."""
        from ..agents.feedback_agent import FeedbackAgent
        from ..agents.base_agent import MarketContext
        
        agent = FeedbackAgent()
        # Create dummy context for analyze call
        context = MarketContext(
            nifty_price=0,
            nifty_change_percent=0,
            technical_summary={},
            pattern_summary={},
            sentiment_summary={},
            global_markets={},
            news_headlines=[]
        )
        return agent.analyze(context).content
