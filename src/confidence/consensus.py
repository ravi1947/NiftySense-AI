"""Consensus engine for multi-agent agreement."""

from typing import Optional
from dataclasses import dataclass


@dataclass
class ConsensusResult:
    """Result of consensus analysis."""
    consensus_reached: bool
    consensus_direction: str  # 'bullish', 'bearish', 'neutral', 'mixed'
    agreement_level: float  # 0-1
    dissenting_agents: list[str]
    consensus_confidence: float
    summary: str


class ConsensusEngine:
    """
    Analyzes agreement between multiple agents.
    
    Implements debate-style consensus where:
    - Full agreement: High confidence boost
    - Partial agreement: Moderate confidence
    - Disagreement: Flags for caution
    """
    
    def analyze_consensus(
        self,
        planner_response: dict,
        validator_response: dict,
        backtest_response: dict
    ) -> ConsensusResult:
        """
        Analyze consensus between agents.
        
        Args:
            planner_response: Response from Planner Agent
            validator_response: Response from Validator Agent
            backtest_response: Response from Backtesting Agent
            
        Returns:
            ConsensusResult with agreement analysis
        """
        # Extract directions/signals from each agent
        planner_direction = planner_response.get('direction', 'neutral')
        planner_confidence = planner_response.get('confidence', 50) / 100
        
        # Validator's verdict
        validation_passed = validator_response.get('validation_passed', False)
        validator_confidence = validator_response.get('revised_confidence', 50) / 100
        validator_direction = validator_response.get('suggested_adjustments', {}).get(
            'direction', planner_direction
        )
        
        # Backtester's historical verdict
        backtest_success = backtest_response.get('historical_success_rate', 50)
        backtest_confidence = backtest_response.get('adjusted_confidence', 50) / 100
        
        # Determine backtester direction based on historical average return
        hist_avg = backtest_response.get('statistics', {}).get('average_return', 0)
        if hist_avg > 1:
            backtest_direction = 'bullish'
        elif hist_avg < -1:
            backtest_direction = 'bearish'
        else:
            backtest_direction = 'neutral'
        
        # Count directions
        directions = [planner_direction, validator_direction, backtest_direction]
        direction_counts = {
            'bullish': directions.count('bullish'),
            'bearish': directions.count('bearish'),
            'neutral': directions.count('neutral')
        }
        
        # Find majority
        max_count = max(direction_counts.values())
        majority_directions = [d for d, c in direction_counts.items() if c == max_count]
        
        # Determine consensus
        if max_count == 3:
            consensus_reached = True
            consensus_direction = majority_directions[0]
            agreement_level = 1.0
        elif max_count == 2:
            consensus_reached = True
            consensus_direction = majority_directions[0]
            agreement_level = 0.67
        else:
            consensus_reached = False
            consensus_direction = 'mixed'
            agreement_level = 0.33
        
        # Identify dissenting agents
        dissenting = []
        if planner_direction != consensus_direction and consensus_direction != 'mixed':
            dissenting.append(f"Planner ({planner_direction})")
        if validator_direction != consensus_direction and consensus_direction != 'mixed':
            dissenting.append(f"Validator ({validator_direction})")
        if backtest_direction != consensus_direction and consensus_direction != 'mixed':
            dissenting.append(f"Backtester ({backtest_direction})")
        
        # Calculate consensus confidence
        confidences = [planner_confidence, validator_confidence, backtest_confidence]
        avg_confidence = sum(confidences) / len(confidences)
        
        # Adjust based on agreement level
        consensus_confidence = avg_confidence * agreement_level
        
        # Extra penalty if validator doesn't pass
        if not validation_passed:
            consensus_confidence *= 0.8
        
        # Generate summary
        summary = self._generate_summary(
            consensus_reached,
            consensus_direction,
            agreement_level,
            dissenting,
            validation_passed,
            backtest_success
        )
        
        return ConsensusResult(
            consensus_reached=consensus_reached,
            consensus_direction=consensus_direction,
            agreement_level=round(agreement_level, 2),
            dissenting_agents=dissenting,
            consensus_confidence=round(consensus_confidence, 2),
            summary=summary
        )
    
    def _generate_summary(
        self,
        reached: bool,
        direction: str,
        agreement: float,
        dissenting: list[str],
        validation_passed: bool,
        backtest_success: float
    ) -> str:
        """Generate consensus summary."""
        
        if reached and agreement == 1.0:
            summary = f"✅ FULL CONSENSUS: All agents agree on {direction.upper()} outlook. "
        elif reached:
            summary = f"⚡ MAJORITY CONSENSUS: 2/3 agents support {direction.upper()} prediction. "
            if dissenting:
                summary += f"Dissent from: {', '.join(dissenting)}. "
        else:
            summary = "⚠️ NO CONSENSUS: Agents disagree on market direction. "
            summary += "Consider waiting for clearer signals. "
        
        if not validation_passed:
            summary += "⚠️ Validator flagged concerns. "
        
        if backtest_success >= 60:
            summary += f"📊 Historical patterns support ({backtest_success:.0f}% success rate)."
        elif backtest_success < 40:
            summary += f"📊 Historical patterns unfavorable ({backtest_success:.0f}% success rate)."
        
        return summary
    
    def get_debate_summary(
        self,
        planner_reasoning: str,
        validator_reasoning: str,
        backtest_reasoning: str
    ) -> str:
        """Create a debate-style summary of agent perspectives."""
        
        debate = "🎯 AGENT DEBATE SUMMARY\n"
        debate += "=" * 40 + "\n\n"
        
        debate += "📋 PLANNER AGENT:\n"
        debate += f'   "{planner_reasoning[:200]}..."\n\n' if len(planner_reasoning) > 200 else f'   "{planner_reasoning}"\n\n'
        
        debate += "✅ VALIDATOR AGENT:\n"
        debate += f'   "{validator_reasoning[:200]}..."\n\n' if len(validator_reasoning) > 200 else f'   "{validator_reasoning}"\n\n'
        
        debate += "📊 BACKTESTING AGENT:\n"
        debate += f'   "{backtest_reasoning[:200]}..."' if len(backtest_reasoning) > 200 else f'   "{backtest_reasoning}"'
        
        return debate
