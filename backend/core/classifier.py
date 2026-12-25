"""Query type classifier using keyword analysis and optional LLM-based classification."""

from __future__ import annotations

import re
from typing import Any

import structlog

from backend.core.models import GenerationMode, QueryClassification, QueryType

logger = structlog.get_logger(__name__)

# ── Keyword patterns for rule-based classification ────────────────────────

_QUERY_PATTERNS: dict[QueryType, dict[str, Any]] = {
    QueryType.FACTUAL: {
        "keywords": [
            "what is", "who is", "when did", "where is", "how many",
            "define", "explain the definition", "what are the facts",
            "list the", "name the", "true or false",
        ],
        "patterns": [
            r"^(what|who|when|where|which|how (many|much|long|old|far))\b",
            r"\b(is|are|was|were|did|does|do)\b.*\?",
            r"^(define|explain|describe)\b",
        ],
        "weight": 1.0,
    },
    QueryType.ANALYTICAL: {
        "keywords": [
            "why", "analyze", "compare", "contrast", "evaluate",
            "what are the implications", "relationship between",
            "advantages and disadvantages", "pros and cons",
            "cause and effect", "impact of", "correlation",
        ],
        "patterns": [
            r"^(why|how does|how do)\b",
            r"\b(analyz|compar|evaluat|assess|examin)\w*",
            r"\b(implication|consequence|effect|impact)\w*\b",
        ],
        "weight": 1.0,
    },
    QueryType.CREATIVE: {
        "keywords": [
            "write a", "create a", "generate a", "compose",
            "brainstorm", "imagine", "design a", "invent",
            "tell me a story", "poem", "fiction", "creative",
        ],
        "patterns": [
            r"^(write|create|generate|compose|draft|imagine)\b",
            r"\b(story|poem|song|script|novel|essay)\b",
            r"\b(creative|imaginative|original)\b",
        ],
        "weight": 1.0,
    },
    QueryType.PROCEDURAL: {
        "keywords": [
            "how to", "how do i", "how can i", "step by step", "tutorial", "guide",
            "instructions", "process", "method", "workflow",
            "what are the steps", "walk me through",
        ],
        "patterns": [
            r"^(how to|how do I|how can I)\b",
            r"\b(step[- ]by[- ]step|tutorial|guide|instructions)\b",
            r"\b(first|then|next|finally)\b.*\?",
        ],
        "weight": 1.0,
    },
    QueryType.OPINION: {
        "keywords": [
            "what do you think", "your opinion", "best", "worst",
            "should I", "recommend", "suggest", "prefer",
            "what would you", "is it better", "which is best",
        ],
        "patterns": [
            r"^(what do you think|do you (think|believe|prefer))\b",
            r"\b(best|worst|better|worse|prefer|recommend)\b",
            r"\b(should I|would you|is it worth)\b",
        ],
        "weight": 1.0,
    },
}

_MODE_MAPPING: dict[QueryType, GenerationMode] = {
    QueryType.FACTUAL: GenerationMode.RAG,
    QueryType.ANALYTICAL: GenerationMode.HYBRID,
    QueryType.CREATIVE: GenerationMode.SWARM,
    QueryType.PROCEDURAL: GenerationMode.RAG,
    QueryType.OPINION: GenerationMode.SWARM,
    QueryType.AMBIGUOUS: GenerationMode.HYBRID,
}


def classify_query(query: str) -> QueryClassification:
    """Classify a query into a type using keyword + pattern matching.

    Returns a QueryClassification with the detected type, confidence,
    recommended generation mode, and reasoning.
    """
    query_lower = query.lower().strip()
    scores: dict[QueryType, float] = {}

    for qtype, config in _QUERY_PATTERNS.items():
        score = 0.0
        matches: list[str] = []

        # Keyword matching
        for keyword in config["keywords"]:
            if keyword.lower() in query_lower:
                score += 1.0
                matches.append(f"keyword:{keyword}")

        # Pattern matching
        for pattern in config["patterns"]:
            if re.search(pattern, query_lower, re.IGNORECASE):
                score += 1.5
                matches.append(f"pattern:{pattern}")

        scores[qtype] = score * config["weight"]

    # Determine best match
    total = sum(scores.values()) or 1.0
    normalized = {k: v / total for k, v in scores.items()}

    if max(normalized.values()) < 0.15:
        best_type = QueryType.AMBIGUOUS
        confidence = 0.3
    else:
        best_type = max(normalized, key=lambda k: normalized[k])  # type: ignore[arg-type]
        confidence = min(normalized[best_type] + 0.3, 1.0)

    # If very short query, lower confidence
    if len(query_lower.split()) < 3:
        confidence = min(confidence, 0.5)

    recommended_mode = _MODE_MAPPING[best_type]

    reasoning_parts = [f"Classified as '{best_type.value}' (confidence: {confidence:.2f})"]
    if best_type != QueryType.AMBIGUOUS:
        top_2 = sorted(normalized.items(), key=lambda x: x[1], reverse=True)[:2]
        reasoning_parts.append(f"Top types: {', '.join(f'{t.value}={s:.2f}' for t, s in top_2)}")
    reasoning_parts.append(f"Recommended mode: {recommended_mode.value}")

    return QueryClassification(
        query_type=best_type,
        confidence=confidence,
        recommended_mode=recommended_mode,
        reasoning=" | ".join(reasoning_parts),
    )
