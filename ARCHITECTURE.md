# Architecture: SwarmMind

## Overview

One model gives one viewpoint. SwarmMind explores whether a population of varied agents, combined with retrieval, can surface agreement and dissent. Simulated agents with different personalities debate a question and report how far they agree.

## Diagram

```mermaid
flowchart LR
  n0["Question<br/><small>CLI or API</small>"]
  n1["Classifier<br/><small>Rules pick a route</small>"]
  n2["Swarm engine<br/><small>Agents debate in rounds</small>"]
  n3["RAG<br/><small>Needs Qdrant and Neo4j</small>"]
  n4["Consensus<br/><small>Score and dissent</small>"]
  n5["React dashboard<br/><small>Needs the full stack</small>"]
  n0 --> n1
  n1 --> n2
  n1 --> n3
  n2 --> n4
  n3 --> n4
  n4 --> n5
```

## Components

| Component | Location | Responsibility |
|---|---|---|
| Classifier | `backend/core/classifier.py` | Keyword and pattern rules |
| Swarm engine | `backend/swarm/engine.py` | Runs the debate rounds |
| Behaviours | `backend/swarm/behaviors.py` | Posts, influence and bias updates |
| Consensus | `backend/swarm/consensus.py` | Scores agreement and dissent |
| API | `backend/main.py` | FastAPI service |
| Frontend | `frontend/` | React dashboard |
| Offline demo | `scripts/run_swarm_demo.py` | Runs without any service |
| Setup scripts | `scripts/` | Create tables, add sample knowledge, run training |
| Tests | `tests/` | 52 tests, no services needed |

## Data flow

1. The classifier picks a query type and route
2. Agents are created with varied personalities
3. Each round, agents post and influence one another
4. Consensus and topics are scored
5. The final answer includes the dissenting view

## Key design decisions

- Rule-based agents make simulations fast and free to run
- Dissent is reported with the consensus
- Services are optional for the engine itself

## Limitations and current status

**Status:** Partial - engine and all 52 tests run offline; full stack not tested

- Agent text is template-based, so the 'answer' is a simulation of debate, not expert advice
- /api/query returns a demo answer, and /api/analytics, /api/models/comparison and /api/metrics return fixed sample numbers
- Training was not run: it needs a GPU, a large model and the trl package
- The full stack was not run: it needs Postgres, Qdrant, Neo4j, Redis and MinIO
- The agreement score includes the agents' own confidence (30%), so it can rise without more agreement
