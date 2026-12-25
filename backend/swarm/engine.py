"""Swarm simulation engine — orchestrates multi-round agent interactions."""

from __future__ import annotations

import asyncio
import time
import structlog

from backend.config import get_settings
from backend.core.models import (
    AgentMessage,
    SimulationRequest,
    SimulationResult,
    SimulationRoundResult,
    SimulationStatus,
)
from backend.swarm.agent import SwarmAgent
from backend.swarm.behaviors import (
    apply_influence,
    generate_post,
    update_bias_vectors,
)
from backend.swarm.consensus import (
    compute_consensus_score,
    compute_emotional_climate,
    extract_consensus_answer,
    identify_dominant_topics,
)

logger = structlog.get_logger(__name__)


class SwarmEngine:
    """Multi-agent swarm simulation engine.

    Runs a population of agents through N rounds of debate, influence,
    and consensus-building.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._default_agents = settings.swarm_default_agents
        self._max_agents = settings.swarm_max_agents
        self._default_rounds = settings.swarm_rounds
        self._consensus_threshold = settings.swarm_consensus_threshold

        # Active simulations for WebSocket streaming
        self._active_simulations: dict[str, SimulationResult] = {}
        self._event_queues: dict[str, asyncio.Queue] = {}

    async def simulate(
        self,
        request: SimulationRequest,
        stream: bool = False,
    ) -> SimulationResult:
        """Run a full swarm simulation.

        Args:
            request: Simulation parameters
            stream: If True, publish events to the simulation's event queue

        Returns:
            Complete simulation result with all rounds, consensus, and viz data.
        """
        num_agents = min(request.num_agents, self._max_agents)
        sim_id = f"sim_{int(time.time() * 1000)}"

        result = SimulationResult(
            id=sim_id,
            query=request.query,
            status=SimulationStatus.RUNNING,
            num_agents=num_agents,
            total_rounds=request.rounds,
        )
        self._active_simulations[sim_id] = result

        if stream:
            self._event_queues[sim_id] = asyncio.Queue()

        logger.info("simulation_start", id=sim_id, agents=num_agents, rounds=request.rounds)

        try:
            # Create agent population
            agents = SwarmAgent.create_population(num_agents)
            result.agent_states = [a.to_state() for a in agents]

            all_messages: list[AgentMessage] = []

            for round_num in range(1, request.rounds + 1):
                logger.info("simulation_round", sim_id=sim_id, round=round_num)

                # Generate posts for this round
                round_messages: list[AgentMessage] = []
                for agent in agents:
                    msg = generate_post(
                        agent=agent,
                        query=request.query,
                        round_num=round_num,
                        previous_messages=all_messages,
                        rag_context=request.rag_context,
                    )
                    round_messages.append(msg)
                    agent.messages.append(msg.content)

                all_messages.extend(round_messages)

                # Apply social influence
                apply_influence(agents, round_messages)
                update_bias_vectors(agents, round_messages)

                # Compute round metrics
                consensus = compute_consensus_score(agents, round_messages)
                topics = identify_dominant_topics(round_messages)
                climate = compute_emotional_climate(agents)

                round_result = SimulationRoundResult(
                    round=round_num,
                    messages=round_messages,
                    consensus_score=consensus,
                    dominant_topics=topics,
                    emotional_climate=climate,
                )
                result.rounds.append(round_result)
                result.completed_rounds = round_num

                # Stream event
                if stream and sim_id in self._event_queues:
                    await self._event_queues[sim_id].put({
                        "type": "round_complete",
                        "round": round_num,
                        "consensus": consensus,
                        "topics": topics,
                        "message_count": len(round_messages),
                    })

                # Early stopping if consensus is high enough
                if consensus >= request.consensus_threshold and round_num >= 2:
                    logger.info("early_consensus", sim_id=sim_id, round=round_num, score=consensus)
                    break

            # Finalize
            result.final_consensus = compute_consensus_score(agents, all_messages)
            result.consensus_answer = extract_consensus_answer(agents, all_messages, request.query)
            result.agent_states = [a.to_state() for a in agents]
            result.visualization_data = self._build_visualization_data(agents, all_messages)
            result.status = SimulationStatus.COMPLETED

            logger.info(
                "simulation_complete",
                id=sim_id,
                consensus=result.final_consensus,
                rounds=result.completed_rounds,
            )

        except Exception as e:
            result.status = SimulationStatus.FAILED
            logger.error("simulation_failed", id=sim_id, error=str(e))
            raise
        finally:
            if stream and sim_id in self._event_queues:
                await self._event_queues[sim_id].put({"type": "simulation_complete", "id": sim_id})

        return result

    async def get_simulation_events(self, sim_id: str) -> asyncio.Queue:
        """Get the event queue for a running simulation."""
        if sim_id not in self._event_queues:
            self._event_queues[sim_id] = asyncio.Queue()
        return self._event_queues[sim_id]

    def get_active_simulations(self) -> list[str]:
        """Return IDs of active simulations."""
        return list(self._active_simulations.keys())

    @staticmethod
    def _build_visualization_data(
        agents: list[SwarmAgent],
        messages: list[AgentMessage],
    ) -> dict:
        """Build data structure for frontend visualization."""
        # Nodes: each agent
        nodes = []
        for agent in agents:
            nodes.append({
                "id": agent.id,
                "role": agent.role.value,
                "influence": agent.influence_score,
                "confidence": agent.emotional_state.get("confidence", 0.5),
                "frustration": agent.emotional_state.get("frustration", 0.0),
                "alliances": len(agent.alliances),
                "personality": agent.personality,
            })

        # Edges: alliances and message interactions
        edges = []
        edge_set: set[tuple[str, str]] = set()

        for agent in agents:
            for ally_id in agent.alliances:
                edge_key = tuple(sorted([agent.id, ally_id]))
                if edge_key not in edge_set:
                    edge_set.add(edge_key)
                    edges.append({
                        "source": edge_key[0],
                        "target": edge_key[1],
                        "type": "alliance",
                        "weight": 1.0,
                    })

        for msg in messages:
            for target_id in msg.agreement_targets:
                edge_key = tuple(sorted([msg.agent_id, target_id]))
                if edge_key not in edge_set:
                    edge_set.add(edge_key)
                    edges.append({
                        "source": msg.agent_id,
                        "target": target_id,
                        "type": "agreement",
                        "weight": 0.5,
                    })

        return {
            "nodes": nodes,
            "edges": edges,
            "total_messages": len(messages),
            "total_agents": len(agents),
        }
