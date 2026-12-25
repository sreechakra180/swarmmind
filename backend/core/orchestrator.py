"""Main orchestration engine that coordinates all layers."""

from __future__ import annotations

import time
import structlog

from backend.core.classifier import classify_query
from backend.core.models import (
    EvaluationResult,
    GenerationMode,
    QueryClassification,
    QueryRequest,
    QueryResponse,
    ScoredResponse,
    SimulationRequest,
    SimulationResult,
)
from backend.core.router import RouteDecision, route_query

logger = structlog.get_logger(__name__)


class Orchestrator:
    """Coordinates classification → routing → retrieval → generation → evaluation.

    Each layer is injected via constructor so tests can substitute mocks.
    """

    def __init__(
        self,
        retriever: object | None = None,
        rag_generator: object | None = None,
        swarm_engine: object | None = None,
        swarm_generator: object | None = None,
        hybrid_generator: object | None = None,
        direct_generator: object | None = None,
        scorer: object | None = None,
        short_term_memory: object | None = None,
    ) -> None:
        self.retriever = retriever
        self.rag_generator = rag_generator
        self.swarm_engine = swarm_engine
        self.swarm_generator = swarm_generator
        self.hybrid_generator = hybrid_generator
        self.direct_generator = direct_generator
        self.scorer = scorer
        self.short_term_memory = short_term_memory

    # ── Main query pipeline ───────────────────────────────────────────────

    async def process_query(self, request: QueryRequest) -> QueryResponse:
        """End-to-end query processing pipeline."""
        start = time.monotonic()

        # 1. Classify
        classification = classify_query(request.query)
        logger.info("classified", type=classification.query_type.value, confidence=classification.confidence)

        # 2. Route
        decision = route_query(request, classification)
        logger.info("routed", mode=decision.mode.value, reasoning=decision.reasoning)

        # 3. Retrieve (if needed)
        retrieval_context: list[str] = []
        sources: list[dict] = []
        if decision.use_rag and self.retriever:
            retrieval_result = await self.retriever.retrieve(request.query, top_k=10)
            retrieval_context = [chunk.content for chunk in retrieval_result.chunks]
            sources = [
                {"source": chunk.source, "content": chunk.content[:200], "score": score}
                for chunk, score in zip(retrieval_result.chunks, retrieval_result.scores)
            ]

        # 4. Generate
        scored = await self._generate(request, decision, classification, retrieval_context)

        # 5. Evaluate
        if self.scorer:
            eval_result = await self.scorer.score(
                query=request.query,
                response=scored.response,
                context=retrieval_context,
            )
            scored.scores = {
                "accuracy": eval_result.accuracy,
                "coherence": eval_result.coherence,
                "completeness": eval_result.completeness,
                "novelty": eval_result.novelty,
                "source_use": eval_result.source_use,
            }
            scored.weighted_score = eval_result.weighted_score

        # 6. Store in short-term memory
        if self.short_term_memory:
            await self.short_term_memory.add(
                role="user", content=request.query, metadata={"mode": decision.mode.value}
            )
            await self.short_term_memory.add(
                role="assistant", content=scored.response, metadata={"score": scored.weighted_score}
            )

        elapsed = time.monotonic() - start
        logger.info("query_processed", mode=decision.mode.value, score=scored.weighted_score, elapsed=f"{elapsed:.2f}s")

        return QueryResponse(
            query=request.query,
            answer=scored.response,
            scores=scored.scores,
            weighted_score=scored.weighted_score,
            mode_used=decision.mode,
            sources=sources,
            classification=classification,
            simulation_id=None,
        )

    async def _generate(
        self,
        request: QueryRequest,
        decision: RouteDecision,
        classification: QueryClassification,
        context: list[str],
    ) -> ScoredResponse:
        """Dispatch to the appropriate generator based on routing decision."""
        prompt = request.query
        if context:
            ctx_block = "\n\n".join(context[:5])
            prompt = f"Context:\n{ctx_block}\n\nQuestion: {request.query}"

        if decision.mode == GenerationMode.RAG and self.rag_generator:
            response = await self.rag_generator.generate(prompt, context=context)
        elif decision.mode == GenerationMode.SWARM:
            # Run swarm simulation first
            swarm_answer = ""
            if self.swarm_engine:
                sim_request = SimulationRequest(
                    query=request.query,
                    num_agents=decision.num_agents,
                    rounds=decision.rounds,
                    rag_context=[{"content": c} for c in context],
                )
                sim_result = await self.swarm_engine.simulate(sim_request)
                swarm_answer = sim_result.consensus_answer
            if self.swarm_generator:
                response = await self.swarm_generator.generate(
                    prompt, context=context, swarm_consensus=swarm_answer
                )
            else:
                response = swarm_answer or "Swarm simulation produced no consensus."
        elif decision.mode == GenerationMode.HYBRID:
            # RAG + Swarm
            rag_context = context
            swarm_answer = ""
            if self.swarm_engine:
                sim_request = SimulationRequest(
                    query=request.query,
                    num_agents=decision.num_agents,
                    rounds=decision.rounds,
                    rag_context=[{"content": c} for c in context],
                )
                sim_result = await self.swarm_engine.simulate(sim_request)
                swarm_answer = sim_result.consensus_answer
            if self.hybrid_generator:
                response = await self.hybrid_generator.generate(
                    prompt, context=rag_context, swarm_consensus=swarm_answer
                )
            else:
                response = swarm_answer or (rag_context[0] if rag_context else "No answer generated.")
        else:
            # Direct LLM
            if self.direct_generator:
                response = await self.direct_generator.generate(prompt)
            else:
                response = f"[Direct mode] Received query: {request.query}"

        return ScoredResponse(
            response=response,
            scores={"accuracy": 0.0, "coherence": 0.0, "completeness": 0.0, "novelty": 0.0, "source_use": 0.0},
            weighted_score=0.0,
            sources=[],
            classification=classification,
            mode_used=decision.mode,
        )

    # ── Standalone simulation ─────────────────────────────────────────────

    async def run_simulation(self, request: SimulationRequest) -> SimulationResult:
        """Run a standalone swarm simulation."""
        if not self.swarm_engine:
            raise RuntimeError("Swarm engine not configured")
        return await self.swarm_engine.simulate(request)
