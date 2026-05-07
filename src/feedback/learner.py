"""Learning insights generator."""

from typing import Optional
from dataclasses import dataclass


@dataclass
class Insight:
    """A learning insight."""
    insight_id: str
    insight_type: str
    title: str
    description: str
    recommendations: list[str]


class LearningInsightsGenerator:
    """Generates learning insights from prediction history."""
    
    def get_recent_insights(self, limit: int = 10) -> list[dict]:
        """Get recent learning insights."""
        from ..agents.feedback_agent import FeedbackAgent
        agent = FeedbackAgent()
        return agent.get_recent_learnings(limit)
    
    def get_insights_by_type(self, insight_type: str) -> list[dict]:
        """Get insights of a specific type."""
        all_insights = self.get_recent_insights(50)
        return [i for i in all_insights if i.get('insight_type') == insight_type]
    
    def get_success_patterns(self) -> list[dict]:
        """Get patterns from successful predictions."""
        return self.get_insights_by_type('success')
    
    def get_failure_analysis(self) -> list[dict]:
        """Get analysis of failed predictions."""
        return self.get_insights_by_type('failure')
    
    def get_improvement_recommendations(self) -> list[str]:
        """Get aggregated improvement recommendations."""
        insights = self.get_recent_insights(20)
        
        recommendations = []
        for insight in insights:
            recs = insight.get('recommendations', [])
            recommendations.extend(recs)
        
        # Deduplicate while preserving order
        seen = set()
        unique_recs = []
        for rec in recommendations:
            if rec not in seen:
                seen.add(rec)
                unique_recs.append(rec)
        
        return unique_recs[:10]
    
    def generate_summary_report(self) -> dict:
        """Generate a summary report of learning insights."""
        from ..agents.feedback_agent import FeedbackAgent
        
        agent = FeedbackAgent()
        accuracy = agent.get_historical_accuracy()
        
        success_insights = self.get_success_patterns()
        failure_insights = self.get_failure_analysis()
        recommendations = self.get_improvement_recommendations()
        
        return {
            'historical_accuracy': accuracy,
            'success_patterns_count': len(success_insights),
            'failure_analyses_count': len(failure_insights),
            'top_recommendations': recommendations[:5],
            'recent_successes': [
                {'title': i['title'], 'description': i['description']}
                for i in success_insights[:3]
            ],
            'recent_failures': [
                {'title': i['title'], 'description': i['description']}
                for i in failure_insights[:3]
            ]
        }
