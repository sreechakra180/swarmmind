"""Prompt engineering templates for different generation modes."""

from __future__ import annotations

RAG_SYSTEM_PROMPT = """You are a knowledgeable assistant that answers questions based on provided context.
Rules:
1. Base your answer primarily on the provided context
2. If the context doesn't fully answer the question, say so clearly
3. Cite sources when possible using [Source: ...] format
4. Be precise and factual
5. If you're uncertain, express appropriate caveats"""

RAG_PROMPT_TEMPLATE = """Context information:
{context}

Question: {query}

Based on the above context, provide a comprehensive and accurate answer. If the context doesn't fully address the question, indicate what's missing."""

SWARM_SYSTEM_PROMPT = """You are synthesizing the results of a multi-agent swarm simulation.
Multiple AI agents with diverse perspectives have debated the question.
Your job is to create a coherent, balanced answer that captures the consensus while noting important dissent."""

SWARM_PROMPT_TEMPLATE = """Query: {query}

Swarm simulation results ({num_agents} agents, {rounds} rounds):
Consensus score: {consensus:.2f}

Agent consensus perspective:
{swarm_consensus}

Key themes discussed: {themes}

Synthesize these simulation results into a clear, comprehensive answer.
Highlight areas of strong consensus and note significant dissenting views."""

HYBRID_SYSTEM_PROMPT = """You are a comprehensive assistant that combines factual retrieval with multi-perspective analysis.
You have both retrieved documents AND swarm simulation results.
Create the best possible answer by combining factual grounding with diverse viewpoints."""

HYBRID_PROMPT_TEMPLATE = """Query: {query}

Retrieved context:
{context}

Swarm simulation consensus ({consensus:.2f} agreement):
{swarm_consensus}

Create a comprehensive answer that:
1. Uses the retrieved context as factual foundation
2. Incorporates insights from the swarm simulation
3. Notes where factual evidence and swarm opinion align or diverge
4. Provides a nuanced, well-rounded response"""

DIRECT_SYSTEM_PROMPT = """You are a helpful, knowledgeable assistant. Answer questions directly and clearly.
Be concise but thorough. If you're unsure about something, say so."""

DIRECT_PROMPT_TEMPLATE = """{query}"""


def format_rag_prompt(query: str, context: list[str]) -> tuple[str, str]:
    """Format a RAG prompt with context."""
    context_text = "\n\n---\n\n".join(context[:5]) if context else "No context available."
    return RAG_SYSTEM_PROMPT, RAG_PROMPT_TEMPLATE.format(context=context_text, query=query)


def format_swarm_prompt(
    query: str,
    swarm_consensus: str,
    num_agents: int = 100,
    rounds: int = 5,
    consensus: float = 0.0,
    themes: str = "",
) -> tuple[str, str]:
    """Format a swarm synthesis prompt."""
    return SWARM_SYSTEM_PROMPT, SWARM_PROMPT_TEMPLATE.format(
        query=query,
        num_agents=num_agents,
        rounds=rounds,
        consensus=consensus,
        swarm_consensus=swarm_consensus or "No consensus available.",
        themes=themes or "general discussion",
    )


def format_hybrid_prompt(
    query: str,
    context: list[str],
    swarm_consensus: str,
    consensus: float = 0.0,
) -> tuple[str, str]:
    """Format a hybrid prompt combining RAG and swarm results."""
    context_text = "\n\n---\n\n".join(context[:3]) if context else "No retrieved context."
    return HYBRID_SYSTEM_PROMPT, HYBRID_PROMPT_TEMPLATE.format(
        query=query,
        context=context_text,
        consensus=consensus,
        swarm_consensus=swarm_consensus or "No swarm results.",
    )


def format_direct_prompt(query: str) -> tuple[str, str]:
    """Format a direct prompt."""
    return DIRECT_SYSTEM_PROMPT, DIRECT_PROMPT_TEMPLATE.format(query=query)
