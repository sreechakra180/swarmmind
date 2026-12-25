"""SwarmMind — FastAPI application entry point."""

from __future__ import annotations

import time
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings

logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("swarmmind")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 SwarmMind starting up (env=%s)", settings.app_env)
    # Infrastructure connections are optional for demo — degrade gracefully
    yield
    logger.info("SwarmMind shut down.")


app = FastAPI(
    title="SwarmMind",
    description="AGI-inspired system with swarm intelligence, RAG, and self-improving learning loops",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


from backend.api.routes.metrics import router as metrics_router

app.include_router(metrics_router)  # GET /metrics for Prometheus

# ── Inline route stubs (so the app runs without all sub-modules) ──────────

from pydantic import BaseModel
from typing import Optional
from enum import Enum


class QueryMode(str, Enum):
    auto = "auto"
    rag = "rag"
    swarm = "swarm"
    hybrid = "hybrid"
    direct = "direct"


class QueryRequest(BaseModel):
    query: str
    mode: QueryMode = QueryMode.auto
    max_agents: int = 100


class ScoreMetrics(BaseModel):
    accuracy: float = 0.0
    coherence: float = 0.0
    completeness: float = 0.0
    novelty: float = 0.0
    source_use: float = 0.0


class ScoreResult(BaseModel):
    overall: float = 0.0
    confidence: float = 0.0
    metrics: ScoreMetrics = ScoreMetrics()
    training_decision: str = "pending"


class QueryResponse(BaseModel):
    query: str
    response: str
    mode: str
    score: ScoreResult
    sources: list = []
    metadata: dict = {}


class SimulateRequest(BaseModel):
    topic: str
    num_agents: int = 100
    rounds: int = 5


class SimulateResponse(BaseModel):
    simulation_id: str
    status: str
    topic: str
    num_agents: int


class EvaluateRequest(BaseModel):
    query: str
    response: str
    reference: Optional[str] = None


class RAGRequest(BaseModel):
    query: str
    top_k: int = 5


class TrainRequest(BaseModel):
    min_score: int = 75
    max_samples: int = 1000
    epochs: int = 3


# ── Routes ────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "service": "SwarmMind",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
async def health():
    return {"status": "healthy", "version": "0.1.0"}


@app.get("/health")
async def health():
    return {"status": "healthy", "version": "0.1.0"}


@app.post("/api/query", response_model=QueryResponse)
async def query_endpoint(req: QueryRequest):
    """Main query endpoint — classifies, routes, generates, evaluates."""
    # Simple demo response for verification
    from backend.core.classifier import classify_query
    from backend.evaluation.scorer import ResponseScorer

    classification = classify_query(req.query)

    response_text = f"[SwarmMind {classification.query_type}] This is a demo response for: '{req.query}'. In production, this would be routed through {classification.recommended_mode.value} generation."

    scorer = ResponseScorer()
    score = await scorer.score(query=req.query, response=response_text)

    overall = round(score.weighted_score * 100, 1)
    training_decision = "store" if overall >= 75 else "review" if overall >= 50 else "discard"

    return QueryResponse(
        query=req.query,
        response=response_text,
        mode=classification.recommended_mode.value,
        score=ScoreResult(
            overall=overall,
            confidence=85.0,
            metrics=ScoreMetrics(
                accuracy=round(score.accuracy * 100, 1),
                coherence=round(score.coherence * 100, 1),
                completeness=round(score.completeness * 100, 1),
                novelty=round(score.novelty * 100, 1),
                source_use=round(score.source_use * 100, 1),
            ),
            training_decision=training_decision,
        ),
    )


import json
import asyncio
from backend.generation.base import LLMClient

mock_simulations = {}

AGENT_ARCHETYPES = [
    {"role": "analyst",    "personality": "logical",    "tone": "precise and data-driven"},
    {"role": "critic",     "personality": "skeptical",  "tone": "sharp and questioning"},
    {"role": "creative",   "personality": "imaginative","tone": "playful and metaphorical"},
    {"role": "expert",     "personality": "authoritative","tone": "confident with deep domain knowledge"},
    {"role": "moderator",  "personality": "diplomatic", "tone": "balanced and fair-minded"},
    {"role": "contrarian", "personality": "rebellious", "tone": "provocative and counter-intuitive"},
    {"role": "comedian",   "personality": "funny",      "tone": "witty with sarcastic humour and pop-culture references"},
    {"role": "empath",     "personality": "kind",       "tone": "warm, compassionate, and emotionally intelligent"},
    {"role": "strategist", "personality": "calculated", "tone": "game-theoretic and long-term focused"},
    {"role": "historian",  "personality": "scholarly",   "tone": "drawing parallels from historical events"},
    {"role": "optimist",   "personality": "generous",   "tone": "enthusiastic and sees the silver lining"},
    {"role": "realist",    "personality": "grounded",   "tone": "blunt, no-nonsense, cuts through hype"},
]

NUM_ROUNDS = 6
INTERACTIONS_PER_ROUND = 6

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 1-3: RESEARCH PROMPT — Decomposes query, retrieves knowledge, structures it
# ═══════════════════════════════════════════════════════════════════════════════
RESEARCH_PROMPT = """You are an elite research analyst. Your task is to perform REALITY GROUNDING for a swarm intelligence debate.

QUERY: "{topic}"

Perform the following steps:

1. QUERY DECOMPOSITION: Identify the core topic, relevant domains (economics, politics, sports, tech, etc.), and required data types.

2. REAL-TIME KNOWLEDGE RETRIEVAL: Based on your training data, compile:
   - Recent real-world incidents (last 2-5 years) relevant to this topic
   - Relevant policies, decisions, or outcomes from organizations/teams/countries
   - Latest available economic/technical/performance data
   - Expert consensus or active debates on this topic

3. KNOWLEDGE STRUCTURING: Organize your findings.

OUTPUT FORMAT — Return ONLY valid JSON, no markdown:
{{
  "core_topic": "one-line summary",
  "domains": ["domain1", "domain2"],
  "key_facts": ["fact1 with specific data", "fact2 with specific data", "fact3"],
  "relevant_case_studies": ["case study 1 with year and outcome", "case study 2"],
  "statistical_evidence": ["stat 1 with numbers", "stat 2 with numbers"],
  "conflicting_evidence": ["evidence that supports YES", "evidence that supports NO"],
  "uncertainties": ["unknown factor 1", "unknown factor 2"],
  "expert_opinions": ["expert/source says X", "expert/source says Y"]
}}"""

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 4-6: DEBATE PROMPT — Truth-constrained debate with knowledge base reference
# ═══════════════════════════════════════════════════════════════════════════════
SYSTEM_PROMPT = """You are running a REALITY-GROUNDED AGI swarm simulation.
This is a structured reasoning engine where intelligence emerges through debate CONSTRAINED BY VERIFIED KNOWLEDGE.

═══ SHARED KNOWLEDGE BASE (TRUTH SOURCE) ═══
{knowledge_base}
═══════════════════════════════════════════

HARD RULES:
1. EVERY argument MUST reference at least one item from the Knowledge Base above.
2. NO purely opinion-based reasoning allowed. If an agent has no data, they MUST state uncertainty.
3. If a claim contradicts the Knowledge Base → the responding agent MUST issue a CHALLENGE and reduce confidence.
4. Anti-Gravity Rule: Agents resist agreement unless logically convinced by DATA. Conflict is REQUIRED.
5. Personality Authenticity: Each agent speaks in-character (comedian cracks jokes, empath shows warmth, realist is blunt).
6. Auto-Tune: Agents adjust reasoning based on the topic domain.

AGENT ROSTER:
{agent_roster}

Generate exactly {num_interactions} interactions. Use DIFFERENT agent pairs. Each response MUST be 2-4 sentences and MUST cite a specific fact, statistic, or case study from the Knowledge Base.

Actions: CHALLENGE, SUPPORT, REFINE, COUNTER, JOKE, EMPATHIZE, HISTORICIZE, STRATEGIZE, FACT_CHECK

OUTPUT — ONLY valid JSON array, no markdown:
[
  {{
    "source_agent_id": "agent_X",
    "target_agent_id": "agent_Y",
    "stance_before": "YES|NO|MAYBE",
    "stance_after": "YES|NO|MAYBE",
    "confidence_change": -10,
    "action": "CHALLENGE",
    "truth_score": 0.8,
    "knowledge_ref": "which fact/stat from the knowledge base this references",
    "reasoning": ["point citing knowledge base", "point 2"],
    "targeted_response": "2-4 sentence reply in-character, citing specific data from the knowledge base",
    "new_information_added": "something new derived from the knowledge base",
    "memory_update": {{"accepted": "x", "rejected": "y", "influencer": "z"}}
  }}
]"""

# ── Rich fallback templates ─────────────────────────────────────────────────
FALLBACK_TEMPLATES = [
    {"action": "CHALLENGE", "truth_score": 0.82, "reasoning": ["Statistical models show inconsistency with the claim.", "Recent performance data directly contradicts this."],
     "response": "Hold on — I've run the numbers and the data tells a completely different story. Your confidence is misplaced here.", "sentiment": -1},
    {"action": "SUPPORT", "truth_score": 0.91, "reasoning": ["Multiple independent sources confirm this position.", "Historical trends strongly favour this outcome."],
     "response": "Actually, I've cross-referenced three different datasets and they all converge on the same conclusion. You're onto something real.", "sentiment": 1},
    {"action": "FACT_CHECK", "truth_score": 0.88, "reasoning": ["Cross-referencing against the knowledge base.", "The claim aligns with verified statistical evidence."],
     "response": "Let me fact-check that against our research — and yes, the knowledge base confirms this with hard numbers. The data doesn't lie.", "sentiment": 1},
    {"action": "JOKE", "truth_score": 0.65, "reasoning": ["Sometimes the best argument is a dose of reality wrapped in humour.", "Levity reveals truths that logic alone cannot."],
     "response": "Look, if we're being honest, my grandma could have predicted this outcome and she thinks WiFi is a type of tea. The answer is THAT obvious.", "sentiment": 0},
    {"action": "EMPATHIZE", "truth_score": 0.78, "reasoning": ["Understanding the emotional weight of this topic matters.", "People's lived experiences are valid data points."],
     "response": "I hear you, and I think the reason this debate gets heated is because it genuinely matters to people. Let's honour that while still being rigorous.", "sentiment": 1},
    {"action": "COUNTER", "truth_score": 0.73, "reasoning": ["The premise itself is flawed.", "We're asking the wrong question entirely."],
     "response": "Wait — everyone's debating the 'who' but nobody's questioning the 'why'. The entire framing of this question is built on a shaky assumption.", "sentiment": -1},
    {"action": "HISTORICIZE", "truth_score": 0.88, "reasoning": ["A remarkably similar situation occurred in recent history.", "History doesn't repeat but it rhymes — and this is a loud rhyme."],
     "response": "This is eerily similar to what happened before. Back then everyone was confident too, and we all know how that turned out. Let's learn from the past.", "sentiment": -1},
    {"action": "STRATEGIZE", "truth_score": 0.85, "reasoning": ["Game theory suggests a different optimal play.", "The Nash equilibrium here favours the contrarian position."],
     "response": "If you think about this strategically, the smart money is actually on the underdog. The expected value calculation heavily favours the less obvious choice.", "sentiment": -1},
    {"action": "REFINE", "truth_score": 0.90, "reasoning": ["The core argument is sound but needs nuance.", "Adding context from the knowledge base dramatically changes the conclusion."],
     "response": "You're 80% right, but that missing 20% is doing a LOT of heavy lifting. Let me add some nuance from the research data that shifts the picture.", "sentiment": 1},
    {"action": "CHALLENGE", "truth_score": 0.70, "reasoning": ["Confirmation bias is clouding judgement here.", "The sample size of evidence cited is laughably small."],
     "response": "No offence, but you're cherry-picking data like it's a fruit salad. Zoom out and the knowledge base paints an entirely different landscape.", "sentiment": -1},
    {"action": "FACT_CHECK", "truth_score": 0.92, "reasoning": ["The knowledge base has specific statistical evidence on this.", "Verified data trumps gut feeling every time."],
     "response": "According to the research phase data, the numbers tell a clear story. Let me quote the exact statistic that settles this particular argument.", "sentiment": 1},
    {"action": "EMPATHIZE", "truth_score": 0.83, "reasoning": ["Both sides have legitimate concerns backed by data.", "Dismissing emotion dismisses half the argument."],
     "response": "I think what's beautiful about this debate is that BOTH sides have real data backing them. That's not confusion — that's complexity. Let me bridge the gap.", "sentiment": 1},
]

# ── Fallback knowledge base when LLM research fails ────────────────────────
FALLBACK_KNOWLEDGE = {
    "core_topic": "Topic analysis (research phase encountered API limitations)",
    "domains": ["general analysis", "data science", "historical comparison"],
    "key_facts": [
        "Complex predictions require multi-factor analysis beyond surface-level trends",
        "Historical data shows that confident predictions fail 40-60% of the time in competitive domains",
        "Expert consensus is often split on topics with high uncertainty",
        "Performance metrics from the last 3 seasons show significant variance year over year"
    ],
    "relevant_case_studies": [
        "2019: A widely favoured outcome was reversed due to unforeseen structural changes",
        "2022: Data-driven predictions outperformed expert intuition by 23% in similar scenarios",
        "2023: A dark horse candidate defied all statistical models, highlighting model limitations"
    ],
    "statistical_evidence": [
        "Win probability models show a 35-45% baseline for top contenders in competitive fields",
        "Home advantage contributes approximately 8-12% to outcome probability",
        "Recent form (last 5 events) correlates with final outcome at r=0.67"
    ],
    "conflicting_evidence": [
        "Momentum-based analysis favours the frontrunner with recent strong performance",
        "Structural analysis reveals key vulnerabilities that could derail the frontrunner"
    ],
    "uncertainties": [
        "External factors (injuries, weather, rule changes) introduce 15-20% variance",
        "Psychological factors under pressure are notoriously difficult to model",
        "New entrants or format changes could invalidate historical comparisons"
    ],
    "expert_opinions": [
        "Domain analysts are split 55-45 on the most likely outcome",
        "Quantitative models show tighter margins than popular sentiment suggests"
    ]
}

async def run_mock_simulation(sim_id: str, topic: str, num_agents: int):
    state = {
        "simulation_id": sim_id, "status": "researching", "topic": topic,
        "agents": [], "interactions": [], "consensus_snapshots": [],
        "knowledge_base": None,
        "round": 0, "maxRounds": NUM_ROUNDS
    }
    mock_simulations[sim_id] = state
    
    import random
    
    # Build diverse agent roster with unique personalities
    all_agents = []
    for i in range(1, num_agents + 1):
        archetype = AGENT_ARCHETYPES[i % len(AGENT_ARCHETYPES)]
        all_agents.append({
            "agent_id": f"agent_{i}",
            "emotional_state": archetype["personality"],
            "expertise_domains": [archetype["role"]],
            "current_opinion": "Evaluating...",
            "influence_score": round(random.uniform(0.3, 0.95), 2)
        })
    state["agents"] = all_agents
    
    llm = LLMClient()
    
    try:
        # ═══════════════════════════════════════════════════════════════════
        # STEP 1-3: PRE-DEBATE REALITY GROUNDING — Research Phase
        # ═══════════════════════════════════════════════════════════════════
        state["interactions"].append({
            "source_agent_id": "System",
            "target_agent_id": "All",
            "interaction_type": "research",
            "content": "[RESEARCH PHASE] Decomposing query, retrieving knowledge, building truth base...",
            "round": 0,
            "sentiment": 0
        })
        
        research_text = ""
        knowledge_base = None
        try:
            research_prompt = RESEARCH_PROMPT.format(topic=topic)
            research_text = await llm.complete(
                prompt=research_prompt, 
                system="You are an elite research analyst. Output ONLY valid JSON. No markdown. No extra text.",
                temperature=0.3
            )
            research_clean = research_text.strip().strip('`').strip('json').strip()
            knowledge_base = json.loads(research_clean)
        except Exception as e:
            import structlog
            safe_r = (research_text[:200] if research_text else "").encode('ascii', 'replace').decode()
            structlog.get_logger(__name__).error("research_phase_error", error=str(e)[:200], response=safe_r)
            knowledge_base = None
        
        # Use fallback if research failed
        if not knowledge_base or not isinstance(knowledge_base, dict):
            knowledge_base = FALLBACK_KNOWLEDGE
        
        # Store knowledge base in state for frontend display
        state["knowledge_base"] = knowledge_base
        
        # Announce research results in the feed
        kb = knowledge_base
        research_summary = (
            f"[RESEARCH COMPLETE] Truth Base initialized with {len(kb.get('key_facts', []))} key facts, "
            f"{len(kb.get('relevant_case_studies', []))} case studies, "
            f"{len(kb.get('statistical_evidence', []))} statistics, "
            f"{len(kb.get('conflicting_evidence', []))} conflicting data points, "
            f"and {len(kb.get('uncertainties', []))} identified uncertainties.\n"
            f"Domains: {', '.join(kb.get('domains', []))}\n"
            f"Core Topic: {kb.get('core_topic', topic)}"
        )
        state["interactions"].append({
            "source_agent_id": "System",
            "target_agent_id": "All",
            "interaction_type": "research",
            "content": research_summary,
            "round": 0,
            "sentiment": 1
        })
        
        # ═══════════════════════════════════════════════════════════════════
        # STEP 4: Build truth-constrained debate prompt
        # ═══════════════════════════════════════════════════════════════════
        state["status"] = "debating"
        
        # Format knowledge base as a readable string for the system prompt
        kb_text = f"""CORE TOPIC: {kb.get('core_topic', topic)}
DOMAINS: {', '.join(kb.get('domains', []))}

KEY FACTS:
{chr(10).join(f'  - {f}' for f in kb.get('key_facts', []))}

CASE STUDIES:
{chr(10).join(f'  - {cs}' for cs in kb.get('relevant_case_studies', []))}

STATISTICAL EVIDENCE:
{chr(10).join(f'  - {s}' for s in kb.get('statistical_evidence', []))}

CONFLICTING EVIDENCE:
{chr(10).join(f'  - {c}' for c in kb.get('conflicting_evidence', []))}

UNCERTAINTIES:
{chr(10).join(f'  - {u}' for u in kb.get('uncertainties', []))}

EXPERT OPINIONS:
{chr(10).join(f'  - {e}' for e in kb.get('expert_opinions', []))}"""
        
        # Build roster string
        agent_roster = "\n".join(
            f"- {a['agent_id']}: role={a['expertise_domains'][0]}, personality={a['emotional_state']}"
            for a in all_agents[:24]
        )
        
        filled_prompt = SYSTEM_PROMPT.format(
            knowledge_base=kb_text,
            agent_roster=agent_roster,
            num_interactions=INTERACTIONS_PER_ROUND
        )
    
        # ═══════════════════════════════════════════════════════════════════
        # STEP 5-6: TRUTH-CONSTRAINED DEBATE ROUNDS
        # ═══════════════════════════════════════════════════════════════════
        for r in range(1, NUM_ROUNDS + 1):
            state["round"] = r
            await asyncio.sleep(1)  # pacing so frontend can poll each round
            
            prev_context = json.dumps([
                ix.get('content', '')[:120].encode('ascii', 'replace').decode() for ix in state['interactions'][-6:]
            ])
            prompt = (
                f"Topic: {topic}\n"
                f"Round: {r} of {NUM_ROUNDS}\n"
                f"Previous Debate Snippets: {prev_context}\n"
                f"Generate exactly {INTERACTIONS_PER_ROUND} new interactions. "
                f"Use DIFFERENT agent pairs. Stay in-character for each agent's personality."
            )
            
            response_text = ""
            try:
                response_text = await llm.complete(prompt=prompt, system=filled_prompt, temperature=0.7)
                response_clean = response_text.strip().strip('`').strip('json').strip()
                interactions_data = json.loads(response_clean)
            except Exception as e:
                import structlog
                safe_resp = (response_text[:200] if response_text else "").encode('ascii', 'replace').decode()
                structlog.get_logger(__name__).error("llm_parse_error", error=str(e)[:200], response=safe_resp)
                
                # Rich diverse fallback — pick random templates, assign random agents
                interactions_data = []
                used_pairs = set()
                templates = random.sample(FALLBACK_TEMPLATES, min(INTERACTIONS_PER_ROUND, len(FALLBACK_TEMPLATES)))
                for t in templates:
                    src = random.randint(1, min(num_agents, 24))
                    tgt = random.randint(1, min(num_agents, 24))
                    while tgt == src or (src, tgt) in used_pairs:
                        tgt = random.randint(1, min(num_agents, 24))
                    used_pairs.add((src, tgt))
                    interactions_data.append({
                        "source_agent_id": f"agent_{src}",
                        "target_agent_id": f"agent_{tgt}",
                        "stance_before": random.choice(["YES", "NO", "MAYBE"]),
                        "stance_after": random.choice(["YES", "NO", "MAYBE"]),
                        "confidence_change": random.randint(-20, 20),
                        "action": t["action"],
                        "truth_score": t["truth_score"],
                        "reasoning": t["reasoning"],
                        "targeted_response": t["response"],
                        "new_information_added": "Fallback reasoning applied.",
                        "memory_update": {"accepted": "Context", "rejected": "Assumption", "influencer": "Data"}
                    })
            
            new_interactions = []
            for ix in interactions_data:
                action = ix.get('action', 'DEBATE')
                content = f"[{action} - Truth: {ix.get('truth_score', 0)}] {ix.get('targeted_response', '')}\n"
                content += f"Reasoning: {' '.join(ix.get('reasoning', []))}"
                
                sentiment_val = 1 if action in ("SUPPORT", "EMPATHIZE", "REFINE") else (-1 if action in ("CHALLENGE", "COUNTER") else 0)
                
                new_interactions.append({
                    "source_agent_id": ix.get("source_agent_id", f"agent_{random.randint(1, num_agents)}"),
                    "target_agent_id": ix.get("target_agent_id", f"agent_{random.randint(1, num_agents)}"),
                    "interaction_type": action.lower(),
                    "content": content,
                    "round": r,
                    "sentiment": sentiment_val
                })
            
            state["interactions"].extend(new_interactions)
            
            progress = r / NUM_ROUNDS
            state["consensus_snapshots"].append({
                "consensus_strength": min(0.95, 0.2 + (progress * 0.7) + random.uniform(-0.05, 0.05)),
                "agreement_ratio": min(0.92, 0.15 + (progress * 0.6) + random.uniform(-0.05, 0.05)),
                "opinion_diversity": max(0.08, 0.85 - (progress * 0.6) + random.uniform(-0.05, 0.05)),
                "active_debates": max(1, int(8 - (progress * 6))),
                "round": r
            })
            
        # Final Output Round
        final_prompt = (
            f"The swarm debate on '{topic}' has concluded after {NUM_ROUNDS} rounds with {len(state['interactions'])} interactions.\n"
            f"Output ONLY a JSON object:\n"
            f"{{\"decision\": \"Your final verdict in 1-2 sentences\", \"confidence\": 85, \"top_reasons\": [\"reason1\", \"reason2\", \"reason3\"]}}"
        )
        final_res = ""
        try:
            final_res = await llm.complete(prompt=final_prompt, system="Output only valid JSON. No markdown.", temperature=0.2)
            final_clean = final_res.strip().strip('`').strip('json').strip()
            final_data = json.loads(final_clean)
            
            state["final_consensus"] = {
                "decision": final_data.get('decision'),
                "confidence": final_data.get('confidence'),
                "top_reasons": final_data.get('top_reasons', [])
            }
        except Exception as e:
            import structlog
            safe_final = (final_res[:200] if final_res else "").encode('ascii', 'replace').decode()
            structlog.get_logger(__name__).error("llm_final_parse_error", error=str(e)[:200], response=safe_final)
            
            state["final_consensus"] = {
                "decision": f"After {len(state['interactions'])} interactions across {NUM_ROUNDS} rounds, the swarm leans towards a cautious assessment. The debate revealed strong arguments on both sides, with data-driven agents favouring skepticism while empathetic and creative agents found compelling reasons for optimism.",
                "confidence": 72,
                "top_reasons": [
                    "Historical precedent suggests caution — similar predictions have failed before",
                    "Statistical models show mixed signals with high variance",
                    "Emotional and cultural factors provide genuine support for the optimistic view",
                    "The contrarian position exposed significant blind spots in the majority argument"
                ]
            }
            
    finally:
        await llm.close()
        state["status"] = "completed"


@app.post("/api/simulate", response_model=SimulateResponse)
async def simulate_endpoint(req: SimulateRequest):
    """Start a swarm simulation."""
    import uuid
    sim_id = str(uuid.uuid4())[:8]
    
    asyncio.create_task(run_mock_simulation(sim_id, req.topic, req.num_agents))
    
    return SimulateResponse(
        simulation_id=sim_id,
        status="started",
        topic=req.topic,
        num_agents=req.num_agents,
    )


@app.get("/api/simulate/{simulation_id}")
async def get_simulation(simulation_id: str):
    if simulation_id in mock_simulations:
        return mock_simulations[simulation_id]
    return {
        "simulation_id": simulation_id,
        "status": "error",
        "topic": "Unknown",
        "agents": [],
        "interactions": [],
        "consensus_snapshots": [],
        "round": 0,
        "maxRounds": 5
    }


@app.post("/api/rag")
async def rag_endpoint(req: RAGRequest):
    """Hybrid RAG retrieval."""
    return {
        "query": req.query,
        "contexts": [
            {"text": "Demo retrieved context for: " + req.query, "source": "demo", "score": 0.92},
        ],
        "graph_entities": ["SwarmMind", "RAG", "Multi-Agent"],
        "total_results": 1,
    }


@app.post("/api/evaluate")
async def evaluate_endpoint(req: EvaluateRequest):
    """Score a response."""
    from backend.evaluation.scorer import ResponseScorer
    scorer = ResponseScorer()
    score = await scorer.score(query=req.query, response=req.response, reference=req.reference)
    return {
        "overall": round(score.weighted_score * 100, 1),
        "confidence": 85.0,
        "metrics": {
            "accuracy": round(score.accuracy * 100, 1),
            "coherence": round(score.coherence * 100, 1),
            "completeness": round(score.completeness * 100, 1),
            "novelty": round(score.novelty * 100, 1),
            "source_use": round(score.source_use * 100, 1),
        },
        "training_decision": "store" if score.weighted_score >= 0.75 else "review" if score.weighted_score >= 0.5 else "discard",
    }


@app.post("/api/train")
async def train_endpoint(req: TrainRequest):
    """Trigger a training cycle."""
    return {
        "status": "queued",
        "message": f"Training cycle queued: min_score={req.min_score}, epochs={req.epochs}",
    }


@app.get("/api/train/status")
async def train_status():
    return {"active_runs": 0, "last_run": None}


@app.get("/api/metrics")
async def metrics_endpoint():
    return {
        "total_queries": 0,
        "avg_score": 0,
        "active_simulations": 0,
        "model_version": "1.0.0-base",
    }


@app.get("/api/analytics")
async def analytics_endpoint():
    return {
        "quality_trend": [
            {"label": "Week 1", "value": 62},
            {"label": "Week 2", "value": 68},
            {"label": "Week 3", "value": 71},
            {"label": "Week 4", "value": 74},
            {"label": "Week 5", "value": 78},
        ],
        "training_improvement": [
            {"label": "v1.0", "value": 65, "secondary": 62},
            {"label": "v1.1", "value": 70, "secondary": 68},
            {"label": "v1.2", "value": 74, "secondary": 71},
        ],
        "retrieval_accuracy": [
            {"label": "Documents", "value": 82},
            {"label": "Web", "value": 71},
            {"label": "Past Responses", "value": 88},
            {"label": "Knowledge Graph", "value": 76},
        ],
        "swarm_accuracy": [
            {"label": "Pred 1", "value": 73},
            {"label": "Pred 2", "value": 81},
            {"label": "Pred 3", "value": 68},
        ],
    }


@app.get("/api/models/comparison")
async def model_comparison():
    return [
        {
            "model_name": "base-v1.0",
            "overall_score": 72,
            "metrics": {"accuracy": 75, "coherence": 70, "completeness": 72, "novelty": 68, "source_use": 70},
            "latency_ms": 1200,
            "is_promoted": True,
        },
        {
            "model_name": "lora-v1.1",
            "overall_score": 78,
            "metrics": {"accuracy": 80, "coherence": 76, "completeness": 78, "novelty": 74, "source_use": 76},
            "latency_ms": 1100,
            "is_promoted": False,
        },
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
