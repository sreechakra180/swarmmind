"""Individual evaluation metric implementations.

Five metrics:
1. Accuracy — factual correctness
2. Coherence — logical flow and readability
3. Completeness — coverage of the question
4. Novelty — originality of insight
5. Source Use — effective use of provided context
"""

from __future__ import annotations

import re
import math
from collections import Counter


def compute_accuracy(
    query: str,
    response: str,
    reference: str | None = None,
    context: list[str] | None = None,
) -> float:
    """Estimate factual accuracy.

    Heuristic approach:
    - If reference is provided, compute ROUGE-L style overlap
    - Otherwise, use proxy signals: specificity, hedging language, contradictions
    """
    if reference:
        return _rouge_l_score(response, reference)

    score = 0.5  # baseline

    # Reward specific claims (numbers, dates, proper nouns)
    specifics = len(re.findall(r'\b\d{4}\b|\b\d+\.?\d*%?\b|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+', response))
    score += min(0.2, specifics * 0.03)

    # Penalize excessive hedging
    hedging = len(re.findall(
        r'\b(might|maybe|perhaps|possibly|I think|I believe|not sure|uncertain)\b',
        response.lower()
    ))
    score -= min(0.15, hedging * 0.03)

    # Penalize contradictions within response
    contradiction_markers = len(re.findall(r'\b(however|but|although|on the other hand|conversely)\b', response.lower()))
    if contradiction_markers > 3:
        score -= 0.1

    # Reward source alignment if context provided
    if context:
        context_terms = set()
        for ctx in context:
            context_terms.update(ctx.lower().split())
        response_terms = set(response.lower().split())
        overlap = len(context_terms & response_terms) / max(len(response_terms), 1)
        score += min(0.15, overlap * 0.3)

    return max(0.0, min(1.0, score))


def compute_coherence(response: str) -> float:
    """Measure logical flow and readability.

    Signals:
    - Sentence length variation (natural writing has variety)
    - Transition words between sentences
    - Paragraph structure
    - No abrupt topic shifts
    """
    if not response.strip():
        return 0.0

    sentences = re.split(r'[.!?]+', response)
    sentences = [s.strip() for s in sentences if s.strip()]

    if len(sentences) < 1:
        return 0.3

    score = 0.5

    # Sentence length variety
    lengths = [len(s.split()) for s in sentences]
    if len(lengths) > 1:
        mean_len = sum(lengths) / len(lengths)
        variance = sum((l - mean_len) ** 2 for l in lengths) / len(lengths)
        cv = math.sqrt(variance) / mean_len if mean_len > 0 else 0
        # Moderate variation is ideal
        if 0.2 < cv < 0.8:
            score += 0.15
        elif cv > 1.5:
            score -= 0.1

    # Transition words
    transitions = len(re.findall(
        r'\b(furthermore|moreover|additionally|however|therefore|consequently|'
        r'thus|hence|nevertheless|nonetheless|in addition|on the other hand|'
        r'similarly|conversely|meanwhile|subsequently)\b',
        response.lower()
    ))
    score += min(0.15, transitions * 0.04)

    # Paragraph structure (double newlines)
    paragraphs = response.split('\n\n')
    if 2 <= len(paragraphs) <= 6:
        score += 0.1
    elif len(paragraphs) > 10:
        score -= 0.05

    # Average sentence length (not too short, not too long)
    avg_length = sum(lengths) / len(lengths)
    if 10 <= avg_length <= 30:
        score += 0.1
    elif avg_length > 50:
        score -= 0.1

    return max(0.0, min(1.0, score))


def compute_completeness(
    query: str,
    response: str,
    context: list[str] | None = None,
) -> float:
    """Measure how completely the response addresses the query.

    Signals:
    - Coverage of query terms in response
    - Response length relative to query complexity
    - Presence of structured elements (lists, headings)
    """
    if not response.strip():
        return 0.0

    query_terms = set(re.findall(r'\b[a-z]{3,}\b', query.lower()))
    response_terms = set(re.findall(r'\b[a-z]{3,}\b', response.lower()))

    # Remove stop words
    stop_words = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "have", "has",
        "had", "do", "does", "did", "will", "would", "shall", "should", "may",
        "might", "must", "can", "could", "of", "in", "to", "for", "with", "on",
        "at", "from", "by", "about", "as", "into", "through", "during", "this",
        "that", "and", "but", "or", "not", "you", "your", "what", "which", "who",
        "how", "when", "where", "why",
    }
    query_terms -= stop_words
    response_terms -= stop_words

    if not query_terms:
        return 0.5

    # Term coverage
    covered = len(query_terms & response_terms)
    coverage = covered / len(query_terms)

    score = coverage * 0.5

    # Response length bonus (longer responses tend to be more complete)
    word_count = len(response.split())
    if word_count > 100:
        score += 0.15
    elif word_count > 50:
        score += 0.1
    elif word_count < 20:
        score -= 0.1

    # Structured elements bonus
    if re.search(r'^\s*[-*•]\s', response, re.MULTILINE):  # bullet points
        score += 0.1
    if re.search(r'^\s*\d+\.\s', response, re.MULTILINE):  # numbered lists
        score += 0.1
    if re.search(r'^#+\s', response, re.MULTILINE):  # headings
        score += 0.05

    # Context coverage (if provided)
    if context:
        context_terms = set()
        for ctx in context:
            context_terms.update(re.findall(r'\b[a-z]{4,}\b', ctx.lower()))
        context_covered = len(context_terms & response_terms) / max(len(context_terms), 1)
        score += min(0.15, context_covered * 0.3)

    return max(0.0, min(1.0, score))


