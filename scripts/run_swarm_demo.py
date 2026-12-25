"""Run one swarm simulation offline: no API key, database or Docker needed.

    python scripts/run_swarm_demo.py "Should cities ban private cars downtown?"

The agents are rule-based (backend/swarm/behaviors.py); no language model is called.
"""
import asyncio
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import structlog  # noqa: E402

structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.ERROR))
from backend.core.classifier import classify_query  # noqa: E402
from backend.core.models import SimulationRequest  # noqa: E402
from backend.swarm.engine import SwarmEngine  # noqa: E402


def main() -> None:
    query = " ".join(sys.argv[1:]) or "Should cities ban private cars downtown?"
    c = classify_query(query)
    print(f"Query      : {query}")
    print(f"Classified : {c.query_type.value} (confidence {c.confidence:.2f}) -> {c.recommended_mode.value}")
    r = asyncio.run(SwarmEngine().simulate(SimulationRequest(query=query, num_agents=60, rounds=5)))
    print(f"Agents     : {r.num_agents}   rounds completed: {r.completed_rounds}/{r.total_rounds}\n")
    for x in r.rounds:
        bar = "#" * round(x.consensus_score * 30)
        print(f"Round {x.round}: {len(x.messages):3d} messages  consensus {x.consensus_score:.3f} {bar}")
    print(f"\nFinal consensus: {r.final_consensus:.3f}\n")
    print(r.consensus_answer[:700])


if __name__ == "__main__":
    main()
