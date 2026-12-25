"""Tests for the swarm simulation engine."""

import random

import pytest

from backend.core.models import AgentMessage, AgentRole, SimulationRequest, SimulationStatus
from backend.swarm.agent import SwarmAgent
from backend.swarm.consensus import compute_consensus_score, extract_consensus_answer, identify_dominant_topics
from backend.swarm.engine import SwarmEngine


@pytest.fixture(autouse=True)
def fixed_seed():
    random.seed(7)


def message(agent, sentiment, content="Solar power is getting cheaper every year"):
    return AgentMessage(agent_id=agent.id, agent_role=agent.role, content=content, round=1, sentiment=sentiment)


def test_agent_starts_with_values_in_range():
    agent = SwarmAgent(role=AgentRole.EXPERT, custom_expertise=["technology"])
    assert "technology" in agent.expertise_domains
    assert all(0 <= v <= 1 for v in agent.personality.values())
    assert agent.to_state().role == AgentRole.EXPERT


def test_agreement_and_disagreement_change_the_mood():
    agent = SwarmAgent(role=AgentRole.ANALYST)
    before = agent.emotional_state["confidence"]
    agent.update_emotion("agreed_with", 0.1)
    assert agent.emotional_state["confidence"] > before
    agent.update_emotion("disagreed_with", 0.5)
    assert agent.emotional_state["frustration"] > 0


def test_ally_and_opponent_exclude_each_other():
    agent = SwarmAgent()
    agent.form_alliance("x")
    agent.add_opponent("x")
    assert "x" in agent.opponents and "x" not in agent.alliances


@pytest.mark.parametrize("count", [1, 10, 37, 100])
def test_population_has_the_requested_size(count):
    assert len(SwarmAgent.create_population(count)) == count


def test_consensus_is_lower_when_opinions_are_split():
    agents = [SwarmAgent(role=AgentRole.ANALYST) for _ in range(4)]
    united = compute_consensus_score(agents, [message(a, 0.8) for a in agents])
    split = compute_consensus_score(agents, [message(a, s) for a, s in zip(agents, (1, -1, 1, -1))])
    assert 0 <= split < united <= 1
    assert compute_consensus_score(agents, []) == 0


def test_answer_reports_dissent():
    agents = [SwarmAgent(role=AgentRole.ANALYST) for _ in range(3)]
    answer = extract_consensus_answer(agents, [message(a, s) for a, s in zip(agents, (0.5, 0.4, -0.9))], "q")
    assert "1 agents expressed significant dissent" in answer


def test_topics_are_the_most_used_words():
    agent = SwarmAgent()
    topics = identify_dominant_topics([message(agent, 0, "solar solar energy"), message(agent, 0, "solar panels")])
    assert topics[0] == "solar"


@pytest.mark.asyncio
async def test_full_simulation():
    request = SimulationRequest(query="Is AI good for people?", num_agents=20, rounds=3, consensus_threshold=1.0)
    result = await SwarmEngine().simulate(request)
    assert result.status == SimulationStatus.COMPLETED
    assert result.completed_rounds == len(result.rounds) == 3
    assert all(len(r.messages) == 20 for r in result.rounds)
    assert 0 <= result.final_consensus <= 1
    assert result.consensus_answer
    assert len(result.visualization_data["nodes"]) == 20


@pytest.mark.asyncio
async def test_simulation_stops_early_when_agents_agree():
    request = SimulationRequest(query="Is AI good for people?", num_agents=10, rounds=10, consensus_threshold=0.0)
    assert (await SwarmEngine().simulate(request)).completed_rounds == 2
