"""Prediction tracker - wrapper for FeedbackAgent tracking functionality."""

from datetime import datetime
from typing import Optional
from dataclasses import dataclass


@dataclass
class TrackedPrediction:
    """A tracked prediction."""
    prediction_id: str
    created_at: str
    direction: str
    expected_change: float
    confidence: float
    status: str


class PredictionTracker:
    """Tracks predictions for future evaluation."""
    
    def __init__(self, storage_path: str = None):
        from ..config import settings
        self.storage_path = storage_path or settings.prediction_tracking_file
    
    def track(self, prediction: dict, confidence: float) -> str:
        """Track a new prediction."""
        from ..agents.feedback_agent import FeedbackAgent
        agent = FeedbackAgent()
        return agent.store_prediction(prediction, confidence)
    
    def get_pending(self) -> list[dict]:
        """Get all pending predictions."""
        from ..agents.feedback_agent import FeedbackAgent
        agent = FeedbackAgent()
        return agent.get_pending_predictions()
    
    def get_by_id(self, prediction_id: str) -> Optional[dict]:
        """Get a specific prediction by ID."""
        pending = self.get_pending()
        for p in pending:
            if p['id'] == prediction_id:
                return p
        return None
