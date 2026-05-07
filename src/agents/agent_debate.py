"""
Agent Debate - Facilitates structured debates between agents when they disagree.

This module enables agents to resolve conflicts through multi-round debates,
leading to more robust final predictions through adversarial reasoning.
"""

from typing import Any, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class DebateRound:
    """A single round of debate."""
    round_num: int
    agent_responses: dict  # agent_name -> response dict
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class DebateResult:
    """Final result of a multi-round debate."""
    topic: str
    rounds: list[DebateRound]
    consensus_reached: bool
    final_position: dict
    final_direction: str
    final_confidence: float
    winning_arguments: list[str]
    key_concessions: list[str]
    debate_summary: str


class AgentDebate:
    """
    Orchestrates structured debates between agents with opposing views.
    
    The debate follows this structure:
    1. Each agent presents their initial position
    2. Agents exchange counter-arguments for N rounds
    3. A synthesis agent (or rule-based logic) determines consensus
    
    This is invoked when validator 'strongly_disagrees' with planner.
    """
    
    def __init__(
        self, 
        agents: dict[str, Any],  # name -> agent instance
        llm_client: Any = None,
        max_rounds: int = 3
    ):
        """
        Initialize debate orchestrator.
        
        Args:
            agents: Dict mapping agent names to agent instances
            llm_client: Optional LLM for synthesis
            max_rounds: Maximum debate rounds (default: 3)
        """
        self.agents = agents
        self.llm = llm_client
        self.max_rounds = max_rounds
        self.debate_history: list[DebateResult] = []
    
    def run_debate(
        self,
        topic: str,
        initial_positions: dict[str, dict],
        context: Any = None
    ) -> DebateResult:
        """
        Run a structured debate between agents.
        
        Args:
            topic: The debate topic (e.g., "NIFTY 1-week direction")
            initial_positions: Dict mapping agent_name to their position dict
            context: Optional market context for reference
            
        Returns:
            DebateResult with consensus or winner determination
        """
        rounds: list[DebateRound] = []
        current_positions = initial_positions.copy()
        
        print(f"🎯 Starting debate on: {topic}")
        print(f"   Participants: {list(initial_positions.keys())}")
        
        for round_num in range(1, self.max_rounds + 1):
            print(f"   📣 Round {round_num}...")
            
            round_responses = {}
            
            for agent_name, agent in self.agents.items():
                if agent_name not in initial_positions:
                    continue
                
                # Get opponent arguments from previous round
                opponent_args = self._get_opponent_arguments(
                    rounds, agent_name
                ) if rounds else []
                
                # Have agent respond
                response = agent.debate_respond(
                    topic=topic,
                    my_position=current_positions[agent_name],
                    opponent_arguments=opponent_args,
                    round_num=round_num
                )
                
                round_responses[agent_name] = response
                
                # Update position based on response
                if 'strengthened_position' in response:
                    current_positions[agent_name]['direction'] = response['strengthened_position']
            
            rounds.append(DebateRound(
                round_num=round_num,
                agent_responses=round_responses
            ))
            
            # Check for early consensus
            if self._check_consensus(current_positions):
                print(f"   ✅ Consensus reached in round {round_num}")
                break
        
        # Synthesize final result
        result = self._synthesize_result(topic, rounds, current_positions, initial_positions)
        
        # Store in history
        self.debate_history.append(result)
        
        return result
    
    def _get_opponent_arguments(
        self, 
        rounds: list[DebateRound], 
        agent_name: str
    ) -> list[dict]:
        """Get arguments from other agents in the last round."""
        if not rounds:
            return []
        
        last_round = rounds[-1]
        arguments = []
        
        for other_agent, response in last_round.agent_responses.items():
            if other_agent != agent_name:
                arguments.append({
                    'agent': other_agent,
                    'argument': response.get('key_argument', ''),
                    'counter_arguments': response.get('counter_arguments', [])
                })
        
        return arguments
    
    def _check_consensus(self, positions: dict[str, dict]) -> bool:
        """Check if agents have reached consensus on direction."""
        directions = [
            pos.get('direction', 'neutral') 
            for pos in positions.values()
        ]
        
        # Consensus if all directions match
        if len(set(directions)) == 1:
            return True
        
        # Also check if confidence differences are small enough
        confidences = []
        for pos in positions.values():
            conf = pos.get('confidence', 50)
            if isinstance(conf, (int, float)):
                confidences.append(conf)
        
        # If confidences are very close (within 10%), consider it consensus
        if confidences and max(confidences) - min(confidences) < 10:
            return True
        
        return False
    
    def _synthesize_result(
        self,
        topic: str,
        rounds: list[DebateRound],
        final_positions: dict[str, dict],
        initial_positions: dict[str, dict]
    ) -> DebateResult:
        """
        Synthesize the debate into a final result.
        
        Uses either LLM synthesis or rule-based logic.
        """
        # Collect all arguments and concessions
        all_arguments = []
        all_concessions = []
        confidence_changes = {}
        
        for round_data in rounds:
            for agent_name, response in round_data.agent_responses.items():
                if 'key_argument' in response:
                    all_arguments.append({
                        'agent': agent_name,
                        'argument': response['key_argument']
                    })
                all_concessions.extend(response.get('concessions', []))
                
                # Track confidence changes
                if agent_name not in confidence_changes:
                    confidence_changes[agent_name] = 0
                confidence_changes[agent_name] += response.get('confidence_change', 0)
        
        # Determine winner based on confidence and argument strength
        agent_scores = {}
        for agent_name, position in final_positions.items():
            initial_conf = initial_positions[agent_name].get('confidence', 50)
            if isinstance(initial_conf, (int, float)):
                final_conf = initial_conf + confidence_changes.get(agent_name, 0)
            else:
                final_conf = 50
            agent_scores[agent_name] = final_conf
        
        # Winner is the agent with highest final confidence
        winner_agent = max(agent_scores, key=agent_scores.get)
        winner_position = final_positions[winner_agent]
        
        # Calculate final confidence (weighted average)
        total_conf = sum(agent_scores.values())
        if total_conf > 0:
            final_confidence = sum(
                agent_scores[a] * agent_scores[a] 
                for a in agent_scores
            ) / total_conf
        else:
            final_confidence = 50
        
        # Bound confidence
        final_confidence = max(25, min(80, final_confidence))
        
        # Determine final direction
        final_direction = winner_position.get('direction', 'neutral')
        
        # Check if consensus was actually reached
        directions = [pos.get('direction') for pos in final_positions.values()]
        consensus_reached = len(set(directions)) == 1
        
        # Generate summary
        summary = self._generate_debate_summary(
            topic, rounds, winner_agent, final_direction, consensus_reached
        )
        
        return DebateResult(
            topic=topic,
            rounds=rounds,
            consensus_reached=consensus_reached,
            final_position=winner_position,
            final_direction=final_direction,
            final_confidence=final_confidence / 100,  # Normalize to 0-1
            winning_arguments=[a['argument'] for a in all_arguments if a['agent'] == winner_agent],
            key_concessions=list(set(all_concessions))[:3],
            debate_summary=summary
        )
    
    def _generate_debate_summary(
        self,
        topic: str,
        rounds: list[DebateRound],
        winner: str,
        direction: str,
        consensus: bool
    ) -> str:
        """Generate a human-readable debate summary."""
        if consensus:
            return (
                f"Debate on '{topic}' reached CONSENSUS after {len(rounds)} rounds. "
                f"Both agents agree on {direction.upper()} outlook."
            )
        else:
            return (
                f"Debate on '{topic}' concluded after {len(rounds)} rounds. "
                f"{winner} prevailed with {direction.upper()} position. "
                f"Some disagreement remains on magnitude/timing."
            )


def create_debate(
    planner_agent: Any,
    validator_agent: Any,
    llm_client: Any = None
) -> AgentDebate:
    """
    Convenience function to create a debate between planner and validator.
    
    Args:
        planner_agent: The planner agent
        validator_agent: The validator agent
        llm_client: Optional LLM client
        
    Returns:
        Configured AgentDebate instance
    """
    return AgentDebate(
        agents={
            'Planner': planner_agent,
            'Validator': validator_agent
        },
        llm_client=llm_client,
        max_rounds=3
    )