def compute_novelty(
    query: str,
    response: str,
    context: list[str] | None = None,
) -> float:
    """Measure originality and novelty of the response.

    High novelty: unique insights, creative analogies, non-obvious connections
    Low novelty: just restating the question or context
    """
    if not response.strip():
        return 0.0

    score = 0.5

    # Check if response just echoes the query
    query_words = set(query.lower().split())
    response_lower = response.lower()
    echo_ratio = sum(1 for w in query_words if w in response_lower) / max(len(query_words), 1)
    if echo_ratio > 0.8:
        score -= 0.2  # too echoey

    # Creative language markers
    creative_markers = len(re.findall(
        r'\b(analogy|metaphor|imagine|think of it like|in other words|'
        r'essentially|fundamentally|paradoxically|interestingly|'
        r'surprisingly|notably|crucially)\b',
        response_lower
    ))
    score += min(0.15, creative_markers * 0.04)

    # Novel combinations (words not in context)
    if context:
        context_words = set()
        for ctx in context:
            context_words.update(ctx.lower().split())
        response_words = set(response_lower.split())
        novel_words = response_words - context_words - query_words
        novelty_ratio = len(novel_words) / max(len(response_words), 1)
        score += min(0.2, novelty_ratio * 0.5)

    # Length and depth (longer, more detailed responses tend to be more novel)
    sentences = re.split(r'[.!?]+', response)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
    if len(sentences) > 5:
        score += 0.1

    return max(0.0, min(1.0, score))


def compute_source_use(
    response: str,
    context: list[str],
) -> float:
    """Measure how effectively the response uses provided source context.

    Signals:
    - Direct quotes or paraphrases from context
    - Source attribution
    - Not just copying but synthesizing
    """
    if not context or not response.strip():
        return 0.0 if context else 0.5  # no context to use

    score = 0.0
    response_lower = response.lower()

    # Check for source references
    source_refs = len(re.findall(r'\[source[:\s]|according to|as stated in|based on', response_lower))
    score += min(0.2, source_refs * 0.07)

    # Content overlap with context (synthesis, not copying)
    context_combined = " ".join(context).lower()
    context_words = set(re.findall(r'\b[a-z]{4,}\b', context_combined))
    response_words = set(re.findall(r'\b[a-z]{4,}\b', response_lower))

    if context_words:
        overlap = len(context_words & response_words) / len(context_words)
        # Good overlap but not verbatim copying
        if 0.2 < overlap < 0.7:
            score += 0.35
        elif overlap >= 0.7:
            score += 0.2  # might be too much copying
        else:
            score += overlap * 0.3

    # Check for verbatim copying (penalize)
    for ctx in context[:3]:
        # Check for exact substrings longer than 50 chars
        for i in range(0, len(ctx) - 50, 50):
            chunk = ctx[i:i+50]
            if chunk.lower() in response_lower:
                score -= 0.05

    # Multi-source synthesis bonus
    sources_used = 0
    for ctx in context[:5]:
        ctx_terms = set(re.findall(r'\b[a-z]{5,}\b', ctx.lower()))
        if ctx_terms and len(ctx_terms & response_words) / len(ctx_terms) > 0.1:
            sources_used += 1
    if sources_used >= 2:
        score += 0.15

    return max(0.0, min(1.0, score))


def _rouge_l_score(prediction: str, reference: str) -> float:
    """Compute ROUGE-L F1 score between prediction and reference."""
    pred_tokens = prediction.lower().split()
    ref_tokens = reference.lower().split()

    if not pred_tokens or not ref_tokens:
        return 0.0

    # LCS length
    lcs_len = _lcs_length(pred_tokens, ref_tokens)

    precision = lcs_len / len(pred_tokens) if pred_tokens else 0.0
    recall = lcs_len / len(ref_tokens) if ref_tokens else 0.0

    if precision + recall < 1e-9:
        return 0.0

    return 2 * precision * recall / (precision + recall)


def _lcs_length(a: list[str], b: list[str]) -> int:
    """Compute longest common subsequence length."""
    m, n = len(a), len(b)
    # Optimize memory: only need previous row
    prev = [0] * (n + 1)
    for i in range(1, m + 1):
        curr = [0] * (n + 1)
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = max(prev[j], curr[j - 1])
        prev = curr
    return prev[n]
