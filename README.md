# SwarmMind

Simulated agents with different personalities debate a question and report how far they agree.

<!-- demo:start -->
[![Watch the demo of SwarmMind](./demo-thumbnail.jpg)](https://drive.google.com/file/d/1B1TggszgJ5biugQfDDWXGi_Aw8ZVsdGS/view)

**[Watch the video on Google Drive](https://drive.google.com/file/d/1B1TggszgJ5biugQfDDWXGi_Aw8ZVsdGS/view)** (3:19, AI voice) · [Architecture](./ARCHITECTURE.md) · [Narration script](./DEMO_SCRIPT.md)

**Status:** Partial - engine and all 52 tests run offline; full stack not tested
<!-- demo:end -->

## The problem

One model gives one viewpoint. SwarmMind explores whether a population of varied agents, combined with retrieval, can surface agreement and dissent.

## What it does

- Query classifier with keyword rules
- Debate rounds between agents with bias and influence
- Consensus score and dissent note per round
- Retrieval and evaluation modules
- Offline demo script that needs no services

## How it works

```mermaid
flowchart LR
    n00["Question<br/>CLI or API"]
    n10["Classifier<br/>Rules pick a route"]
    n20["Swarm engine<br/>Agents debate in rounds"]
    n21["RAG<br/>Needs Qdrant and Neo4j"]
    n30["Consensus<br/>Score and dissent"]
    n40["React dashboard<br/>Needs the full stack"]
    n00 --> n10
    n10 --> n20
    n10 --> n21
    n20 --> n30
    n21 --> n30
    n30 --> n40
```

## Components

| Part | Where | What it does |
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

## Design decisions

- Rule-based agents make simulations fast and free to run
- Dissent is reported with the consensus
- Services are optional for the engine itself

## Run it

```
python scripts/run_swarm_demo.py "Your question"
docker compose up
```

## Built with

Python, FastAPI, Pydantic, React, TypeScript, D3, Docker Compose

## Known limits

- Agent text is template-based, so the 'answer' is a simulation of debate, not expert advice
- /api/query returns a demo answer, and /api/analytics, /api/models/comparison and /api/metrics return fixed sample numbers
- Training was not run: it needs a GPU, a large model and the trl package
- The full stack was not run: it needs Postgres, Qdrant, Neo4j, Redis and MinIO

## Not in this repository

- API keys: copy `.env.example` to `.env`
